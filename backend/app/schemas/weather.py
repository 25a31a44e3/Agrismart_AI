from pydantic import BaseModel, FiniteFloat


class WeatherCurrent(BaseModel):
    temperature_c: FiniteFloat
    humidity_percent: int
    rain_chance_percent: int


class WeatherDay(BaseModel):
    day: str
    icon: str
    temperature: str
    description: str


class WeatherResponse(BaseModel):
    source: str
    is_live: bool
    location: str
    current: WeatherCurrent
    forecast: list[WeatherDay]
    note: str
