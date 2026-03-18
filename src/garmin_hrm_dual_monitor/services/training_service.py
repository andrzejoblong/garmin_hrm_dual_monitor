"""Business logic for trainings and aggregates."""

from __future__ import annotations

from typing import Any

from sqlmodel.ext.asyncio.session import AsyncSession

from ..models import DeviceInfo, Training
from ..repositories import SampleRepository, TrainingRepository


class TrainingService:
    """Service orchestrating training-related operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.training_repo = TrainingRepository(session)
        self.sample_repo = SampleRepository(session)

    async def start(self, name: str | None) -> Training:
        """Start a new training session."""
        return await self.training_repo.create(name=name)

    async def stop(self, training_id: int) -> Training | None:
        """Stop an active training session."""
        return await self.training_repo.stop(training_id)

    async def get(self, training_id: int) -> Training | None:
        """Get a training by id."""
        return await self.training_repo.get_by_id(training_id)

    async def list(self, limit: int = 50, offset: int = 0) -> list[Training]:
        """List trainings ordered by start timestamp desc."""
        return await self.training_repo.list_all(limit=limit, offset=offset)

    async def get_current(self) -> Training | None:
        """Get current in-progress training."""
        return await self.training_repo.get_current()

    async def save_device_info(self, training_id: int, info_dict: dict[str, Any]) -> DeviceInfo:
        """Persist device metadata for a training session."""
        device_info = DeviceInfo(
            training_id=training_id,
            manufacturer=info_dict.get("manufacturer"),
            model=info_dict.get("model"),
            firmware=info_dict.get("firmware"),
            hardware=info_dict.get("hardware"),
            serial=info_dict.get("serial"),
            address=info_dict.get("address"),
            battery_level=info_dict.get("battery_level"),
        )
        self.session.add(device_info)
        await self.session.commit()
        await self.session.refresh(device_info)
        return device_info

    async def get_stats(self, training_id: int) -> dict:
        """Get aggregate statistics for training samples."""
        return await self.sample_repo.get_stats(training_id)

    async def delete(self, training_id: int) -> bool:
        """Delete a training session."""
        return await self.training_repo.delete(training_id)

    async def update_name(self, training_id: int, name: str) -> Training | None:
        """Update a training's name."""
        return await self.training_repo.update_name(training_id, name)
