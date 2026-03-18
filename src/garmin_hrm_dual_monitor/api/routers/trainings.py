# pyright: reportMissingImports=false
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlmodel.ext.asyncio.session import AsyncSession

from ...database import get_session
from ...schemas import TrainingRead, TrainingStats
from ...services import TrainingService

router = APIRouter()


class TrainingCreate(BaseModel):
    name: str | None = None


class TrainingUpdate(BaseModel):
    name: str | None = None


@router.get("", response_model=list[TrainingRead])
async def list_trainings(
    session: AsyncSession = Depends(get_session),
    limit: int = Query(default=50, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    service = TrainingService(session)
    trainings = await service.list(limit=limit, offset=offset)
    return [TrainingRead.model_validate(training) for training in trainings]


@router.post("", response_model=TrainingRead)
async def create_training(payload: TrainingCreate, session: AsyncSession = Depends(get_session)):
    service = TrainingService(session)
    return TrainingRead.model_validate(await service.start(name=payload.name))


@router.get("/{training_id}", response_model=TrainingRead)
async def get_training(training_id: int, session: AsyncSession = Depends(get_session)):
    service = TrainingService(session)
    training = await service.get(training_id)
    if training is None:
        raise HTTPException(status_code=404, detail="Training not found")
    return TrainingRead.model_validate(training)


@router.post("/{training_id}/stop", response_model=TrainingRead)
async def stop_training(training_id: int, session: AsyncSession = Depends(get_session)):
    service = TrainingService(session)
    training = await service.stop(training_id)
    if training is None:
        raise HTTPException(status_code=404, detail="Training not found")
    return TrainingRead.model_validate(training)


@router.get("/{training_id}/stats", response_model=TrainingStats)
async def get_training_stats(training_id: int, session: AsyncSession = Depends(get_session)):
    service = TrainingService(session)
    training = await service.get(training_id)
    if training is None:
        raise HTTPException(status_code=404, detail="Training not found")
    stats = await service.get_stats(training_id)
    return TrainingStats(**stats)


@router.delete("/{training_id}", status_code=204)
async def delete_training(training_id: int, session: AsyncSession = Depends(get_session)):
    service = TrainingService(session)
    success = await service.delete(training_id)
    if not success:
        raise HTTPException(status_code=404, detail="Training not found")


@router.patch("/{training_id}", response_model=TrainingRead)
async def update_training(
    training_id: int, payload: TrainingUpdate, session: AsyncSession = Depends(get_session)
):
    service = TrainingService(session)
    if payload.name is not None:
        training = await service.update_name(training_id, payload.name)
        if training is None:
            raise HTTPException(status_code=404, detail="Training not found")
        return TrainingRead.model_validate(training)
    raise HTTPException(status_code=400, detail="No fields to update")
