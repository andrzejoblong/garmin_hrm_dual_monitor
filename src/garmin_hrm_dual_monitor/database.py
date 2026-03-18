"""Database engine and session management."""

from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlmodel import SQLModel, create_engine
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.orm import sessionmaker

# Database file location — stored next to the package root
DB_PATH = Path.home() / ".garmin_hrm" / "hrm.db"
DB_URL = f"sqlite+aiosqlite:///{DB_PATH}"

# Async engine (used by FastAPI + repositories)
engine: AsyncEngine = None  # type: ignore[assignment]


def get_engine() -> AsyncEngine:
    """Get or create the async SQLAlchemy engine."""
    global engine
    if engine is None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        engine = create_async_engine(
            DB_URL,
            echo=False,
            connect_args={"check_same_thread": False},
        )
    return engine


async def init_db() -> None:
    """Create all tables if they don't exist."""
    # Import models to register them with SQLModel metadata
    from .models import DeviceInfo, HeartRateSample, Training  # noqa: F401

    async with get_engine().begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency: yield an async DB session."""
    async_session = sessionmaker(
        get_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session() as session:
        yield session


# Type alias for dependency injection
SessionDep = Annotated[AsyncSession, Depends(get_session)]
