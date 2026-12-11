from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MarketplaceListing

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)) -> dict:
    return {
        "listing_count": db.query(MarketplaceListing).count(),
        "services": {
            "crop_advisor": "available",
            "disease_detection": "not_configured",
            "weather": "sample_data",
            "fertilizer_guidance": "available",
            "marketplace": "available",
        },
        "user_statistics": None,
    }
