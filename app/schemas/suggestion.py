from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class SuggestionCreate(BaseModel):
    farmer_id: int
    user_query: str
    english_query: str
    suggested_advice: str
    tools_used: Optional[List[str]] = []


class SuggestionResponse(BaseModel):
    id: int
    farmer_id: int
    user_query: str
    english_query: str
    suggested_advice: str
    tools_used_json: Optional[str] = "[]"
    created_at: datetime

    class Config:
        from_attributes = True
