from typing import List, Dict, Any


def get_rule_based_suggestions(context_data: Dict[str, Any]) -> List[str]:
    """
    Simple deterministic rule-based helper function.
    Turns structured farmer facts into basic suggestions.
    """
    suggestions: List[str] = []
    
    weather = context_data.get("weather")
    soil = context_data.get("soil")
    crops = context_data.get("current_crops", [])
    
    if weather:
        temp = weather.get("temperature", 0)
        humidity = weather.get("humidity", 0)
        rain_24h = weather.get("rain_last_24h", False)
        
        if rain_24h and humidity > 70:
            suggestions.append("Recent rainfall and high humidity detected: consider skipping watering today.")
        elif temp > 30 and not rain_24h:
            suggestions.append("High temperatures without recent rain: check soil moisture and water crops early in the day.")
            
    if soil:
        moisture = soil.get("moisture_level")
        soil_type = soil.get("soil_type")
        
        if moisture == "waterlogged":
            suggestions.append("Soil is waterlogged: ensure field drainage to prevent root rot.")
        elif moisture == "dry" and not (weather and weather.get("rain_last_24h")):
            suggestions.append("Soil is reported dry: schedule irrigation as appropriate for active growth stages.")
            
        if soil_type == "clay" and moisture == "waterlogged":
            suggestions.append("Clay soil retains heavy moisture: avoid heavy equipment to prevent soil compaction.")

    for crop in crops:
        growth = crop.get("growth_stage", "").lower()
        crop_name = crop.get("crop_name", "")
        if "ready to harvest" in growth:
            suggestions.append(f"Crop '{crop_name}' is ready for harvest: prepare post-harvest storage.")
            
    return suggestions
