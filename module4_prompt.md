# Module 4 Detailed Implementation Prompt: Dynamic Confidence Scoring & Human-in-the-Loop (HITL) Gate

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement **Dynamic Confidence Scoring** and the **Human-in-the-Loop (HITL) Gate** for the Farmer AI System. It calculates confidence score $C \in [0.0, 1.0]$ for every query and intercepts low-confidence predictions, underspecified prompts, and modifying CRUD actions before execution.

---

## Decision Matrix & Workflow

```
[ User Request ]
       |
       v
[ Calculate Confidence Score C ]
       |
       +-----------------------+-----------------------+
       |                       |                       |
C >= 0.75 & Read-Only   Modifying CRUD Action    C < 0.75 or Underspecified
       |                       |                       |
       v                       v                       v
[ Auto-Execute ]       [ HITL Approval Gate ]  [ Clarification / Review ]
                               |                       |
                        +------+------+                v
                        |             |        [ Prompt Farmer ]
                    Approved      Rejected     [ For Clarification ]
                        |             |
                        v             v
                 [ Execute Tool ] [ Cancel ]
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 4: Dynamic Confidence Scoring & Human-in-the-Loop (HITL) Gate for the Farmer System.

### STEP 1: Confidence Evaluator (`confidence_evaluator.py`)
Create `confidence_evaluator.py` to calculate composite confidence scores:

```python
import re
from typing import Dict, Any, Tuple

class ConfidenceEvaluator:
    """Calculates composite confidence score C in range [0.0, 1.0] for queries and plans"""

    @staticmethod
    def evaluate_query(query: str, extracted_entities: Dict[str, Any], llm_logprob: float = 0.90) -> Tuple[float, Dict[str, Any]]:
        """
        Calculates confidence score:
        C = 0.4 * P_llm + 0.3 * E_completeness + 0.3 * G_grounding
        """
        query_lower = query.lower()

        # 1. Entity Completeness Score (0.0 to 1.0)
        has_action = bool(extracted_entities.get("intent"))
        has_target = bool(extracted_entities.get("crop") or extracted_entities.get("location_name") or extracted_entities.get("city"))
        
        completeness = 1.0 if (has_action and has_target) else (0.5 if has_action else 0.2)

        # 2. Grounding / Ambiguity Penalty
        ambiguity_markers = ["maybe", "some place", "whatever", "don't know", "stuff", "thing"]
        is_ambiguous = any(marker in query_lower for marker in ambiguity_markers)
        grounding = 0.3 if is_ambiguous else 0.95

        # 3. Composite Score Calculation
        confidence_score = (0.4 * llm_logprob) + (0.3 * completeness) + (0.3 * grounding)
        confidence_score = round(max(0.0, min(1.0, confidence_score)), 2)

        metrics = {
            "confidence_score": confidence_score,
            "llm_certitude": llm_logprob,
            "entity_completeness": completeness,
            "grounding": grounding,
            "is_low_confidence": confidence_score < 0.75
        }

        return confidence_score, metrics
```

---

### STEP 2: HITL Gate Engine (`hitl_gate.py`)
Create `hitl_gate.py` to manage pending human approvals, clarification requests, and execution states:

```python
import uuid
import time
from typing import Dict, Any, Optional, Tuple

MODIFYING_TOOLS = {
    "add_farmer_record", "update_farmer_record", "delete_farmer_record",
    "create_order", "cancel_order", "add_user_location", "delete_user_location"
}

