"""Heart rate sample repository."""

from datetime import datetime
from typing import Optional

from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from ..models import HeartRateSample


class SampleRepository:
    """CRUD operations for HeartRateSample records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        training_id: int,
        heart_rate: int,
        contact_detected: bool,
        rr_intervals: list[float],
        raw_data: Optional[str] = None,
        timestamp: Optional[datetime] = None,
    ) -> HeartRateSample:
        """Insert a new heart rate sample."""
        sample = HeartRateSample(
            training_id=training_id,
            timestamp=timestamp or datetime.utcnow(),
            heart_rate=heart_rate,
            contact_detected=contact_detected,
            raw_data=raw_data,
        )
        sample.set_rr_intervals(rr_intervals)
        self.session.add(sample)
        await self.session.commit()
        await self.session.refresh(sample)
        return sample

    async def add_batch(self, samples: list[HeartRateSample]) -> None:
        """Bulk-insert samples (more efficient for high-frequency writes)."""
        for s in samples:
            self.session.add(s)
        await self.session.commit()

    async def list_by_training(
        self,
        training_id: int,
        limit: int = 10000,
        offset: int = 0,
        since: Optional[datetime] = None,
    ) -> list[HeartRateSample]:
        """Get all samples for a training, optionally filtered by time."""
        query = (
            select(HeartRateSample)
            .where(HeartRateSample.training_id == training_id)
            .order_by(HeartRateSample.timestamp.asc())
            .limit(limit)
            .offset(offset)
        )
        if since is not None:
            query = query.where(HeartRateSample.timestamp > since)
        result = await self.session.exec(query)
        return list(result.all())

    async def get_stats(self, training_id: int) -> dict:
        """Compute aggregate stats for a training."""
        result = await self.session.exec(
            select(
                func.count(HeartRateSample.id).label("total"),
                func.avg(HeartRateSample.heart_rate).label("avg_hr"),
                func.max(HeartRateSample.heart_rate).label("max_hr"),
                func.min(HeartRateSample.heart_rate).label("min_hr"),
                func.avg(HeartRateSample.rr_avg_ms).label("avg_rr"),
            ).where(HeartRateSample.training_id == training_id)
        )
        row = result.first()
        if row is None:
            return {"total": 0, "avg_hr": None, "max_hr": None, "min_hr": None, "avg_rr": None}

        # Fetch RR intervals for RMSSD calculation
        rr_result = await self.session.exec(
            select(HeartRateSample.rr_avg_ms)
            .where(
                HeartRateSample.training_id == training_id,
                HeartRateSample.rr_avg_ms.is_not(None),
            )
            .order_by(HeartRateSample.timestamp.asc())
        )
        rr_values = [v for v in rr_result.all() if v is not None]
        hrv_rmssd = None
        if len(rr_values) > 1:
            diffs = [(rr_values[i + 1] - rr_values[i]) ** 2 for i in range(len(rr_values) - 1)]
            hrv_rmssd = (sum(diffs) / len(diffs)) ** 0.5

        return {
            "total": row.total,
            "avg_hr": round(row.avg_hr, 1) if row.avg_hr is not None else None,
            "max_hr": row.max_hr,
            "min_hr": row.min_hr,
            "avg_rr": round(row.avg_rr, 1) if row.avg_rr is not None else None,
            "hrv_rmssd": round(hrv_rmssd, 1) if hrv_rmssd is not None else None,
        }
