import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_ROOT / ".env")


def _origins_from_environment() -> list[str]:
    configured = os.getenv("CORS_ORIGINS", "")
    if not configured.strip():
        return ["http://127.0.0.1:5500", "http://localhost:5500"]
    return [origin.strip().rstrip("/") for origin in configured.split(",") if origin.strip()]


def _optional_float(name: str) -> float | None:
    value = os.getenv(name, "").strip()
    return float(value) if value else None


assistant_knowledge_file = Path(
    os.getenv(
        "ASSISTANT_KNOWLEDGE_FILE",
        str(BACKEND_ROOT / "knowledge" / "documents.jsonl"),
    )
)
if not assistant_knowledge_file.is_absolute():
    assistant_knowledge_file = BACKEND_ROOT / assistant_knowledge_file


@dataclass(frozen=True)
class Settings:
    database_url: str
    cors_origins: list[str]
    weather_api_key: str | None
    weather_latitude: float | None
    weather_longitude: float | None
    sarvam_api_key: str | None
    assistant_knowledge_file: Path


settings = Settings(
    database_url=os.getenv("DATABASE_URL", "sqlite:///./agrismart.db"),
    cors_origins=_origins_from_environment(),
    weather_api_key=os.getenv("WEATHER_API_KEY", "").strip() or None,
    weather_latitude=_optional_float("WEATHER_LATITUDE"),
    weather_longitude=_optional_float("WEATHER_LONGITUDE"),
    sarvam_api_key=os.getenv("SARVAM_API_KEY", "").strip() or None,
    assistant_knowledge_file=assistant_knowledge_file,
)
