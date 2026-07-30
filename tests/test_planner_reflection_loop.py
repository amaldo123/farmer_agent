import pytest
from app.core.agent_models import ExecutionPlan, ExecutionStep
from app.core.planner import PlannerAgent
from app.core.agent_orchestrator import AgentOrchestrator


@pytest.mark.asyncio
async def test_planner_evaluate_completion_default():
    planner = PlannerAgent()
    plan = ExecutionPlan("Check weather forecast")
    step = ExecutionStep("get_weather_forecast", {"city": "Addis Ababa"})
    step.status = "completed"
    step.result = {"city": "Addis Ababa", "temperature": "22C"}
    plan.add_step(step)

    res = await planner.evaluate_completion("Check weather forecast", plan)
    assert res["is_complete"] is True
    assert "next_steps" in res
    assert isinstance(res["next_steps"], list)


@pytest.mark.asyncio
async def test_orchestrator_reflection_loop_execution():
    orchestrator = AgentOrchestrator()
    res = await orchestrator.run_pipeline("Get weather and soil report for Teff in Adama")

    assert "answer" in res
    assert res["valid"] is True
    assert "trace_logs" in res
    assert len(res["plan"]["steps"]) >= 2
