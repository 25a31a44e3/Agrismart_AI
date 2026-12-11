from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MarketplaceListing
from app.schemas.marketplace import ListingCollection, ListingCreate, ListingRead

router = APIRouter(prefix="/api/marketplace/listings", tags=["marketplace"])


@router.get("", response_model=ListingCollection)
def get_listings(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
) -> ListingCollection:
    count = db.query(MarketplaceListing).count()
    items = db.scalars(
        select(MarketplaceListing)
        .order_by(MarketplaceListing.created_at.desc(), MarketplaceListing.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()
    return ListingCollection(items=items, count=count)


@router.post("", response_model=ListingRead, status_code=status.HTTP_201_CREATED)
def create_listing(
    data: ListingCreate,
    db: Session = Depends(get_db),
) -> MarketplaceListing:
    listing = MarketplaceListing(**data.model_dump())
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


@router.get("/{listing_id}", response_model=ListingRead)
def get_listing(listing_id: int, db: Session = Depends(get_db)) -> MarketplaceListing:
    listing = db.get(MarketplaceListing, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Marketplace listing not found.")
    return listing


@router.delete("/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_listing(listing_id: int, db: Session = Depends(get_db)) -> Response:
    listing = db.get(MarketplaceListing, listing_id)
    if listing is None:
        raise HTTPException(status_code=404, detail="Marketplace listing not found.")
    db.delete(listing)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
