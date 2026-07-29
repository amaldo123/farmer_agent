import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.mcp_server import MCPToolServer

client = TestClient(app)


def test_list_mcp_tools_api():
    res = client.get("/api/mcp/tools")
    assert res.status_code == 200
    data = res.json()
    assert "count" in data
    assert data["count"] >= 15
    assert "tools" in data
    tool_names = [t["name"] for t in data["tools"]]
    assert "get_weather_forecast" in tool_names
    assert "get_market_prices" in tool_names
    assert "add_crop" in tool_names
    assert "get_crop_list" in tool_names


@pytest.mark.asyncio
async def test_mcp_call_tool_market_prices():
    res = await MCPToolServer.call_tool("get_market_prices", {"crop_name": "Teff", "region": "Oromia"})
    assert res["crop"] == "Teff"
    assert res["region"] == "Oromia"
    assert "price_per_quintal" in res


@pytest.mark.asyncio
async def test_mcp_call_tool_weather_range():
    res = await MCPToolServer.call_tool("get_weather_range", {"city": "Bishoftu", "days": 3})
    assert res["city"] == "Bishoftu"
    assert len(res["forecasts"]) == 3


@pytest.mark.asyncio
async def test_mcp_call_tool_farmer_context():
    res = await MCPToolServer.call_tool("get_farmer_context", {})
    assert res["status"] == "success"
    assert "formatted_context_prompt" in res
    assert "farmer_id" in res
