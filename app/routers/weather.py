from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.deps import get_current_farmer
from app.models.farmer import Farmer
from app.models.location import Location
from app.schemas.weather import WeatherResponse
from app.services.weather_service import fetch_and_cache_weather

router = APIRouter(tags=["weather"])


@router.get("/farmers/me/weather", response_model=WeatherResponse)
async def get_farmer_weather(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    location = db.query(Location).filter(Location.farmer_id == current_farmer.id).first()
    if not location:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Farmer location not configured. Please set location first."
        )
    
    snapshot = await fetch_and_cache_weather(location, db)
    return snapshot
