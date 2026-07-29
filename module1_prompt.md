# Module 1 Detailed Implementation Prompt: Initial AI Agent Setup & Multilingual Translation Engine

> **Context for AI Developer**: The target Farmer System currently has **NO AI integration**. This prompt provides the complete blueprint to initialize the foundational AI Agent infrastructure from scratch and integrate the Multilingual Translation Engine for **Amharic (`am`)**, **Afan Oromo (`om`)**, and **English (`en`)**.

---

## Objectives
1. **Initialize Base AI Agent Infrastructure**:
   - Configure LLM client initialization (OpenAI / Mistral API).
   - Establish core `BaseAgent` class and message pipeline.
2. **Multilingual Translation Middleware**:
   - User inputs in Amharic or Afan Oromo $\rightarrow$ Auto-detect / translate to English.
   - Core AI Agent reasons strictly in English.
   - Agent response in English $\rightarrow$ Translate back to user's preferred language (`am`, `om`, or `en`).
3. **Agricultural Terminology Protection**:
   - Ensure terms like **DAP**, **Urea**, **NPK**, **pH 6.5**, **Coffee Rust**, **Teff**, **Maize** are preserved and protected from incorrect literal translation.
4. **Frontend Language Picker**:
   - Add language selector UI dropdown and integrate translation API calls.

---

## Detailed Prompt to Feed the AI

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 1: Base AI Agent Initialization & Multilingual Translation Middleware for the Farmer Application.

### STEP 1: Dependencies & Configuration Setup
1. Update `requirements.txt`:
   - `openai>=1.0.0`
   - `fastapi>=0.100.0`
   - `pydantic>=2.0.0`
   - `python-dotenv>=1.0.0`
2. Environment Configuration (`.env`):
   - `AI_PROVIDER=openai` (or `mistral`)
   - `OPENAI_API_KEY=your_api_key_here`
   - `DEFAULT_LANGUAGE=en`

---

### STEP 2: Base AI Agent Core (`base_agent.py`)
Create `base_agent.py` to establish the initial AI Agent foundation:

```python
import os
from typing import List, Dict, Any, Optional
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class BaseAgent:
    """Foundational AI Agent runner for English reasoning"""
    def __init__(self, model_name: str = "gpt-4o-mini"):
        self.api_key = os.getenv("OPENAI_API_KEY") or os.getenv("MISTRAL_API_KEY")
        if not self.api_key:
            raise ValueError("Missing OpenAI or Mistral API key in environment.")
        
        # Initialize OpenAI or Mistral client
        if os.getenv("MISTRAL_API_KEY"):
            self.client = OpenAI(base_url="https://api.mistral.ai/v1", api_key=os.getenv("MISTRAL_API_KEY"))
            self.model_name = "mistral-small-latest"
        else:
            self.client = OpenAI(api_key=self.api_key)
            self.model_name = model_name

        self.system_prompt = (
            "You are an expert Agricultural & Farming Assistant. "
            "Provide accurate, actionable advice on crops, soil, pest management, and weather. "
            "Always respond in clear, professional English."
        )

    async def run(self, english_prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Executes the AI reasoning pipeline in English"""
        messages = [
            {"role": "system", "content": self.system_prompt},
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
            return f"Agent Error: Unable to process request due to {str(e)}"
```

---

### STEP 3: Multilingual Translation Service (`translation_service.py`)
Create `translation_service.py` to handle translation between **Amharic (`am`)**, **Afan Oromo (`om`)**, and **English (`en`)**:

