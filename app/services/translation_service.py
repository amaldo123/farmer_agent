import re
from typing import Tuple, Dict, List
from app.core.base_agent import BaseAgent

# Agricultural terms to protect during translation
PROTECTED_AGRI_TERMS = [
    "NPK", "DAP", "Urea", "pH", "Teff", "Maize", "Coffee Rust", 
    "Blight", "Compost", "Potassium", "Nitrogen", "Phosphorus"
]


class TranslationService:
    """Handles prompt translation to English and response translation back to target language."""

    def __init__(self, agent: BaseAgent):
        self.agent = agent

    def protect_terms(self, text: str) -> Tuple[str, Dict[str, str]]:
        """Replaces protected terms with placeholders to prevent mistranslation."""
        placeholders = {}
        for idx, term in enumerate(PROTECTED_AGRI_TERMS):
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            if pattern.search(text):
                placeholder = f"__AGRI_TERM_{idx}__"
                # Store exact match or standard term
                match = pattern.search(text)
                actual_found = match.group(0) if match else term
                placeholders[placeholder] = actual_found
                text = pattern.sub(placeholder, text)
        return text, placeholders

    def restore_terms(self, text: str, placeholders: Dict[str, str]) -> str:
        """Restores protected terms from placeholders."""
        for placeholder, original in placeholders.items():
            text = text.replace(placeholder, original)
        return text

    async def translate_to_english(self, text: str, source_lang: str) -> str:
        """Translates Amharic or Afan Oromo input into English for AI reasoning."""
        if not source_lang or source_lang.lower() in ["en", "english"]:
            return text

        text_protected, placeholders = self.protect_terms(text)

        lang_name = "Amharic" if source_lang == "am" else "Afan Oromo" if source_lang == "om" else source_lang
        prompt = (
            f"Translate the following agricultural query from {lang_name} to English. "
            f"Preserve all placeholders like __AGRI_TERM_X__. Return ONLY the translated English text:\n\n"
            f"{text_protected}"
        )

        english_translation = await self.agent.run(prompt)
        return self.restore_terms(english_translation, placeholders)

    async def translate_from_english(self, english_text: str, target_lang: str) -> str:
        """Translates the AI's English output back into Amharic or Afan Oromo."""
        if not target_lang or target_lang.lower() in ["en", "english"]:
            return english_text

        lang_name = "Amharic (አማርኛ)" if target_lang == "am" else "Afan Oromo (Afaan Oromoo)" if target_lang == "om" else target_lang
        text_protected, placeholders = self.protect_terms(english_text)

        prompt = (
            f"Translate the following agricultural answer into natural {lang_name}. "
            f"Maintain professional tone and preserve placeholders like __AGRI_TERM_X__. "
            f"Return ONLY the translated text:\n\n"
            f"{text_protected}"
        )

        translated_response = await self.agent.run(prompt)
        return self.restore_terms(translated_response, placeholders)
