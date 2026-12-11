import os
from io import BytesIO

os.environ["DATABASE_URL"] = "sqlite://"
os.environ.setdefault("CORS_ORIGINS", "http://127.0.0.1:5500")

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.database import Base, engine
from app.models import KnowledgeDocument
from app.main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


def valid_png() -> bytes:
    image = Image.new("RGB", (2, 2), color=(30, 120, 45))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def listing_payload() -> dict:
    return {
        "product_name": "Tomato",
        "category": "Vegetables",
        "quantity_quintals": 10,
        "price_per_quintal_inr": 1800,
        "location": "Test village",
        "contact_details": "+91 9876543210",
    }


def test_health_and_dashboard_summary(client):
    assert client.get("/health").json() == {"status": "ok"}
    summary = client.get("/api/dashboard/summary")
    assert summary.status_code == 200
    assert summary.json()["listing_count"] == 0
    assert summary.json()["services"]["disease_detection"] == "not_configured"
    assert summary.json()["user_statistics"] is None


def test_crop_recommendations_preserve_original_rules(client):
    response = client.post(
        "/api/crops/recommend",
        json={
            "nitrogen": 90,
            "phosphorus": 42,
            "potassium": 43,
            "temperature_c": 25,
            "humidity_percent": 80,
            "soil_ph": 6.5,
            "rainfall_mm": 200,
            "soil_type": "Loamy",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["method"] == "rule_based"
    assert data["is_ml_prediction"] is False
    assert [(item["name"], item["score"]) for item in data["recommendations"]] == [
        ("Rice", 90),
        ("Maize", 82),
        ("Groundnut", 74),
    ]


def test_crop_input_validation(client):
    response = client.post(
        "/api/crops/recommend",
        json={
            "nitrogen": -1,
            "phosphorus": 42,
            "potassium": 43,
            "temperature_c": 25,
            "humidity_percent": 80,
            "soil_ph": 6.5,
            "rainfall_mm": 200,
            "soil_type": "Loamy",
        },
    )
    assert response.status_code == 422


def test_disease_scan_validates_image_and_does_not_invent_diagnosis(client):
    valid_response = client.post(
        "/api/disease/scan",
        files={"file": ("leaf.png", valid_png(), "image/png")},
    )
    assert valid_response.status_code == 200
    body = valid_response.json()
    assert body["accepted"] is True
    assert body["detection_configured"] is False
    assert "No diagnosis" in body["message"]
    assert "disease" not in body
    assert client.post(
        "/api/disease/scan",
        files={"file": ("document.pdf", b"%PDF-1.0", "application/pdf")},
    ).status_code == 415
    assert client.post(
        "/api/disease/scan",
        files={"file": ("bad.png", b"not an image", "image/png")},
    ).status_code == 415


def test_disease_scan_rejects_files_over_size_limit(client):
    response = client.post(
        "/api/disease/scan",
        files={"file": ("large.png", b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024), "image/png")},
    )
    assert response.status_code == 413


def test_disease_scan_rejects_excessive_image_dimensions(client, monkeypatch):
    monkeypatch.setattr("app.routes.disease.MAX_IMAGE_PIXELS", 1)
    response = client.post(
        "/api/disease/scan",
        files={"file": ("small.png", valid_png(), "image/png")},
    )
    assert response.status_code == 413


def test_weather_is_explicitly_sample_when_unconfigured(client, monkeypatch):
    monkeypatch.setattr("app.services.weather_service._has_weather_configuration", lambda: False)
    response = client.get("/api/weather")
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "sample"
    assert data["is_live"] is False
    assert len(data["forecast"]) == 7
    assert "not a live forecast" in data["note"]


def test_fertilizer_advice_only_summarizes_submitted_values(client):
    response = client.post(
        "/api/fertilizer/advice",
        json={"nitrogen": 90, "phosphorus": 42, "potassium": 43, "crop": "Rice"},
    )
    assert response.status_code == 200
    data = response.json()
    assert [item["value_kg_per_ha"] for item in data["nutrients"]] == [90, 42, 43]
    assert "not a fertilizer prescription" in data["note"]


def test_marketplace_crud_and_dashboard_count(client):
    created = client.post("/api/marketplace/listings", json=listing_payload())
    assert created.status_code == 201
    listing = created.json()
    listing_id = listing["id"]
    assert listing["product_name"] == "Tomato"
    assert client.get("/api/dashboard/summary").json()["listing_count"] == 1

    collection = client.get("/api/marketplace/listings")
    assert collection.status_code == 200
    assert collection.json()["count"] == 1
    assert collection.json()["items"][0]["id"] == listing_id
    assert client.get(f"/api/marketplace/listings/{listing_id}").status_code == 200
    assert client.delete(f"/api/marketplace/listings/{listing_id}").status_code == 204
    assert client.get(f"/api/marketplace/listings/{listing_id}").status_code == 404
    assert client.delete(f"/api/marketplace/listings/{listing_id}").status_code == 404


def test_marketplace_rejects_invalid_contact_and_category(client):
    invalid_contact = listing_payload()
    invalid_contact["contact_details"] = "not a phone or email"
    assert client.post("/api/marketplace/listings", json=invalid_contact).status_code == 422

    invalid_category = listing_payload()
    invalid_category["category"] = "Unknown"
    assert client.post("/api/marketplace/listings", json=invalid_category).status_code == 422


def test_assistant_capabilities_are_separate_and_keyless_is_explicit(client, monkeypatch):
    from app.services import assistant_service

    settings_stub = type("SettingsStub", (), {"sarvam_api_key": None})()
    monkeypatch.setattr(
        assistant_service,
        "settings",
        settings_stub,
    )
    response = client.get("/api/assistant/languages")
    assert response.status_code == 200
    data = response.json()
    assert data["provider"] == "Sarvam AI"
    assert data["configured"] is False
    assert len(data["languages"]) == 23
    assert all(not language["speech_recognition"] for language in data["languages"])
    assert all(not language["translation"] for language in data["languages"])
    assert all(not language["speech_generation"] for language in data["languages"])
    assert client.post(
        "/api/assistant/voice",
        files={"file": ("question.webm", b"audio", "audio/webm")},
    ).status_code == 503

    settings_stub.sarvam_api_key = "configured-test-key"
    configured = client.get("/api/assistant/languages").json()
    languages = {language["code"]: language for language in configured["languages"]}
    assert all(language["speech_recognition"] for language in languages.values())
    assert all(language["translation"] for language in languages.values())
    assert all(not language["answer_generation"] for language in languages.values())
    assert languages["te-IN"]["speech_generation"] is True
    assert languages["te-IN"]["text_language_detection"] is True
    assert languages["brx-IN"]["speech_generation"] is False
    assert languages["brx-IN"]["text_language_detection"] is False


@pytest.mark.parametrize(
    ("question", "expected_topic"),
    [
        ("Which crop should I grow?", "crop_selection"),
        ("How do I test my soil pH?", "soil_health"),
        ("What fertilizer nutrients are needed?", "nutrient_management"),
        ("When should I irrigate?", "irrigation"),
        ("What disease causes leaf spots?", "plant_disease"),
        ("How do I manage aphids?", "pest_management"),
        ("How do I choose seed?", "seed_selection"),
        ("When should I harvest?", "sowing_harvesting"),
        ("What is the weather and rainfall forecast?", "weather"),
        ("How can I use organic compost?", "organic_farming"),
        ("How do I care for a fruit orchard?", "horticulture"),
        ("How should I care for dairy cattle?", "livestock"),
        ("What government subsidy scheme is available?", "government_schemes"),
        ("Which tractor machine should I use?", "machinery"),
        ("How should I manage grain storage?", "post_harvest"),
        ("How can I sell produce at market?", "market_guidance"),
    ],
)
def test_assistant_classifies_agriculture_topics(question, expected_topic):
    from app.services.assistant_service import classify_topic

    assert classify_topic(question) == expected_topic


def test_assistant_fails_closed_without_a_verified_source_and_persists_feedback(client, monkeypatch):
    from app.services import assistant_service

    monkeypatch.setattr(assistant_service, "get_assistant_provider", lambda: None)
    session_id = "a39ed663-34b8-4dfb-92c7-8fa4a2f6d990"
    response = client.post(
        "/api/assistant/chat",
        json={
            "question": "What should I do about rice irrigation?",
            "preferred_language": "en-IN",
            "session_id": session_id,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert data["topic"] == "irrigation"
    assert data["related_module"] == "Weather"
    assert data["references"] == []
    assert "cannot give a reliable answer" in data["answer"]

    history = client.get(f"/api/assistant/history?session_id={session_id}")
    assert history.status_code == 200
    assert [message["role"] for message in history.json()["messages"]] == ["user", "assistant"]
    message_id = data["message_id"]
    assert client.post(
        "/api/assistant/feedback",
        json={
            "message_id": message_id,
            "session_id": session_id,
            "rating": 1,
            "reported_incorrect": True,
            "comment": "No verified source was available.",
        },
    ).json() == {"accepted": True}
    assert client.post(
        "/api/assistant/feedback",
        json={
            "message_id": message_id,
            "session_id": "c909bc60-bac1-4e51-9584-8acc327f6ee3",
            "rating": 1,
        },
    ).status_code == 404


def test_assistant_retrieves_only_verified_documents(client, monkeypatch):
    from app.services import assistant_service

    monkeypatch.setattr(assistant_service, "get_assistant_provider", lambda: None)
    session_id = "9349737a-7fd5-49ee-854b-895bf226fb99"
    from app.database import SessionLocal

    with SessionLocal() as db:
        db.add_all(
            [
                KnowledgeDocument(
                    source_key="verified-rice-irrigation",
                    title="Rice irrigation guide",
                    content="Rice irrigation must be planned with local soil and crop stage. Use field observations and recommendations from local agricultural officers.",
                    crop="Rice",
                    topic="irrigation",
                    language="en-IN",
                    publisher="State Agricultural University",
                    publication_info="Reviewed guide",
                    source_url="https://example.edu/rice-irrigation",
                    verified=True,
                ),
                KnowledgeDocument(
                    source_key="unverified-rice-irrigation",
                    title="Unreviewed rice irrigation advice",
                    content="Rice irrigation advice that has not been checked by a reviewer and should not be used.",
                    crop="Rice",
                    topic="irrigation",
                    language="en-IN",
                    publisher="Unknown",
                    publication_info=None,
                    source_url="https://example.edu/unreviewed",
                    verified=False,
                ),
            ]
        )
        db.commit()
    response = client.post(
        "/api/assistant/chat",
        json={
            "question": "What should I know about rice irrigation?",
            "preferred_language": "en-IN",
            "session_id": session_id,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert [reference["source_key"] for reference in data["references"]] == [
        "verified-rice-irrigation"
    ]
    assert "State Agricultural University" in data["answer"]
    assert "unreviewed" not in data["answer"]


def test_assistant_returns_text_when_speech_generation_fails(client, monkeypatch):
    from app.services import assistant_service

    class ProviderStub:
        async def answer(self, question, documents, history):
            return "Use locally reviewed irrigation guidance."

        async def speak(self, text, language):
            raise assistant_service.ProviderUnavailable("Speech provider unavailable.")

        async def identify_language(self, text):
            return "en-IN"

        async def translate(self, text, source, target):
            return text

    monkeypatch.setattr(assistant_service, "get_assistant_provider", lambda: ProviderStub())
    from app.database import SessionLocal

    with SessionLocal() as db:
        db.add(
            KnowledgeDocument(
                source_key="verified-irrigation",
                title="Irrigation basics",
                content="Irrigation should be managed based on local soil, crop stage, and checked regional guidance.",
                crop=None,
                topic="irrigation",
                language="en-IN",
                publisher="State Agricultural University",
                publication_info=None,
                source_url="https://example.edu/irrigation",
                verified=True,
            )
        )
        db.commit()
    response = client.post(
        "/api/assistant/chat",
        json={
            "question": "How should irrigation be managed?",
            "preferred_language": "en-IN",
        },
    )
    assert response.status_code == 200
    assert response.json()["answer"] == "Use locally reviewed irrigation guidance."
    assert response.json()["voice_available"] is False
    assert "shown as text" in response.json()["audio_error"]


def test_assistant_voice_pipeline_returns_transcript_and_audio(client, monkeypatch):
    from app.routes import assistant as assistant_routes
    from app.services import assistant_service

    class ProviderStub:
        async def transcribe(self, filename, content_type, audio):
            assert filename == "question.webm"
            assert content_type == "audio/webm"
            assert audio == b"recorded audio"
            return {"transcript": "rice irrigation question", "language_code": "te-IN"}

        async def identify_language(self, text):
            return "te-IN"

        async def translate(self, text, source, target):
            return "నమ్మదగిన మూలం లేదు."

        async def answer(self, question, documents, history):
            raise AssertionError("An answer without verified sources must not use the model.")

        async def speak(self, text, language):
            assert language == "te-IN"
            return b"wav"

    provider = ProviderStub()
    monkeypatch.setattr(assistant_routes, "get_assistant_provider", lambda: provider)
    monkeypatch.setattr(assistant_service, "get_assistant_provider", lambda: provider)
    session_id = "528c1042-56a5-4131-9e90-d1c120dce888"
    response = client.post(
        "/api/assistant/voice",
        data={"preferred_language": "auto", "session_id": session_id},
        files={"file": ("question.webm", b"recorded audio", "audio/webm")},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["transcript"] == "rice irrigation question"
    assert data["detected_language"] == "te-IN"
    assert data["answer_language"] == "te-IN"
    assert data["voice_available"] is True
    assert data["audio_base64"] == "d2F2"
