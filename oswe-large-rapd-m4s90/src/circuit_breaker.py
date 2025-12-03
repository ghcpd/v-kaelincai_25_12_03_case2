from __future__ import annotations
import time
from dataclasses import dataclass
from .models import CircuitBreakerConfig


class CircuitBreakerOpen(Exception):
    pass


@dataclass
class CircuitBreakerState:
    failures: int = 0
    opened_at: float = 0.0


class CircuitBreaker:
    def __init__(self, config: CircuitBreakerConfig):
        self.config = config
        self.state = CircuitBreakerState()

    def _is_open(self) -> bool:
        if self.state.failures < self.config.failure_threshold:
            return False
        elapsed = time.time() - self.state.opened_at
        return elapsed < self.config.recovery_timeout_seconds

    def _half_open(self) -> bool:
        if self.state.failures < self.config.failure_threshold:
            return False
        elapsed = time.time() - self.state.opened_at
        return elapsed >= self.config.recovery_timeout_seconds

    def call(self, fn, *args, **kwargs):
        if self._is_open():
            raise CircuitBreakerOpen("circuit open")
        try:
            result = fn(*args, **kwargs)
            # success: reset
            self.state.failures = 0
            return result
        except Exception:
            if self._half_open():
                # allow update
                self.state.failures = 1
                self.state.opened_at = time.time()
            else:
                self.state.failures += 1
                if self.state.failures >= self.config.failure_threshold:
                    self.state.opened_at = time.time()
            raise
