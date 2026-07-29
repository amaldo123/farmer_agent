import time
import asyncio
import inspect
from typing import Callable, Any, Optional


class CircuitBreakerOpenException(Exception):
    """Raised when call is made to an OPEN circuit breaker."""

    def __init__(self, service_name: str, recovery_in: float):
        self.service_name = service_name
        self.recovery_in = recovery_in
        super().__init__(f"Circuit Breaker for '{service_name}' is OPEN. Retrying in {recovery_in:.1f}s.")


class CircuitBreaker:
    """Generic Circuit Breaker implementing CLOSED -> OPEN -> HALF_OPEN state transitions."""

    def __init__(
        self,
        name: str,
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
        timeout: float = 5.0
    ):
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
        """Executes func protected by circuit breaker rules and timeouts."""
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
            # Prepare execution (handling both async and sync functions)
            if inspect.iscoroutinefunction(func):
                coro = func(*args, **kwargs)
            else:
                res = func(*args, **kwargs)
                if inspect.isawaitable(res):
                    coro = res
                else:
                    async def _sync_wrapper():
                        return res
                    coro = _sync_wrapper()

            result = await asyncio.wait_for(coro, timeout=self.timeout)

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
