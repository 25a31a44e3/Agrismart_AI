from fastapi import APIRouter

from app.schemas.weather import WeatherResponse
from app.services.weather_service import get_weather

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("", response_model=WeatherResponse)
async def weather() -> WeatherResponse:
    return await get_weather()
