from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Dict, Any


class AppointmentStatus(str, Enum):
    INIT = "INIT"
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


@dataclass
class Appointment:
    appointment_id: str
    user_id: str
    provider_id: str
    slot_start: datetime
    slot_end: datetime
    status: AppointmentStatus = AppointmentStatus.INIT
    idempotency_key: Optional[str] = None
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def mark(self, status: AppointmentStatus):
        self.status = status
        self.updated_at = datetime.utcnow()


@dataclass
class OutboxMessage:
    message_id: str
    appointment_id: str
    event_type: str
    payload: Dict[str, Any]
    created_at: datetime = field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None


@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay_seconds: float = 0.1
    max_delay_seconds: float = 2.0
    jitter: float = 0.05


@dataclass
class CircuitBreakerConfig:
    failure_threshold: int = 3
    recovery_timeout_seconds: int = 30


@dataclass
class ProviderResponse:
    status: AppointmentStatus
    payload: Dict[str, Any]
    retry_after: Optional[float] = None
