from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from typing import Optional


class CropCreate(BaseModel):
    crop_name: str
    land_size: float
    planting_date: Optional[date] = None
    growth_stage: str  # e.g., "just planted", "growing", "ready to harvest"


class CropUpdate(BaseModel):
    crop_name: Optional[str] = None
    land_size: Optional[float] = None
    planting_date: Optional[date] = None
    growth_stage: Optional[str] = None


class CropResponse(BaseModel):
    id: int
    farmer_id: int
    crop_name: str
    land_size: float
    planting_date: Optional[date] = None
    growth_stage: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
