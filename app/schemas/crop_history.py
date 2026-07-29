from pydantic import BaseModel, ConfigDict
from datetime import date
from typing import Optional


class CropHistoryCreate(BaseModel):
    crop_name: str
    season_year: int
    planting_date: Optional[date] = None
    harvest_date: Optional[date] = None
    yield_outcome: Optional[str] = None  # e.g., "good", "poor"
    notes: Optional[str] = None


class CropHistoryResponse(BaseModel):
    id: int
    farmer_id: int
    crop_name: str
    season_year: int
    planting_date: Optional[date] = None
    harvest_date: Optional[date] = None
    yield_outcome: Optional[str] = None
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
