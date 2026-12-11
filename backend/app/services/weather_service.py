from datetime import datetime, timezone

import httpx
from fastapi import HTTPException

from app.schemas.weather import WeatherResponse
from app.utils.config import settings

SAMPLE_FORECAST = [
    ("Today", "☀️", "28°", "Clear"),
    ("Tue", "🌤️", "29°", "Partly cloudy"),
    ("Wed", "🌦️", "27°", "Possible showers"),
    ("Thu", "☁️", "26°", "Cloudy"),
    ("Fri", "🌧️", "25°", "Rain possible"),
    ("Sat", "🌤️", "28°", "Partly cloudy"),
    ("Sun", "☀️", "30°", "Clear"),
]


def _has_weather_configuration() -> bool:
    return bool(
        settings.weather_api_key
        and settings.weather_latitude is not None
        and settings.weather_longitude is not None
    )


def sample_weather() -> WeatherResponse:
    return WeatherResponse(
        source="sample",
        is_live=False,
        location="Andhra Pradesh (sample)",
        current={
            "temperature_c": 28,
            "humidity_percent": 68,
            "rain_chance_percent": 35,
        },
        forecast=[
            {
                "day": day,
                "icon": icon,
                "temperature": temperature,
                "description": description,
            }
            for day, icon, temperature, description in SAMPLE_FORECAST
        ],
        note="Illustrative sample values only; this is not a live forecast.",
    )


def _weather_icon(condition: str) -> str:
    normalized = condition.lower()
    if "thunder" in normalized:
        return "⛈️"
    if "rain" in normalized or "drizzle" in normalized:
        return "🌧️"
    if "snow" in normalized:
        return "❄️"
    if "cloud" in normalized:
        return "☁️"
    if "clear" in normalized:
        return "☀️"
    return "🌤️"


async def live_weather() -> WeatherResponse:
    url = "https://api.openweathermap.org/data/3.0/onecall"
    params = {
        "lat": settings.weather_latitude,
        "lon": settings.weather_longitude,
        "exclude": "minutely,hourly,alerts",
        "units": "metric",
        "appid": settings.weather_api_key,
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail="The configured weather provider could not be reached or returned invalid data.",
        ) from error

    try:
        current = payload["current"]
        daily = payload["daily"]
        forecast = []
        for item in daily[:7]:
            condition = item["weather"][0]
            forecast.append(
                {
                    "day": datetime.fromtimestamp(item["dt"], timezone.utc).strftime("%a"),
                    "icon": _weather_icon(condition["main"]),
                    "temperature": f"{round(item['temp']['day'])}°",
                    "description": condition.get("description", condition["main"]).capitalize(),
                }
            )
        if not forecast:
            raise ValueError("The provider returned no forecast days.")
        return WeatherResponse(
            source="openweathermap",
            is_live=True,
            location="Configured coordinates",
            current={
                "temperature_c": current["temp"],
                "humidity_percent": current["humidity"],
                "rain_chance_percent": round(daily[0].get("pop", 0) * 100),
            },
            forecast=forecast,
            note="Live forecast supplied by OpenWeatherMap.",
        )
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail="The configured weather provider returned an unsupported response.",
        ) from error


async def get_weather() -> WeatherResponse:
    if not _has_weather_configuration():
        return sample_weather()
    return await live_weather()
