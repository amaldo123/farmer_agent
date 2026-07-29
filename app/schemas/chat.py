from pydantic import BaseModel, Field
from typing import Optional


class QueryRequest(BaseModel):
    query: str = Field(..., description="The user's query text in English, Amharic, or Afan Oromo")
    language: str = Field("en", description="Target/Source language code: 'en', 'am', or 'om'")
    farmer_id: Optional[int] = Field(None, description="Optional ID of farmer for context injection")
    bypass_hitl: Optional[bool] = Field(False, description="Set to true when user has explicitly approved HITL prompt")
    updated_arguments: Optional[dict] = Field(None, description="User-edited parameter dictionary from HITL confirmation table")


class QueryResponse(BaseModel):
    original_query: str
    english_query: str
    english_answer: str
    final_answer: str
    language: str
    farmer_id: Optional[int] = None
    cached: bool = False
    similarity_score: Optional[float] = None
    confidence_metrics: Optional[dict] = None
    hitl_status: Optional[str] = "EXECUTE"
    hitl_payload: Optional[dict] = None
    trace_logs: Optional[list] = None
