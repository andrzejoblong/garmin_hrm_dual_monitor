# pyright: reportMissingImports=false
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel.ext.asyncio.session import AsyncSession

from ...database import get_session
from ...models import HeartRateSample
from ...repositories import SampleRepository, TrainingRepository
from ...schemas import SampleCreate, SampleRead

router = APIRouter()


@router.get("/{training_id}/samples", response_model=list[SampleRead])
async def list_samples(
    training_id: int,
    session: AsyncSession = Depends(get_session),
    limit: int = Query(default=1000, ge=1, le=10000),
    offset: int = Query(default=0, ge=0),
):
    training_repo = TrainingRepository(session)
    training = await training_repo.get_by_id(training_id)
    if training is None:
        raise HTTPException(status_code=404, detail="Training not found")

    sample_repo = SampleRepository(session)
    samples = await sample_repo.list_by_training(
        training_id=training_id, limit=limit, offset=offset
    )
    return [SampleRead.model_validate(sample) for sample in samples]


@router.post(
    "/{training_id}/samples", response_model=SampleRead, status_code=status.HTTP_201_CREATED
)
async def create_sample(
    training_id: int, payload: SampleCreate, session: AsyncSession = Depends(get_session)
):
    training_repo = TrainingRepository(session)
    training = await training_repo.get_by_id(training_id)
    if training is None:
        raise HTTPException(status_code=404, detail="Training not found")

    sample = HeartRateSample(
        training_id=training_id,
        timestamp=payload.timestamp or datetime.utcnow(),
        heart_rate=payload.heart_rate,
        contact_detected=payload.contact_detected,
        rr_avg_ms=payload.rr_avg_ms,
        rr_count=payload.rr_count,
    )

    if payload.rr_intervals_ms:
        sample.set_rr_intervals(payload.rr_intervals_ms)

    session.add(sample)
    await session.commit()
    await session.refresh(sample)
    return SampleRead.model_validate(sample)
