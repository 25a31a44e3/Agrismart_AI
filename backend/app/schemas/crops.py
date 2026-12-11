from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat


SoilType = Literal["Loamy", "Clay", "Sandy", "Black soil", "Red soil"]


class CropRecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nitrogen: FiniteFloat = Field(ge=0, le=200)
    phosphorus: FiniteFloat = Field(ge=0, le=200)
    potassium: FiniteFloat = Field(ge=0, le=200)
    temperature_c: FiniteFloat = Field(ge=-5, le=60)
    humidity_percent: FiniteFloat = Field(ge=0, le=100)
    soil_ph: FiniteFloat = Field(ge=0, le=14)
    rainfall_mm: FiniteFloat = Field(ge=0, le=2000)
    soil_type: SoilType


class CropRecommendation(BaseModel):
    name: str
    score: int
    reason: str


class CropRecommendationResponse(BaseModel):
    method: Literal["rule_based"] = "rule_based"
    is_ml_prediction: bool = False
    recommendations: list[CropRecommendation]
    note: str
