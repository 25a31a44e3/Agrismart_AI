from fastapi import APIRouter

from app.schemas.fertilizer import FertilizerAdviceRequest, FertilizerAdviceResponse
from app.services.fertilizer_service import summarize_nutrients

router = APIRouter(prefix="/api/fertilizer", tags=["fertilizer"])


@router.post("/advice", response_model=FertilizerAdviceResponse)
def fertilizer_advice(data: FertilizerAdviceRequest) -> FertilizerAdviceResponse:
    return summarize_nutrients(data)
