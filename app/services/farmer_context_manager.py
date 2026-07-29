from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.models.farmer import Farmer
from app.models.location import Location
from app.models.soil import SoilInfo
from app.models.crop import Crop
from app.models.crop_history import CropHistory
from app.services.suggestion_history_store import SuggestionHistoryStore


class FarmerContextManager:
    """Assembles farmer profile, location, soil, crop history, and prior AI advice into a structured context block."""

    @staticmethod
    def build_full_context(db: Session, farmer_id: int) -> Dict[str, Any]:
        farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
        if not farmer:
            return {
                "profile": {"farmer_id": farmer_id, "name": "Unknown Farmer"},
                "location": {},
                "soil": {},
                "crops": [],
                "crop_history": [],
                "prior_suggestions": []
            }

        location = db.query(Location).filter(Location.farmer_id == farmer_id).first()
        soil = db.query(SoilInfo).filter(SoilInfo.farmer_id == farmer_id).first()
        crops = db.query(Crop).filter(Crop.farmer_id == farmer_id).all()
        crop_histories = db.query(CropHistory).filter(CropHistory.farmer_id == farmer_id).all()
        prior_suggestions = SuggestionHistoryStore.get_recent_suggestions(db, farmer_id, limit=5)

        return {
            "farmer": farmer,
            "location": location,
            "soil": soil,
            "crops": crops,
            "crop_history": crop_histories,
            "prior_suggestions": prior_suggestions
        }

    @classmethod
    def format_context_for_prompt(cls, db: Session, farmer_id: int) -> str:
        """Formats the context into a clean markdown block for the LLM System Prompt."""
        ctx = cls.build_full_context(db, farmer_id)
        farmer = ctx.get("farmer")
        if not farmer:
            return ""

        location = ctx.get("location")
        soil = ctx.get("soil")
        crops = ctx.get("crops", [])
        past_sug = ctx.get("prior_suggestions", [])

        loc_str = f"{location.city_or_woreda or 'N/A'}, {location.region or 'N/A'}" if location else "N/A"
        soil_str = f"{soil.soil_type or 'Standard'} (pH {soil.ph_level or 'N/A'}, Moisture: {soil.moisture_level or 'N/A'})" if soil else "Standard"

        crop_lines = [
            f"  - {c.crop_name} ({c.land_size} ha, planted {c.planting_date.strftime('%Y-%m-%d') if c.planting_date else 'N/A'}, Status: {c.growth_stage})"
            for c in crops
        ]
        if not crop_lines:
            crop_lines = ["  - No active crops recorded yet."]

        sug_lines = []
        for idx, s in enumerate(past_sug, 1):
            short_advice = s.suggested_advice[:150].replace("\n", " ")
            sug_lines.append(f"  {idx}. Query: '{s.user_query}' -> Previous Advice: '{short_advice}...'")

        if not sug_lines:
            sug_lines = ["  - No prior advice recorded yet."]

        formatted_block = (
            "### FARMER CONTEXT & HISTORY (AUTOMATICALLY INJECTED)\n"
            f"- **Farmer ID:** {farmer.id} ({farmer.name})\n"
            f"- **Location:** {loc_str}\n"
            f"- **Soil Characteristics:** {soil_str}\n"
            "- **Active Crops & History:**\n"
            + "\n".join(crop_lines) + "\n"
            f"- **Prior AI Suggestions History (Last {len(past_sug)} Advice Sessions):**\n"
            + "\n".join(sug_lines) + "\n"
        )
        return formatted_block
