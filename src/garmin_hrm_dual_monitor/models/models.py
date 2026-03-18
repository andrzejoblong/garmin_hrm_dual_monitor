"""SQLModel ORM models for HRM database."""

import json
from datetime import datetime
from enum import Enum
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel


class TrainingStatus(str, Enum):
    """Status of a training session."""

    in_progress = "in_progress"
    completed = "completed"


class Training(SQLModel, table=True):
    """A training session."""

    __tablename__ = "trainings"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: Optional[str] = Field(default=None, max_length=255)
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = Field(default=None)
    status: TrainingStatus = Field(default=TrainingStatus.in_progress)

    # Relationships
    samples: list["HeartRateSample"] = Relationship(
        back_populates="training", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    device_info: Optional["DeviceInfo"] = Relationship(
        back_populates="training", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class HeartRateSample(SQLModel, table=True):
    """A single heart rate measurement."""

    __tablename__ = "heart_rate_samples"

    id: Optional[int] = Field(default=None, primary_key=True)
    training_id: int = Field(foreign_key="trainings.id", ondelete="CASCADE", index=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    heart_rate: int
    contact_detected: bool = Field(default=True)
    rr_avg_ms: Optional[float] = Field(default=None)
    rr_count: int = Field(default=0)
    rr_intervals_ms: Optional[str] = Field(default=None)  # JSON array stored as text
    raw_data: Optional[str] = Field(default=None)

    # Relationship
    training: Optional[Training] = Relationship(back_populates="samples")

    def set_rr_intervals(self, intervals: list[float]) -> None:
        """Serialize RR intervals list to JSON string."""
        self.rr_intervals_ms = json.dumps(intervals) if intervals else None
        self.rr_count = len(intervals)
        self.rr_avg_ms = sum(intervals) / len(intervals) if intervals else None

    def get_rr_intervals(self) -> list[float]:
        """Deserialize RR intervals from JSON string."""
        if not self.rr_intervals_ms:
            return []
        return json.loads(self.rr_intervals_ms)


class DeviceInfo(SQLModel, table=True):
    """BLE device information captured at training start."""

    __tablename__ = "device_info"

    id: Optional[int] = Field(default=None, primary_key=True)
    training_id: int = Field(
        foreign_key="trainings.id", ondelete="CASCADE", unique=True, index=True
    )
    manufacturer: Optional[str] = Field(default=None)
    model: Optional[str] = Field(default=None)
    firmware: Optional[str] = Field(default=None)
    hardware: Optional[str] = Field(default=None)
    serial: Optional[str] = Field(default=None)
    address: Optional[str] = Field(default=None)
    battery_level: Optional[int] = Field(default=None)

    # Relationship
    training: Optional[Training] = Relationship(back_populates="device_info")
