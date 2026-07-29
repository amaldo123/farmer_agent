from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class SoilInfo(Base):
    __tablename__ = "soil_info"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), unique=True, nullable=False)
    soil_type = Column(String, nullable=True)  # e.g., "clay", "sandy", "loamy", "not sure"
    ph_level = Column(Float, nullable=True)
    moisture_level = Column(String, nullable=True)  # e.g., "dry", "moist", "waterlogged"
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    farmer = relationship("Farmer", back_populates="soil_info")
