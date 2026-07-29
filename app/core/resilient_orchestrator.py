from typing import Dict, Any, Optional, Callable
from app.core.circuit_breaker import CircuitBreaker, CircuitBreakerOpenException
from app.services.offline_fallbacks import OfflineFallbackProvider

# Define distinct circuit breaker instances
llm_breaker = CircuitBreaker("LLMCircuitBreaker", failure_threshold=3, recovery_timeout=30.0, timeout=6.0)
mcp_breaker = CircuitBreaker("MCPToolCircuitBreaker", failure_threshold=3, recovery_timeout=30.0, timeout=5.0)
cache_breaker = CircuitBreaker("SemanticCacheCircuitBreaker", failure_threshold=2, recovery_timeout=15.0, timeout=2.0)


class ResilientOrchestrator:
    """Orchestrator with integrated circuit breaker resilience."""

    def __init__(self, agent_service, cache_service=None, mcp_service=None):
        self.agent = agent_service
        self.cache = cache_service
        self.mcp = mcp_service

    async def process_query(self, query: str, context_prompt: Optional[str] = None) -> Dict[str, Any]:
        # 1. Semantic Cache Call protected by cache_breaker
        if self.cache:
            try:
                cached = await cache_breaker.call(self.cache.lookup, query)
                if cached and cached.get("hit"):
                    return {
                        "answer": cached["answer"],
                        "source": "semantic_cache",
                        "cached": True,
                        "similarity_score": cached.get("similarity"),
                        "degraded": False
                    }
            except (CircuitBreakerOpenException, Exception) as e:
                print(f"[RECOVERY] Cache bypassed due to: {e}")

        # 2. LLM / AI Reasoning protected by llm_breaker
        try:
            answer = await llm_breaker.call(self.agent.run, query, context_prompt=context_prompt)

            # Store in cache if healthy and cache available
            if self.cache:
                try:
                    await cache_breaker.call(self.cache.store, query, answer)
                except Exception:
                    pass

            return {
                "answer": answer,
                "source": "llm_agent",
                "cached": False,
                "similarity_score": None,
                "degraded": False
            }

        except (CircuitBreakerOpenException, Exception) as e:
            print(f"[RECOVERY] LLM failed ({e}). Falling back to Offline Provider.")
            fallback_answer = OfflineFallbackProvider.get_offline_crop_advice(query)
            return {
                "answer": fallback_answer,
                "source": "offline_fallback",
                "cached": False,
                "similarity_score": None,
                "degraded": True
            }

    async def execute_tool(self, tool_func: Callable, *args, **kwargs) -> Dict[str, Any]:
        # 3. External Tool / API protected by mcp_breaker
        try:
            result = await mcp_breaker.call(tool_func, *args, **kwargs)
            return {"result": result, "degraded": False}
        except (CircuitBreakerOpenException, Exception) as e:
            print(f"[RECOVERY] Tool execution failed ({e}). Returning historical estimate.")
            city = kwargs.get("city", "Default")
            estimate = OfflineFallbackProvider.get_offline_weather_estimate(city)
            return {"result": estimate, "degraded": True}
