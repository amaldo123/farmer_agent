from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.deps import get_current_farmer
from app.models.farmer import Farmer
from app.models.location import Location
from app.models.soil import SoilInfo
from app.schemas.farmer import FarmerResponse, FarmerUpdate
from app.schemas.location import LocationCreate, LocationUpdate, LocationResponse
from app.schemas.soil import SoilInfoCreateUpdate, SoilInfoResponse
from app.schemas.context import FarmerContextResponse
from app.services.context_service import build_farmer_context

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.get("/me", response_model=FarmerResponse)
def get_farmer_me(current_farmer: Farmer = Depends(get_current_farmer)):
    return current_farmer


@router.put("/me", response_model=FarmerResponse)
def update_farmer_me(
    payload: FarmerUpdate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    if payload.name is not None:
        current_farmer.name = payload.name
    if payload.preferred_language is not None:
        current_farmer.preferred_language = payload.preferred_language
    
    db.commit()
    db.refresh(current_farmer)
    return current_farmer


@router.put("/me/location", response_model=LocationResponse)
def update_farmer_location(
    payload: LocationUpdate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    location = db.query(Location).filter(Location.farmer_id == current_farmer.id).first()
    if not location:
        if not payload.region:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Region is required to create a location"
            )
        location = Location(
            farmer_id=current_farmer.id,
            region=payload.region,
            city_or_woreda=payload.city_or_woreda,
            latitude=payload.latitude,
            longitude=payload.longitude
        )
        db.add(location)
    else:
        if payload.region is not None:
            location.region = payload.region
        if payload.city_or_woreda is not None:
            location.city_or_woreda = payload.city_or_woreda
        if payload.latitude is not None:
            location.latitude = payload.latitude
        if payload.longitude is not None:
            location.longitude = payload.longitude

    db.commit()
    db.refresh(location)
    return location


@router.put("/me/soil", response_model=SoilInfoResponse)
def update_farmer_soil(
    payload: SoilInfoCreateUpdate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    soil = db.query(SoilInfo).filter(SoilInfo.farmer_id == current_farmer.id).first()
    if not soil:
        soil = SoilInfo(
            farmer_id=current_farmer.id,
            soil_type=payload.soil_type,
            ph_level=payload.ph_level,
            nitrogen=payload.nitrogen,
            phosphorus=payload.phosphorus,
            potassium=payload.potassium,
            rainfall=payload.rainfall,
            temperature=payload.temperature,
            humidity=payload.humidity,
            moisture_level=payload.moisture_level
        )
        db.add(soil)
    else:
        if payload.soil_type is not None:
            soil.soil_type = payload.soil_type
        if payload.ph_level is not None:
            soil.ph_level = payload.ph_level
        if payload.nitrogen is not None:
            soil.nitrogen = payload.nitrogen
        if payload.phosphorus is not None:
            soil.phosphorus = payload.phosphorus
        if payload.potassium is not None:
            soil.potassium = payload.potassium
        if payload.rainfall is not None:
            soil.rainfall = payload.rainfall
        if payload.temperature is not None:
            soil.temperature = payload.temperature
        if payload.humidity is not None:
            soil.humidity = payload.humidity
        if payload.moisture_level is not None:
            soil.moisture_level = payload.moisture_level

    db.commit()
    db.refresh(soil)
    return soil


@router.get("/me/context", response_model=FarmerContextResponse)
def get_farmer_context(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    context_data = build_farmer_context(current_farmer, db)
    return context_data
