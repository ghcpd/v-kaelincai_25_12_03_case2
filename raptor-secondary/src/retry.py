import time
from typing import Callable, Type, Tuple


def retry_with_backoff(func: Callable, *, max_attempts: int = 3, backoff_base: float = 0.05, backoff_factor: float = 2.0,
                       retry_on: Tuple[Type[BaseException], ...] = (Exception,), sleep: Callable[[float], None] = time.sleep):
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            return func(attempt=attempt)
        except retry_on as exc:  # type: ignore
            last_exc = exc
            if attempt == max_attempts:
                raise
            delay = backoff_base * (backoff_factor ** (attempt - 1))
            sleep(delay)
    if last_exc:
        raise last_exc
