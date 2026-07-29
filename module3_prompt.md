# Module 3 Detailed Implementation Prompt: Resilience Circuit Breaker Infrastructure

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement a **Circuit Breaker Resilience Infrastructure** for the Farmer AI System. It protects external LLM APIs, MCP tool services, and Vector Databases from cascading failures, timeouts, and outage spikes.

---

## State Machine Architecture

```
                 [ Normal Execution ]
                     CLOSED State
                          |
             (Consecutive Failures >= 3)
                          |
                          v
                     OPEN State ------------+
             (Fast-fail with Fallback)      |
                          |                 | (Request during timeout)
               (Recovery Timeout: 30s)      |
                          |                 v
                          v          [ Return Graceful ]
                   HALF_OPEN State   [ Offline Fallback ]
                          |
             +------------+------------+
             |                         |
       (Trial Succeeds)          (Trial Fails)
             |                         |
             v                         v
        CLOSED State              OPEN State
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 3: Resilience Circuit Breaker Infrastructure for the Farmer System.

### STEP 1: Circuit Breaker Engine (`circuit_breaker.py`)
Create `circuit_breaker.py` implementing the State Machine (CLOSED, OPEN, HALF_OPEN):

```python
import time
import functools
import asyncio
from typing import Callable, Any, Dict, Optional

class CircuitBreakerOpenException(Exception):
    """Raised when call is made to an OPEN circuit breaker"""
    def __init__(self, service_name: str, recovery_in: float):
        self.service_name = service_name
        self.recovery_in = recovery_in
        super().__init__(f"Circuit Breaker for '{service_name}' is OPEN. Retrying in {recovery_in:.1f}s.")

class CircuitBreaker:
    """Generic Circuit Breaker implementing CLOSED -> OPEN -> HALF_OPEN state transitions"""
    
    def __init__(self, name: str, failure_threshold: int = 3, recovery_timeout: float = 30.0, timeout: float = 5.0):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.timeout = timeout
        
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        self.failure_count = 0
        self.last_failure_time = 0.0
        self.last_state_change = time.time()

    def _set_state(self, new_state: str):
        if self.state != new_state:
            print(f"[CIRCUIT BREAKER] '{self.name}' transitioned from {self.state} -> {new_state}")
            self.state = new_state
            self.last_state_change = time.time()

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """Executes func protected by circuit breaker rules and timeouts"""
        now = time.time()

        # Check if OPEN breaker has reached recovery timeout to transition to HALF_OPEN
        if self.state == "OPEN":
            elapsed = now - self.last_failure_time
            if elapsed > self.recovery_timeout:
                self._set_state("HALF_OPEN")
            else:
                remaining = self.recovery_timeout - elapsed
                raise CircuitBreakerOpenException(self.name, remaining)

        try:
            # Execute target function with strict execution timeout
            result = await asyncio.wait_for(func(*args, **kwargs), timeout=self.timeout)

            # Success: reset state to CLOSED if in HALF_OPEN or clearing failures
            if self.state in ["HALF_OPEN", "CLOSED"]:
                self.failure_count = 0
                self._set_state("CLOSED")
            return result

        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            print(f"[CIRCUIT BREAKER] '{self.name}' failure {self.failure_count}/{self.failure_threshold}: {e}")

            if self.failure_count >= self.failure_threshold or self.state == "HALF_OPEN":
                self._set_state("OPEN")

            raise e
```

---

### STEP 2: Designated Circuit Breakers & Offline Fallbacks (`offline_fallbacks.py`)
Create `offline_fallbacks.py` to provide degraded offline responses when services fail:

```python
from typing import Dict, Any

