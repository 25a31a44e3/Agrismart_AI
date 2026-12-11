from io import BytesIO
from collections.abc import Mapping

from fastapi import APIRouter, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from app.schemas.disease import DiseaseScanResponse
from app.services.disease_service import disease_model

router = APIRouter(prefix="/api/disease", tags=["disease"])
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
ALLOWED_IMAGE_TYPES = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


async def _read_limited_image(file: UploadFile) -> bytes:
    content = bytearray()
    while chunk := await file.read(64 * 1024):
        content.extend(chunk)
        if len(content) > MAX_IMAGE_SIZE_BYTES:
            raise HTTPException(status_code=413, detail="Image must be 5 MB or smaller.")
    return bytes(content)


@router.post("/scan", response_model=DiseaseScanResponse, response_model_exclude_none=True)
async def scan_disease(file: UploadFile = File(...)) -> DiseaseScanResponse:
    expected_format = ALLOWED_IMAGE_TYPES.get(file.content_type or "")
    if expected_format is None:
        raise HTTPException(
            status_code=415,
            detail="Upload a JPEG, PNG, or WEBP image.",
        )
    content = await _read_limited_image(file)
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded image is empty.")

    try:
        with Image.open(BytesIO(content)) as image:
            if image.format != expected_format:
                raise HTTPException(
                    status_code=415,
                    detail="The uploaded image content does not match its declared file type.",
                )
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise HTTPException(status_code=413, detail="Image dimensions must not exceed 20 megapixels.")
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise HTTPException(status_code=415, detail="The uploaded file is not a valid image.") from error

    analysis = await disease_model.analyze(content, file.content_type or "")
    if isinstance(analysis, Mapping):
        return DiseaseScanResponse(
            accepted=True,
            detection_configured=True,
            message="The configured disease model completed analysis.",
            media_type=file.content_type or "",
            size_bytes=len(content),
            prediction=dict(analysis),
        )
    return DiseaseScanResponse(
        accepted=True,
        detection_configured=analysis.configured,
        message=analysis.message,
        media_type=file.content_type or "",
        size_bytes=len(content),
    )
