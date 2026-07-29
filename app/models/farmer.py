from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    name = Column(String, nullable=False)
    preferred_language = Column(String, nullable=False, default="am")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    location = relationship("Location", back_populates="farmer", uselist=False, cascade="all, delete-orphan")
    crops = relationship("Crop", back_populates="farmer", cascade="all, delete-orphan")
    crop_history = relationship("CropHistory", back_populates="farmer", cascade="all, delete-orphan")
    soil_info = relationship("SoilInfo", back_populates="farmer", uselist=False, cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="farmer", cascade="all, delete-orphan")
    refresh_tokens = relationship("RefreshToken", back_populates="farmer", cascade="all, delete-orphan")
    suggestions_history = relationship("SuggestionHistory", back_populates="farmer", cascade="all, delete-orphan")
