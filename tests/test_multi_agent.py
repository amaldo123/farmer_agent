import pytest
from app.core.agent_models import ExecutionPlan, ExecutionStep
from app.core.planner import PlannerAgent
from app.core.router import RouterDispatcher
from app.core.executor import ExecutorService
from app.core.validator import ValidatorAgent
from app.core.critic import CriticAgent
from app.core.agent_orchestrator import AgentOrchestrator


@pytest.mark.asyncio
async def test_planner_agent_keyword_fallback():
    planner = PlannerAgent()
    plan = await planner.plan("Get weather and soil report for Teff in Adama")

    assert len(plan.steps) >= 2
    tool_names = [s.tool_name for s in plan.steps]
    assert "get_weather_forecast" in tool_names
    assert "get_soil_analysis" in tool_names


@pytest.mark.asyncio
async def test_router_dispatcher():
    router = RouterDispatcher()
    plan = ExecutionPlan("Check weather")
    plan.add_step(ExecutionStep("get_weather_forecast", {}))

    routed_plan = await router.route(plan)
    assert routed_plan.steps[0].arguments["city"] == "Addis Ababa"
    assert "Executing tool service" in routed_plan.steps[0].description


@pytest.mark.asyncio
async def test_executor_service():
    executor = ExecutorService()
    plan = ExecutionPlan("Soil test for Field A")
    plan.add_step(ExecutionStep("get_soil_analysis", {"location": "Field A"}))

    executed_plan = await executor.execute(plan)
    assert executed_plan.complete is True
    assert executed_plan.steps[0].status == "completed"
    assert executed_plan.steps[0].result["soil_type"] == "Clay Loam"
    assert executed_plan.steps[0].result["ph_level"] == 6.5


@pytest.mark.asyncio
async def test_validator_and_critic():
    validator = ValidatorAgent()
    critic = CriticAgent()

    plan = ExecutionPlan("Soil test")
    step = ExecutionStep("get_soil_analysis", {})
    step.status = "completed"
    step.result = {"soil_type": "Clay Loam"}
    plan.add_step(step)

    valid, issues = await validator.validate(plan)
    assert valid is True
    assert len(issues) == 0

    feedback = await critic.critique("Soil test", "Clay loam identified", plan)
    assert "Pass" in feedback


@pytest.mark.asyncio
async def test_full_agent_orchestrator_pipeline():
    orchestrator = AgentOrchestrator()
    result = await orchestrator.run_pipeline("What is the weather and soil status for Teff in Adama?")

    assert result["valid"] is True
    assert "plan" in result
    assert len(result["plan"]["steps"]) >= 2
    assert "critic_feedback" in result
    assert "Adama" in result["answer"]
