from fastapi import APIRouter

from app.schemas.crops import CropRecommendationRequest, CropRecommendationResponse
from app.services.crop_service import recommend_crops

router = APIRouter(prefix="/api/crops", tags=["crops"])


@router.post("/recommend", response_model=CropRecommendationResponse)
def crop_recommendation(data: CropRecommendationRequest) -> CropRecommendationResponse:
    return CropRecommendationResponse(
        recommendations=recommend_crops(data),
        note="Transparent rule-based suitability scores; not a trained ML prediction.",
    )
