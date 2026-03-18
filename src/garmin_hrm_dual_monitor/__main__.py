"""Main entry point for the Garmin HRM-Dual Monitor application."""
# pyright: reportMissingImports=false

import argparse
import asyncio
import sys
import uvicorn

from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

from .api.app import app
from .api.routers.ws import manager as ws_manager
from .database import get_engine, init_db
from .reader import DbDataSink, WebSocketDataSink, main as reader_main
from .services.training_service import TrainingService


async def run_all(args: argparse.Namespace) -> None:
    """Run API server and BLE monitor with training lifecycle orchestration."""
    await init_db()

    session_factory = sessionmaker(get_engine(), class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as session:
        service = TrainingService(session)
        training = await service.start(name=getattr(args, "training_name", None))
    if training.id is None:
        raise RuntimeError("Failed to create training session")
    training_id = training.id

    db_sink = DbDataSink(training_id=training_id, session_factory=session_factory)
    ws_sink = WebSocketDataSink(ws_manager)

    config = uvicorn.Config(app, host="0.0.0.0", port=args.api_port, log_level="warning")
    server = uvicorn.Server(config)
    api_task = asyncio.create_task(server.serve())

    try:
        await reader_main(
            enable_debug=args.debug,
            output_file=args.output,
            flush_interval=args.flush_interval,
            skip_invalid=args.skip_invalid,
            web_dashboard=args.web_dashboard,
            web_port=args.web_port,
            sinks=[db_sink, ws_sink],
        )
    finally:
        async with session_factory() as session:
            service = TrainingService(session)
            await service.stop(training_id)

        server.should_exit = True
        try:
            await asyncio.wait_for(api_task, timeout=5.0)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            pass


def main() -> None:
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
    parser.add_argument(
        "--api-port",
        type=int,
        default=8000,
        help="Port for FastAPI server (default: 8000)",
    )
    parser.add_argument(
        "--training-name",
        type=str,
        default=None,
        help="Optional training name for persisted session",
    )
    args = parser.parse_args()

    try:
        asyncio.run(run_all(args))
    except KeyboardInterrupt:
        # Clean exit on Ctrl+C, message already printed by main()
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
