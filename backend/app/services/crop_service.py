from app.schemas.crops import CropRecommendation, CropRecommendationRequest


def recommend_crops(data: CropRecommendationRequest) -> list[CropRecommendation]:
    temperature = data.temperature_c
    humidity = data.humidity_percent
    soil_ph = data.soil_ph
    rainfall = data.rainfall_mm
    soil = data.soil_type

    candidates = [
        {
            "name": "Rice",
            "score": 50
            + (18 if rainfall > 150 else 0)
            + (12 if humidity > 65 else 0)
            + (10 if 5.5 <= soil_ph <= 7 else 0)
            + (8 if soil == "Clay" else 0),
            "reason": "Often suited to higher water availability and moisture-retentive soils.",
        },
        {
            "name": "Maize",
            "score": 50
            + (14 if 18 <= temperature <= 32 else 0)
            + (12 if 50 <= rainfall <= 180 else 0)
            + (10 if 5.5 <= soil_ph <= 7.5 else 0)
            + (8 if soil == "Loamy" else 0),
            "reason": "Can suit moderate temperatures and well-drained loamy soils.",
        },
        {
            "name": "Groundnut",
            "score": 50
            + (14 if 20 <= temperature <= 32 else 0)
            + (12 if 50 <= rainfall <= 120 else 0)
            + (10 if 5.8 <= soil_ph <= 7.2 else 0)
            + (8 if soil == "Sandy" else 0),
            "reason": "Often prefers warm conditions and well-drained soil.",
        },
        {
            "name": "Millets",
            "score": 55
            + (15 if rainfall < 100 else 0)
            + (10 if temperature >= 25 else 0)
            + (8 if soil == "Sandy" else 0),
            "reason": "Some millet varieties can tolerate comparatively lower rainfall.",
        },
    ]

    ranked = sorted(candidates, key=lambda candidate: candidate["score"], reverse=True)
    return [
        CropRecommendation(
            name=candidate["name"],
            score=min(96, max(40, candidate["score"])),
            reason=candidate["reason"],
        )
        for candidate in ranked[:3]
    ]
