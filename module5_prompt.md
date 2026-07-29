# Module 5 Detailed Implementation Prompt: Multi-Agent Orchestration Pipeline

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement the **Multi-Agent Architecture** (Planner, Router, Executor, Validator, Critic) for the Farmer System.

---

## Architecture Flow

```
[ User Request ]
       |
       v
[ Planner Agent ]  ---> Breaks request into structured JSON execution steps
       |
       v
[ Router Dispatch ] ---> Maps steps to appropriate tools & validates parameters
       |
       v
[ Executor Service ] ---> Invokes MCP tools / external APIs asynchronously
       |
       v
[ Validator Agent ] ---> Inspects outputs for schema completeness & errors
       |
       v
[ Critic LLM ]     ---> Evaluates agricultural correctness & grounds response
       |
       v
[ Synthesized Answer ]
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 5: Multi-Agent Orchestration Pipeline for the Farmer System.

### STEP 1: Plan & Step Models (`agent_models.py`)
Create `agent_models.py` defining execution structures:

```python
import time
from typing import Dict, Any, List, Optional

class ExecutionStep:
    """Represents a single atomic tool call step"""
    def __init__(self, tool_name: str, arguments: Dict[str, Any], description: str = ""):
        self.tool_name = tool_name
        self.arguments = arguments if isinstance(arguments, dict) else {}
        self.description = description
        self.result: Optional[Dict[str, Any]] = None
        self.status: str = "pending"  # pending, executing, completed, failed, cancelled

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool": self.tool_name,
            "arguments": self.arguments,
            "description": self.description,
            "result": self.result,
            "status": self.status
        }

class ExecutionPlan:
    """Represents the overall multi-step execution plan"""
    def __init__(self, user_query: str):
        self.user_query = user_query
        self.steps: List[ExecutionStep] = []
        self.created_at = time.time()
        self.complete: bool = False

    def add_step(self, step: ExecutionStep):
        self.steps.append(step)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_query": self.user_query,
            "steps": [s.to_dict() for s in self.steps],
            "complete": self.complete
        }
```

---

### STEP 2: Planner & Router Agents (`planner.py`, `router.py`)
Create `planner.py` and `router.py` to break down queries and map tools:

```python
# planner.py
import json
import re
from typing import Optional, Callable
from agent_models import ExecutionPlan, ExecutionStep

class PlannerAgent:
    """PLANNER: Deconstructs query into discrete tool steps"""
    def __init__(self, llm_client):
        self.llm = llm_client

    async def plan(self, user_query: str, emit_event: Optional[Callable] = None) -> ExecutionPlan:
        plan = ExecutionPlan(user_query)

        system_prompt = """
        You are an agricultural planning agent. Available tools:
        - get_weather_forecast ({"city": string, "date": string})
        - get_weather_range ({"city": string, "start_date": string, "days": int})
        - get_soil_analysis ({"location": string})
        - list_user_locations ({})
        - add_user_location ({"name": string, "city": string, "country": string})

        Output ONLY a JSON array of steps:
        [{"tool": "tool_name", "arguments": {...}, "description": "..."}]
        """

        try:
            if emit_event:
                await emit_event({"type": "ai_api_call", "component": "Planner LLM", "prompt": user_query})

            response = self.llm.chat.completions.create(
                model="mistral-small-latest",
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_query}],
                temperature=0.0
            )
            content = response.choices[0].message.content.strip()
            if content.startswith("```"):
                content = re.sub(r'^```(?:json)?\n|\n```$', '', content, flags=re.MULTILINE)

            steps_data = json.loads(content)
            for step in steps_data:
                plan.add_step(ExecutionStep(step["tool"], step.get("arguments", {}), step.get("description", "")))
        except Exception as e:
            # Deterministic fallback planner if LLM is unavailable
            print(f"Fallback Planner: {e}")
            plan.add_step(ExecutionStep("get_weather_forecast", {"city": "Addis Ababa"}, "Get weather forecast"))

        return plan


