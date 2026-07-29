from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class SoilInfoCreateUpdate(BaseModel):
    soil_type: Optional[str] = None  # "clay", "sandy", "loamy", "not sure"
    ph_level: Optional[float] = None
    moisture_level: Optional[str] = None  # "dry", "moist", "waterlogged"


class SoilInfoResponse(BaseModel):
    id: int
    farmer_id: int
    soil_type: Optional[str] = None
    ph_level: Optional[float] = None
    moisture_level: Optional[str] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
