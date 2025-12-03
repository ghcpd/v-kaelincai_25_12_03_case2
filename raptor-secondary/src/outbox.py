import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List


class OutboxStatus(str, Enum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


@dataclass
class OutboxEvent:
    event_id: str
    event_type: str
    payload: Dict[str, Any]
    status: OutboxStatus = OutboxStatus.PENDING
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def mark_sent(self):
        self.status = OutboxStatus.SENT
        self.updated_at = time.time()

    def mark_failed(self):
        self.status = OutboxStatus.FAILED
        self.updated_at = time.time()


class Outbox:
    def __init__(self):
        self._events: List[OutboxEvent] = []

    def add(self, event_type: str, payload: Dict[str, Any]) -> OutboxEvent:
        event = OutboxEvent(event_id=str(uuid.uuid4()), event_type=event_type, payload=payload)
        self._events.append(event)
        return event

    def list(self) -> List[OutboxEvent]:
        return list(self._events)

    def clear(self):
        self._events.clear()
