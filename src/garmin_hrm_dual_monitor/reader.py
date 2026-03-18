# pyright: reportMissingImports=false

import asyncio
import csv
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Protocol

from bleak import BleakClient, BleakScanner
from sqlmodel.ext.asyncio.session import AsyncSession

from .api.routers.ws import ConnectionManager
from .repositories.sample import SampleRepository
from .services.training_service import TrainingService

HR_UUID = "00002a37-0000-1000-8000-00805f9b34fb"
BATTERY_UUID = "00002a19-0000-1000-8000-00805f9b34fb"

# Device Information
DEVICE_INFO = {
    "Manufacturer Name": "00002a29-0000-1000-8000-00805f9b34fb",
    "Model Number": "00002a24-0000-1000-8000-00805f9b34fb",
    "Serial Number": "00002a25-0000-1000-8000-00805f9b34fb",
    "Firmware Revision": "00002a26-0000-1000-8000-00805f9b34fb",
    "Hardware Revision": "00002a27-0000-1000-8000-00805f9b34fb",
    "Software Revision": "00002a28-0000-1000-8000-00805f9b34fb",
}

# Global variables for connection monitoring
last_reading_time = None
is_sensor_contact = False
debug_mode = False  # Set to True to see raw data
last_rr_time = None  # Track when we last received RR intervals
last_flush_time = None  # Track when we last flushed CSV to disk
skip_invalid_samples = False  # Whether to skip invalid samples in CSV


class DataSink(Protocol):
    async def on_sample(self, sample_dict: dict) -> None:
        pass


class CsvDataSink:
    def __init__(self, path: str, flush_interval: int, skip_invalid: bool):
        self._path = Path(path)
        self._flush_interval = flush_interval
        self._skip_invalid = skip_invalid
        self._file = open(self._path, "w", newline="")
        self._writer = csv.DictWriter(
            self._file,
            fieldnames=[
                "timestamp",
                "heart_rate",
                "contact_detected",
                "rr_avg_ms",
                "rr_count",
                "rr_intervals_ms",
                "raw_data",
            ],
        )
        self._writer.writeheader()
        self._last_flush_time: datetime | None = datetime.now()

    @property
    def path(self) -> Path:
        return self._path

    async def on_sample(self, sample_dict: dict) -> None:
        if self._skip_invalid and not sample_dict.get("is_valid", True):
            return

        rr_avg = sample_dict.get("rr_avg_ms")
        rr_intervals = sample_dict.get("rr_intervals", [])
        rr_list = ",".join([f"{rr:.1f}" for rr in rr_intervals]) if rr_intervals else ""

        self._writer.writerow(
            {
                "timestamp": sample_dict.get("timestamp"),
                "heart_rate": sample_dict.get("heart_rate"),
                "contact_detected": sample_dict.get("contact_detected"),
                "rr_avg_ms": f"{rr_avg:.1f}" if isinstance(rr_avg, (int, float)) else "",
                "rr_count": sample_dict.get("rr_count", 0),
                "rr_intervals_ms": rr_list,
                "raw_data": sample_dict.get("raw_data", ""),
            }
        )

        if self._last_flush_time is None:
            self._last_flush_time = datetime.now()

        time_since_flush = (datetime.now() - self._last_flush_time).total_seconds()
        if time_since_flush >= self._flush_interval:
            self._file.flush()
            self._last_flush_time = datetime.now()

    def close(self) -> None:
        self._file.flush()
        self._file.close()


class WebSocketDataSink:
    def __init__(self, manager: ConnectionManager):
        self._manager = manager

    async def on_sample(self, sample_dict: dict) -> None:
        await self._manager.broadcast(sample_dict)


