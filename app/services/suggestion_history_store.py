import json
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.suggestion import SuggestionHistory


class SuggestionHistoryStore:
    """Manages saving and fetching prior AI suggestions per farmer."""

    @staticmethod
    def save_suggestion(
        db: Session,
        farmer_id: int,
        user_query: str,
        english_query: str,
        advice: str,
        tools_used: Optional[List[str]] = None
    ) -> Optional[SuggestionHistory]:
        """Persists AI advice to history after every request."""
        if not farmer_id:
            return None
        if tools_used is None:
            tools_used = []

        try:
            from app.models.farmer import Farmer
            farmer_exists = db.query(Farmer).filter(Farmer.id == farmer_id).first()
            if not farmer_exists:
                return None

            suggestion = SuggestionHistory(
                farmer_id=farmer_id,
                user_query=user_query,
                english_query=english_query,
                suggested_advice=advice,
                tools_used_json=json.dumps(tools_used)
            )
            db.add(suggestion)
            db.commit()
            db.refresh(suggestion)
            return suggestion
        except Exception as e:
            db.rollback()
            return None

    @staticmethod
    def get_recent_suggestions(db: Session, farmer_id: int, limit: int = 5) -> List[SuggestionHistory]:
        """Retrieves the N most recent prior AI suggestions for context injection."""
        return (
            db.query(SuggestionHistory)
            .filter(SuggestionHistory.farmer_id == farmer_id)
            .order_by(SuggestionHistory.created_at.desc())
            .limit(limit)
            .all()
        )
