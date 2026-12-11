from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


FertilizerCrop = Literal["Rice", "Maize", "Groundnut", "Cotton", "Chilli", "Other"]


class FertilizerAdviceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nitrogen: FiniteFloat = Field(ge=0, le=10000)
    phosphorus: FiniteFloat = Field(ge=0, le=10000)
    potassium: FiniteFloat = Field(ge=0, le=10000)
    crop: FertilizerCrop = "Rice"


class NutrientValue(BaseModel):
    name: str
    value_kg_per_ha: float
    guidance: str


class FertilizerAdviceResponse(BaseModel):
    crop: FertilizerCrop
    nutrients: list[NutrientValue]
    note: str
