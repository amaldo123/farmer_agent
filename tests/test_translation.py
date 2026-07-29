import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.base_agent import BaseAgent
from app.services.translation_service import TranslationService, PROTECTED_AGRI_TERMS

client = TestClient(app)


def test_base_agent_initialization():
    agent = BaseAgent()
    assert agent.system_prompt is not None
    assert "Agricultural & Farming Assistant" in agent.system_prompt


@pytest.mark.asyncio
async def test_agricultural_term_protection():
    agent = BaseAgent()
    service = TranslationService(agent)

    sample_text = "Apply DAP and Urea to Teff crops when pH is 6.5"
    protected_text, placeholders = service.protect_terms(sample_text)

    # Check placeholders exist in protected_text
    assert "DAP" not in protected_text or placeholders
    assert len(placeholders) >= 3

    # Restore terms
    restored = service.restore_terms(protected_text, placeholders)
    assert restored == sample_text


@pytest.mark.asyncio
async def test_translation_service_english_passthrough():
    agent = BaseAgent()
    service = TranslationService(agent)

    prompt = "What is the best fertilizer for Teff?"
    english_query = await service.translate_to_english(prompt, "en")
    assert english_query == prompt

    response = await service.translate_from_english("Use DAP fertilizer.", "en")
    assert response == "Use DAP fertilizer."


def test_chat_endpoint_english():
    response = client.post(
        "/api/farmer/chat",
        json={"query": "What is the best timing for applying Urea to Maize?", "language": "en"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "en"
    assert data["original_query"] == "What is the best timing for applying Urea to Maize?"
    assert "Maize" in data["english_query"] or "Urea" in data["english_query"]
    assert len(data["final_answer"]) > 0


def test_chat_endpoint_amharic():
    response = client.post(
        "/api/farmer/chat",
        json={"query": "የጤፍ ማዳበሪያ DAP አጠቃቀም እንዴት ነው?", "language": "am"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "am"
    assert data["original_query"] == "የጤፍ ማዳበሪያ DAP አጠቃቀም እንዴት ነው?"
    assert len(data["final_answer"]) > 0


def test_chat_endpoint_afan_oromo():
    response = client.post(
        "/api/farmer/chat",
        json={"query": "Waa'ee xaa'oo NPK boqqolloon kenne mee naaf ibsi", "language": "om"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "om"
    assert len(data["final_answer"]) > 0


def test_chat_endpoint_empty_query():
    response = client.post(
        "/api/farmer/chat",
        json={"query": "   ", "language": "en"}
    )
    assert response.status_code == 400
    assert "cannot be empty" in response.json()["detail"].lower()
