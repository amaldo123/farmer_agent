from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class SuggestionHistory(Base):
    __tablename__ = "farmer_suggestions_history"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False, index=True)
    user_query = Column(Text, nullable=False)
    english_query = Column(Text, nullable=False)
    suggested_advice = Column(Text, nullable=False)
    tools_used_json = Column(Text, nullable=True, default="[]")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    farmer = relationship("Farmer", back_populates="suggestions_history")
