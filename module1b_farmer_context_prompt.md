# Module 1B Implementation Prompt: Farmer Full Context Injection & Prior Suggestions Persistence

> **Context for AI Developer**: This prompt specifies how to build the **Farmer Context Injection Engine** and **Prior Suggestions History Persistence**. On **every request to the AI**, the system must fetch the farmer's complete profile (location, crops, soil metrics) AND their **past AI suggestions history**, formatting and injecting them directly into the LLM context window.

---

## Context Injection Flow

```
[ Incoming Farmer Request ]
             |
             v
[ Fetch Full Farmer Context ]
    |---> 1. Farmer Profile & Location (GPS, Soil Type, Region)
    |---> 2. Active Crops & Crop History (Planting Dates, Crop Types)
    |---> 3. Recent Prior AI Suggestions (Last 5 recommendations from `farmer_suggestions_history`)
             |
             v
[ Format Context Block ] ---> Inject into System/User Prompt
             |
             v
[ Execute LLM Reasoning ] ---> AI reasoning informed by full farmer history
             |
             v
[ Save Generated Advice ] ---> Insert into `farmer_suggestions_history` database table
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Farmer Full Context Injection & Prior Suggestions Persistence for the Farmer System.

### STEP 1: Database Schemas (`context_db.py`)
Create `context_db.py` to persist farmer profiles, crop history, and prior AI suggestions:

```python
import sqlite3
import json
import uuid
import time
from typing import Dict, Any, List

DB_PATH = "farmer_system.db"

def init_context_tables():
    """Initializes SQLite tables for farmer context and suggestion history"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Farmer Profiles Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS farmer_profiles (
            farmer_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            preferred_language TEXT DEFAULT 'en',
            location_name TEXT,
            city TEXT,
            region TEXT,
            soil_type TEXT,
            created_at REAL NOT NULL
        )
    """)

    # 2. Farmer Crop History Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS farmer_crop_history (
            id TEXT PRIMARY KEY,
            farmer_id TEXT NOT NULL,
            crop_name TEXT NOT NULL,
            field_size_ha REAL,
            planting_date TEXT,
            status TEXT DEFAULT 'active', -- active, harvested
            FOREIGN KEY(farmer_id) REFERENCES farmer_profiles(farmer_id)
        )
    """)

    # 3. Prior Suggestions History Table (CRITICAL FOR LLM CONTEXT)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS farmer_suggestions_history (
            id TEXT PRIMARY KEY,
            farmer_id TEXT NOT NULL,
            user_query TEXT NOT NULL,
            english_query TEXT NOT NULL,
            suggested_advice TEXT NOT NULL,
            tools_used_json TEXT,
            created_at REAL NOT NULL,
            FOREIGN KEY(farmer_id) REFERENCES farmer_profiles(farmer_id)
        )
    """)

    conn.commit()
    conn.close()

init_context_tables()
```

---

### STEP 2: Suggestion History Store (`suggestion_history_store.py`)
Create `suggestion_history_store.py` to record and retrieve past AI advice:

```python
import sqlite3
import json
import uuid
import time
from typing import List, Dict, Any

DB_PATH = "farmer_system.db"

