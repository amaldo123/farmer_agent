import pytest
from app.core.planner import PlannerAgent
from app.core.executor import ExecutorService
from app.core.hitl_gate import HITLGate


@pytest.mark.asyncio
async def test_planner_multi_loop_decomposition():
    planner = PlannerAgent()
    query = "Add 2.5 ha Teff crop, update Maize growth stage to Flowering, and list my crops"
    plan = await planner.plan(query)

    assert len(plan.steps) >= 3
    tool_names = [step.tool_name for step in plan.steps]
    assert "add_crop" in tool_names
    assert "update_crop" in tool_names
    assert "get_crop_list" in tool_names


@pytest.mark.asyncio
async def test_executor_multi_loop_execution():
    executor = ExecutorService()
    planner = PlannerAgent()
    query = "Add Teff crop and update Maize growth stage"
    plan = await planner.plan(query)

    executed_plan = await executor.execute(plan)
    assert executed_plan.complete is True
    for step in executed_plan.steps:
        assert step.status == "completed"
        assert "status" in step.result and step.result["status"] == "success"


def test_descriptive_hitl_confirmation_prompts():
    hitl = HITLGate(confidence_threshold=0.75)

    # Test Delete Crop Descriptive Prompt
    status, payload = hitl.inspect_request(
        query="Delete my Teff crop record",
        tool_name="delete_crop",
        arguments={"crop_name": "Teff", "crop_id": 3}
    )
    assert status == "HITL_APPROVAL"
    assert "CONFIRMATION REQUIRED" in payload["reason"]
    assert "PERMANENTLY DELETE crop record 'Teff'" in payload["reason"]

    # Test Location Update Descriptive Prompt
    status_loc, payload_loc = hitl.inspect_request(
        query="Update my farm field location",
        tool_name="update_location_info",
        arguments={"region": "Amhara", "city_or_woreda": "Bahir Dar"}
    )
    assert status_loc == "HITL_APPROVAL"
    assert "Region 'Amhara', Woreda 'Bahir Dar'" in payload_loc["reason"]


def test_missing_parameter_clarification_gate():
    hitl = HITLGate(confidence_threshold=0.75)

    # Missing crop_name on add_crop tool
    status, payload = hitl.inspect_request(
        query="Add a crop to my field",
        tool_name="add_crop",
        arguments={}
    )
    assert status == "CLARIFICATION"
    assert payload["missing_param"] == "crop_name"
    assert "Which crop would you like to add" in payload["prompt"]
