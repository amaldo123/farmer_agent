from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.core.deps import get_current_farmer
from app.models.farmer import Farmer
from app.models.interaction import Interaction
from app.schemas.interaction import InteractionCreate, InteractionResponse

router = APIRouter(tags=["interactions"])


@router.post("/farmers/me/interactions", response_model=InteractionResponse, status_code=status.HTTP_201_CREATED)
def create_interaction(
    payload: InteractionCreate,
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    interaction = Interaction(
        farmer_id=current_farmer.id,
        question_text=payload.question_text,
        answer_text=payload.answer_text
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("/farmers/me/interactions", response_model=List[InteractionResponse])
def list_interactions(
    current_farmer: Farmer = Depends(get_current_farmer),
    db: Session = Depends(get_db)
):
    return (
        db.query(Interaction)
        .filter(Interaction.farmer_id == current_farmer.id)
        .order_by(Interaction.created_at.desc())
        .all()
    )
