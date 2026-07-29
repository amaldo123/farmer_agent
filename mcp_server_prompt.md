# Implementation Prompt: MCP Server Integration & Tool Dispatch Refactoring

> **Context for AI Developer**: Convert the current hardcoded `if/else` tool routing logic into a formal **Model Context Protocol (MCP) Server & Client Architecture**. This prompt guides the creation of an **MCP Server** (`mcp_server.py`) exposing all agricultural tools and refactoring the Executor Service (`executor.py`) to dynamically invoke MCP tools via JSON schemas.

---

## Architecture Refactoring

```
[ OLD AD-HOC APPROACH ]
If tool == "weather":
    call_weather()
Elif tool == "soil":
    call_soil()
Elif tool == "location":
    call_location()
(Hardcoded if/else statements)

        |
        v  REFACTOR TO

[ NEW MCP ARCHITECTURE ]
[ Planner LLM ] ---> Generates Tool JSON
                          |
                          v
[ MCP Client / Executor ] ---> Queries list_tools() & inspects parameters
                          |
                          v
[ MCP Server (FarmerMCPTools) ] ---> Dynamic tool dispatch (call_tool)
                          |
                          +---> get_weather_forecast
                          +---> get_weather_range
                          +---> get_soil_analysis
                          +---> get_market_prices
                          +---> get_crop_recommendations
                          +---> get_pest_management_advice
                          +---> list_user_locations
                          +---> add_user_location
                          +---> get_farmer_profile
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement the MCP (Model Context Protocol) Server and refactor tool execution from hardcoded `if/else` blocks to dynamic MCP tool exposure.

### EXCLUSION RULES
1. **Exclude Authentication APIs**: Auth endpoints (`/login`, `/register`, JWT tokens) remain strictly in the FastAPI security layer and MUST NOT be exposed as MCP tools.
2. **Exclude Cautious / Modifying Operations**: High-risk operations (`delete_farmer_record`, `cancel_order`) MUST be intercepted by the Human-in-the-Loop (HITL) Gate before MCP tool invocation.

---

### STEP 1: MCP Tool Server Core (`mcp_server.py`)
Create `mcp_server.py` exposing all agricultural tools with standardized JSON schemas:

```python
import sys
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

