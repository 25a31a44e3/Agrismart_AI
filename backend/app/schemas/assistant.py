from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


SUPPORTED_LANGUAGE_CODES = {
    "as-IN", "bn-IN", "brx-IN", "doi-IN", "en-IN", "gu-IN", "hi-IN",
    "kn-IN", "kok-IN", "ks-IN", "mai-IN", "ml-IN", "mni-IN", "mr-IN",
    "ne-IN", "od-IN", "pa-IN", "sa-IN", "sat-IN", "sd-IN", "ta-IN",
    "te-IN", "ur-IN",
}


class AssistantChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=2, max_length=2000)
    preferred_language: str = Field(default="auto", max_length=10)
    session_id: UUID | None = None

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question must not be blank.")
        return value

    @field_validator("preferred_language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        if value != "auto" and value not in SUPPORTED_LANGUAGE_CODES:
            raise ValueError("Choose auto or a supported language code.")
        return value


class KnowledgeDocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_key: str = Field(min_length=2, max_length=160)
    title: str = Field(min_length=2, max_length=300)
    content: str = Field(min_length=50, max_length=50000)
    crop: str | None = Field(default=None, max_length=100)
    topic: str = Field(min_length=2, max_length=100)
    language: str = Field(min_length=2, max_length=20)
    publisher: str = Field(min_length=2, max_length=200)
    publication_info: str | None = Field(default=None, max_length=300)
    source_url: HttpUrl
    verified: bool = False


class KnowledgeReference(BaseModel):
    source_key: str
    title: str
    publisher: str
    source_url: str
    crop: str | None
    topic: str
    language: str
    publication_info: str | None


class AssistantChatResponse(BaseModel):
    session_id: UUID
    message_id: int | None = None
    transcript: str | None = None
    answer: str
    detected_language: str | None
    answer_language: str
    topic: str
    related_module: str | None = None
    related_page: str | None = None
    references: list[KnowledgeReference]
    audio_base64: str | None = None
    audio_content_type: str | None = None
    voice_available: bool
    audio_error: str | None = None


class AssistantHistoryMessage(BaseModel):
    id: int
    role: str
    content: str
    language: str | None
    topic: str | None
    references: list[KnowledgeReference]
    created_at: datetime


class AssistantHistoryResponse(BaseModel):
    session_id: UUID
    messages: list[AssistantHistoryMessage]


class AssistantFeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: int = Field(gt=0)
    session_id: UUID
    rating: int = Field(ge=1, le=5)
    reported_incorrect: bool = False
    comment: str | None = Field(default=None, max_length=1000)


class AssistantFeedbackResponse(BaseModel):
    accepted: bool


class LanguageCapability(BaseModel):
    code: str
    name: str
    speech_recognition: bool
    text_language_detection: bool
    translation: bool
    speech_generation: bool
    answer_generation: bool


class LanguageCapabilitiesResponse(BaseModel):
    provider: str
    configured: bool
    knowledge_base_document_count: int
    languages: list[LanguageCapability]
