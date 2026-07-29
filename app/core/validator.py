from typing import Tuple, List
from app.core.agent_models import ExecutionPlan


class ValidatorAgent:
    """VALIDATOR: Checks execution step result integrity and schema completeness."""

    async def validate(self, plan: ExecutionPlan) -> Tuple[bool, List[str]]:
        issues = []
        for step in plan.steps:
            if step.status == "failed":
                issues.append(f"Step '{step.tool_name}' failed: {step.result}")
            elif step.result is None:
                issues.append(f"Step '{step.tool_name}' returned null result")
            elif isinstance(step.result, dict) and "error" in step.result:
                issues.append(f"Step '{step.tool_name}' error: {step.result['error']}")

        return len(issues) == 0, issues
