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
    ) -> SuggestionHistory:
        """Persists AI advice to history after every request."""
        if tools_used is None:
            tools_used = []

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
