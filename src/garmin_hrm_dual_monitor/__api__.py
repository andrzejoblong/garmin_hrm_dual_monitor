"""Standalone FastAPI server entry point."""
# pyright: reportMissingImports=false
import uvicorn

from .api.app import app


def main() -> None:
    """Start the Garmin HRM API server."""
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")


if __name__ == "__main__":
    main()