class HITLGate:
    """Manages Human-in-the-Loop approvals and Clarification Gates"""
    
    def __init__(self, confidence_threshold: float = 0.75):
        self.confidence_threshold = confidence_threshold
        self.pending_actions: Dict[str, Dict[str, Any]] = {}
        self.pending_clarifications: Dict[str, Dict[str, Any]] = {}

    def inspect_request(self, query: str, tool_name: str, arguments: dict, confidence_score: float) -> Tuple[str, Optional[Dict[str, Any]]]:
        """
        Determines routing decision:
        - 'EXECUTE': High confidence read-only action.
        - 'HITL_APPROVAL': Modifying CRUD action or low confidence (C < 0.75).
        - 'CLARIFICATION': Missing vital parameters (e.g. target crop or city).
        """
        # 1. Modifying Action Check
        if tool_name in MODIFYING_TOOLS:
            action_id = f"act_{uuid.uuid4().hex[:8]}"
            action_data = {
                "action_id": action_id,
                "tool": tool_name,
                "arguments": arguments,
                "query": query,
                "reason": f"Modifying action '{tool_name}' requires human confirmation.",
                "timestamp": time.time()
            }
            self.pending_actions[action_id] = action_data
            return "HITL_APPROVAL", action_data

        # 2. Low Confidence Check (C < 0.75)
        if confidence_score < self.confidence_threshold:
            action_id = f"act_{uuid.uuid4().hex[:8]}"
            action_data = {
                "action_id": action_id,
                "tool": tool_name,
                "arguments": arguments,
                "query": query,
                "reason": f"Low AI confidence score ({confidence_score} < {self.confidence_threshold}) requires human review.",
                "timestamp": time.time()
            }
            self.pending_actions[action_id] = action_data
            return "HITL_APPROVAL", action_data

        # 3. Parameter Clarification Check
        if tool_name in ["get_weather_forecast", "add_user_location"] and not arguments.get("city"):
            clarify_id = f"clr_{uuid.uuid4().hex[:8]}"
            clarify_data = {
                "clarify_id": clarify_id,
                "query": query,
                "prompt": f"Which city or region is this location in?",
                "missing_param": "city",
                "timestamp": time.time()
            }
            self.pending_clarifications[clarify_id] = clarify_data
            return "CLARIFICATION", clarify_data

        return "EXECUTE", None

    def confirm_action(self, action_id: str, approved: bool) -> Optional[Dict[str, Any]]:
        """Approve or reject a pending action at HITL Gate"""
        if action_id not in self.pending_actions:
            return None
        
        action = self.pending_actions.pop(action_id)
        action["approved"] = approved
        action["decision_at"] = time.time()
        return action
```

---

### STEP 3: API Integration (`app.py`)
Add REST endpoints for human confirmation and prompt clarification:

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
from hitl_gate import HITLGate
from confidence_evaluator import ConfidenceEvaluator

app = FastAPI(title="Farmer System with HITL & Confidence Scoring")

hitl = HITLGate(confidence_threshold=0.75)

class ConfirmRequest(BaseModel):
    action_id: str
    approved: bool

class ClarifyRequest(BaseModel):
    clarify_id: str
    provided_value: str

@app.post("/api/hitl/confirm")
async def confirm_hitl_action(req: ConfirmRequest):
    result = hitl.confirm_action(req.action_id, req.approved)
    if not result:
        raise HTTPException(status_code=404, detail="Pending action ID not found or expired.")
    
    if req.approved:
        return {"status": "success", "message": f"Action '{result['tool']}' approved and executing.", "action": result}
    else:
        return {"status": "cancelled", "message": f"Action '{result['tool']}' rejected by user.", "action": result}
```

---

## Verification & Testing
1. **High Confidence Query (`C = 0.95`)**: `"What is the weather forecast in Tokyo today?"`
   - Decision: `EXECUTE` $\rightarrow$ Auto-completes instantly.
2. **Modifying Action**: `"Add Kyoto as my Culture Trip location"`
   - Decision: `HITL_APPROVAL` $\rightarrow$ Pauses execution, returns `action_id`, presents approval modal on UI.
3. **Low Confidence / Underspecified**: `"Add a location called school"`
   - Decision: `CLARIFICATION` $\rightarrow$ Prompts user *"Which city is 'school' located in?"*.
```
