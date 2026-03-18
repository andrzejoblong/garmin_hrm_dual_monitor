# pyright: reportMissingImports=false
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ..database import init_db
from .routers import samples, trainings, ws


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Garmin HRM API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(trainings.router, prefix="/api/trainings", tags=["trainings"])
app.include_router(samples.router, prefix="/api/trainings", tags=["samples"])
app.include_router(ws.router, tags=["websocket"])
