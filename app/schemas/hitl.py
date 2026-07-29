from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class ConfirmRequest(BaseModel):
    action_id: str = Field(..., description="The pending action ID to approve or reject")
    approved: bool = Field(..., description="True to execute, False to cancel")
    updated_arguments: Optional[Dict[str, Any]] = Field(None, description="Optional user-edited arguments table values")


class ConfirmResponse(BaseModel):
    status: str
    message: str
    action: Optional[Dict[str, Any]] = None


class ClarifyRequest(BaseModel):
    clarify_id: str = Field(..., description="The pending clarification ID")
    provided_value: str = Field(..., description="The value provided by the user")


class ClarifyResponse(BaseModel):
    status: str
    message: str
    clarification: Optional[Dict[str, Any]] = None
