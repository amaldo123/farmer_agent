from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class WeatherResponse(BaseModel):
    id: int
    location_id: int
    fetched_at: datetime
    temperature: float
    humidity: float
    rain_last_24h: bool

    model_config = ConfigDict(from_attributes=True)
