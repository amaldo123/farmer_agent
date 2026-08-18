from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

SOIL_TYPES = ["Clay", "Loamy", "Peaty", "Sandy", "Silty"]
REGIONS = ["East", "North", "South", "West"]
CROPS = ["banana", "chickpea", "coffee", "cotton", "maize", "rice", "sugarcane", "wheat"]


class CropRecommendationRequest(BaseModel):
    N: float = Field(..., description="Nitrogen content in soil (mg/kg)")
    P: float = Field(..., description="Phosphorus content in soil (mg/kg)")
    K: float = Field(..., description="Potassium content in soil (mg/kg)")
    temperature: float = Field(..., description="Temperature in °C")
    humidity: float = Field(..., description="Relative humidity %")
    ph: float = Field(..., ge=0.0, le=14.0, description="Soil pH level (0-14)")
    rainfall: float = Field(..., ge=0.0, description="Rainfall in mm")
    soil_type: str = Field(..., description="Soil type: Clay, Loamy, Peaty, Sandy, Silty")
    region: str = Field(..., description="Region: East, North, South, West")


class CropRecommendationResponse(BaseModel):
    recommended_crop: str
    inputs_used: Dict[str, Any]
    model: str = "crop_recommendation_rf"


class PlantationDayRequest(BaseModel):
    N: float = Field(..., description="Nitrogen content in soil (mg/kg)")
    P: float = Field(..., description="Phosphorus content in soil (mg/kg)")
    K: float = Field(..., description="Potassium content in soil (mg/kg)")
    temperature: float = Field(..., description="Temperature in °C")
    humidity: float = Field(..., description="Relative humidity %")
    ph: float = Field(..., ge=0.0, le=14.0, description="Soil pH level (0-14)")
    rainfall: float = Field(..., ge=0.0, description="Rainfall in mm")
    soil_type: str = Field(..., description="Soil type: Clay, Loamy, Peaty, Sandy, Silty")
    region: str = Field(..., description="Region: East, North, South, West")
    crop: str = Field(..., description="Crop name: banana, chickpea, coffee, cotton, maize, rice, sugarcane, wheat")


class PlantationDayResponse(BaseModel):
    recommended_plantation_day: float
    inputs_used: Dict[str, Any]
    model: str = "plantation_day_tree"


class HarvestDaysRequest(BaseModel):
    N: float = Field(..., description="Nitrogen content in soil (mg/kg)")
    P: float = Field(..., description="Phosphorus content in soil (mg/kg)")
    K: float = Field(..., description="Potassium content in soil (mg/kg)")
    temperature: float = Field(..., description="Temperature in °C")
    humidity: float = Field(..., description="Relative humidity %")
    ph: float = Field(..., ge=0.0, le=14.0, description="Soil pH level (0-14)")
    rainfall: float = Field(..., ge=0.0, description="Rainfall in mm")
    soil_type: str = Field(..., description="Soil type: Clay, Loamy, Peaty, Sandy, Silty")
    region: str = Field(..., description="Region: East, North, South, West")
    crop: str = Field(..., description="Crop name: banana, chickpea, coffee, cotton, maize, rice, sugarcane, wheat")


class HarvestDaysResponse(BaseModel):
    estimated_harvest_days: float
    inputs_used: Dict[str, Any]
    model: str = "harvest_days_tree"
