import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.trajectory_store import TrajectoryStore
from app.services.evaluator_engine import TrajectoryEvaluator
from app.database import get_db

client = TestClient(app)


def test_trajectory_store_and_evaluator(db_session):
    # 1. Log trajectory
    plan_dict = {
        "user_query": "What is the weather in Adama?",
        "steps": [{"tool": "get_weather_forecast", "arguments": {"city": "Adama"}, "status": "completed", "result": {"temperature": "25C"}}]
    }
    trj_id = TrajectoryStore.log_trajectory(
        db=db_session,
        user_id="test_farmer_1",
        query="What is the weather in Adama?",
        plan_dict=plan_dict,
        status="completed",
        execution_time=0.45
    )
    assert trj_id.startswith("trj_")

    # 2. Save evaluation
    eval_id = TrajectoryStore.save_evaluation(
        db=db_session,
        trajectory_id=trj_id,
        task_acc=4.8,
        hallucination=0.0,
        tool_acc=1.0,
        efficiency=1.0,
        feedback="Optimal execution"
    )
    assert eval_id.startswith("evl_")

    # 3. Fetch metrics
    metrics = TrajectoryStore.get_all_metrics(db_session)
    assert len(metrics) >= 1
    item = next(m for m in metrics if m["trajectory_id"] == trj_id)
    assert item["task_accuracy"] == 4.8
    assert item["hallucination_rate"] == 0.0


@pytest.mark.asyncio
async def test_evaluator_engine_calculation(db_session):
    evaluator = TrajectoryEvaluator()
    plan_dict = {
        "steps": [{"tool": "get_weather_forecast", "arguments": {"city": "Addis Ababa"}}]
    }
    trj_id = TrajectoryStore.log_trajectory(
        db=db_session,
        user_id="test_calc_user",
        query="Check weather forecast in Addis Ababa",
        plan_dict=plan_dict,
        status="completed",
        execution_time=0.5
    )

    res = await evaluator.evaluate(
        db=db_session,
        trajectory_id=trj_id,
        query="Check weather forecast in Addis Ababa",
        answer="Sunny 22C",
        plan_dict=plan_dict
    )
    assert res["task_accuracy"] == 5.0
    assert res["hallucination_rate"] == 0.0
    assert res["tool_accuracy"] == 1.0


def test_admin_metrics_and_dashboard_api():
    # Test GET /api/admin/metrics
    metrics_res = client.get("/api/admin/metrics")
    assert metrics_res.status_code == 200
    data = metrics_res.json()
    assert "total_executions" in data
    assert "averages" in data
    assert "task_accuracy" in data["averages"]

    # Test GET /admin/dashboard
    dash_res = client.get("/admin/dashboard")
    assert dash_res.status_code == 200
    assert "Trajectory" in dash_res.text
