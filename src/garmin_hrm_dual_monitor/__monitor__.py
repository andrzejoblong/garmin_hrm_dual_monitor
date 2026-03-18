"""Standalone BLE monitor service - connects to API server."""
# pyright: reportMissingImports=false

import argparse
import asyncio
import sys
from datetime import datetime

import aiohttp

from .reader import main as reader_main


class HttpDataSink:
    """Sends heart rate samples to API server via HTTP."""

    def __init__(self, api_url: str, training_id: int):
        self.api_url = api_url
        self.training_id = training_id
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def on_sample(self, sample_dict: dict) -> None:
        """Send sample to API server."""
        session = await self._get_session()

        rr_intervals = sample_dict.get("rr_intervals", [])
        timestamp_str = sample_dict.get("timestamp")
        timestamp = datetime.fromisoformat(timestamp_str) if timestamp_str else datetime.utcnow()

        payload = {
            "heart_rate": sample_dict.get("heart_rate"),
            "contact_detected": sample_dict.get("contact_detected", True),
            "rr_avg_ms": sample_dict.get("rr_avg_ms"),
            "rr_count": len(rr_intervals),
            "rr_intervals_ms": rr_intervals if rr_intervals else None,
            "timestamp": timestamp.isoformat(),
        }

        try:
            async with session.post(
                f"{self.api_url}/api/trainings/{self.training_id}/samples", json=payload
            ) as resp:
                if resp.status not in (200, 201):
                    text = await resp.text()
                    print(
                        f"⚠️  Failed to send sample to API (HTTP {resp.status}): {text[:100]}"
                    )
        except Exception as e:
            print(f"⚠️  Error sending sample to API: {e}")

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()


async def create_training(api_url: str, name: str | None) -> int:
    """Create a new training session via API."""
    async with aiohttp.ClientSession() as session:
        payload = {"name": name}
        async with session.post(f"{api_url}/api/trainings", json=payload) as resp:
            if resp.status not in (200, 201):
                text = await resp.text()
                raise RuntimeError(f"Failed to create training (HTTP {resp.status}): {text}")
            data = await resp.json()
            return data["id"]


async def stop_training(api_url: str, training_id: int) -> None:
    """Stop training session via API."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{api_url}/api/trainings/{training_id}/stop"
        ) as resp:
            if resp.status not in (200, 201):
                print(f"⚠️  Failed to stop training (HTTP {resp.status})")


async def run_monitor_with_retry(args: argparse.Namespace) -> None:
    """Run BLE monitor with retry logic when sensor not found."""
    api_url = f"http://{args.api_host}:{args.api_port}"
    retry_delay = 5

    print(f"🔗 Connecting to API server at {api_url}...")

    # Create training session
    try:
        training_id = await create_training(api_url, args.training_name)
        print(f"✅ Created training session #{training_id}\n")
    except Exception as e:
        print(f"❌ Failed to connect to API server: {e}")
        print("\n💡 Make sure API server is running:")
        print("   poetry run garmin-hrm-api\n")
        sys.exit(1)

    http_sink = HttpDataSink(api_url, training_id)

    try:
        while True:
            try:
                await reader_main(
                    enable_debug=args.debug,
                    output_file=args.output,
                    flush_interval=args.flush_interval,
                    skip_invalid=args.skip_invalid,
                    web_dashboard=False,
                    web_port=8080,
                    sinks=[http_sink],
                )
                # If we reach here, sensor disconnected normally
                break
            except KeyboardInterrupt:
                raise
            except Exception as e:
                error_msg = str(e)
                if "HRM sensor not found" in error_msg or not error_msg:
                    print(f"\n🔍 Sensor not found. Retrying in {retry_delay}s...")
                    print("   (Make sure HRM-Dual is turned on and in range)")
                    print("   (Press Ctrl+C to exit)\n")
                    await asyncio.sleep(retry_delay)
                else:
                    print(f"\n❌ Error: {e}")
                    raise
    finally:
        print("\n🛑 Stopping training session...")
        await stop_training(api_url, training_id)
        await http_sink.close()
        print("✅ Monitor stopped\n")


def main() -> None:
    """Entry point for standalone monitor service."""
    parser = argparse.ArgumentParser(
        description="Garmin HRM-Dual BLE Monitor (connects to API server)"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode to show raw BLE data",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Output CSV file path for local logging (optional)",
    )
    parser.add_argument(
        "--flush-interval",
        type=int,
        default=10,
        help="Flush CSV data to file every N seconds (default: 10)",
    )
    parser.add_argument(
        "--skip-invalid",
        action="store_true",
        help="Skip writing invalid samples to CSV",
    )
    parser.add_argument(
        "--training-name",
        type=str,
        default=None,
        help="Optional training name",
    )
    parser.add_argument(
        "--api-host",
        type=str,
        default="localhost",
        help="API server host (default: localhost)",
    )
    parser.add_argument(
        "--api-port",
        type=int,
        default=8000,
        help="API server port (default: 8000)",
    )

    args = parser.parse_args()

    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("  Garmin HRM-Dual Monitor Service")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n")

    try:
        asyncio.run(run_monitor_with_retry(args))
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
