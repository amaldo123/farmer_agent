import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from app.main import app
from app.models.farmer import Farmer
from app.models.crop import Crop
from app.models.soil import SoilInfo
from app.services.suggestion_history_store import SuggestionHistoryStore
from app.services.farmer_context_manager import FarmerContextManager

client = TestClient(app)


def test_suggestion_history_store(db_session):
    farmer = Farmer(
        phone_number="+251977777777",
        hashed_password="hashed_pass_xyz",
        name="Context Farmer",
        preferred_language="en"
    )
    db_session.add(farmer)
    db_session.commit()
    db_session.refresh(farmer)

    # Save first suggestion
    sug1 = SuggestionHistoryStore.save_suggestion(
        db=db_session,
        farmer_id=farmer.id,
        user_query="What fertilizer for Teff?",
        english_query="What fertilizer for Teff?",
        advice="Apply 100kg/ha DAP at planting.",
        tools_used=["weather_tool"]
    )
    assert sug1.id is not None
    assert sug1.farmer_id == farmer.id

    # Retrieve suggestions
    history = SuggestionHistoryStore.get_recent_suggestions(db_session, farmer.id, limit=5)
    assert len(history) == 1
    assert history[0].suggested_advice == "Apply 100kg/ha DAP at planting."


def test_farmer_context_formatting(db_session):
    farmer = Farmer(
        phone_number="+251988888888",
        hashed_password="hashed_pass_xyz",
        name="Abebe Context",
        preferred_language="en"
    )
    db_session.add(farmer)
    db_session.commit()
    db_session.refresh(farmer)

    crop = Crop(
        farmer_id=farmer.id,
        crop_name="Teff",
        land_size=2.5,
        growth_stage="Active",
        planting_date=datetime.now().date()
    )
    db_session.add(crop)

    soil = SoilInfo(
        farmer_id=farmer.id,
        soil_type="Clay-Loam",
        ph_level=6.5,
        moisture_level="moist"
    )
    db_session.add(soil)
    db_session.commit()

    # Save prior suggestion
    SuggestionHistoryStore.save_suggestion(
        db=db_session,
        farmer_id=farmer.id,
        user_query="Initial query",
        english_query="Initial query",
        advice="Prior advice details",
        tools_used=[]
    )

    formatted_block = FarmerContextManager.format_context_for_prompt(db_session, farmer.id)
    assert "FARMER CONTEXT & HISTORY" in formatted_block
    assert "Abebe Context" in formatted_block
    assert "Teff" in formatted_block
    assert "Clay-Loam" in formatted_block
    assert "Prior advice details" in formatted_block


def test_chat_endpoint_with_context_memory(client, db_session):
    farmer = Farmer(
        phone_number="+251999999999",
        hashed_password="hashed_pass_xyz",
        name="Interactive Farmer",
        preferred_language="en"
    )
    db_session.add(farmer)
    db_session.commit()

    # Request 1
    res1 = client.post(
        "/api/farmer/chat",
        json={"query": "What fertilizer for Teff?", "language": "en", "farmer_id": farmer.id}
    )
    assert res1.status_code == 200

    # Request 2 (Should inject history of Request 1)
    res2 = client.post(
        "/api/farmer/chat",
        json={"query": "When should I top-dress?", "language": "en", "farmer_id": farmer.id}
    )
    assert res2.status_code == 200

    # Verify history has 2 recorded suggestions
    history = SuggestionHistoryStore.get_recent_suggestions(db_session, farmer.id, limit=5)
    assert len(history) == 2
