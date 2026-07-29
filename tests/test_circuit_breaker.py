import time
import pytest
import asyncio
from app.core.circuit_breaker import CircuitBreaker, CircuitBreakerOpenException
from app.services.offline_fallbacks import OfflineFallbackProvider
from app.core.resilient_orchestrator import ResilientOrchestrator


@pytest.mark.asyncio
async def test_circuit_breaker_state_transitions():
    breaker = CircuitBreaker("TestBreaker", failure_threshold=2, recovery_timeout=0.2, timeout=0.1)
    assert breaker.state == "CLOSED"

    async def failing_func():
        raise ValueError("Simulated external failure")

    # Failure 1
    with pytest.raises(ValueError):
        await breaker.call(failing_func)
    assert breaker.state == "CLOSED"
    assert breaker.failure_count == 1

    # Failure 2 -> Breaker trips to OPEN
    with pytest.raises(ValueError):
        await breaker.call(failing_func)
    assert breaker.state == "OPEN"

    # Fast-fail while OPEN -> raises CircuitBreakerOpenException
    with pytest.raises(CircuitBreakerOpenException):
        await breaker.call(failing_func)

    # Wait for recovery timeout -> HALF_OPEN trial
    await asyncio.sleep(0.25)

    async def success_func():
        return "Success"

    result = await breaker.call(success_func)
    assert result == "Success"
    assert breaker.state == "CLOSED"
    assert breaker.failure_count == 0


def test_offline_fallback_provider():
    teff_advice = OfflineFallbackProvider.get_offline_crop_advice("What fertilizer for Teff?")
    assert "DAP fertilizer" in teff_advice
    assert "offline mode" in teff_advice

    maize_advice = OfflineFallbackProvider.get_offline_crop_advice("How to grow Maize?")
    assert "75cm x 25cm" in maize_advice

    weather_est = OfflineFallbackProvider.get_offline_weather_estimate("Adama")
    assert weather_est["city"] == "Adama"
    assert weather_est["temperature"] == 22.0
    assert "offline" in weather_est["note"].lower()


@pytest.mark.asyncio
async def test_resilient_orchestrator_fallback():
    class FailingAgent:
        async def run(self, prompt: str, context_prompt: str = None):
            raise RuntimeError("API Outage")

    failing_agent = FailingAgent()
    orchestrator = ResilientOrchestrator(agent_service=failing_agent)

    # Calling process_query when LLM fails should gracefully return degraded fallback response
    res = await orchestrator.process_query("What should I plant for Teff?")
    assert res["degraded"] is True
    assert res["source"] == "offline_fallback"
    assert "DAP fertilizer" in res["answer"]
