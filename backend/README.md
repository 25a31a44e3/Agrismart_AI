# AgriSmart AI backend

This FastAPI service backs the existing static frontend. It uses Pydantic for request and response validation, SQLAlchemy 2 for persistence, and SQLite by default. Routes, schemas, models, and business services are kept separate. The SQLAlchemy URL can be changed to a PostgreSQL URL when a PostgreSQL driver is installed.

The only initial database table is `marketplace_listings`; it is created automatically when the API starts. This prototype does not include user accounts or authentication. Marketplace contact details are returned by the listing API, so use test data only until access controls and a privacy policy are added.

## Install and run on Windows

From the project directory:

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`. Interactive endpoint documentation is at `http://127.0.0.1:8000/docs`.

The SQLite database defaults to `backend/agrismart.db` when the server is started from the `backend` directory. Configuration is loaded from environment variables or `backend/.env`.

## Start the frontend

In a second terminal, from the project directory:

```powershell
python -m http.server 5500 --directory frontend
```

Open `http://127.0.0.1:5500`. The frontend API base URL is centralized in `frontend/js/config.js`. Change `window.AGRISMART_API_BASE_URL` there if the API is hosted elsewhere. Do not put provider keys or passwords in frontend files.

`CORS_ORIGINS` is a comma-separated list of exact frontend origins. The defaults allow `http://127.0.0.1:5500` and `http://localhost:5500`.

## Configuration

Copy `.env.example` to `.env`. Important settings:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | SQLAlchemy database URL; defaults to SQLite. |
| `CORS_ORIGINS` | Allowed browser origins, comma-separated. |
| `WEATHER_API_KEY` | Optional OpenWeatherMap One Call API 3.0 key. |
| `WEATHER_LATITUDE` / `WEATHER_LONGITUDE` | Coordinates required to request live weather. |
| `SARVAM_API_KEY` | Optional backend-only key for assistant speech, translation and answer services. |
| `ASSISTANT_KNOWLEDGE_FILE` | JSONL file containing reviewed agricultural knowledge documents. |

When all three weather settings are supplied, the backend requests live current/daily weather from OpenWeatherMap. If they are absent or incomplete, `/api/weather` returns clearly labelled sample data and `is_live: false`. Provider failures return an error; they do not silently fall back to sample values.

## Multilingual voice assistant

The assistant is available at `/api/assistant/chat`, `/api/assistant/voice`,
`/api/assistant/languages`, `/api/assistant/history`, and
`/api/assistant/feedback`. The frontend includes the Voice Assistant page. The API
key is read only by the backend from `SARVAM_API_KEY`; never add it to frontend
files or commit a populated `.env`.

Sarvam's published capability matrix differs by operation. In the current
integration, speech recognition and translation are advertised for 22 scheduled
Indian languages plus English. Speech generation is advertised only for Bengali,
English, Gujarati, Hindi, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil and
Telugu. Other languages remain text-only. See the live
[Sarvam speech recognition](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe),
[translation](https://docs.sarvam.ai/api-reference/text/translate-text),
[speech generation](https://docs.sarvam.ai/api-reference/text-to-speech/convert),
[language identification](https://docs.sarvam.ai/api-reference/text/identify-language),
and [chat completion](https://docs.sarvam.ai/api-reference/chat/chat-completions-v1)
documentation for provider changes and model-specific limits. `/languages`
reports each capability separately; automatic text language identification is
reported separately and is narrower than translation. The API marks the
provider unavailable until its key is configured.

No agricultural source documents are bundled. Until reviewed source material is
provided, the assistant deliberately refuses to provide unsourced farming
instructions. Add one JSON object per line to the configured knowledge file; each
record must include `source_key`, `title`, `content`, `topic`, `language`,
`publisher`, `source_url`, and `verified: true`, with optional `crop` and
`publication_info`. Only documents explicitly marked verified are retrieved and
sent to Sarvam as context. See `knowledge/README.md` for the expected review
workflow. Conversation text is stored in the local database by unguessable
session ID; uploaded audio is processed in memory and is not stored.

## API endpoints

### Dashboard

- `GET /api/dashboard/summary` — marketplace count, backend service status, and a placeholder for future user statistics.
- `GET /health` — basic process health.

### Crop Advisor

- `POST /api/crops/recommend`

Example request:

```json
{
  "nitrogen": 90,
  "phosphorus": 42,
  "potassium": 43,
  "temperature_c": 25,
  "humidity_percent": 80,
  "soil_ph": 6.5,
  "rainfall_mm": 200,
  "soil_type": "Loamy"
}
```

The response ranks Rice, Maize, Groundnut, and Millets using the original frontend rules. It is explicitly marked `rule_based`, not an ML prediction. Input ranges match the existing crop form.

### Disease Scan

- `POST /api/disease/scan` — multipart field `file`; JPEG, PNG, and WEBP only, up to 5 MB.

The service validates the image but does not store it or run a model. It returns `detection_configured: false` and states that no diagnosis was made. Unsupported, malformed, and oversized uploads receive HTTP 415 or 413 responses.

### Weather

- `GET /api/weather` — current conditions and up to seven forecast days. Responses identify their source and whether they are live.

### Soil & Fertilizer

- `POST /api/fertilizer/advice`

Example request:

```json
{
  "nitrogen": 90,
  "phosphorus": 42,
  "potassium": 43,
  "crop": "Rice"
}
```

Returns an input summary and educational caveat, not fertilizer quantities or prescriptions.

### Marketplace

- `GET /api/marketplace/listings` — paginated listing collection and total count.
- `POST /api/marketplace/listings` — creates a listing; returns HTTP 201.
- `GET /api/marketplace/listings/{listing_id}` — reads one listing; missing IDs return HTTP 404.
- `DELETE /api/marketplace/listings/{listing_id}` — deletes a listing; missing IDs return HTTP 404 and successful deletion returns HTTP 204.

Listing fields are `product_name`, `category`, `quantity_quintals`, `price_per_quintal_inr`, `location`, and `contact_details`. Contact details must be a phone number or email address. Quantities and prices must be finite and positive.

## Tests

From the `backend` directory, install dependencies as above and run:

```powershell
pytest
```

The API tests use an isolated in-memory SQLite database and cover validation, rule-based crop ranking, safe disease-scan responses, sample weather labeling, fertilizer summaries, dashboard counts, and marketplace CRUD.