class DbDataSink:
    def __init__(self, training_id: int, session_factory: Callable[[], AsyncSession]):
        self._training_id = training_id
        self._session_factory = session_factory

    async def on_sample(self, sample_dict: dict) -> None:
        async with self._session_factory() as session:
            await self._save_sample(session, sample_dict)

    async def _save_sample(self, session: AsyncSession, sample_dict: dict) -> None:
        training_service = TrainingService(session)
        training = await training_service.get(self._training_id)
        if training is None:
            return

        timestamp_raw = sample_dict.get("timestamp")
        timestamp = (
            datetime.fromisoformat(timestamp_raw)
            if isinstance(timestamp_raw, str)
            else datetime.utcnow()
        )

        repository = SampleRepository(session)
        await repository.add(
            training_id=self._training_id,
            heart_rate=int(sample_dict.get("heart_rate", 0)),
            contact_detected=bool(sample_dict.get("contact_detected", True)),
            rr_intervals=list(sample_dict.get("rr_intervals", [])),
            raw_data=sample_dict.get("raw_data"),
            timestamp=timestamp,
        )


class _LegacyWebServerDataSink:
    def __init__(self, web_server):
        self._web_server = web_server

    async def on_sample(self, sample_dict: dict) -> None:
        await self._web_server.broadcast_hr_data(sample_dict)


def parse_heart_rate(data: bytearray, debug: bool = False) -> tuple[int, bool, dict]:
    """Parse heart rate data from BLE characteristic.

    Args:
        data: Raw bytearray from heart rate characteristic
        debug: If True, return additional debug information

    Returns:
        Tuple of (heart_rate in bpm, sensor_contact_detected, debug_info)
    """
    flag = data[0]
    hr_format = flag & 0x01
    sensor_contact_status = (flag >> 1) & 0x03  # Bits 1-2: Sensor Contact Status
    energy_expended_present = (flag >> 3) & 0x01  # Bit 3
    rr_interval_present = (flag >> 4) & 0x01  # Bit 4

    # Sensor contact status interpretation:
    # 0x00 = Not supported (feature not available) - assume contact OK
    # 0x01 = Supported and detected
    # 0x02 = Supported but NOT detected
    # 0x03 = Supported and detected
    if sensor_contact_status == 0x00:
        # Feature not supported - assume sensor is in contact
        contact_detected = True
        contact_supported = False
    elif sensor_contact_status == 0x02:
        # Explicitly NOT in contact
        contact_detected = False
        contact_supported = True
    else:  # 0x01 or 0x03
        # Contact detected
        contact_detected = True
        contact_supported = True

    # Parse heart rate value
    offset = 1
    if hr_format == 0:
        hr_value = data[offset]
        offset += 1
    else:
        hr_value = int.from_bytes(data[offset:offset+2], byteorder="little")
        offset += 2

    # Parse Energy Expended if present
    energy_expended = None
    if energy_expended_present:
        energy_expended = int.from_bytes(data[offset:offset+2], byteorder="little")
        offset += 2

    # Parse RR-Intervals if present
    rr_intervals = []
    if rr_interval_present and offset < len(data):
        # RR intervals are in 1/1024 second resolution
        while offset + 1 < len(data):
            rr_raw = int.from_bytes(data[offset:offset+2], byteorder="little")
            rr_ms = (rr_raw / 1024.0) * 1000  # Convert to milliseconds
            rr_intervals.append(rr_ms)
            offset += 2

    debug_info = {
        "raw_flag": f"0x{flag:02X}",
        "flag_binary": f"0b{flag:08b}",
        "hr_format": "UINT16" if hr_format else "UINT8",
        "contact_status_bits": f"0b{sensor_contact_status:02b}",
        "contact_status_value": sensor_contact_status,
        "contact_supported": contact_supported,
        "energy_expended_present": energy_expended_present,
        "rr_interval_present": rr_interval_present,
        "energy_expended": energy_expended,
        "rr_intervals": rr_intervals,
        "rr_count": len(rr_intervals),
        "raw_data": data.hex(" "),
    }

    return hr_value, contact_detected, debug_info


