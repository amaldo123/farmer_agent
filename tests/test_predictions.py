import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.prediction_service import prediction_service
from app.services.mcp_server import MCPToolServer, FarmerMCPTools
from app.core.planner import PlannerAgent

client = TestClient(app)


# 1. Unit Tests for Prediction Service
def test_predict_crop_service_valid():
    res = prediction_service.predict_crop(
        N=90, P=42, K=43, temperature=20.8, humidity=82.0, ph=6.5, rainfall=202.9,
        soil_type="Loamy", region="North"
    )
    assert "recommended_crop" in res
    assert isinstance(res["recommended_crop"], str)
    assert res["recommended_crop"] in ["banana", "chickpea", "coffee", "cotton", "maize", "rice", "sugarcane", "wheat"]
    assert res["model"] == "crop_recommendation_rf"


def test_predict_plantation_day_service_valid():
    res = prediction_service.predict_plantation_day(
        N=90, P=42, K=43, temperature=20.8, humidity=82.0, ph=6.5, rainfall=202.9,
        soil_type="Loamy", region="North", crop="rice"
    )
    assert "recommended_plantation_day" in res
    assert isinstance(res["recommended_plantation_day"], (int, float))
    assert res["model"] == "plantation_day_tree"


def test_predict_harvest_days_service_valid():
    res = prediction_service.predict_harvest_days(
        N=90, P=42, K=43, temperature=20.8, humidity=82.0, ph=6.5, rainfall=202.9,
        soil_type="Loamy", region="North", crop="rice"
    )
    assert "estimated_harvest_days" in res
    assert isinstance(res["estimated_harvest_days"], (int, float))
    assert res["model"] == "harvest_days_tree"


def test_prediction_validation_invalid_soil():
    with pytest.raises(ValueError, match="Invalid soil_type"):
        prediction_service.predict_crop(
            N=90, P=42, K=43, temperature=20.8, humidity=82.0, ph=6.5, rainfall=202.9,
            soil_type="UnknownSoil", region="North"
        )


def test_prediction_validation_invalid_ph():
    with pytest.raises(ValueError, match="Soil pH must be between"):
        prediction_service.predict_crop(
            N=90, P=42, K=43, temperature=20.8, humidity=82.0, ph=16.0, rainfall=202.9,
            soil_type="Loamy", region="North"
        )


# 2. End-to-End REST API Endpoint Tests
def test_api_predict_crop_success():
    payload = {
        "N": 90, "P": 42, "K": 43,
        "temperature": 20.8, "humidity": 82.0,
        "ph": 6.5, "rainfall": 202.9,
        "soil_type": "Loamy", "region": "North"
    }
    response = client.post("/api/predict/crop", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "recommended_crop" in data
    assert data["model"] == "crop_recommendation_rf"


def test_api_predict_plantation_day_success():
    payload = {
        "N": 90, "P": 42, "K": 43,
        "temperature": 20.8, "humidity": 82.0,
        "ph": 6.5, "rainfall": 202.9,
        "soil_type": "Loamy", "region": "North",
        "crop": "rice"
    }
    response = client.post("/api/predict/plantation-day", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "recommended_plantation_day" in data
    assert data["model"] == "plantation_day_tree"


def test_api_predict_harvest_days_success():
    payload = {
        "N": 90, "P": 42, "K": 43,
        "temperature": 20.8, "humidity": 82.0,
        "ph": 6.5, "rainfall": 202.9,
        "soil_type": "Loamy", "region": "North",
        "crop": "rice"
    }
    response = client.post("/api/predict/harvest-days", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "estimated_harvest_days" in data
    assert data["model"] == "harvest_days_tree"


# 3. MCP Tool Server Integration Tests
def test_mcp_list_tools_includes_three_prediction_tools():
    tools = MCPToolServer.list_tools()
    tool_names = [t["name"] for t in tools]
    assert "crop_recommendation_tool" in tool_names
    assert "plantation_day_tool" in tool_names
    assert "harvest_days_tool" in tool_names

    # Check distinct tool schemas
    crop_tool = next(t for t in tools if t["name"] == "crop_recommendation_tool")
    plant_tool = next(t for t in tools if t["name"] == "plantation_day_tool")
    harvest_tool = next(t for t in tools if t["name"] == "harvest_days_tool")

    assert crop_tool["description"] == "Use this tool when the user wants a crop recommendation."
    assert plant_tool["description"] == "Use this tool when the user wants to know the recommended plantation/planting day."
    assert harvest_tool["description"] == "Use this tool when the user wants to know the estimated number of days until harvest."

    assert "crop" not in crop_tool["parameters"]["properties"]
    assert "crop" in plant_tool["parameters"]["properties"]
    assert "crop" in harvest_tool["parameters"]["properties"]


@pytest.mark.asyncio
async def test_mcp_call_tool_crop_recommendation():
    args = {
        "N": 90, "P": 42, "K": 43,
        "temperature": 20.8, "humidity": 82.0,
        "ph": 6.5, "rainfall": 202.9,
        "soil_type": "Loamy", "region": "North"
    }
    res = await MCPToolServer.call_tool("crop_recommendation_tool", args)
    assert "recommended_crop" in res


# 4. Planner Selective Tool Calling Tests
@pytest.mark.asyncio
async def test_planner_selective_tool_routing():
    planner = PlannerAgent()
    
    # Query 1: Crop recommendation only
    plan1 = await planner.plan("What crop should I plant?")
    tool_names1 = [step.tool_name for step in plan1.steps]
    assert "crop_recommendation_tool" in tool_names1
    assert "plantation_day_tool" not in tool_names1
    assert "harvest_days_tool" not in tool_names1

    # Query 2: Plantation day only
    plan2 = await planner.plan("When should I plant?")
    tool_names2 = [step.tool_name for step in plan2.steps]
    assert "plantation_day_tool" in tool_names2
    assert "crop_recommendation_tool" not in tool_names2
    assert "harvest_days_tool" not in tool_names2

    # Query 3: Harvest days only
    plan3 = await planner.plan("How many days until harvest?")
    tool_names3 = [step.tool_name for step in plan3.steps]
    assert "harvest_days_tool" in tool_names3
    assert "crop_recommendation_tool" not in tool_names3
    assert "plantation_day_tool" not in tool_names3
