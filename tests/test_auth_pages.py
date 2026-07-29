import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_login_and_dashboard_pages():
    login_res = client.get("/login")
    assert login_res.status_code == 200
    assert "FarmLine Portal" in login_res.text

    dash_res = client.get("/dashboard")
    assert dash_res.status_code == 200
    assert "Farmer Dashboard" in dash_res.text


def test_unauthenticated_personal_query_guidance():
    # Query asking for personal context without farmer_id
    res = client.post(
        "/api/farmer/chat",
        json={"query": "List of my crops and my field soil history", "language": "en", "bypass_hitl": True}
    )
    assert res.status_code == 200
    data = res.json()
    assert "login.html" in data["final_answer"]
    assert "dashboard.html" in data["final_answer"]
