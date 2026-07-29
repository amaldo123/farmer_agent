from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.deps import get_current_farmer
from app.models.farmer import Farmer
from app.models.crop_history import CropHistory
from app.schemas.crop_history import CropHistoryCreate, CropHistoryResponse

router = APIRouter(tags=["crop-history"])


@router.post("/farmers/me/crop-history", response_model=CropHistoryResponse, status_code=status.HTTP_201_CREATED)
@router.post("/crop-history", response_model=CropHistoryResponse, status_code=status.HTTP_201_CREATED)
def create_crop_history(
    payload: CropHistoryCreate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    history_item = CropHistory(
        farmer_id=current_farmer.id,
        crop_name=payload.crop_name,
        season_year=payload.season_year,
        planting_date=payload.planting_date,
        harvest_date=payload.harvest_date,
        yield_outcome=payload.yield_outcome,
        notes=payload.notes
    )
    db.add(history_item)
    db.commit()
    db.refresh(history_item)
    return history_item


@router.get("/farmers/me/crop-history", response_model=List[CropHistoryResponse])
@router.get("/crop-history", response_model=List[CropHistoryResponse])
def list_crop_history(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    return (
        db.query(CropHistory)
        .filter(CropHistory.farmer_id == current_farmer.id)
        .order_by(CropHistory.season_year.desc())
        .all()
    )
