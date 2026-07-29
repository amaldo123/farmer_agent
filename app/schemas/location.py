from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class LocationCreate(BaseModel):
    region: str
    city_or_woreda: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class LocationUpdate(BaseModel):
    region: Optional[str] = None
    city_or_woreda: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class LocationResponse(BaseModel):
    id: int
    farmer_id: int
    region: str
    city_or_woreda: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