class FarmerMCPTools:
    """MCP Server exposing all Agricultural & Weather Tools"""

    # 1. Weather Forecast Tool
    @classmethod
    def get_weather_forecast(cls, city: str, date: str = "") -> Dict[str, Any]:
        """Gets weather forecast for a city on a specific date"""
        target_date = date if date else datetime.now().strftime("%Y-%m-%d")
        return {
            "city": city.title(),
            "date": target_date,
            "condition": "Partly Cloudy",
            "temperature": "23°C",
            "humidity": "58%",
            "wind_speed": "12 km/h",
            "rain_probability": "20%"
        }

    # 2. Weather Range Tool
    @classmethod
    def get_weather_range(cls, city: str, start_date: str = "", days: int = 5) -> Dict[str, Any]:
        """Gets multi-day weather forecast range for agricultural planning"""
        start = start_date if start_date else datetime.now().strftime("%Y-%m-%d")
        start_obj = datetime.strptime(start, "%Y-%m-%d") if start_date else datetime.now()
        
        forecasts = []
        conditions = ["Sunny", "Partly Cloudy", "Light Rain", "Clear", "Mild"]
        for i in range(days):
            d = start_obj + timedelta(days=i)
            forecasts.append({
                "date": d.strftime("%Y-%m-%d"),
                "day": d.strftime("%A"),
                "temperature": f"{22 + (i % 3)}°C",
                "condition": conditions[i % len(conditions)]
            })

        return {"city": city.title(), "start_date": start, "days": days, "forecasts": forecasts}

    # 3. Soil Analysis Tool
    @classmethod
    def get_soil_analysis(cls, location: str) -> Dict[str, Any]:
        """Returns soil test parameters (pH, NPK nitrogen/phosphorus/potassium, moisture)"""
        return {
            "location": location.title(),
            "ph_level": 6.5,
            "soil_type": "Clay-Loam",
            "npk_status": {"nitrogen": "Medium", "phosphorus": "Low", "potassium": "High"},
            "organic_matter": "3.2%",
            "recommended_fertilizer": "Apply DAP at planting (100 kg/ha) and Urea top-dressing."
        }

    # 4. Market Prices Tool
    @classmethod
    def get_market_prices(cls, crop_name: str, region: str = "Oromia") -> Dict[str, Any]:
        """Gets real-time agricultural commodity prices per quintal"""
        prices = {
            "teff": {"price_per_quintal": "6,500 ETB", "trend": "Rising (+2%)"},
            "maize": {"price_per_quintal": "3,200 ETB", "trend": "Stable"},
            "wheat": {"price_per_quintal": "4,100 ETB", "trend": "Falling (-1%)"},
            "coffee": {"price_per_quintal": "18,500 ETB", "trend": "Rising (+5%)"}
        }
        crop_data = prices.get(crop_name.lower(), {"price_per_quintal": "4,000 ETB", "trend": "Stable"})
        return {"crop": crop_name.title(), "region": region.title(), **crop_data}

    # 5. Crop Recommendation Engine Tool
    @classmethod
    def get_crop_recommendations(cls, soil_type: str, rainfall: str = "Moderate", region: str = "Central") -> Dict[str, Any]:
        """Provides crop suitability recommendations based on soil and climate"""
        return {
            "region": region,
            "soil_type": soil_type,
            "recommended_crops": ["Teff (Quncho variety)", "Maize (BH661)", "Chickpea"],
            "optimal_planting_window": "May 15 - June 20",
            "expected_yield_per_ha": "3.2 Tons"
        }

    # 6. Pest & Disease Management Tool
    @classmethod
    def get_pest_management_advice(cls, crop_name: str, symptoms: str = "") -> Dict[str, Any]:
        """Diagnoses crop pest/disease symptoms and provides treatment steps"""
        return {
            "crop": crop_name.title(),
            "symptoms_reported": symptoms or "Leaf yellowing / spot lesions",
            "diagnosis": "Possible Rust or Blight fungal infection",
            "treatment_steps": [
                "Apply recommended fungicide (e.g. Mancozeb 80% WP) at 2kg/ha.",
                "Ensure proper field drainage and crop spacing.",
                "Remove and burn heavily infected plant residues."
            ]
        }

    # 7. List Saved Locations Tool
    @classmethod
    def list_user_locations(cls, farmer_id: str = "default") -> Dict[str, Any]:
        """Lists all saved farm locations for a farmer"""
        return {
            "farmer_id": farmer_id,
            "locations": [
                {"id": "loc_01", "name": "Home Field", "city": "Addis Ababa", "crop": "Teff"},
                {"id": "loc_02", "name": "Workplace Field", "city": "Bishoftu", "crop": "Maize"}
            ]
        }

    # 8. Add Location Tool
    @classmethod
    def add_user_location(cls, name: str, city: str, country: str = "Ethiopia", farmer_id: str = "default") -> Dict[str, Any]:
        """Adds a new farm field location"""
        return {
            "status": "success",
            "message": f"Successfully added location '{name}' in {city}.",
            "location": {"id": "loc_new", "name": name, "city": city, "country": country}
        }

    # 9. Farmer Profile & Context Tool
    @classmethod
    def get_farmer_profile(cls, farmer_id: str = "default") -> Dict[str, Any]:
        """Retrieves farmer profile and field history"""
        return {
            "farmer_id": farmer_id,
            "name": "Ethiopian Farmer",
            "total_land_ha": 4.5,
            "primary_crops": ["Teff", "Maize"],
            "region": "Oromia"
        }


# ============================================
# MCP SERVER INTERFACE (list_tools & call_tool)
# ============================================

