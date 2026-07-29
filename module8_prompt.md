# Module 8 Detailed Implementation Prompt: Per-User Token Accounting & Cost Analytics

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement **Per-User Token Accounting** and **Cost Analytics** for the Farmer AI System. It tracks prompt tokens, completion tokens, calculates financial cost per user, and enforces daily/monthly token quotas.

---

## Token Accounting Architecture

```
[ LLM API Response ]
         |
         v
[ Extract Usage Tokens ] ---> (Prompt Tokens + Completion Tokens)
         |
         v
[ Calculate Model Cost ] ---> Cost = (Prompt * Price_P) + (Completion * Price_C)
         |
         v
[ Update User Ledger DB ] ---> Table: `user_token_usage`
         |
         v
[ Check Quota Limit ]
         |
    +----+----+
    |         |
Under Quota  Quota Exceeded (Limit 50,000 tokens/day)
    |         |
    v         v
[ Allow ]  [ Block (HTTP 429 / Friendly Agent Message) ]
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 8: Per-User Token Usage Accounting and Cost Analytics for the Farmer System.

### STEP 1: Model Pricing Matrix & Token Tracker (`token_tracker.py`)
Create `token_tracker.py` to calculate cost and log token consumption:

```python
import sqlite3
import time
from datetime import datetime
from typing import Dict, Any

DB_PATH = "farmer_system.db"

# Model pricing matrix per 1,000,000 tokens (USD)
MODEL_PRICING = {
    "gpt-4o-mini": {"prompt": 0.15, "completion": 0.60},
    "gpt-4o": {"prompt": 2.50, "completion": 10.00},
    "mistral-small-latest": {"prompt": 0.10, "completion": 0.30}
}

def init_token_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_token_usage (
            user_id TEXT NOT NULL,
            date_str TEXT NOT NULL,         -- YYYY-MM-DD
            prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            total_cost REAL DEFAULT 0.0,
            request_count INTEGER DEFAULT 0,
            PRIMARY KEY(user_id, date_str)
        )
    """)
    conn.commit()
    conn.close()

init_token_db()

class TokenTracker:
    """Calculates LLM cost and updates per-user token database"""

    @staticmethod
    def calculate_cost(model_name: str, prompt_tokens: int, completion_tokens: int) -> float:
        pricing = MODEL_PRICING.get(model_name, {"prompt": 0.15, "completion": 0.60})
        prompt_cost = (prompt_tokens / 1_000_000) * pricing["prompt"]
        completion_cost = (completion_tokens / 1_000_000) * pricing["completion"]
        return round(prompt_cost + completion_cost, 6)

    @classmethod
    def record_usage(cls, user_id: str, model_name: str, prompt_tokens: int, completion_tokens: int):
        total_tokens = prompt_tokens + completion_tokens
        cost = cls.calculate_cost(model_name, prompt_tokens, completion_tokens)
        today_str = datetime.now().strftime("%Y-%m-%d")

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO user_token_usage (user_id, date_str, prompt_tokens, completion_tokens, total_tokens, total_cost, request_count)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(user_id, date_str) DO UPDATE SET
                prompt_tokens = prompt_tokens + excluded.prompt_tokens,
                completion_tokens = completion_tokens + excluded.completion_tokens,
                total_tokens = total_tokens + excluded.total_tokens,
                total_cost = total_cost + excluded.total_cost,
                request_count = request_count + 1
        """, (user_id, today_str, prompt_tokens, completion_tokens, total_tokens, cost))

        conn.commit()
        conn.close()

    @staticmethod
    def get_user_daily_usage(user_id: str) -> Dict[str, Any]:
        today_str = datetime.now().strftime("%Y-%m-%d")
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT * FROM user_token_usage WHERE user_id = ? AND date_str = ?",
            (user_id, today_str)
        )
        row = cursor.fetchone()
        conn.close()

        if row:
            return dict(row)
        return {"user_id": user_id, "date_str": today_str, "total_tokens": 0, "total_cost": 0.0, "request_count": 0}
```

---

### STEP 2: Quota & Limit Enforcer (`quota_enforcer.py`)
Create `quota_enforcer.py` to enforce daily token limits per user tier:

```python
from token_tracker import TokenTracker

# Daily Token Quotas per tier
TIER_QUOTAS = {
    "standard_farmer": 50000,    # 50,000 tokens/day
    "premium_farmer": 500000,   # 500,000 tokens/day
    "admin": 10000000           # Unlimited
}

class QuotaExceededException(Exception):
    """Raised when a user exceeds their daily token quota"""
    def __init__(self, user_id: str, limit: int, current: int):
        self.user_id = user_id
        self.limit = limit
        self.current = current
        super().__init__(f"Daily token quota exceeded for '{user_id}': {current}/{limit} tokens used today.")

class QuotaEnforcer:
    """Enforces daily token usage limits"""

    @staticmethod
    def check_quota(user_id: str, tier: str = "standard_farmer"):
        daily_limit = TIER_QUOTAS.get(tier, 50000)
        usage = TokenTracker.get_user_daily_usage(user_id)
        current_tokens = usage.get("total_tokens", 0)

        if current_tokens >= daily_limit:
            raise QuotaExceededException(user_id, daily_limit, current_tokens)
```

---

### STEP 3: Integration Middleware (`app.py`)
Attach Quota Check & Token Accounting to FastAPI endpoint:

```python
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from quota_enforcer import QuotaEnforcer, QuotaExceededException
from token_tracker import TokenTracker

app = FastAPI(title="Farmer System with Token Analytics")

@app.post("/api/farmer/query")
async def process_farmer_query(user_id: str, query: str, user_tier: str = "standard_farmer"):
    # 1. Enforce Daily Token Quota before execution
    try:
        QuotaEnforcer.check_quota(user_id, user_tier)
    except QuotaExceededException as e:
        raise HTTPException(status_code=429, detail=str(e))

    # 2. Execute AI LLM Call (Simulated usage metrics)
    prompt_tokens = len(query.split()) * 4
    completion_tokens = 150
    model = "mistral-small-latest"

    # 3. Record Token Accounting
    TokenTracker.record_usage(user_id, model, prompt_tokens, completion_tokens)

    daily_usage = TokenTracker.get_user_daily_usage(user_id)

    return {
        "user_id": user_id,
        "query": query,
        "tokens_used_this_request": prompt_tokens + completion_tokens,
        "daily_total_tokens": daily_usage["total_tokens"],
        "daily_total_cost_usd": daily_usage["total_cost"]
    }
```

---

## Verification & Testing
1. Send queries under 50,000 tokens $\rightarrow$ Allowed, tracks tokens and USD cost in DB.
2. Exceed 50,000 daily tokens $\rightarrow$ Raises `QuotaExceededException` $\rightarrow$ Returns HTTP 429 *"Daily token quota exceeded"*.
```
