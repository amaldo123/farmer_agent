import os
from typing import List, Dict, Any, Optional
from openai import OpenAI
from dotenv import load_dotenv
from app.config import settings

load_dotenv()


class BaseAgent:
    """Foundational AI Agent runner for English reasoning."""

    def __init__(self, model_name: str = "gpt-4o-mini"):
        mistral_key = settings.MISTRAL_API_KEY or os.getenv("MISTRAL_API_KEY")
        openai_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        provider = (settings.AI_PROVIDER or os.getenv("AI_PROVIDER") or "").lower()

        if (provider == "mistral" or not (openai_key and openai_key.strip())) and mistral_key and mistral_key.strip():
            self.client = OpenAI(base_url="https://api.mistral.ai/v1", api_key=mistral_key.strip())
            self.model_name = "mistral-small-latest"
        elif openai_key and openai_key.strip():
            self.client = OpenAI(api_key=openai_key.strip())
            self.model_name = model_name
        else:
            self.client = None
            self.model_name = model_name

        self.system_prompt = (
            "You are an expert Agricultural & Farming Assistant. "
            "Provide accurate, actionable advice on crops, soil, pest management, and weather. "
            "Always respond in clear, professional English."
        )

    async def run(self, english_prompt: str, context_prompt: Optional[str] = None) -> str:
        """Executes the AI reasoning pipeline in English with optional injected context."""
        system_content = self.system_prompt
        if context_prompt and context_prompt.strip():
            system_content = (
                f"{self.system_prompt}\n\n"
                "Use the injected Farmer Context and Prior Suggestions History below to tailor your advice:\n"
                f"{context_prompt}"
            )

        if not self.client:
            return self._mock_fallback_response(english_prompt)

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": english_prompt}
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.3
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            # Fallback when API key is invalid or external LLM service is unreachable
            return self._mock_fallback_response(english_prompt, str(e))

    def _mock_fallback_response(self, prompt: str, error_msg: Optional[str] = None) -> str:
        """Provides fallback offline response when LLM service is offline or unconfigured."""
        if "Translate the following" in prompt:
            lines = prompt.split("\n\n")
            content = lines[-1] if len(lines) > 1 else prompt
            return content.strip()

        lowered = prompt.lower()
        if any(w in lowered for w in ["plant", "crop", "grow", "recommend"]):
            return (
                "Based on regional agricultural conditions, top recommended crops for this season include:\n"
                "- **Teff**: High market demand, thrives in well-drained loam soil with moderate rainfall.\n"
                "- **Maize / Corn**: Excellent yield with DAP application at planting and Urea top-dressing.\n"
                "- **Pulses (Chickpeas / Faba Beans)**: Great for soil nitrogen restoration.\n\n"
                "(Note: Running in offline mode. Set OPENAI_API_KEY in .env for dynamic AI generation.)"
            )
        elif any(w in lowered for w in ["fertilizer", "dap", "urea", "npk"]):
            return (
                "Recommended Fertilizer Practice:\n"
                "- Apply DAP (100 kg/ha) at planting time.\n"
                "- Top-dress with Urea (50-100 kg/ha) 30 to 45 days after germination during tillering.\n\n"
                "(Note: Running in offline mode. Set OPENAI_API_KEY in .env for dynamic AI generation.)"
            )
        
        return (
            f"Agricultural Assistant Guidance for: '{prompt}'.\n"
            "Ensure regular soil testing, proper crop rotation, and timely weeding.\n\n"
            "(Note: Running in offline mode. Set OPENAI_API_KEY in .env for dynamic AI generation.)"
        )
