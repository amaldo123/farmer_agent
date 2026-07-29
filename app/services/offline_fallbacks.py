from typing import Dict, Any


class OfflineFallbackProvider:
    """Provides local rule-based agricultural answers when LLMs or APIs are offline."""

    @staticmethod
    def get_offline_crop_advice(query: str) -> str:
        """Rule-based fallback for general crop advice when LLM is unavailable."""
        query_lower = query.lower() if query else ""

        if "teff" in query_lower:
            return (
                "OFFLINE FALLBACK ADVICE: For Teff crops, ensure well-drained soil. "
                "Apply DAP fertilizer at planting (100kg/ha) and Urea top-dressing at 35 days. "
                "(Note: AI Assistant is currently operating in offline mode)."
            )
        elif "maize" in query_lower or "corn" in query_lower:
            return (
                "OFFLINE FALLBACK ADVICE: For Maize, plant at 75cm x 25cm spacing. "
                "Keep fields clear of weeds during the first 6 weeks. "
                "(Note: AI Assistant is currently operating in offline mode)."
            )
        else:
            return (
                "OFFLINE FALLBACK ADVICE: General Agricultural Guidance: Maintain good soil organic matter, "
                "rotate crops regularly, and monitor for early signs of pests. "
                "(Note: AI Assistant is currently operating in offline mode)."
            )

    @staticmethod
    def get_offline_weather_estimate(city: str) -> Dict[str, Any]:
        """Historical average weather fallback when weather API is offline."""
        city_name = city.title() if city else "Local Region"
        return {
            "city": city_name,
            "condition": "Seasonal Average (Partly Cloudy)",
            "temperature": 22.0,
            "humidity": 60.0,
            "rain_last_24h": False,
            "note": "Historical average data - Weather service offline"
        }