class _HeartRateHandler:
    def __init__(self, sinks: list[DataSink]):
        self._sinks = sinks

    def __call__(self, sender, data):
        global last_reading_time, is_sensor_contact, debug_mode, last_rr_time

        hr, contact_detected, debug_info = parse_heart_rate(data, debug=debug_mode)
        last_reading_time = datetime.now()
        is_sensor_contact = contact_detected

        if debug_mode:
            print(f"\n[DEBUG] Raw data: {debug_info['raw_data']}")
            print(f"[DEBUG] Flag byte: {debug_info['raw_flag']} ({debug_info['flag_binary']})")
            print(f"[DEBUG] HR Format: {debug_info['hr_format']}")
            print(f"[DEBUG] Contact status bits: {debug_info['contact_status_bits']} (value={debug_info['contact_status_value']})")
            print(f"[DEBUG] Contact feature supported: {debug_info['contact_supported']}")
            print(f"[DEBUG] Energy Expended present: {debug_info['energy_expended_present']}")
            print(f"[DEBUG] RR-Interval present: {debug_info['rr_interval_present']}")
            if debug_info['energy_expended'] is not None:
                print(f"[DEBUG] Energy Expended: {debug_info['energy_expended']} kJ")
            if debug_info['rr_intervals']:
                print(f"[DEBUG] RR-Intervals ({debug_info['rr_count']}): {[f'{rr:.1f}ms' for rr in debug_info['rr_intervals']]}")
            print(f"[DEBUG] Contact detected: {contact_detected}")

        # Show contact status only if the feature is supported
        if debug_info.get('contact_supported', True):
            if contact_detected:
                hr_display = f"Heart Rate: {hr} bpm [CONTACT OK]"
            else:
                hr_display = f"Heart Rate: {hr} bpm [WARNING: Sensor not in contact]"
        else:
            # Feature not supported, just show HR
            hr_display = f"Heart Rate: {hr} bpm"

        # Check if sample is valid (for --skip-invalid flag)
        is_valid_sample = True

        # Check RR intervals for abnormal values (poor sensor contact detection)
        if debug_info['rr_intervals'] and hr > 0:
            expected_rr = 60000 / hr  # Expected RR interval in ms based on heart rate
            avg_rr = sum(debug_info['rr_intervals']) / len(debug_info['rr_intervals'])

            # If measured RR is more than 2x expected, sensor contact is likely poor
            if avg_rr > expected_rr * 2.0:
                hr_display += f"\nWARNING: RR interval ({avg_rr:.0f} ms) >> expected ({expected_rr:.0f} ms) - Check sensor contact!"
                is_valid_sample = False

            # Update last RR time
            last_rr_time = last_reading_time
        else:
            # No RR intervals in this packet - check if it's been too long
            if last_rr_time is not None:
                time_since_rr = (last_reading_time - last_rr_time).total_seconds()
                if time_since_rr > 2.0:  # No RR intervals for more than 2 seconds
                    hr_display += f"\nWARNING: No RR intervals for {time_since_rr:.1f}s - Check sensor contact!"
                    is_valid_sample = False

        # Add RR interval info if present and not in debug mode
        if debug_info['rr_intervals'] and not debug_mode:
            rr_avg = sum(debug_info['rr_intervals']) / len(debug_info['rr_intervals'])
            hr_display += f" [RR: {rr_avg:.0f}ms]"

        print(hr_display)

        sample_dict = {
            'heart_rate': hr,
            'rr_intervals': debug_info['rr_intervals'],
            'rr_avg_ms': sum(debug_info['rr_intervals']) / len(debug_info['rr_intervals']) if debug_info['rr_intervals'] else None,
            'contact_detected': contact_detected,
            'timestamp': last_reading_time.isoformat(),
            'is_valid': is_valid_sample,
            'raw_data': debug_info['raw_data'],
            'rr_count': debug_info['rr_count'],
        }
        for sink in self._sinks:
            asyncio.create_task(sink.on_sample(sample_dict))


