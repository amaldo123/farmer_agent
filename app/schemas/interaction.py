from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional


class InteractionCreate(BaseModel):
    question_text: str
    answer_text: Optional[str] = None


class InteractionResponse(BaseModel):
    id: int
    farmer_id: int
    question_text: str
    answer_text: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