class OfflineFallbackProvider:
    """Provides local rule-based agricultural answers when LLMs or APIs are offline"""
    
    @staticmethod
    def get_offline_crop_advice(query: str) -> str:
        """Rule-based fallback for general crop advice when LLM is unavailable"""
        query_lower = query.lower()
        
        if "teff" in query_lower:
            return (
                "OFFLINE FALLBACK ADVICE: For Teff crops, ensure well-drained soil. "
                "Apply DAP fertilizer at planting (100kg/ha) and Urea top-dressing at 35 days. "
                "(Note: AI Assistant is currently operating in offline mode)."
            )
        elif "maize" in query_lower or "corn" in query_lower:
            return (
                "OFFLINE FALLBACK ADVICE: For Maize, plant at 75cm x 25cm spacing. "
                "Keep fields clear of weeds during the first 6 weeks. "
                "(Note: AI Assistant is currently operating in offline mode)."
            )
        else:
            return (
                "OFFLINE FALLBACK ADVICE: General Agricultural Guidance: Maintain good soil organic matter, "
                "rotate crops regularly, and monitor for early signs of pests. "
                "(Note: AI Assistant is currently operating in offline mode)."
            )

    @staticmethod
    def get_offline_weather_estimate(city: str) -> Dict[str, Any]:
        """Historical average weather fallback when weather API is offline"""
        return {
            "city": city.title(),
            "condition": "Seasonal Average (Partly Cloudy)",
            "temperature": "22°C",
            "humidity": "60%",
            "wind_speed": "10 km/h",
            "note": "Historical average data - Weather service offline"
        }
```

---

### STEP 3: Decorating Core Services (`resilient_orchestrator.py`)
Instantiate circuit breakers for each service target and attach fallbacks:

```python
from circuit_breaker import CircuitBreaker, CircuitBreakerOpenException
from offline_fallbacks import OfflineFallbackProvider
from typing import Dict, Any

# Define distinct circuit breaker instances
llm_breaker = CircuitBreaker("LLMCircuitBreaker", failure_threshold=3, recovery_timeout=30.0, timeout=6.0)
mcp_breaker = CircuitBreaker("MCPToolCircuitBreaker", failure_threshold=3, recovery_timeout=30.0, timeout=5.0)
cache_breaker = CircuitBreaker("SemanticCacheCircuitBreaker", failure_threshold=2, recovery_timeout=15.0, timeout=2.0)

class ResilientOrchestrator:
    """Orchestrator with integrated circuit breaker resilience"""

    def __init__(self, agent_service, mcp_service, cache_service):
        self.agent = agent_service
        self.mcp = mcp_service
        self.cache = cache_service

    async def process_query(self, query: str) -> Dict[str, Any]:
        # 1. Semantic Cache Call protected by cache_breaker
        try:
            cached = await cache_breaker.call(self.cache.lookup, query)
            if cached and cached.get("hit"):
                return {"answer": cached["answer"], "source": "semantic_cache"}
        except (CircuitBreakerOpenException, Exception) as e:
            print(f"[RECOVERY] Cache bypassed due to: {e}")

        # 2. LLM / AI Reasoning protected by llm_breaker
        try:
            answer = await llm_breaker.call(self.agent.run, query)
            
            # Store in cache if healthy
            try:
                await cache_breaker.call(self.cache.store, query, answer)
            except Exception:
                pass

            return {"answer": answer, "source": "llm_agent"}

        except (CircuitBreakerOpenException, Exception) as e:
            print(f"[RECOVERY] LLM failed ({e}). Falling back to Offline Provider.")
            fallback_answer = OfflineFallbackProvider.get_offline_crop_advice(query)
            return {"answer": fallback_answer, "source": "offline_fallback", "degraded": True}

    async def execute_tool(self, tool_name: str, args: dict) -> Dict[str, Any]:
        # 3. External Tool / API protected by mcp_breaker
        try:
            result = await mcp_breaker.call(self.mcp.call_tool, tool_name, args)
            return result
        except (CircuitBreakerOpenException, Exception) as e:
            print(f"[RECOVERY] Tool '{tool_name}' failed ({e}). Returning historical estimate.")
            city = args.get("city", "Default")
            return OfflineFallbackProvider.get_offline_weather_estimate(city)
```

---

## Verification & Testing
1. **Normal State (CLOSED)**: All LLM, MCP, and Cache requests pass normally.
2. **Simulate LLM Downtime (Trigger 3 Failures)**:
   - `LLMCircuitBreaker` transitions to **OPEN**.
   - Subsequent calls instantly return `OfflineFallbackProvider` guidance in $<2\text{ms}$ without attempting HTTP calls to OpenAI/Mistral.
3. **Recovery Test (HALF_OPEN)**: After 30 seconds, next request executes trial call. If successful, breaker transitions back to **CLOSED**.
```
