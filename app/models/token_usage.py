from sqlalchemy import Column, Integer, String, Float
from app.database import Base


class UserTokenUsage(Base):
    """Tracks per-user token consumption and financial cost per date."""

    __tablename__ = "user_token_usage"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True, nullable=False)
    date_str = Column(String, index=True, nullable=False)  # YYYY-MM-DD
    prompt_tokens = Column(Integer, default=0, nullable=False)
    completion_tokens = Column(Integer, default=0, nullable=False)
    total_tokens = Column(Integer, default=0, nullable=False)
    total_cost = Column(Float, default=0.0, nullable=False)
    request_count = Column(Integer, default=0, nullable=False)
