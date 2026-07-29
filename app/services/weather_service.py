import json
from datetime import datetime, timezone, timedelta
import httpx
from sqlalchemy.orm import Session
from app.models.location import Location
from app.models.weather import WeatherSnapshot
from app.config import settings

REGION_COORDINATES = {
    "oromia": (8.54, 39.27),
    "amhara": (11.60, 37.38),
    "tigray": (13.50, 39.47),
    "snnpr": (6.80, 38.47),
    "sidama": (6.80, 38.47),
    "somali": (9.30, 42.80),
    "afar": (11.70, 41.00),
    "gambela": (8.25, 34.58),
    "benishangul-gumuz": (10.00, 35.00),
    "harari": (9.31, 42.13),
    "dire dawa": (9.60, 41.86),
    "addis ababa": (9.03, 38.74),
}


def get_coordinates_for_location(location: Location) -> tuple[float, float]:
    if location.latitude is not None and location.longitude is not None:
        return (location.latitude, location.longitude)
    
    region_key = (location.region or "").strip().lower()
    return REGION_COORDINATES.get(region_key, (9.03, 38.74))  # Default fallback to Addis Ababa coordinates


async def fetch_and_cache_weather(location: Location, db: Session) -> WeatherSnapshot:
    # 1. Check for cached snapshot within last WEATHER_CACHE_MINUTES
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=settings.WEATHER_CACHE_MINUTES)
    
    latest_snapshot = (
        db.query(WeatherSnapshot)
        .filter(WeatherSnapshot.location_id == location.id)
        .order_by(WeatherSnapshot.fetched_at.desc())
        .first()
    )
    
    if latest_snapshot and latest_snapshot.fetched_at:
        snapshot_time = latest_snapshot.fetched_at
        if snapshot_time.tzinfo is None:
            snapshot_time = snapshot_time.replace(tzinfo=timezone.utc)
        if snapshot_time >= cutoff:
            return latest_snapshot

    # 2. Fetch fresh weather data from Open-Meteo
    lat, lon = get_coordinates_for_location(location)
    url = f"{settings.WEATHER_API_BASE_URL}?latitude={lat}&longitude={lon}&current_weather=true&hourly=relative_humidity_2m,rain"
    
    temperature = 22.0
    humidity = 65.0
    rain_last_24h = False
    raw_resp_text = None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                raw_resp_text = json.dumps(data)
                current = data.get("current_weather", {})
                temperature = current.get("temperature", 22.0)
                
                # Extract humidity and rain if present
                hourly = data.get("hourly", {})
                humidities = hourly.get("relative_humidity_2m", [])
                rains = hourly.get("rain", [])
                
                if humidities:
                    humidity = float(humidities[0])
                if rains:
                    rain_last_24h = any(r > 0.1 for r in rains[:24])
                elif current.get("weathercode", 0) in [51, 53, 55, 61, 63, 65, 80, 81, 82, 95]:
                    rain_last_24h = True
    except Exception as e:
        # If external API fails, record fallback defaults or keep last snapshot if available
        if latest_snapshot:
            return latest_snapshot

    new_snapshot = WeatherSnapshot(
        location_id=location.id,
        fetched_at=datetime.now(timezone.utc),
        temperature=temperature,
        humidity=humidity,
        rain_last_24h=rain_last_24h,
        raw_response=raw_resp_text
    )
    db.add(new_snapshot)
    db.commit()
    db.refresh(new_snapshot)
    return new_snapshot
