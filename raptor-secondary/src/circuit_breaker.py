import time
from enum import Enum
from typing import Callable


class BreakerState(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreaker:
    def __init__(self, *, failure_threshold: int = 3, recovery_timeout: float = 1.0, success_threshold: int = 1, time_func: Callable[[], float] = time.time):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold
        self.time_func = time_func
        self.state = BreakerState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.open_since: float | None = None

    def allow_request(self) -> bool:
        if self.state == BreakerState.OPEN:
            if self.open_since is not None and self.time_func() - self.open_since >= self.recovery_timeout:
                self.state = BreakerState.HALF_OPEN
                self.failure_count = 0
                self.success_count = 0
            else:
                return False
        return True

    def record_success(self):
        if self.state in (BreakerState.HALF_OPEN, BreakerState.OPEN):
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self.state = BreakerState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                self.open_since = None
        else:
            # closed
            self.failure_count = 0

    def record_failure(self):
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = BreakerState.OPEN
            self.open_since = self.time_func()


class CircuitOpenError(Exception):
    pass


def guard_breaker(breaker: CircuitBreaker, func: Callable, *, on_failure: Callable | None = None):
    if not breaker.allow_request():
        raise CircuitOpenError("Circuit is open")
    try:
        result = func()
    except Exception:
        breaker.record_failure()
        if on_failure:
            on_failure()
        raise
    else:
        breaker.record_success()
        return result
