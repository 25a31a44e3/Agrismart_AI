from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantFeedbackRequest,
    AssistantFeedbackResponse,
    AssistantHistoryMessage,
    AssistantHistoryResponse,
    LanguageCapabilitiesResponse,
    SUPPORTED_LANGUAGE_CODES,
)
from app.services.assistant_service import (
    MAX_AUDIO_BYTES,
    ProviderRequestError,
    ProviderUnavailable,
    add_feedback,
    get_assistant_provider,
    get_language_capabilities,
    get_history,
    respond_to_question,
    store_conversation,
)

router = APIRouter(prefix="/api/assistant", tags=["assistant"])
ALLOWED_AUDIO_TYPES = {
    "audio/aac",
    "audio/flac",
    "audio/mp4",
    "audio/mpeg",
    "audio/ogg",
    "audio/wav",
    "audio/webm",
    "audio/x-wav",
}


def _provider_error(error: Exception) -> HTTPException:
    if isinstance(error, ProviderUnavailable):
        return HTTPException(status_code=503, detail=str(error))
    return HTTPException(status_code=502, detail=str(error))


@router.post("/chat", response_model=AssistantChatResponse)
async def chat(
    request: AssistantChatRequest,
    db: Session = Depends(get_db),
) -> AssistantChatResponse:
    session_id = request.session_id or uuid4()
    try:
        response = await respond_to_question(
            db,
            request.question,
            request.preferred_language,
            session_id=session_id,
        )
    except (ProviderUnavailable, ProviderRequestError) as error:
        raise _provider_error(error) from error
    message_id = store_conversation(db, session_id, request.question, response)
    return response.model_copy(update={"message_id": message_id})


@router.post("/voice", response_model=AssistantChatResponse)
async def voice(
    file: UploadFile = File(...),
    preferred_language: str = Form(default="auto"),
    session_id: UUID | None = Form(default=None),
    db: Session = Depends(get_db),
) -> AssistantChatResponse:
    provider = get_assistant_provider()
    if provider is None:
        raise HTTPException(
            status_code=503,
            detail="Voice assistant is unavailable until SARVAM_API_KEY is configured.",
        )
    if preferred_language != "auto" and preferred_language not in SUPPORTED_LANGUAGE_CODES:
        raise HTTPException(status_code=422, detail="Choose auto or a supported language code.")
    content_type = (file.content_type or "").split(";", maxsplit=1)[0].strip().lower()
    if content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Use a supported audio recording such as WebM, WAV, MP3, OGG, or MP4.",
        )
    audio = await file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="Audio recordings must be 8 MB or smaller.")
    if not audio:
        raise HTTPException(status_code=422, detail="The audio recording is empty.")
    try:
        transcription = await provider.transcribe(
            Path(file.filename or "recording.webm").name,
            content_type,
            audio,
        )
    except (ProviderUnavailable, ProviderRequestError) as error:
        raise _provider_error(error) from error
    transcript = transcription.get("transcript")
    if not isinstance(transcript, str) or not transcript.strip():
        raise HTTPException(
            status_code=422,
            detail="Speech was unclear. Please try again or type your question.",
        )
    detected = transcription.get("language_code")
    detected_language = detected if detected in SUPPORTED_LANGUAGE_CODES else None
    session_id = session_id or uuid4()
    try:
        response = await respond_to_question(
            db,
            transcript.strip(),
            preferred_language,
            detected_language=detected_language,
            session_id=session_id,
        )
    except (ProviderUnavailable, ProviderRequestError) as error:
        raise _provider_error(error) from error
    message_id = store_conversation(db, session_id, transcript.strip(), response)
    return response.model_copy(
        update={"message_id": message_id, "transcript": transcript.strip()}
    )


@router.get("/languages", response_model=LanguageCapabilitiesResponse)
def languages(db: Session = Depends(get_db)) -> LanguageCapabilitiesResponse:
    return get_language_capabilities(db)


@router.get("/history", response_model=AssistantHistoryResponse)
def history(
    session_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> AssistantHistoryResponse:
    messages = [
        AssistantHistoryMessage(
            id=message.id,
            role=message.role,
            content=message.content,
            language=message.language,
            topic=message.topic,
            references=references,
            created_at=message.created_at,
        )
        for message, references in get_history(db, session_id, limit)
    ]
    return AssistantHistoryResponse(session_id=session_id, messages=messages)


@router.post("/feedback", response_model=AssistantFeedbackResponse)
def feedback(
    request: AssistantFeedbackRequest,
    db: Session = Depends(get_db),
) -> AssistantFeedbackResponse:
    try:
        add_feedback(
            db,
            message_id=request.message_id,
            session_id=request.session_id,
            rating=request.rating,
            reported_incorrect=request.reported_incorrect,
            comment=request.comment,
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return AssistantFeedbackResponse(accepted=True)
