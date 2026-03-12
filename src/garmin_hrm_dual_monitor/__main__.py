"""Main entry point for the Garmin HRM-Dual Monitor application."""

import argparse
import asyncio
import sys

from .reader import main as reader_main


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Garmin HRM-Dual Monitor")
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode to show raw BLE data",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=str,
        help="Output CSV file path for logging data (e.g., hrm_data.csv)",
    )
    parser.add_argument(
        "--flush-interval",
        type=int,
        default=10,
        help="Flush data to file every N seconds (default: 10)",
    )
    parser.add_argument(
        "--skip-invalid",
        action="store_true",
        help="Skip writing invalid samples (abnormal RR intervals or missing RR for >2s) to CSV",
    )
    parser.add_argument(
        "--web-dashboard",
        "-w",
        action="store_true",
        help="Enable web dashboard for live visualization (opens on http://localhost:8080)",
    )
    parser.add_argument(
        "--web-port",
        type=int,
        default=8080,
        help="Port for web dashboard (default: 8080)",
    )
    args = parser.parse_args()
    
    try:
        asyncio.run(reader_main(
            enable_debug=args.debug,
            output_file=args.output,
            flush_interval=args.flush_interval,
            skip_invalid=args.skip_invalid,
            web_dashboard=args.web_dashboard,
            web_port=args.web_port
        ))
    except KeyboardInterrupt:
        # Clean exit on Ctrl+C, message already printed by main()
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