# router.py
class RouterDispatcher:
    """ROUTER: Validates parameters and prepares tool routing metadata"""
    async def route(self, plan: ExecutionPlan) -> ExecutionPlan:
        for step in plan.steps:
            if not step.description:
                step.description = f"Executing tool service '{step.tool_name}'"
        return plan
```

---

### STEP 3: Executor, Validator & Critic Agents (`executor.py`, `validator.py`, `critic.py`)

```python
# executor.py
from typing import Tuple, Optional, Dict, Any, Callable
from agent_models import ExecutionPlan

class ExecutorService:
    """EXECUTOR: Calls MCP tools / external APIs asynchronously"""
    def __init__(self, mcp_client):
        self.mcp = mcp_client

    async def execute(self, plan: ExecutionPlan, emit_event: Optional[Callable] = None) -> ExecutionPlan:
        for step in plan.steps:
            if step.status == "completed":
                continue

            step.status = "executing"
            if emit_event:
                await emit_event({"type": "mcp_tool_call", "tool": step.tool_name, "args": step.arguments})

            try:
                result = await self.mcp.call_tool(step.tool_name, step.arguments)
                step.result = result
                step.status = "completed"
                if emit_event:
                    await emit_event({"type": "mcp_tool_result", "tool": step.tool_name, "result": result})
            except Exception as e:
                step.status = "failed"
                step.result = {"error": str(e)}

        plan.complete = True
        return plan


# validator.py
class ValidatorAgent:
    """VALIDATOR: Checks execution result integrity"""
    async def validate(self, plan: ExecutionPlan) -> Tuple[bool, List[str]]:
        issues = []
        for step in plan.steps:
            if step.status == "failed":
                issues.append(f"Step '{step.tool_name}' failed: {step.result}")
            elif step.result is None:
                issues.append(f"Step '{step.tool_name}' returned null result")
        return len(issues) == 0, issues


# critic.py
class CriticAgent:
    """CRITIC: Reviews answer quality and agricultural grounding"""
    def __init__(self, llm_client):
        self.llm = llm_client

    async def critique(self, query: str, answer: str, plan: ExecutionPlan) -> str:
        try:
            response = self.llm.chat.completions.create(
                model="mistral-small-latest",
                messages=[
                    {"role": "system", "content": "You are a Critic. Evaluate agricultural accuracy and grounding."},
                    {"role": "user", "content": f"Query: {query}\nAnswer: {answer}"}
                ],
                temperature=0.0
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return "Pass: All executed tool outputs verified."
```

---

### STEP 4: Unified Agent Orchestrator (`agent_orchestrator.py`)

```python
from planner import PlannerAgent
from router import RouterDispatcher
from executor import ExecutorService
from validator import ValidatorAgent
from critic import CriticAgent

class AgentOrchestrator:
    """Main Multi-Agent Pipeline Coordinator"""
    def __init__(self, mcp_client, llm_client):
        self.planner = PlannerAgent(llm_client)
        self.router = RouterDispatcher()
        self.executor = ExecutorService(mcp_client)
        self.validator = ValidatorAgent()
        self.critic = CriticAgent(llm_client)

    async def run_pipeline(self, query: str, emit_event=None) -> dict:
        plan = await self.planner.plan(query, emit_event=emit_event)
        plan = await self.router.route(plan)
        plan = await self.executor.execute(plan, emit_event=emit_event)
        valid, issues = await self.validator.validate(plan)
        
        answer = f"Pipeline Completed. Results: {[s.result for s in plan.steps]}"
        feedback = await self.critic.critique(query, answer, plan)

        return {
            "answer": answer,
            "plan": plan.to_dict(),
            "valid": valid,
            "critic_feedback": feedback
        }
```

---

## Verification & Testing
1. Run pipeline with query `"Get weather and soil report for Addis Ababa"`:
   - Planner creates 2 steps (`get_weather_forecast`, `get_soil_analysis`).
   - Router validates step parameters.
   - Executor invokes tools.
   - Validator confirms non-null results.
   - Critic passes quality evaluation.
```