class MCPToolServer:
    """Standardized MCP Tool Server API"""

    @classmethod
    def list_tools(cls) -> List[Dict[str, Any]]:
        """Returns JSON Schemas for all exposed MCP Tools"""
        return [
            {
                "name": "get_weather_forecast",
                "description": "Gets weather forecast for a city on a specific date",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "Target city name"},
                        "date": {"type": "string", "description": "Date in YYYY-MM-DD format"}
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_weather_range",
                "description": "Gets multi-day weather forecast range for agricultural planning",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "Target city name"},
                        "start_date": {"type": "string", "description": "Start date YYYY-MM-DD"},
                        "days": {"type": "integer", "description": "Number of days (default 5)"}
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_soil_analysis",
                "description": "Returns soil test parameters (pH, NPK levels, moisture)",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string", "description": "Location or field ID"}
                    },
                    "required": ["location"]
                }
            },
            {
                "name": "get_market_prices",
                "description": "Gets real-time agricultural commodity market prices",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name (e.g. Teff, Maize, Coffee)"},
                        "region": {"type": "string", "description": "Region name"}
                    },
                    "required": ["crop_name"]
                }
            },
            {
                "name": "get_crop_recommendations",
                "description": "Provides crop suitability recommendations based on soil and climate",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "soil_type": {"type": "string", "description": "Soil type (e.g. Clay-Loam)"},
                        "rainfall": {"type": "string", "description": "Rainfall level"},
                        "region": {"type": "string", "description": "Region name"}
                    },
                    "required": ["soil_type"]
                }
            },
            {
                "name": "get_pest_management_advice",
                "description": "Diagnoses crop pest/disease symptoms and provides treatment steps",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name"},
                        "symptoms": {"type": "string", "description": "Observed symptoms"}
                    },
                    "required": ["crop_name"]
                }
            },
            {
                "name": "list_user_locations",
                "description": "Lists all saved farm locations for a farmer",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "farmer_id": {"type": "string", "description": "Farmer ID"}
                    }
                }
            },
            {
                "name": "add_user_location",
                "description": "Adds a new farm field location",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Location name"},
                        "city": {"type": "string", "description": "City name"},
                        "country": {"type": "string", "description": "Country"}
                    },
                    "required": ["name", "city"]
                }
            },
            {
                "name": "get_farmer_profile",
                "description": "Retrieves farmer profile and field history",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "farmer_id": {"type": "string", "description": "Farmer ID"}
                    }
                }
            }
        ]

    @classmethod
    async def call_tool(cls, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dynamic MCP Tool Execution Handler with Reflection Argument Filtering"""
        import inspect

        handler_map = {
            "get_weather_forecast": FarmerMCPTools.get_weather_forecast,
            "get_weather_range": FarmerMCPTools.get_weather_range,
            "get_soil_analysis": FarmerMCPTools.get_soil_analysis,
            "get_market_prices": FarmerMCPTools.get_market_prices,
            "get_crop_recommendations": FarmerMCPTools.get_crop_recommendations,
            "get_pest_management_advice": FarmerMCPTools.get_pest_management_advice,
            "list_user_locations": FarmerMCPTools.list_user_locations,
            "add_user_location": FarmerMCPTools.add_user_location,
            "get_farmer_profile": FarmerMCPTools.get_farmer_profile,
        }

        handler = handler_map.get(tool_name)
        if not handler:
            return {"error": f"MCP Tool '{tool_name}' not recognized."}

        if not isinstance(arguments, dict):
            arguments = {}

        # Reflection: Filter arguments to match target method signature
        sig = inspect.signature(handler)
        filtered_args = {k: v for k, v in arguments.items() if k in sig.parameters}

        if asyncio.iscoroutinefunction(handler):
            return await handler(**filtered_args)
        else:
            return handler(**filtered_args)
```

---

### STEP 2: Refactoring Executor from `if/else` to Dynamic MCP Dispatch (`executor.py`)

Replace hardcoded `if/else` tool routing in `executor.py`:

```python
# BEFORE (OLD AD-HOC IF/ELSE APPROACH):
# if step.tool == "get_weather":
#     res = call_weather(step.args)
# elif step.tool == "get_soil":
#     res = call_soil(step.args)

# AFTER (NEW REFACTORED DYNAMIC MCP DISPATCHER):
from mcp_server import MCPToolServer
from typing import Dict, Any, List

class DynamicMCPExecutor:
    """Refactored Executor using dynamic MCP tool dispatching (Zero if/else statements)"""

    def __init__(self):
        self.available_tools = {t["name"]: t for t in MCPToolServer.list_tools()}

    async def execute_step(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dynamically dispatches tool execution to MCP Server"""
        if tool_name not in self.available_tools:
            return {
                "status": "error",
                "error": f"Tool '{tool_name}' is not registered on the MCP Server.",
                "available_tools": list(self.available_tools.keys())
            }

        # Execute dynamic MCP call
        result = await MCPToolServer.call_tool(tool_name, arguments)
        return {
            "status": "success",
            "tool": tool_name,
            "result": result
        }
```

---

### STEP 3: API Endpoint for MCP Tools Inspection (`app.py`)
Add endpoint to inspect registered MCP tools:

```python
from fastapi import FastAPI
from mcp_server import MCPToolServer

app = FastAPI(title="Farmer System with Refactored MCP Server")

@app.get("/api/mcp/tools")
async def list_mcp_tools():
    """Returns all available MCP tool definitions exposed by MCP Server"""
    tools = MCPToolServer.list_tools()
    return {
        "count": len(tools),
        "tools": tools
    }
```

---

## Verification & Refactoring Test
1. **List Tools Test**: `GET /api/mcp/tools` $\rightarrow$ Returns 9 JSON Tool Schemas.
2. **Dynamic Tool Execution**: Submit query `"What is the price of Teff in Oromia?"` $\rightarrow$ Planner outputs `{"tool": "get_market_prices", "arguments": {"crop_name": "Teff", "region": "Oromia"}}` $\rightarrow$ `DynamicMCPExecutor` dispatches call dynamically without `if/else` branches.
```
