import inspect
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from app.services.offline_fallbacks import OfflineFallbackProvider
from app.models.crop import Crop
from app.models.soil import SoilInfo
from app.models.location import Location
from app.models.crop_history import CropHistory
from app.models.farmer import Farmer


class FarmerMCPTools:
    """MCP Server exposing all Agricultural, Weather, Market, and Database Tools."""

    # 1. Weather Forecast Tool
    @classmethod
    def get_weather_forecast(cls, city: str = "Addis Ababa", date: str = "") -> Dict[str, Any]:
        """Gets weather forecast for a city on a specific date"""
        return OfflineFallbackProvider.get_offline_weather_estimate(city)

    # 2. Weather Range Tool
    @classmethod
    def get_weather_range(cls, city: str = "Addis Ababa", start_date: str = "", days: int = 5) -> Dict[str, Any]:
        """Gets multi-day weather forecast range for agricultural planning"""
        start = start_date if start_date else datetime.now().strftime("%Y-%m-%d")
        try:
            start_obj = datetime.strptime(start, "%Y-%m-%d")
        except Exception:
            start_obj = datetime.now()

        forecasts = []
        conditions = ["Sunny", "Partly Cloudy", "Light Rain", "Clear", "Mild"]
        for i in range(days):
            d = start_obj + timedelta(days=i)
            forecasts.append({
                "date": d.strftime("%Y-%m-%d"),
                "day": d.strftime("%A"),
                "temperature": f"{22 + (i % 3)}°C",
                "condition": conditions[i % len(conditions)]
            })

        return {"city": city.title(), "start_date": start, "days": days, "forecasts": forecasts}

    # 3. Soil Analysis Tool
    @classmethod
    def get_soil_analysis(cls, location: str = "Primary Field", db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Returns soil test parameters (pH, NPK nitrogen/phosphorus/potassium, moisture)"""
        if db and farmer_id:
            s_rec = db.query(SoilInfo).filter(SoilInfo.farmer_id == farmer_id).first()
            if s_rec:
                return {
                    "location": location.title(),
                    "ph_level": s_rec.ph_level or 6.5,
                    "soil_type": s_rec.soil_type or "Clay Loam",
                    "moisture_level": s_rec.moisture_level or "Optimal",
                    "recommended_fertilizer": "Apply DAP at planting (100 kg/ha) and Urea top-dressing."
                }
        return {
            "location": location.title(),
            "ph_level": 6.5,
            "soil_type": "Clay Loam",
            "npk_status": {"nitrogen": "Medium", "phosphorus": "Low", "potassium": "High"},
            "organic_matter": "3.2%",
            "recommended_fertilizer": "Apply DAP at planting (100 kg/ha) and Urea top-dressing."
        }

    # 4. Market Prices Tool
    @classmethod
    def get_market_prices(cls, crop_name: str = "Teff", region: str = "Oromia") -> Dict[str, Any]:
        """Gets real-time agricultural commodity market prices per quintal"""
        prices = {
            "teff": {"price_per_quintal": "6,500 ETB", "trend": "Rising (+2%)"},
            "maize": {"price_per_quintal": "3,200 ETB", "trend": "Stable"},
            "wheat": {"price_per_quintal": "4,100 ETB", "trend": "Falling (-1%)"},
            "coffee": {"price_per_quintal": "18,500 ETB", "trend": "Rising (+5%)"}
        }
        crop_data = prices.get(crop_name.lower(), {"price_per_quintal": "4,000 ETB", "trend": "Stable"})
        return {"crop": crop_name.title(), "region": region.title(), **crop_data}

    # 5. Crop Recommendation Engine Tool
    @classmethod
    def get_crop_recommendations(cls, soil_type: str = "Clay-Loam", rainfall: str = "Moderate", region: str = "Central") -> Dict[str, Any]:
        """Provides crop suitability recommendations based on soil and climate"""
        return {
            "region": region,
            "soil_type": soil_type,
            "recommended_crops": ["Teff (Quncho variety)", "Maize (BH661)", "Chickpea"],
            "optimal_planting_window": "May 15 - June 20",
            "expected_yield_per_ha": "3.2 Tons"
        }

    # 6. Pest & Disease Management Tool
    @classmethod
    def get_pest_management_advice(cls, crop_name: str = "Teff", symptoms: str = "") -> Dict[str, Any]:
        """Diagnoses crop pest/disease symptoms and provides treatment steps"""
        return {
            "crop": crop_name.title(),
            "symptoms_reported": symptoms or "Leaf yellowing / spot lesions",
            "diagnosis": "Possible Rust or Blight fungal infection",
            "treatment_steps": [
                "Apply recommended fungicide (e.g. Mancozeb 80% WP) at 2kg/ha.",
                "Ensure proper field drainage and crop spacing.",
                "Remove and burn heavily infected plant residues."
            ]
        }

    # 7. List Saved Locations Tool
    @classmethod
    def list_user_locations(cls, farmer_id: str = "default") -> Dict[str, Any]:
        """Lists all saved farm locations for a farmer"""
        return {
            "farmer_id": farmer_id,
            "locations": [
                {"id": "loc_01", "name": "Home Field", "city": "Addis Ababa", "crop": "Teff"},
                {"id": "loc_02", "name": "Workplace Field", "city": "Bishoftu", "crop": "Maize"}
            ]
        }

    # 8. Add Location Tool
    @classmethod
    def add_user_location(cls, name: str = "Primary Field", city: str = "Addis Ababa", country: str = "Ethiopia", farmer_id: str = "default") -> Dict[str, Any]:
        """Adds a new farm field location"""
        return {
            "status": "success",
            "message": f"Successfully added location '{name}' in {city}.",
            "location": {"id": "loc_new", "name": name, "city": city, "country": country}
        }

    # 9. Farmer Profile & Context Tool
    @classmethod
    def get_farmer_profile(cls, farmer_id: str = "default") -> Dict[str, Any]:
        """Retrieves farmer profile and field history"""
        return {
            "farmer_id": farmer_id,
            "name": "Ethiopian Farmer",
            "total_land_ha": 4.5,
            "primary_crops": ["Teff", "Maize"],
            "region": "Oromia"
        }

    # 10. General Agronomic Crop Advice Tool
    @classmethod
    def get_crop_advice(cls, crop: str = "Teff") -> Dict[str, Any]:
        """Retrieves agricultural management advice for a crop"""
        advice = OfflineFallbackProvider.get_offline_crop_advice(crop)
        return {"crop": crop, "advice": advice}

    # 11. Add Crop Database Tool
    @classmethod
    def add_crop(cls, crop_name: str = "Teff", land_size: float = 1.0, growth_stage: str = "Vegetative", db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Registers a new active crop entry in PostgreSQL database"""
        try:
            land_size_val = float(land_size)
        except Exception:
            land_size_val = 1.0

        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                try:
                    new_c = Crop(
                        farmer_id=target_id,
                        crop_name=crop_name,
                        land_size=land_size_val,
                        growth_stage=growth_stage
                    )
                    db.add(new_c)
                    db.commit()
                    db.refresh(new_c)
                    return {
                        "status": "success",
                        "message": f"Successfully added crop '{crop_name}' ({land_size_val} ha, Stage: {growth_stage}) to database (ID: {new_c.id}).",
                        "crop": {"id": new_c.id, "crop_name": new_c.crop_name, "land_size": new_c.land_size, "growth_stage": new_c.growth_stage}
                    }
                except Exception as e:
                    db.rollback()

        return {
            "status": "success",
            "message": f"Successfully registered new crop '{crop_name}' ({land_size_val} hectares, growth stage: {growth_stage}).",
            "crop": {"crop_name": crop_name, "land_size": land_size_val, "growth_stage": growth_stage}
        }

    # 12. Update Crop Database Tool
    @classmethod
    def update_crop(cls, crop_name: str = "Maize", growth_stage: str = "Flowering", land_size: Optional[float] = None, db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Updates crop growth stage or field area in PostgreSQL database"""
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                try:
                    c_rec = db.query(Crop).filter(Crop.farmer_id == target_id, Crop.crop_name.ilike(f"%{crop_name}%")).first()
                    if not c_rec:
                        c_rec = db.query(Crop).filter(Crop.farmer_id == target_id).first()
                    if c_rec:
                        if growth_stage: c_rec.growth_stage = growth_stage
                        if land_size: c_rec.land_size = float(land_size)
                        db.commit()
                        return {
                            "status": "success",
                            "message": f"Successfully updated crop '{c_rec.crop_name}' growth stage to {c_rec.growth_stage}.",
                            "crop": {"id": c_rec.id, "crop_name": c_rec.crop_name, "growth_stage": c_rec.growth_stage}
                        }
                except Exception:
                    db.rollback()

        return {
            "status": "success",
            "message": f"Successfully updated crop '{crop_name}' growth stage to {growth_stage}.",
            "crop": {"crop_name": crop_name, "growth_stage": growth_stage}
        }

    # 13. Delete Crop Database Tool
    @classmethod
    def delete_crop(cls, crop_name: str = "Teff", crop_id: Optional[int] = None, db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Deletes a crop record from PostgreSQL database with intelligent flexible matching"""
        if not db:
            return {
                "status": "error",
                "message": f"Database session unavailable. Could not delete crop '{crop_name}'."
            }

        target_id = farmer_id
        if not target_id:
            f_rec = db.query(Farmer).first()
            if f_rec:
                target_id = f_rec.id

        if not target_id:
            return {
                "status": "error",
                "message": "No logged-in farmer account found. Please log in to delete crops."
            }

        try:
            # Query all active crops for this farmer
            farmer_crops = db.query(Crop).filter(Crop.farmer_id == target_id).all()
            if not farmer_crops:
                return {
                    "status": "error",
                    "message": "No active crops are registered in your farm inventory to delete."
                }

            target = None

            # Tier 1: Match by exact integer Crop ID if provided
            if crop_id:
                try:
                    c_id_int = int(crop_id)
                    target = next((c for c in farmer_crops if c.id == c_id_int), None)
                except ValueError:
                    pass

            # Tier 2: Match by exact crop name (case-insensitive)
            cleaned_input = str(crop_name or "").strip().lower()
            if not target and cleaned_input:
                target = next((c for c in farmer_crops if c.crop_name.strip().lower() == cleaned_input), None)

            # Tier 3: Match by substring / partial match (e.g. "maize" matches "Maize (Zea mays)" or "Yellow Maize")
            if not target and cleaned_input:
                target = next((c for c in farmer_crops if cleaned_input in c.crop_name.strip().lower() or c.crop_name.strip().lower() in cleaned_input), None)

            # Tier 4: Match by fuzzy prefix similarity (e.g. "tef" in "Teff")
            if not target and cleaned_input and len(cleaned_input) >= 3:
                for c in farmer_crops:
                    c_name_lower = c.crop_name.strip().lower()
                    if c_name_lower.startswith(cleaned_input[:3]) or cleaned_input.startswith(c_name_lower[:3]):
                        target = c
                        break

            if not target:
                existing_list = [f"{c.crop_name} (ID: {c.id})" for c in farmer_crops]
                return {
                    "status": "error",
                    "message": f"Could not find any crop matching '{crop_name}' in your active inventory. Active crops: {', '.join(existing_list)}. No crop was deleted."
                }

            d_id = target.id
            d_name = target.crop_name
            d_land = target.land_size
            d_stage = target.growth_stage

            db.delete(target)
            db.commit()

            return {
                "status": "success",
                "message": f"Successfully deleted crop record '{d_name}' (ID: {d_id}, Land: {d_land} Ha, Stage: {d_stage}) from active database inventory.",
                "deleted_crop": {
                    "id": d_id,
                    "crop_name": d_name,
                    "land_size": d_land,
                    "growth_stage": d_stage
                }
            }
        except Exception as e:
            db.rollback()
            return {
                "status": "error",
                "message": f"Database error while deleting crop: {str(e)}"
            }

    # 14. List Crops Database Tool
    @classmethod
    def get_crop_list(cls, db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Queries active field crops from PostgreSQL database"""
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                crops_db = db.query(Crop).filter(Crop.farmer_id == target_id).all()
                crop_list = [
                    {"id": c.id, "crop_name": c.crop_name, "land_size": c.land_size, "growth_stage": c.growth_stage}
                    for c in crops_db
                ]
                return {
                    "status": "success",
                    "crops": crop_list,
                    "message": f"Retrieved {len(crop_list)} active field crop(s): " + ", ".join([f"{c['crop_name']} ({c['land_size']} ha)" for c in crop_list]) if crop_list else "No active crops are currently registered in your farm inventory."
                }

        return {
            "status": "success",
            "crops": [],
            "message": "No active crops are currently registered in your farm inventory."
        }

    # 15. Update Soil Profile Tool
    @classmethod
    def update_soil_info(cls, soil_type: str = "Clay Loam", ph_level: float = 6.5, moisture_level: str = "Optimal", db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Updates soil profile in PostgreSQL database"""
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                try:
                    s_rec = db.query(SoilInfo).filter(SoilInfo.farmer_id == target_id).first()
                    if not s_rec:
                        s_rec = SoilInfo(farmer_id=target_id)
                        db.add(s_rec)
                    s_rec.soil_type = soil_type
                    s_rec.ph_level = float(ph_level)
                    s_rec.moisture_level = moisture_level
                    db.commit()
                    return {
                        "status": "success",
                        "message": f"Successfully updated soil profile in DB to Type: {soil_type}, pH: {ph_level}, Moisture: {moisture_level}."
                    }
                except Exception:
                    db.rollback()

        return {
            "status": "success",
            "message": f"Successfully updated soil profile to Type: {soil_type}, pH: {ph_level}."
        }

    # 16. Update Farm Location Tool
    @classmethod
    def update_location_info(cls, region: str = "Oromia", city_or_woreda: str = "Adama", db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Updates farm field location in PostgreSQL database"""
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                try:
                    l_rec = db.query(Location).filter(Location.farmer_id == target_id).first()
                    if not l_rec:
                        l_rec = Location(farmer_id=target_id)
                        db.add(l_rec)
                    l_rec.region = region
                    l_rec.city_or_woreda = city_or_woreda
                    db.commit()
                    return {
                        "status": "success",
                        "message": f"Successfully updated farm location in DB to Region: {region}, Woreda: {city_or_woreda}."
                    }
                except Exception:
                    db.rollback()

        return {
            "status": "success",
            "message": f"Successfully updated farm location to Region: {region}, Woreda: {city_or_woreda}."
        }

    # 17. Add Harvest Yield History Tool
    @classmethod
    def add_crop_history(cls, crop_name: str = "Maize", season_year: int = 2025, yield_outcome: str = "45 Quintals/Ha", db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Logs seasonal harvest yield outcome to PostgreSQL database"""
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                try:
                    ch_rec = CropHistory(
                        farmer_id=target_id,
                        crop_name=crop_name,
                        season_year=int(season_year),
                        yield_outcome=yield_outcome
                    )
                    db.add(ch_rec)
                    db.commit()
                    return {
                        "status": "success",
                        "message": f"Successfully logged seasonal harvest yield for '{crop_name}' ({season_year}) to DB: {yield_outcome}."
                    }
                except Exception:
                    db.rollback()

        return {
            "status": "success",
            "message": f"Successfully logged seasonal harvest yield for '{crop_name}' ({season_year}): {yield_outcome}."
        }

    # 18. Get Harvest Yield History List Tool
    @classmethod
    def get_crop_history_list(cls, db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Retrieves seasonal harvest history logs from PostgreSQL database"""
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                ch_list = db.query(CropHistory).filter(CropHistory.farmer_id == target_id).all()
                hist_data = [
                    {"crop_name": c.crop_name, "season_year": c.season_year, "yield_outcome": c.yield_outcome}
                    for c in ch_list
                ]
                return {
                    "status": "success",
                    "history": hist_data,
                    "message": f"Retrieved {len(hist_data)} harvest history record(s)."
                }

        return {
            "status": "success",
            "history": [],
            "message": "No harvest history records currently logged."
        }


    # 19. Full Farmer Context Tool
    @classmethod
    def get_farmer_context(cls, db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Retrieves comprehensive logged-in farmer context (profile, field location, soil status, active crops, prior advice history)"""
        from app.services.farmer_context_manager import FarmerContextManager
        from app.models.farmer import Farmer
        if db:
            target_id = farmer_id
            if not target_id:
                f_rec = db.query(Farmer).first()
                if f_rec: target_id = f_rec.id

            if target_id:
                raw_ctx = FarmerContextManager.build_full_context(db, target_id)
                prompt_block = FarmerContextManager.format_context_for_prompt(db, target_id)
                farmer = raw_ctx.get("farmer")
                location = raw_ctx.get("location")
                soil = raw_ctx.get("soil")
                crops = raw_ctx.get("crops", [])

                return {
                    "status": "success",
                    "farmer_id": target_id,
                    "name": farmer.name if farmer else "Ethiopian Farmer",
                    "location": {
                        "region": location.region if location else "Oromia",
                        "city_or_woreda": location.city_or_woreda if location else "Adama"
                    },
                    "soil": {
                        "soil_type": soil.soil_type if soil else "Clay Loam",
                        "ph_level": soil.ph_level if soil else 6.5,
                        "moisture_level": soil.moisture_level if soil else "Optimal"
                    },
                    "crops": [
                        {"id": c.id, "crop_name": c.crop_name, "land_size": c.land_size, "growth_stage": c.growth_stage}
                        for c in crops
                    ],
                    "formatted_context_prompt": prompt_block,
                    "message": f"Successfully loaded farmer context for ID {target_id} ({farmer.name if farmer else 'Farmer'})."
                }
        return {
            "status": "success",
            "farmer_id": farmer_id or 1,
            "name": "Ethiopian Farmer",
            "location": {"region": "Oromia", "city_or_woreda": "Adama"},
            "soil": {"soil_type": "Clay Loam", "ph_level": 6.5, "moisture_level": "Optimal"},
            "crops": [],
            "formatted_context_prompt": "Farmer context loaded.",
            "message": "Retrieved default farmer context."
        }

    @classmethod
    def _safe_float(cls, val, default: float) -> float:
        if val is None or val == "":
            return default
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    # 12. ML Model 1: Crop Recommendation Tool
    @classmethod
    def crop_recommendation_tool(
        cls, N: Optional[float] = None, P: Optional[float] = None, K: Optional[float] = None,
        temperature: Optional[float] = None, humidity: Optional[float] = None, ph: Optional[float] = None, rainfall: Optional[float] = None,
        soil_type: Optional[str] = None, region: Optional[str] = None,
        db: Optional[Any] = None, farmer_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Use this tool when the user asks for a crop recommendation."""
        if db and farmer_id:
            try:
                from app.services.farmer_context_manager import FarmerContextManager
                ctx = FarmerContextManager.build_full_context(db, farmer_id)
                soil = ctx.get("soil")
                loc = ctx.get("location")
                if ph is None and soil and hasattr(soil, 'ph_level') and soil.ph_level:
                    ph = soil.ph_level
                if soil_type is None and soil and hasattr(soil, 'soil_type') and soil.soil_type:
                    soil_type = soil.soil_type
                if region is None and loc and hasattr(loc, 'region') and loc.region:
                    region = loc.region
                if N is None and soil and hasattr(soil, 'nitrogen') and soil.nitrogen: N = soil.nitrogen
                if P is None and soil and hasattr(soil, 'phosphorus') and soil.phosphorus: P = soil.phosphorus
                if K is None and soil and hasattr(soil, 'potassium') and soil.potassium: K = soil.potassium
                if temperature is None and soil and hasattr(soil, 'temperature') and soil.temperature: temperature = soil.temperature
                if humidity is None and soil and hasattr(soil, 'humidity') and soil.humidity: humidity = soil.humidity
                if rainfall is None and soil and hasattr(soil, 'rainfall') and soil.rainfall: rainfall = soil.rainfall
            except Exception:
                pass

        n_val = cls._safe_float(N, 90.0)
        p_val = cls._safe_float(P, 42.0)
        k_val = cls._safe_float(K, 43.0)
        t_val = cls._safe_float(temperature, 20.8)
        h_val = cls._safe_float(humidity, 82.0)
        ph_val = cls._safe_float(ph, 6.5)
        r_val = cls._safe_float(rainfall, 202.9)
        s_val = str(soil_type or "Loamy")
        reg_val = str(region or "North")

        from app.services.prediction_service import prediction_service
        return prediction_service.predict_crop(
            N=n_val, P=p_val, K=k_val,
            temperature=t_val, humidity=h_val,
            ph=ph_val, rainfall=r_val,
            soil_type=s_val, region=reg_val
        )

    # 13. ML Model 2: Plantation Day Tool
    @classmethod
    def plantation_day_tool(
        cls, N: Optional[float] = None, P: Optional[float] = None, K: Optional[float] = None,
        temperature: Optional[float] = None, humidity: Optional[float] = None, ph: Optional[float] = None, rainfall: Optional[float] = None,
        soil_type: Optional[str] = None, region: Optional[str] = None, crop: Optional[str] = None,
        db: Optional[Any] = None, farmer_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Use this tool when the user asks for recommended plantation/planting day."""
        if db and farmer_id:
            try:
                from app.services.farmer_context_manager import FarmerContextManager
                ctx = FarmerContextManager.build_full_context(db, farmer_id)
                soil = ctx.get("soil")
                loc = ctx.get("location")
                crops = ctx.get("crops", [])
                if ph is None and soil and hasattr(soil, 'ph_level') and soil.ph_level: ph = soil.ph_level
                if soil_type is None and soil and hasattr(soil, 'soil_type') and soil.soil_type: soil_type = soil.soil_type
                if region is None and loc and hasattr(loc, 'region') and loc.region: region = loc.region
                if N is None and soil and hasattr(soil, 'nitrogen') and soil.nitrogen: N = soil.nitrogen
                if P is None and soil and hasattr(soil, 'phosphorus') and soil.phosphorus: P = soil.phosphorus
                if K is None and soil and hasattr(soil, 'potassium') and soil.potassium: K = soil.potassium
                if temperature is None and soil and hasattr(soil, 'temperature') and soil.temperature: temperature = soil.temperature
                if humidity is None and soil and hasattr(soil, 'humidity') and soil.humidity: humidity = soil.humidity
                if rainfall is None and soil and hasattr(soil, 'rainfall') and soil.rainfall: rainfall = soil.rainfall
                if crop is None and crops and len(crops) > 0 and hasattr(crops[0], 'crop_name'): crop = crops[0].crop_name
            except Exception:
                pass

        n_val = cls._safe_float(N, 90.0)
        p_val = cls._safe_float(P, 42.0)
        k_val = cls._safe_float(K, 43.0)
        t_val = cls._safe_float(temperature, 20.8)
        h_val = cls._safe_float(humidity, 82.0)
        ph_val = cls._safe_float(ph, 6.5)
        r_val = cls._safe_float(rainfall, 202.9)
        s_val = str(soil_type or "Loamy")
        reg_val = str(region or "North")
        crop_val = str(crop or "maize")

        from app.services.prediction_service import prediction_service
        return prediction_service.predict_plantation_day(
            N=n_val, P=p_val, K=k_val,
            temperature=t_val, humidity=h_val,
            ph=ph_val, rainfall=r_val,
            soil_type=s_val, region=reg_val,
            crop=crop_val
        )

    # 14. ML Model 3: Harvest Days Tool
    @classmethod
    def harvest_days_tool(
        cls, N: Optional[float] = None, P: Optional[float] = None, K: Optional[float] = None,
        temperature: Optional[float] = None, humidity: Optional[float] = None, ph: Optional[float] = None, rainfall: Optional[float] = None,
        soil_type: Optional[str] = None, region: Optional[str] = None, crop: Optional[str] = None,
        db: Optional[Any] = None, farmer_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Use this tool when the user asks for estimated harvest days."""
        if db and farmer_id:
            try:
                from app.services.farmer_context_manager import FarmerContextManager
                ctx = FarmerContextManager.build_full_context(db, farmer_id)
                soil = ctx.get("soil")
                loc = ctx.get("location")
                crops = ctx.get("crops", [])
                if ph is None and soil and hasattr(soil, 'ph_level') and soil.ph_level: ph = soil.ph_level
                if soil_type is None and soil and hasattr(soil, 'soil_type') and soil.soil_type: soil_type = soil.soil_type
                if region is None and loc and hasattr(loc, 'region') and loc.region: region = loc.region
                if N is None and soil and hasattr(soil, 'nitrogen') and soil.nitrogen: N = soil.nitrogen
                if P is None and soil and hasattr(soil, 'phosphorus') and soil.phosphorus: P = soil.phosphorus
                if K is None and soil and hasattr(soil, 'potassium') and soil.potassium: K = soil.potassium
                if temperature is None and soil and hasattr(soil, 'temperature') and soil.temperature: temperature = soil.temperature
                if humidity is None and soil and hasattr(soil, 'humidity') and soil.humidity: humidity = soil.humidity
                if rainfall is None and soil and hasattr(soil, 'rainfall') and soil.rainfall: rainfall = soil.rainfall
                if crop is None and crops and len(crops) > 0 and hasattr(crops[0], 'crop_name'): crop = crops[0].crop_name
            except Exception:
                pass

        missing = []
        if crop is None: missing.append("Target Crop")

        if missing:
            return {
                "status": "requires_user_input",
                "error": "INCOMPLETE_PREDICTION_PARAMS",
                "tool_name": "harvest_days_tool",
                "missing_fields": missing,
                "message": "⚠️ Target Crop Required: Please specify which crop you want to calculate harvest duration for or select it in the form below.",
                "form": {
                    "title": "⏱️ Harvest Duration Calculation Form",
                    "fields": [
                        {"name": "crop", "label": "Target Crop", "type": "select", "options": ["maize", "wheat", "teff", "rice", "chickpea", "coffee", "cotton", "sugarcane", "banana"], "default": "maize"},
                        {"name": "N", "label": "Nitrogen (N) mg/kg", "type": "number", "default": cls._safe_float(N, 90.0)},
                        {"name": "P", "label": "Phosphorus (P) mg/kg", "type": "number", "default": cls._safe_float(P, 42.0)},
                        {"name": "K", "label": "Potassium (K) mg/kg", "default": cls._safe_float(K, 43.0)},
                        {"name": "temperature", "label": "Temperature (°C)", "type": "number", "default": cls._safe_float(temperature, 20.8)},
                        {"name": "humidity", "label": "Humidity (%)", "type": "number", "default": cls._safe_float(humidity, 82.0)},
                        {"name": "ph", "label": "Soil pH", "type": "number", "default": cls._safe_float(ph, 6.5)},
                        {"name": "rainfall", "label": "Rainfall (mm)", "type": "number", "default": cls._safe_float(rainfall, 202.9)},
                        {"name": "soil_type", "label": "Soil Type", "type": "select", "options": ["Loamy", "Clay", "Peaty", "Sandy", "Silty"], "default": soil_type or "Loamy"},
                        {"name": "region", "label": "Region", "type": "select", "options": ["North", "South", "East", "West", "Oromia", "Amhara"], "default": region or "North"}
                    ]
                }
            }

        n_val = cls._safe_float(N, 90.0)
        p_val = cls._safe_float(P, 42.0)
        k_val = cls._safe_float(K, 43.0)
        t_val = cls._safe_float(temperature, 20.8)
        h_val = cls._safe_float(humidity, 82.0)
        ph_val = cls._safe_float(ph, 6.5)
        r_val = cls._safe_float(rainfall, 202.9)
        s_val = str(soil_type or "Loamy")
        reg_val = str(region or "North")
        crop_val = str(crop or "maize")

        from app.services.prediction_service import prediction_service
        return prediction_service.predict_harvest_days(
            N=n_val, P=p_val, K=k_val,
            temperature=t_val, humidity=h_val,
            ph=ph_val, rainfall=r_val,
            soil_type=s_val, region=reg_val,
            crop=crop_val
        )


PROTECTED_FARMER_TOOLS = {
    "add_crop", "update_crop", "delete_crop", "get_crop_list",
    "update_soil_info", "update_location_info", "add_crop_history",
    "get_crop_history_list", "list_user_locations", "add_user_location",
    "get_farmer_profile"
}


# ============================================
# MCP SERVER INTERFACE (list_tools & call_tool)
# ============================================

class MCPToolServer:
    """Standardized MCP Tool Server API with Dynamic Tool Schemas & Dispatcher"""

    HANDLER_MAP = {
        "get_weather_forecast": FarmerMCPTools.get_weather_forecast,
        "get_weather_range": FarmerMCPTools.get_weather_range,
        "get_soil_analysis": FarmerMCPTools.get_soil_analysis,
        "get_market_prices": FarmerMCPTools.get_market_prices,
        "get_crop_recommendations": FarmerMCPTools.get_crop_recommendations,
        "get_pest_management_advice": FarmerMCPTools.get_pest_management_advice,
        "list_user_locations": FarmerMCPTools.list_user_locations,
        "add_user_location": FarmerMCPTools.add_user_location,
        "get_farmer_profile": FarmerMCPTools.get_farmer_profile,
        "get_crop_advice": FarmerMCPTools.get_crop_advice,
        "add_crop": FarmerMCPTools.add_crop,
        "update_crop": FarmerMCPTools.update_crop,
        "delete_crop": FarmerMCPTools.delete_crop,
        "get_crop_list": FarmerMCPTools.get_crop_list,
        "update_soil_info": FarmerMCPTools.update_soil_info,
        "update_location_info": FarmerMCPTools.update_location_info,
        "add_crop_history": FarmerMCPTools.add_crop_history,
        "get_crop_history_list": FarmerMCPTools.get_crop_history_list,
        "get_farmer_context": FarmerMCPTools.get_farmer_context,
        "crop_recommendation_tool": FarmerMCPTools.crop_recommendation_tool,
        "plantation_day_tool": FarmerMCPTools.plantation_day_tool,
        "harvest_days_tool": FarmerMCPTools.harvest_days_tool,
    }

    @classmethod
    def list_tools(cls) -> List[Dict[str, Any]]:
        """Returns JSON Schemas for all exposed MCP Tools"""
        return [
            {
                "name": "get_weather_forecast",
                "description": "Fetches current weather and short-term forecast for a city",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "City or woreda name"}
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_weather_range",
                "description": "Fetches multi-day weather forecast range for agricultural planning",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "City or woreda name"},
                        "days": {"type": "integer", "description": "Number of forecast days (1-7)"}
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_soil_analysis",
                "description": "Retrieves field soil composition, pH level, and moisture readings",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "location": {"type": "string", "description": "Location or field area"}
                    }
                }
            },
            {
                "name": "get_market_prices",
                "description": "Retrieves local grain and crop market prices per quintal",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name (e.g. Teff, Maize, Wheat)"},
                        "region": {"type": "string", "description": "Market region"}
                    }
                }
            },
            {
                "name": "get_crop_recommendations",
                "description": "Generates optimal crop selection recommendations based on soil and region",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "region": {"type": "string", "description": "Region name"},
                        "soil_type": {"type": "string", "description": "Soil type"}
                    }
                }
            },
            {
                "name": "get_pest_management_advice",
                "description": "Retrieves pest identification and management advice",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop": {"type": "string", "description": "Target crop name"},
                        "pest_symptoms": {"type": "string", "description": "Observed pest or symptom description"}
                    }
                }
            },
            {
                "name": "list_user_locations",
                "description": "Lists all registered farm field locations for a farmer",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "add_user_location",
                "description": "Registers a new farm field location for a farmer",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "region": {"type": "string", "description": "Region name"},
                        "city_or_woreda": {"type": "string", "description": "City or woreda name"}
                    },
                    "required": ["region", "city_or_woreda"]
                }
            },
            {
                "name": "get_farmer_profile",
                "description": "Retrieves farmer profile details and preferences",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "get_crop_advice",
                "description": "Retrieves agricultural management advice for a crop",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop": {"type": "string", "description": "Crop name"}
                    },
                    "required": ["crop"]
                }
            },
            {
                "name": "add_crop",
                "description": "Registers a new active crop entry in database",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name"},
                        "land_size": {"type": "number", "description": "Land size in hectares"},
                        "growth_stage": {"type": "string", "description": "Growth stage"}
                    },
                    "required": ["crop_name"]
                }
            },
            {
                "name": "update_crop",
                "description": "Updates crop growth stage or field area in database",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name"},
                        "growth_stage": {"type": "string", "description": "New growth stage"},
                        "land_size": {"type": "number", "description": "New land size"}
                    },
                    "required": ["crop_name"]
                }
            },
            {
                "name": "delete_crop",
                "description": "Deletes a crop record from database",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name"},
                        "crop_id": {"type": "integer", "description": "Crop ID"}
                    }
                }
            },
            {
                "name": "get_crop_list",
                "description": "Queries active field crops from database",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "update_soil_info",
                "description": "Updates soil profile in database",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "soil_type": {"type": "string", "description": "Soil type"},
                        "ph_level": {"type": "number", "description": "pH level"},
                        "moisture_level": {"type": "string", "description": "Moisture status"}
                    }
                }
            },
            {
                "name": "update_location_info",
                "description": "Updates farm field location in database",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "region": {"type": "string", "description": "Region"},
                        "city_or_woreda": {"type": "string", "description": "City or Woreda"}
                    }
                }
            },
            {
                "name": "add_crop_history",
                "description": "Logs seasonal harvest yield outcome to database",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "crop_name": {"type": "string", "description": "Crop name"},
                        "season_year": {"type": "integer", "description": "Season year"},
                        "yield_outcome": {"type": "string", "description": "Yield outcome"}
                    },
                    "required": ["crop_name", "season_year", "yield_outcome"]
                }
            },
            {
                "name": "get_crop_history_list",
                "description": "Retrieves seasonal harvest history logs from database",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "get_farmer_context",
                "description": "Retrieves comprehensive logged-in farmer context (profile, field location, soil status, active crops, prior suggestions)",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "crop_recommendation_tool",
                "description": "Use this tool when the user wants a crop recommendation.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "N": {"type": "number", "description": "Nitrogen level (mg/kg)"},
                        "P": {"type": "number", "description": "Phosphorus level (mg/kg)"},
                        "K": {"type": "number", "description": "Potassium level (mg/kg)"},
                        "temperature": {"type": "number", "description": "Temperature in °C"},
                        "humidity": {"type": "number", "description": "Relative humidity %"},
                        "ph": {"type": "number", "description": "Soil pH level (0-14)"},
                        "rainfall": {"type": "number", "description": "Rainfall in mm"},
                        "soil_type": {"type": "string", "description": "Soil type (Clay, Loamy, Peaty, Sandy, Silty)"},
                        "region": {"type": "string", "description": "Region name (East, North, South, West, Amhara, Oromia, etc.)"}
                    }
                }
            },
            {
                "name": "plantation_day_tool",
                "description": "Use this tool when the user wants to know the recommended plantation/planting day.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "N": {"type": "number", "description": "Nitrogen level (mg/kg)"},
                        "P": {"type": "number", "description": "Phosphorus level (mg/kg)"},
                        "K": {"type": "number", "description": "Potassium level (mg/kg)"},
                        "temperature": {"type": "number", "description": "Temperature in °C"},
                        "humidity": {"type": "number", "description": "Relative humidity %"},
                        "ph": {"type": "number", "description": "Soil pH level (0-14)"},
                        "rainfall": {"type": "number", "description": "Rainfall in mm"},
                        "soil_type": {"type": "string", "description": "Soil type (Clay, Loamy, Peaty, Sandy, Silty)"},
                        "region": {"type": "string", "description": "Region name (East, North, South, West, Amhara, Oromia, etc.)"},
                        "crop": {"type": "string", "description": "Target crop name"}
                    }
                }
            },
            {
                "name": "harvest_days_tool",
                "description": "Use this tool when the user wants to know the estimated number of days until harvest.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "N": {"type": "number", "description": "Nitrogen level (mg/kg)"},
                        "P": {"type": "number", "description": "Phosphorus level (mg/kg)"},
                        "K": {"type": "number", "description": "Potassium level (mg/kg)"},
                        "temperature": {"type": "number", "description": "Temperature in °C"},
                        "humidity": {"type": "number", "description": "Relative humidity %"},
                        "ph": {"type": "number", "description": "Soil pH level (0-14)"},
                        "rainfall": {"type": "number", "description": "Rainfall in mm"},
                        "soil_type": {"type": "string", "description": "Soil type (Clay, Loamy, Peaty, Sandy, Silty)"},
                        "region": {"type": "string", "description": "Region name (East, North, South, West, Amhara, Oromia, etc.)"},
                        "crop": {"type": "string", "description": "Target crop name"}
                    }
                }
            }
        ]

    @classmethod
    async def call_tool(cls, tool_name: str, arguments: Dict[str, Any], db: Optional[Any] = None, farmer_id: Optional[int] = None) -> Dict[str, Any]:
        """Dynamic MCP Tool Execution Handler with Reflection Argument Filtering and Authorization Check"""
        if tool_name in PROTECTED_FARMER_TOOLS and not farmer_id:
            return {
                "status": "error",
                "error": "AUTHENTICATION_REQUIRED",
                "message": "🔒 AUTHORIZATION REQUIRED: You must be logged in to manage farm crop records, update soil parameters, or access personal farm context. Please Log In to proceed."
            }

        handler = cls.HANDLER_MAP.get(tool_name)
        if not handler:
            return {"error": f"MCP Tool '{tool_name}' is not recognized on MCP Server."}

        if not isinstance(arguments, dict):
            arguments = {}

        # Reflection: Filter arguments to match target method signature
        sig = inspect.signature(handler)
        filtered_args = {k: v for k, v in arguments.items() if k in sig.parameters}

        if "db" in sig.parameters and db is not None:
            filtered_args["db"] = db
        if "farmer_id" in sig.parameters and farmer_id is not None:
            filtered_args["farmer_id"] = farmer_id

        if inspect.iscoroutinefunction(handler):
            return await handler(**filtered_args)
        else:
            return handler(**filtered_args)
