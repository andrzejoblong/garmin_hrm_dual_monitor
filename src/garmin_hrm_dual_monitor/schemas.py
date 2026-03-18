# pyright: reportMissingImports=false
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TrainingRead(BaseModel):
    id: int
    name: str | None
    started_at: datetime
    ended_at: datetime | None
    status: str

    model_config = ConfigDict(from_attributes=True)


class TrainingStats(BaseModel):
    total: int
    avg_hr: float | None
    max_hr: int | None
    min_hr: int | None
    avg_rr: float | None
    hrv_rmssd: float | None


class SampleRead(BaseModel):
    id: int
    training_id: int
    timestamp: datetime
    heart_rate: int
    contact_detected: bool
    rr_avg_ms: float | None
    rr_count: int
    rr_intervals_ms: str | None

    model_config = ConfigDict(from_attributes=True)


class SampleCreate(BaseModel):
    heart_rate: int
    contact_detected: bool = True
    rr_avg_ms: float | None = None
    rr_count: int = 0
    rr_intervals_ms: list[float] | None = None
    timestamp: datetime | None = None


class LiveHREvent(BaseModel):
    heart_rate: int
    contact_detected: bool
    rr_avg_ms: float | None
    rr_intervals: list[float]
    timestamp: str
    is_valid: bool
