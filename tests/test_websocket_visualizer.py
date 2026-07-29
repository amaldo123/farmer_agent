import json
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_websocket_orchestrator_endpoint():
    with client.websocket_connect("/ws/orchestrator") as websocket:
        # Send query payload
        websocket.send_text(json.dumps({"action": "ask", "query": "What is the weather in Adama?"}))

        # Receive events
        events = []
        for _ in range(15):
            try:
                data = websocket.receive_text()
                parsed = json.loads(data)
                events.append(parsed)
                if parsed.get("type") == "pipeline_completed":
                    break
            except Exception:
                break

        # Verify node_discovered events received
        node_events = [e for e in events if e.get("type") == "node_discovered"]
        assert len(node_events) >= 1
        assert any(e["node_id"] == "planner" for e in node_events)

        # Verify pipeline completion event received
        completed_events = [e for e in events if e.get("type") == "pipeline_completed"]
        assert len(completed_events) >= 1
        assert "answer" in completed_events[0]
