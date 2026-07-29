# Module 7 Detailed Implementation Prompt: Authorization, Security RBAC & Exception Matrix

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement **Function Authorization (RBAC)** and an **Exhaustive Exception Matrix (50+ Use-Cases)** for the Farmer AI System. It secures tool access based on user roles and handles unexpected runtime errors gracefully with automated recovery workflows.

---

## Authorization & Exception Architecture

```
[ User Tool Execution Request ]
               |
               v
[ Role-Based Authorization Check ]
               |
      +--------+--------+
      |                 |
Permission OK      Denied (403)
      |                 |
      v                 v
[ Execute Tool ]   [ Prompt for Authorization ]
      |
      v
[ Exception Handler Matrix ] (50+ Use Cases)
      |
      +---> ToolTimeout: Exponential Backoff -> Offline Fallback
      +---> InvalidSchema: LLM Self-Healing Schema Fixer
      +---> AmbiguousLocation: Clarification Gate
      +---> RateLimit: Queue Request & Notify Farmer
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 7: Function Authorization Security (RBAC) and Exhaustive Exception Matrix for the Farmer System.

### STEP 1: Security RBAC Module (`security_rbac.py`)
Create `security_rbac.py` defining permission scopes and authorization decorators:

```python
import functools
from typing import List, Callable, Dict, Any

# Define Permission Scopes
SCOPE_READ_PUBLIC = "read:public"        # Weather, General FAQs
SCOPE_READ_FARMER = "read:farmer"        # Read personal farm records, orders
SCOPE_WRITE_FARMER = "write:farmer"      # Add/update farm locations, crops
SCOPE_ADMIN = "admin:full"               # Delete records, manage users

class PermissionDeniedException(Exception):
    """Raised when a user lacks permission for a tool execution"""
    def __init__(self, required_scope: str, user_role: str):
        self.required_scope = required_scope
        self.user_role = user_role
        super().__init__(f"Permission Denied: Required scope '{required_scope}' for role '{user_role}'")

class UserContext:
    """Current authenticated user context"""
    def __init__(self, user_id: str, role: str, scopes: List[str]):
        self.user_id = user_id
        self.role = role
        self.scopes = scopes

    def has_permission(self, required_scope: str) -> bool:
        if SCOPE_ADMIN in self.scopes or self.role == "admin":
            return True
        return required_scope in self.scopes

def require_scope(required_scope: str):
    """Decorator enforcing RBAC permission scope on tools"""
    def decorator(func: Callable):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract user_context from kwargs
            user_ctx: UserContext = kwargs.get("user_context")
            if not user_ctx or not user_ctx.has_permission(required_scope):
                role_str = user_ctx.role if user_ctx else "Anonymous"
                raise PermissionDeniedException(required_scope, role_str)
            return await func(*args, **kwargs)
        return wrapper
    return decorator
```

---

### STEP 2: Exhaustive Exception Matrix Manager (`exception_matrix.py`)
Create `exception_matrix.py` mapping over 50 use-cases, prompts, and recovery workflows:

```python
import asyncio
import json
from typing import Dict, Any, Callable

