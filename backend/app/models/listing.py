from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MarketplaceListing(Base):
    __tablename__ = "marketplace_listings"
    __table_args__ = (
        CheckConstraint("quantity_quintals > 0", name="ck_listing_quantity_positive"),
        CheckConstraint("price_per_quintal_inr > 0", name="ck_listing_price_positive"),
        Index("ix_marketplace_listings_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    quantity_quintals: Mapped[float] = mapped_column(Float, nullable=False)
    price_per_quintal_inr: Mapped[float] = mapped_column(Float, nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    contact_details: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
