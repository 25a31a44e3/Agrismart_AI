from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.models import MarketplaceListing
from app.routes import assistant, crops, dashboard, disease, fertilizer, marketplace, weather
from app.services.assistant_service import load_knowledge_documents
from app.utils.config import settings


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(bind=engine)
    load_knowledge_documents()
    yield


app = FastAPI(
    title="AgriSmart AI API",
    description="Backend services for the AgriSmart AI farming prototype.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)

app.include_router(dashboard.router)
app.include_router(crops.router)
app.include_router(disease.router)
app.include_router(fertilizer.router)
app.include_router(marketplace.router)
app.include_router(weather.router)
app.include_router(assistant.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend"

if frontend_dir.is_dir():
    app.mount(
        "/css",
        StaticFiles(directory=str(frontend_dir / "css")),
        name="frontend-css",
    )
    app.mount(
        "/js",
        StaticFiles(directory=str(frontend_dir / "js")),
        name="frontend-js",
    )

    @app.get("/", include_in_schema=False)
    def frontend() -> FileResponse:
        return FileResponse(frontend_dir / "index.html")
