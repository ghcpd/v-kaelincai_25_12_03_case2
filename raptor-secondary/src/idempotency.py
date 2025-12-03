import threading
from typing import Any, Dict, Optional


class IdempotencyStore:
    """
    Simple in-memory idempotency store. For production, back with a DB with
    unique constraint on idempotency_key + scope.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._store: Dict[str, Dict[str, Any]] = {}

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            return self._store.get(key)

    def put(self, key: str, value: Dict[str, Any]):
        with self._lock:
            self._store[key] = value
            return self._store[key]

    def clear(self):
        with self._lock:
            self._store.clear()
