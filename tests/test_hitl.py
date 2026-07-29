import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.confidence_evaluator import ConfidenceEvaluator
from app.core.hitl_gate import HITLGate

client = TestClient(app)


def test_confidence_evaluator_scoring():
    # 1. Clear query with action and target -> High Confidence (>= 0.75)
    score1, metrics1 = ConfidenceEvaluator.evaluate_query(
        "What fertilizer should I apply to Teff?",
        extracted_entities={"intent": "get_fertilizer", "crop": "Teff"}
    )
    assert score1 >= 0.75
    assert metrics1["is_low_confidence"] is False

    # 2. Ambiguous query -> Penalty applied
    score2, metrics2 = ConfidenceEvaluator.evaluate_query(
        "Maybe send some stuff somewhere",
        extracted_entities={}
    )
    assert score2 < 0.75
    assert metrics2["is_low_confidence"] is True


def test_hitl_gate_inspection():
    gate = HITLGate(confidence_threshold=0.75)

    # Read-only high confidence -> EXECUTE
    status1, data1 = gate.inspect_request(
        query="What is the weather for Teff in Adama?",
        tool_name="get_weather",
        arguments={"city": "Adama"},
        confidence_score=0.90
    )
    assert status1 == "EXECUTE"

    # Modifying CRUD tool -> HITL_APPROVAL
    status2, data2 = gate.inspect_request(
        query="Delete crop Teff from my field",
        tool_name="delete_crop",
        arguments={"crop_name": "Teff"},
        confidence_score=0.90
    )
    assert status2 == "HITL_APPROVAL"
    assert data2["action_id"] in gate.pending_actions

    # Missing required parameter -> CLARIFICATION
    status3, data3 = gate.inspect_request(
        query="What is the weather today?",
        tool_name="get_weather_forecast",
        arguments={},
        confidence_score=0.90
    )
    assert status3 == "CLARIFICATION"
    assert data3["clarify_id"] in gate.pending_clarifications


from app.routers.hitl import hitl_gate


def test_hitl_confirmation_and_clarification_endpoints():
    # 1. Trigger pending HITL approval via shared hitl_gate
    status, action_data = hitl_gate.inspect_request(
        query="Delete crop Teff",
        tool_name="delete_crop",
        arguments={"crop_name": "Teff"},
        confidence_score=0.90
    )
    action_id = action_data["action_id"]

    # Test GET pending
    pending_res = client.get("/api/hitl/pending")
    assert pending_res.status_code == 200
    assert action_id in pending_res.json()["pending_actions"]

    # Test POST confirm
    confirm_res = client.post(
        "/api/hitl/confirm",
        json={"action_id": action_id, "approved": True}
    )
    assert confirm_res.status_code == 200
    confirm_data = confirm_res.json()
    assert confirm_data["status"] == "success"
    assert confirm_data["action"]["approved"] is True
