import re
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, field_validator


class ListingCategory(str, Enum):
    grains = "Grains"
    vegetables = "Vegetables"
    fruits = "Fruits"
    pulses = "Pulses"
    spices = "Spices"
    other = "Other"


class ListingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_name: str = Field(min_length=2, max_length=100)
    category: ListingCategory
    quantity_quintals: FiniteFloat = Field(gt=0, le=1_000_000)
    price_per_quintal_inr: FiniteFloat = Field(gt=0, le=10_000_000)
    location: str = Field(min_length=2, max_length=160)
    contact_details: str = Field(min_length=7, max_length=120)

    @field_validator("product_name", "location", "contact_details")
    @classmethod
    def strip_and_reject_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank.")
        if any(ord(character) < 32 for character in value):
            raise ValueError("Control characters are not allowed.")
        return value

    @field_validator("contact_details")
    @classmethod
    def validate_contact(cls, value: str) -> str:
        email_pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
        phone_pattern = r"^\+?[0-9][0-9 ()-]{5,18}[0-9]$"
        if not (re.fullmatch(email_pattern, value) or re.fullmatch(phone_pattern, value)):
            raise ValueError("Enter a valid email address or phone number.")
        return value


class ListingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_name: str
    category: ListingCategory
    quantity_quintals: float
    price_per_quintal_inr: float
    location: str
    contact_details: str
    created_at: datetime


class ListingCollection(BaseModel):
    items: list[ListingRead]
    count: int
