from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.deps import get_current_farmer
from app.models.farmer import Farmer
from app.models.crop import Crop
from app.schemas.crop import CropCreate, CropUpdate, CropResponse

router = APIRouter(tags=["crops"])


@router.post("/farmers/me/crops", response_model=CropResponse, status_code=status.HTTP_201_CREATED)
@router.post("/crops", response_model=CropResponse, status_code=status.HTTP_201_CREATED)
def create_crop(
    payload: CropCreate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    crop = Crop(
        farmer_id=current_farmer.id,
        crop_name=payload.crop_name,
        land_size=payload.land_size,
        planting_date=payload.planting_date,
        growth_stage=payload.growth_stage
    )
    db.add(crop)
    db.commit()
    db.refresh(crop)
    return crop


@router.get("/farmers/me/crops", response_model=List[CropResponse])
@router.get("/crops", response_model=List[CropResponse])
def list_crops(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    return db.query(Crop).filter(Crop.farmer_id == current_farmer.id).all()


@router.put("/farmers/me/crops/{crop_id}", response_model=CropResponse)
@router.put("/crops/{crop_id}", response_model=CropResponse)
def update_crop(
    crop_id: int,
    payload: CropUpdate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    crop = db.query(Crop).filter(Crop.id == crop_id, Crop.farmer_id == current_farmer.id).first()
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Crop not found"
        )
    
    if payload.crop_name is not None:
        crop.crop_name = payload.crop_name
    if payload.land_size is not None:
        crop.land_size = payload.land_size
    if payload.planting_date is not None:
        crop.planting_date = payload.planting_date
    if payload.growth_stage is not None:
        crop.growth_stage = payload.growth_stage

    db.commit()
    db.refresh(crop)
    return crop


@router.delete("/farmers/me/crops/{crop_id}", status_code=status.HTTP_204_NO_CONTENT)
@router.delete("/crops/{crop_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_crop(
    crop_id: int,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    crop = db.query(Crop).filter(Crop.id == crop_id, Crop.farmer_id == current_farmer.id).first()
    if not crop:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Crop not found"
        )
    db.delete(crop)
    db.commit()
    return None
