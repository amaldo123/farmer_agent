from sqlalchemy import Column, Integer, Float, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class WeatherSnapshot(Base):
    __tablename__ = "weather_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    location_id = Column(Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False)
    fetched_at = Column(DateTime(timezone=True), server_default=func.now())
    temperature = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)
    rain_last_24h = Column(Boolean, nullable=False, default=False)
    raw_response = Column(Text, nullable=True)

    # Relationships
    location = relationship("Location", back_populates="weather_snapshots")
