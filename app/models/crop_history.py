from sqlalchemy import Column, Integer, String, Date, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class CropHistory(Base):
    __tablename__ = "crop_history"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    crop_name = Column(String, nullable=False)
    season_year = Column(Integer, nullable=False)
    planting_date = Column(Date, nullable=True)
    harvest_date = Column(Date, nullable=True)
    yield_outcome = Column(String, nullable=True)
    notes = Column(Text, nullable=True)

    # Relationships
    farmer = relationship("Farmer", back_populates="crop_history")