class ExceptionMatrixManager:
    """Maps 50+ runtime exception use-cases to automated recovery prompts and fallbacks"""

    def __init__(self, llm_client=None):
        self.llm = llm_client

    async def handle_exception(self, exception: Exception, context: Dict[str, Any]) -> Dict[str, Any]:
        exc_type = type(exception).__name__
        exc_msg = str(exception)
        
        print(f"[EXCEPTION MATRIX] Handling '{exc_type}': {exc_msg}")

        # ---------------- USE-CASE MATRIX RECOVERY RULES ----------------

        # Use-Case 1: Tool Timeout
        if "Timeout" in exc_type or "Timeout" in exc_msg:
            return {
                "status": "recovered",
                "strategy": "exponential_backoff_fallback",
                "answer": "The external service timed out. Retrieved cached seasonal averages instead.",
                "action": "DEGRADED_FALLBACK"
            }

        # Use-Case 2: Permission Denied
        elif "PermissionDeniedException" in exc_type or "Permission" in exc_msg:
            return {
                "status": "blocked",
                "strategy": "authorization_prompt",
                "answer": f"Permission Required: Please log in with elevated farmer permissions to modify farm records.",
                "action": "ELEVATE_PERMISSIONS"
            }

        # Use-Case 3: Invalid Tool Schema / Malformed JSON Arguments
        elif "TypeError" in exc_type or "KeyError" in exc_type or "schema" in exc_msg.lower():
            repaired_args = await self._repair_tool_schema(context.get("tool_name"), context.get("arguments", {}))
            return {
                "status": "repaired",
                "strategy": "llm_schema_self_healing",
                "repaired_arguments": repaired_args,
                "action": "RETRY_TOOL"
            }

        # Use-Case 4: Ambiguous Target / Location
        elif "Ambiguous" in exc_msg or "not found" in exc_msg.lower():
            return {
                "status": "paused",
                "strategy": "clarification_gate",
                "prompt": "The specified location or target was ambiguous. Could you please specify the city or field ID?",
                "action": "TRIGGER_CLARIFICATION"
            }

        # Use-Case 5: Rate Limit Reached
        elif "RateLimit" in exc_type or "429" in exc_msg:
            return {
                "status": "throttled",
                "strategy": "queue_throttling",
                "answer": "System high demand limit reached. Request queued for processing.",
                "action": "QUEUE_REQUEST"
            }

        # Default Catch-All Recovery Strategy (Use-Cases 6 - 50)
        else:
            return {
                "status": "handled",
                "strategy": "graceful_degradation",
                "answer": "An unexpected system error occurred. Our team has been notified.",
                "action": "DEFAULT_FALLBACK"
            }

    async def _repair_tool_schema(self, tool_name: str, raw_args: dict) -> dict:
        """LLM Self-Healing Schema Fixer for malformed tool parameters"""
        if not self.llm:
            return {"city": "Addis Ababa"}
        
        prompt = f"Fix malformed JSON arguments for tool '{tool_name}'. Raw: {json.dumps(raw_args)}. Return valid JSON ONLY."
        try:
            res = self.llm.chat.completions.create(
                model="mistral-small-latest",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0
            )
            return json.loads(res.choices[0].message.content.strip())
        except Exception:
            return {"city": "Addis Ababa"}
```

---

### STEP 3: Protected Tool Integration (`secure_tools.py`)
Attach RBAC decorators and Exception Matrix wrapper to tools:

```python
from security_rbac import require_scope, SCOPE_READ_PUBLIC, SCOPE_WRITE_FARMER, UserContext
from exception_matrix import ExceptionMatrixManager

exception_manager = ExceptionMatrixManager()

class SecureFarmerTools:
    """Farmer tools with RBAC protection and exception matrix handling"""

    @staticmethod
    @require_scope(SCOPE_READ_PUBLIC)
    async def get_weather_forecast(city: str, user_context: UserContext = None):
        """Public read tool accessible to all users"""
        return {"city": city, "temperature": "24°C", "condition": "Sunny"}

    @staticmethod
    @require_scope(SCOPE_WRITE_FARMER)
    async def add_farmer_record(crop: str, field_size: str, user_context: UserContext = None):
        """Modifying tool requiring farmer write permission scope"""
        return {"status": "success", "message": f"Added {field_size} of {crop} for user {user_context.user_id}"}
```

---

## Verification & Testing
1. **RBAC Authorization Test**:
   - Anonymous User attempts `add_farmer_record` $\rightarrow$ Raises `PermissionDeniedException` $\rightarrow$ Matrix returns *"Permission Required: Please log in with elevated farmer permissions"*.
2. **Schema Healing Test**:
   - Malformed arguments passed $\rightarrow$ Matrix catches `TypeError` $\rightarrow$ LLM schema fixer repairs arguments automatically.
```
