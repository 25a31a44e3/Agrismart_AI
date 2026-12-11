from pydantic import BaseModel


class DiseaseScanResponse(BaseModel):
    accepted: bool
    detection_configured: bool
    message: str
    media_type: str
    size_bytes: int
    prediction: dict[str, object] | None = None
