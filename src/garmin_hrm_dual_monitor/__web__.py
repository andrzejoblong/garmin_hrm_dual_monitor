"""CLI entry point for web dashboard."""

import argparse
import asyncio

from .web_server import main as web_main


def main():
    """Main entry point for web dashboard."""
    parser = argparse.ArgumentParser(description="Garmin HRM-Dual Web Dashboard")
    parser.add_argument(
        "--csv-file",
        "-f",
        type=str,
        help="CSV file to display (optional, for viewing saved data)",
    )
    parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=8080,
        help="Port to run web server on (default: 8080)",
    )
    args = parser.parse_args()
    
    try:
        asyncio.run(web_main(csv_file=args.csv_file, port=args.port))
    except KeyboardInterrupt:
        print("\nWeb server stopped")


if __name__ == "__main__":
    main()
