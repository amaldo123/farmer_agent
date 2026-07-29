import time
from typing import Dict, Any, List, Optional


class ExecutionStep:
    """Represents a single atomic tool call step."""

    def __init__(self, tool_name: str, arguments: Optional[Dict[str, Any]] = None, description: str = ""):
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
    """Represents the overall multi-step execution plan."""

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
