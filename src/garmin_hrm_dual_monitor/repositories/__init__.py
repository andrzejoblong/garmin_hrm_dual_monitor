"""Repository layer for database access."""

from .sample import SampleRepository
from .training import TrainingRepository

__all__ = ["TrainingRepository", "SampleRepository"]
