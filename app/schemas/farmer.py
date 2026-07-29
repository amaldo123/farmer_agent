from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class FarmerResponse(BaseModel):
    id: int
    phone_number: str
    name: str
    preferred_language: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FarmerUpdate(BaseModel):
    name: Optional[str] = None
    preferred_language: Optional[str] = None
