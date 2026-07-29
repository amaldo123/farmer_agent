from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date


class FarmerContextIdentity(BaseModel):
    name: str
    preferred_language: str


class LocationContext(BaseModel):
    region: str
    city_or_woreda: Optional[str] = None
    has_coordinates: bool


class CropContext(BaseModel):
    crop_name: str
    land_size: float
    growth_stage: str
    planting_date: Optional[date] = None


class CropHistorySummaryContext(BaseModel):
    crop_name: str
    season_year: int
    yield_outcome: Optional[str] = None
    notes: Optional[str] = None


class SoilContext(BaseModel):
    soil_type: Optional[str] = None
    ph_level: Optional[float] = None
    moisture_level: Optional[str] = None


class WeatherContext(BaseModel):
    temperature: float
    humidity: float
    rain_last_24h: bool
    fetched_at: datetime


class FarmerContextResponse(BaseModel):
    farmer: FarmerContextIdentity
    location: LocationContext
    current_crops: List[CropContext]
    crop_history_summary: List[CropHistorySummaryContext]
    soil: Optional[SoilContext] = None
    weather: Optional[WeatherContext] = None
    recent_questions: List[str]
    rule_based_suggestions: List[str]
