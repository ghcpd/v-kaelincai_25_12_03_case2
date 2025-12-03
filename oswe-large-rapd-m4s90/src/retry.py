import random
import time
from typing import Callable, Any, Tuple
from .models import RetryPolicy


def _backoff(policy: RetryPolicy, attempt: int) -> float:
    delay = min(policy.base_delay_seconds * (2 ** (attempt - 1)), policy.max_delay_seconds)
    jitter = random.uniform(-policy.jitter, policy.jitter)
    return max(0.0, delay + jitter)


def retryable(policy: RetryPolicy, fn: Callable[..., Any], *args, **kwargs) -> Tuple[Any, int]:
    last_exc = None
    for attempt in range(1, policy.max_attempts + 1):
        try:
            return fn(*args, **kwargs), attempt
        except Exception as exc:
            last_exc = exc
            if attempt == policy.max_attempts:
                break
            time.sleep(_backoff(policy, attempt))
    raise last_exc