def hr_handler(sinks: list[DataSink]):
    return _HeartRateHandler(sinks)


def disconnected_callback(client):
    """Handle disconnection events."""
    print("\nWARNING: Device disconnected!")


async def main(
    enable_debug: bool = False,
    output_file: str | None = None,
    flush_interval: int = 10,
    skip_invalid: bool = False,
    web_dashboard: bool = False,
    web_port: int = 8080,
    sinks: list[DataSink] | None = None,
):
    global last_reading_time, is_sensor_contact, debug_mode, last_rr_time, last_flush_time, skip_invalid_samples

    debug_mode = enable_debug
    last_rr_time = None  # Initialize RR interval tracking
    last_flush_time = None  # Initialize flush tracking
    skip_invalid_samples = skip_invalid

    active_sinks = list(sinks or [])
    csv_sink: CsvDataSink | None = None

    # Setup web dashboard if requested
    if web_dashboard:
        from .web_server import HRWebServer

        web_server = HRWebServer(csv_file=output_file, port=web_port)
        await web_server.start()
        active_sinks.append(_LegacyWebServerDataSink(web_server))
        print("")  # Empty line for readability

    # Setup CSV logging if requested
    if output_file:
        csv_sink = CsvDataSink(path=output_file, flush_interval=flush_interval, skip_invalid=skip_invalid)
        active_sinks.append(csv_sink)
        print(f"📝 Logging to: {csv_sink.path.absolute()}\n")

    print("Scanning for BLE devices...")
    devices = await BleakScanner.discover(timeout=5.0)
    hrm_device = None
    for d in devices:
        if d.name and "HRM" in d.name:
            hrm_device = d
            break

    if hrm_device is None:
        raise RuntimeError("HRM sensor not found!")

    print(f"Connecting to {hrm_device.name} ({hrm_device.address})...")
    async with BleakClient(
        hrm_device.address, disconnected_callback=disconnected_callback
    ) as client:
        if not client.is_connected:
            print("Connection failed.")
            return
        print("Connected.")

        # Read battery level
        try:
            battery_level = await client.read_gatt_char(BATTERY_UUID)
            print(f"Battery level: {int(battery_level[0])}%")
        except Exception as e:
            print("Battery information unavailable or error:", e)

        # Read device information
        print("Device information:")
        for name, uuid in DEVICE_INFO.items():
            try:
                value = await client.read_gatt_char(uuid)
                print(f"  {name}: {value.decode(errors='ignore')}")
            except Exception:
                print(f"  {name}: unavailable")

        # Start live heart rate monitoring
        print("\nSubscribing to heart rate measurements (press Ctrl+C to exit)...")
        print("[CONTACT OK] = Sensor in contact | [WARNING] = No contact detected\n")
        
        if skip_invalid:
            print("Skip invalid mode: Only valid samples will be saved to CSV\n")

        await client.start_notify(HR_UUID, hr_handler(active_sinks))
        last_reading_time = datetime.now()

        try:
            while client.is_connected:
                await asyncio.sleep(1)

                # Check if we haven't received data for more than 5 seconds
                if last_reading_time and (datetime.now() - last_reading_time) > timedelta(
                    seconds=5
                ):
                    print("WARNING: No heart rate data received for 5 seconds...")

        except (KeyboardInterrupt, asyncio.CancelledError):
            print("\n\nStopping monitoring...")
        except Exception as e:
            print(f"\nError: {e}")
        finally:
            try:
                if client.is_connected:
                    await client.stop_notify(HR_UUID)
            except Exception:
                pass  # Ignore errors during cleanup

            if csv_sink:
                try:
                    csv_sink.close()
                    print(f"Data saved to: {output_file}")
                except Exception:
                    pass  # Ignore errors during file closing

if __name__ == "__main__":
    asyncio.run(main())
