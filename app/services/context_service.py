from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from app.models.farmer import Farmer
from app.models.location import Location
from app.models.crop import Crop
from app.models.crop_history import CropHistory
from app.models.soil import SoilInfo
from app.models.weather import WeatherSnapshot
from app.models.interaction import Interaction
from app.services.advisor_service import get_rule_based_suggestions


def build_farmer_context(farmer: Farmer, db: Session) -> Dict[str, Any]:
    # 1. Farmer Identity
    farmer_data = {
        "name": farmer.name,
        "preferred_language": farmer.preferred_language,
    }

    # 2. Location
    location = db.query(Location).filter(Location.farmer_id == farmer.id).first()
    location_data = None
    weather_data = None

    if location:
        has_coords = (location.latitude is not None and location.longitude is not None)
        location_data = {
            "region": location.region,
            "city_or_woreda": location.city_or_woreda,
            "has_coordinates": has_coords,
        }

        # Latest Weather Snapshot for this location
        latest_weather = (
            db.query(WeatherSnapshot)
            .filter(WeatherSnapshot.location_id == location.id)
            .order_by(WeatherSnapshot.fetched_at.desc())
            .first()
        )
        if latest_weather:
            weather_data = {
                "temperature": latest_weather.temperature,
                "humidity": latest_weather.humidity,
                "rain_last_24h": latest_weather.rain_last_24h,
                "fetched_at": latest_weather.fetched_at,
            }

    # 3. Current Active Crops
    crops = db.query(Crop).filter(Crop.farmer_id == farmer.id).all()
    current_crops_data = [
        {
            "crop_name": c.crop_name,
            "land_size": c.land_size,
            "growth_stage": c.growth_stage,
            "planting_date": c.planting_date,
        }
        for c in crops
    ]

    # 4. Crop History Summary
    history = (
        db.query(CropHistory)
        .filter(CropHistory.farmer_id == farmer.id)
        .order_by(CropHistory.season_year.desc())
        .all()
    )
    crop_history_data = [
        {
            "crop_name": h.crop_name,
            "season_year": h.season_year,
            "yield_outcome": h.yield_outcome,
            "notes": h.notes,
        }
        for h in history
    ]

    # 5. Soil Info
    soil = db.query(SoilInfo).filter(SoilInfo.farmer_id == farmer.id).first()
    soil_data = None
    if soil:
        soil_data = {
            "soil_type": soil.soil_type,
            "ph_level": soil.ph_level,
            "moisture_level": soil.moisture_level,
        }

    # 6. Recent Interactions / Questions
    interactions = (
        db.query(Interaction)
        .filter(Interaction.farmer_id == farmer.id)
        .order_by(Interaction.created_at.desc())
        .limit(10)
        .all()
    )
    recent_questions = [i.question_text for i in interactions]

    context_obj = {
        "farmer": farmer_data,
        "location": location_data,
        "current_crops": current_crops_data,
        "crops": current_crops_data,
        "crop_history_summary": crop_history_data,
        "soil": soil_data,
        "soil_info": soil_data,
        "weather": weather_data,
        "recent_questions": recent_questions,
    }

    # Add rule-based suggestions
    context_obj["rule_based_suggestions"] = get_rule_based_suggestions(context_obj)

    return context_obj
