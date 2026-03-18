"""Training session repository."""

from datetime import datetime

from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from ..models import Training, TrainingStatus


class TrainingRepository:
    """CRUD operations for Training sessions."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, name: str | None = None) -> Training:
        """Create a new training session."""
        training = Training(
            name=name,
            started_at=datetime.utcnow(),
            status=TrainingStatus.in_progress,
        )
        self.session.add(training)
        await self.session.commit()
        await self.session.refresh(training)
        return training

    async def get_by_id(self, training_id: int) -> Training | None:
        """Get a training by its ID."""
        return await self.session.get(Training, training_id)

    async def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Training]:
        """List all training sessions, newest first."""
        result = await self.session.exec(
            select(Training).order_by(Training.started_at.desc()).limit(limit).offset(offset)
        )
        return list(result.all())

    async def get_current(self) -> Training | None:
        """Get the currently active (in_progress) training, if any."""
        result = await self.session.exec(
            select(Training)
            .where(Training.status == TrainingStatus.in_progress)
            .order_by(Training.started_at.desc())
            .limit(1)
        )
        return result.first()

    async def stop(self, training_id: int) -> Training | None:
        """Mark a training as completed."""
        training = await self.get_by_id(training_id)
        if training is None:
            return None
        training.ended_at = datetime.utcnow()
        training.status = TrainingStatus.completed
        self.session.add(training)
        await self.session.commit()
        await self.session.refresh(training)
        return training

    async def update_name(self, training_id: int, name: str) -> Training | None:
        """Update a training's name."""
        training = await self.get_by_id(training_id)
        if training is None:
            return None
        training.name = name
        self.session.add(training)
        await self.session.commit()
        await self.session.refresh(training)
        return training

    async def delete(self, training_id: int) -> bool:
        """Delete a training session (cascade deletes samples via FK constraint)."""
        training = await self.get_by_id(training_id)
        if training is None:
            return False
        await self.session.delete(training)
        await self.session.commit()
        return True
