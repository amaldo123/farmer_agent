from pydantic import BaseModel, Field
from typing import Optional


class FarmerRegister(BaseModel):
    phone_number: str = Field(..., json_schema_extra={"example": "+251911234567"})
    password: str = Field(..., min_length=6)
    name: str = Field(..., json_schema_extra={"example": "Abebe Bikila"})
    preferred_language: str = Field(default="am", json_schema_extra={"example": "am"})
    region: str = Field(..., json_schema_extra={"example": "Oromia"})
    city_or_woreda: Optional[str] = Field(None, json_schema_extra={"example": "Adama"})
    latitude: Optional[float] = Field(None, json_schema_extra={"example": 8.54})
    longitude: Optional[float] = Field(None, json_schema_extra={"example": 39.27})


class FarmerLogin(BaseModel):
    phone_number: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class AccessTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
