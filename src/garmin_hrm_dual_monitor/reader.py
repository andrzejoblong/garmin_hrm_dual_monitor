import asyncio
import csv
from datetime import datetime, timedelta
from pathlib import Path

from bleak import BleakClient, BleakScanner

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
csv_writer = None
csv_file = None
last_rr_time = None  # Track when we last received RR intervals
last_flush_time = None  # Track when we last flushed CSV to disk
skip_invalid_samples = False  # Whether to skip invalid samples in CSV
web_server = None  # Web server instance for live streaming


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


def hr_handler(sender, data):
    """Handle incoming heart rate data."""
    global last_reading_time, is_sensor_contact, debug_mode, csv_writer, last_rr_time, skip_invalid_samples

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

    # Write to CSV if enabled (skip if --skip-invalid and sample is invalid)
    if csv_writer and (not skip_invalid_samples or is_valid_sample):
        timestamp = last_reading_time.isoformat()
        rr_avg = sum(debug_info['rr_intervals']) / len(debug_info['rr_intervals']) if debug_info['rr_intervals'] else None
        rr_count = debug_info['rr_count']
        rr_list = ','.join([f"{rr:.1f}" for rr in debug_info['rr_intervals']]) if debug_info['rr_intervals'] else ''
        
        csv_writer.writerow({
            'timestamp': timestamp,
            'heart_rate': hr,
            'contact_detected': contact_detected,
            'rr_avg_ms': f"{rr_avg:.1f}" if rr_avg else '',
            'rr_count': rr_count,
            'rr_intervals_ms': rr_list,
            'raw_data': debug_info['raw_data']
        })
    
    # Broadcast to web dashboard if enabled
    if web_server:
        asyncio.create_task(web_server.broadcast_hr_data({
            'heart_rate': hr,
            'rr_intervals': debug_info['rr_intervals'],
            'rr_avg_ms': sum(debug_info['rr_intervals']) / len(debug_info['rr_intervals']) if debug_info['rr_intervals'] else None,
            'contact_detected': contact_detected,
            'timestamp': last_reading_time.isoformat(),
            'is_valid': is_valid_sample
        }))


def disconnected_callback(client):
    """Handle disconnection events."""
    print("\nWARNING: Device disconnected!")


async def main(enable_debug: bool = False, output_file: str = None, flush_interval: int = 10, skip_invalid: bool = False, web_dashboard: bool = False, web_port: int = 8080):
    """Main function to discover and monitor HRM Dual device.
    
    Args:
        enable_debug: Enable debug output showing raw BLE data
        output_file: Path to CSV file for logging data (optional)
        flush_interval: Flush CSV to disk every N seconds (default: 10)
        skip_invalid: Skip writing invalid samples to CSV (default: False)
        web_dashboard: Enable web dashboard for live visualization (default: False)
        web_port: Port for web dashboard (default: 8080)
    """
    global last_reading_time, is_sensor_contact, debug_mode, csv_writer, csv_file, last_rr_time, last_flush_time, skip_invalid_samples, web_server
    
    debug_mode = enable_debug
    last_rr_time = None  # Initialize RR interval tracking
    last_flush_time = None  # Initialize flush tracking
    skip_invalid_samples = skip_invalid

    # Setup web dashboard if requested
    if web_dashboard:
        from .web_server import HRWebServer
        web_server = HRWebServer(csv_file=output_file, port=web_port)
        await web_server.start()
        print("")  # Empty line for readability

    # Setup CSV logging if requested
    if output_file:
        csv_path = Path(output_file)
        csv_file = open(csv_path, 'w', newline='')
        csv_writer = csv.DictWriter(csv_file, fieldnames=[
            'timestamp', 'heart_rate', 'contact_detected', 
            'rr_avg_ms', 'rr_count', 'rr_intervals_ms', 'raw_data'
        ])
        csv_writer.writeheader()
        print(f"📝 Logging to: {csv_path.absolute()}\n")

    print("Scanning for BLE devices...")
    devices = await BleakScanner.discover(timeout=5.0)
    hrm_device = None
    for d in devices:
        if d.name and "HRM" in d.name:
            hrm_device = d
            break

    if hrm_device is None:
        print("HRM sensor not found!")
        return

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

        await client.start_notify(HR_UUID, hr_handler)
        last_reading_time = datetime.now()
        last_flush_time = datetime.now()

        try:
            while client.is_connected:
                await asyncio.sleep(1)

                # Check if we haven't received data for more than 5 seconds
                if last_reading_time and (datetime.now() - last_reading_time) > timedelta(
                    seconds=5
                ):
                    print("WARNING: No heart rate data received for 5 seconds...")
                
                # Flush CSV to disk periodically to prevent data loss
                if csv_file and last_flush_time:
                    time_since_flush = (datetime.now() - last_flush_time).total_seconds()
                    if time_since_flush >= flush_interval:
                        csv_file.flush()
                        last_flush_time = datetime.now()
                        if debug_mode:
                            print(f"[DEBUG] CSV flushed to disk (interval: {flush_interval}s)")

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
            
            # Close CSV file
            if csv_file:
                try:
                    csv_file.flush()  # Final flush before closing
                    csv_file.close()
                    if output_file:
                        print(f"Data saved to: {output_file}")
                except Exception:
                    pass  # Ignore errors during file closing

if __name__ == "__main__":
    asyncio.run(main())
