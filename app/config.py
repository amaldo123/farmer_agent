from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    PROJECT_NAME: str = "FarmLine Backend"
    VERSION: str = "2.0.0"
    
    DATABASE_URL: str = "postgresql+psycopg2://postgres:Fanostam%40123@127.0.0.1:5432/farmer_agent"
    SECRET_KEY: str = "farmline_super_secret_jwt_key_change_in_production_32bytes_min"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    
    WEATHER_API_BASE_URL: str = "https://api.open-meteo.com/v1/forecast"
    WEATHER_CACHE_MINUTES: int = 60
    
    AI_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = None
    MISTRAL_API_KEY: Optional[str] = None
    DEFAULT_LANGUAGE: str = "en"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
