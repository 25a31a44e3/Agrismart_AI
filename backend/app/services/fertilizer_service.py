from app.schemas.fertilizer import FertilizerAdviceRequest, FertilizerAdviceResponse, NutrientValue


def summarize_nutrients(data: FertilizerAdviceRequest) -> FertilizerAdviceResponse:
    nutrients = [
        NutrientValue(
            name=name,
            value_kg_per_ha=value,
            guidance="Compare this value with the crop-specific range on your soil-test report.",
        )
        for name, value in (
            ("Nitrogen", data.nitrogen),
            ("Phosphorus", data.phosphorus),
            ("Potassium", data.potassium),
        )
    ]
    return FertilizerAdviceResponse(
        crop=data.crop,
        nutrients=nutrients,
        note=(
            "This is an input summary, not a fertilizer prescription. Follow a laboratory "
            "soil-test report and local agricultural extension advice."
        ),
    )
