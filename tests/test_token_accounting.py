import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.token_tracker import TokenTracker
from app.core.quota_enforcer import QuotaEnforcer, QuotaExceededException
from app.models.token_usage import UserTokenUsage

client = TestClient(app)


def test_token_cost_calculation():
    # mistral-small-latest: $0.10 / M prompt, $0.30 / M completion
    cost = TokenTracker.calculate_cost("mistral-small-latest", prompt_tokens=1000, completion_tokens=1000)
    assert cost > 0.0
    assert pytest.approx(cost, abs=1e-5) == 0.0004

    # gpt-4o: $2.50 / M prompt, $10.00 / M completion
    cost_gpt4 = TokenTracker.calculate_cost("gpt-4o", prompt_tokens=1_000_000, completion_tokens=1_000_000)
    assert pytest.approx(cost_gpt4, abs=1e-3) == 12.50


def test_token_tracker_record_and_get(db_session):
    user_id = "test_user_quota_1"
    res1 = TokenTracker.record_usage(db_session, user_id, "mistral-small-latest", 100, 200)
    assert res1["prompt_tokens"] == 100
    assert res1["completion_tokens"] == 200
    assert res1["total_tokens"] == 300
    assert res1["request_count"] == 1

    # Record second request
    res2 = TokenTracker.record_usage(db_session, user_id, "mistral-small-latest", 200, 300)
    assert res2["total_tokens"] == 800
    assert res2["request_count"] == 2

    # Fetch daily usage
    daily = TokenTracker.get_user_daily_usage(db_session, user_id)
    assert daily["total_tokens"] == 800


def test_quota_enforcer(db_session):
    user_id = "test_quota_user_2"
    # Under quota
    QuotaEnforcer.check_quota(db_session, user_id, tier="standard_farmer")

    # Record massive usage exceeding 50,000 tokens
    TokenTracker.record_usage(db_session, user_id, "mistral-small-latest", 30000, 30000)

    # Quota check should now raise QuotaExceededException
    with pytest.raises(QuotaExceededException) as exc_info:
        QuotaEnforcer.check_quota(db_session, user_id, tier="standard_farmer")
    assert exc_info.value.limit == 50000
    assert exc_info.value.current == 60000


def test_admin_metrics_token_analytics():
    res = client.get("/api/admin/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "token_analytics" in data
    assert "total_tokens_consumed" in data["token_analytics"]
    assert "total_cost_usd" in data["token_analytics"]