class SuggestionHistoryStore:
    """Manages saving and fetching prior AI suggestions per farmer"""

    @staticmethod
    def save_suggestion(farmer_id: str, user_query: str, english_query: str, advice: str, tools_used: List[str]):
        """Persists AI advice to history after every request"""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        suggestion_id = f"sug_{uuid.uuid4().hex[:8]}"
        
        cursor.execute(
            "INSERT INTO farmer_suggestions_history VALUES (?, ?, ?, ?, ?, ?, ?)",
            (suggestion_id, farmer_id, user_query, english_query, advice, json.dumps(tools_used), time.time())
        )
        conn.commit()
        conn.close()
        print(f"[CONTEXT] Saved prior AI suggestion '{suggestion_id}' for farmer '{farmer_id}'.")

    @staticmethod
    def get_recent_suggestions(farmer_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Retrieves the N most recent prior AI suggestions for context injection"""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT user_query, english_query, suggested_advice, created_at
            FROM farmer_suggestions_history
            WHERE farmer_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (farmer_id, limit))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]
```

---

### STEP 3: Full Farmer Context Manager (`farmer_context_manager.py`)
Create `farmer_context_manager.py` to assemble the complete context payload before every LLM call:

```python
import sqlite3
from typing import Dict, Any, List
from suggestion_history_store import SuggestionHistoryStore

DB_PATH = "farmer_system.db"

class FarmerContextManager:
    """Assembles farmer profile, location, crop history, and prior AI advice into a structured context block"""

    @staticmethod
    def build_full_context(farmer_id: str) -> Dict[str, Any]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # 1. Fetch Profile
        cursor.execute("SELECT * FROM farmer_profiles WHERE farmer_id = ?", (farmer_id,))
        profile_row = cursor.fetchone()
        profile = dict(profile_row) if profile_row else {
            "farmer_id": farmer_id, "name": "Default Farmer", "city": "Addis Ababa", 
            "region": "Oromia", "soil_type": "Clay-Loam", "preferred_language": "en"
        }

        # 2. Fetch Active Crops & History
        cursor.execute("SELECT * FROM farmer_crop_history WHERE farmer_id = ?", (farmer_id,))
        crops = [dict(r) for r in cursor.fetchall()]
        if not crops:
            crops = [{"crop_name": "Teff", "field_size_ha": 2.5, "planting_date": "2026-05-10", "status": "active"}]

        conn.close()

        # 3. Fetch Prior Suggestions History (Last 5 recommendations)
        past_suggestions = SuggestionHistoryStore.get_recent_suggestions(farmer_id, limit=5)

        return {
            "profile": profile,
            "crop_history": crops,
            "prior_suggestions": past_suggestions
        }

    @classmethod
    def format_context_for_prompt(cls, farmer_id: str) -> str:
        """Formats the context into a clean markdown block for the LLM System Prompt"""
        context = cls.build_full_context(farmer_id)
        p = context["profile"]
        crops = context["crop_history"]
        past_sug = context["prior_suggestions"]

        crop_lines = [f"  - {c['crop_name']} ({c.get('field_size_ha', 'N/A')} ha, planted {c.get('planting_date', 'N/A')}, Status: {c.get('status', 'active')})" for c in crops]
        
        sug_lines = []
        for idx, s in enumerate(past_sug, 1):
            sug_lines.append(f"  {idx}. Query: '{s['user_query']}' -> Previous Advice given: '{s['suggested_advice'][:150]}...'")

        if not sug_lines:
            sug_lines = ["  - No prior advice recorded yet."]

        formatted_block = f"""
### FARMER CONTEXT & HISTORY (AUTOMATICALLY INJECTED)
- **Farmer ID:** {p['farmer_id']} ({p.get('name', 'Farmer')})
- **Location:** {p.get('city', 'N/A')}, {p.get('region', 'N/A')}
- **Soil Characteristics:** {p.get('soil_type', 'Standard')}
- **Active Crops & History:**
{chr(10).join(crop_lines)}

- **Prior AI Suggestions History (Last {len(past_sug)} Advice Sessions):**
{chr(10).join(sug_lines)}
"""
        return formatted_block
```

---

### STEP 4: Injection Hook on EVERY AI Request (`base_agent.py` / Orchestrator)
Update the core AI Agent runner to format and attach the context block on every prompt:

```python
from farmer_context_manager import FarmerContextManager
from suggestion_history_store import SuggestionHistoryStore

class ResilientFarmerAgent:
    """Agent runner that injects full farmer context on EVERY request and persists advice"""

    def __init__(self, llm_client):
        self.llm = llm_client

    async def process_farmer_request(self, farmer_id: str, user_query: str, english_query: str) -> str:
        # 1. Automatically format and inject Full Farmer Context & Prior Suggestions
        farmer_context_prompt = FarmerContextManager.format_context_for_prompt(farmer_id)

        system_prompt = (
            "You are an expert Agricultural Assistant. "
            "Use the injected Farmer Context and Prior Suggestions History below to tailor your advice:\n"
            f"{farmer_context_prompt}"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": english_query}
        ]

        # 2. Call LLM
        response = self.llm.chat.completions.create(
            model="mistral-small-latest",
            messages=messages,
            temperature=0.3
        )
        answer = response.choices[0].message.content.strip()

        # 3. CRITICAL: Persist generated advice to Prior Suggestions History DB table for future requests
        SuggestionHistoryStore.save_suggestion(
            farmer_id=farmer_id,
            user_query=user_query,
            english_query=english_query,
            advice=answer,
            tools_used=["get_weather_forecast"]
        )

        return answer
```

---

## Verification & Testing
1. **First Request**: Farmer asks `"What fertilizer should I use for my Teff field?"`
   - Outcome: Context is injected (Teff field: 2.5 ha). Advice generated $\rightarrow$ Automatically saved to `farmer_suggestions_history`.
2. **Second Request**: Farmer asks `"When should I apply the top-dressing?"`
   - Outcome: AI context window receives prior suggestion #1 (*"Apply DAP 100kg/ha at planting..."*). AI references the previous recommendation perfectly!
```