```python
import re
from typing import Tuple, List

# Agricultural terms to protect during translation
PROTECTED_AGRI_TERMS = [
    "NPK", "DAP", "Urea", "pH", "Teff", "Maize", "Coffee Rust", 
    "Blight", "Compost", "Potassium", "Nitrogen", "Phosphorus"
]

class TranslationService:
    """Handles prompt translation to English and response translation back to target language"""
    
    def __init__(self, agent: BaseAgent):
        self.agent = agent

    def protect_terms(self, text: str) -> Tuple[str, dict]:
        """Replaces protected terms with placeholders to prevent mistranslation"""
        placeholders = {}
        for idx, term in enumerate(PROTECTED_AGRI_TERMS):
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            if pattern.search(text):
                placeholder = f"__AGRI_TERM_{idx}__"
                placeholders[placeholder] = term
                text = pattern.sub(placeholder, text)
        return text, placeholders

    def restore_terms(self, text: str, placeholders: dict) -> str:
        """Restores protected terms from placeholders"""
        for placeholder, original in placeholders.items():
            text = text.replace(placeholder, original)
        return text

    async def translate_to_english(self, text: str, source_lang: str) -> str:
        """Translates Amharic or Afan Oromo input into English for AI reasoning"""
        if source_lang.lower() in ["en", "english"]:
            return text

        text_protected, placeholders = self.protect_terms(text)

        prompt = (
            f"Translate the following agricultural query from {source_lang} to English. "
            f"Preserve all placeholders like __AGRI_TERM_X__. Return ONLY the translated English text:\n\n"
            f"{text_protected}"
        )

        english_translation = await self.agent.run(prompt)
        return self.restore_terms(english_translation, placeholders)

    async def translate_from_english(self, english_text: str, target_lang: str) -> str:
        """Translates the AI's English output back into Amharic or Afan Oromo"""
        if target_lang.lower() in ["en", "english"]:
            return english_text

        lang_name = "Amharic (አማርኛ)" if target_lang == "am" else "Afan Oromo (Afaan Oromoo)"
        text_protected, placeholders = self.protect_terms(english_text)

        prompt = (
            f"Translate the following agricultural answer into natural {lang_name}. "
            f"Maintain professional tone and preserve placeholders like __AGRI_TERM_X__. "
            f"Return ONLY the translated text:\n\n"
            f"{text_protected}"
        )

        translated_response = await self.agent.run(prompt)
        return self.restore_terms(translated_response, placeholders)
```

---

### STEP 4: API Integration (`app.py`)
Add translation & agent execution endpoints in `app.py`:

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from base_agent import BaseAgent
from translation_service import TranslationService

app = FastAPI(title="Farmer Agentic API with Multilingual Support")

agent = BaseAgent()
translator = TranslationService(agent)

class QueryRequest(BaseModel):
    query: str
    language: str = "en"  # "en", "am", or "om"

class QueryResponse(BaseModel):
    original_query: str
    english_query: str
    english_answer: str
    final_answer: str
    language: str

@app.post("/api/farmer/chat", response_model=QueryResponse)
async def farmer_chat(req: QueryRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    # 1. Translate incoming prompt to English
    english_query = await translator.translate_to_english(req.query, req.language)

    # 2. Run Base AI Agent reasoning in English
    english_answer = await agent.run(english_query)

    # 3. Translate response back to user's preferred language
    final_answer = await translator.translate_from_english(english_answer, req.language)

    return QueryResponse(
        original_query=req.query,
        english_query=english_query,
        english_answer=english_answer,
        final_answer=final_answer,
        language=req.language
    )
```

---

### STEP 5: Frontend Language Selector Integration
Add language selector dropdown in the HTML UI:

```html
<!-- Language Selector Dropdown -->
<div class="lang-selector-group">
  <label for="langSelect">Preferred Language / ቋንቋ / Afaan:</label>
  <select id="langSelect" onchange="changeLanguage()">
    <option value="en" selected>English</option>
    <option value="am">Amharic - አማርኛ</option>
    <option value="om">Afan Oromo - Afaan Oromoo</option>
  </select>
</div>

<script>
  async function sendFarmerQuery() {
    const query = document.getElementById('queryInput').value;
    const lang = document.getElementById('langSelect').value;

    const res = await fetch('/api/farmer/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: query, language: lang })
    });
    
    const data = await res.json();
    document.getElementById('answerBox').textContent = data.final_answer;
  }
</script>
```

---

## Verification & Testing
1. Send an English query: `"What is the best fertilizer for Teff?"` $\rightarrow$ Returns English response.
2. Send an Amharic query: `"የጤፍ ማዳበሪያ አጠቃቀም እንዴት ነው?"` (Language: `am`) $\rightarrow$ Translates to English $\rightarrow$ Agent reasons $\rightarrow$ Returns translated Amharic response.
3. Send an Afan Oromo query: `"Waa'ee xaa'oo boqqolloon kenne mee naaf ibsi"` (Language: `om`) $\rightarrow$ Translates to English $\rightarrow$ Returns translated Afan Oromo response.
```
