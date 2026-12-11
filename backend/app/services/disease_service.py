from dataclasses import dataclass
from collections.abc import Mapping
from typing import Protocol


class PlantDiseaseModel(Protocol):
    async def predict(self, image_bytes: bytes, media_type: str) -> Mapping[str, object]:
        ...


@dataclass(frozen=True)
class DiseaseDetectionStatus:
    configured: bool
    message: str


class DiseaseDetectionService:
    def __init__(self, model: PlantDiseaseModel | None = None):
        self._model = model

    async def analyze(self, image_bytes: bytes, media_type: str) -> DiseaseDetectionStatus | Mapping[str, object]:
        if self._model is None:
            return DiseaseDetectionStatus(
                configured=False,
                message="Image accepted, but disease detection is not configured. No diagnosis was made.",
            )
        return await self._model.predict(image_bytes, media_type)


disease_model = DiseaseDetectionService()
