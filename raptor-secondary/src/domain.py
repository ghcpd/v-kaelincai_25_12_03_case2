from __future__ import annotations
import uuid
import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Dict, Any


class AppointmentStatus(str, Enum):
    INIT = "INIT"
    IN_PROGRESS = "IN_PROGRESS"
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    COMPENSATING = "COMPENSATING"
    COMPENSATED = "COMPENSATED"


@dataclass
class AppointmentRequest:
    patient_id: str
    provider_id: str
    timeslot: str  # ISO8601
    reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    scenario: Optional[str] = None  # for mocks/testing

    def with_scenario(self, scenario: str) -> "AppointmentRequest":
        self.scenario = scenario
        return self


@dataclass
class Appointment:
    appointment_id: str
    status: AppointmentStatus
    patient_id: str
    provider_id: str
    timeslot: str
    reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: dt.datetime = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    updated_at: dt.datetime = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    version: int = 0

    def transition(self, new_status: AppointmentStatus):
        self.status = new_status
        self.updated_at = dt.datetime.now(dt.timezone.utc)
        self.version += 1


@dataclass
class ProviderResponse:
    status: AppointmentStatus
    appointment_id: Optional[str] = None
    provider_token: Optional[str] = None
    message: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


class TransientError(Exception):
    pass


class PermanentError(Exception):
    pass


class TimeoutError(Exception):
    pass


class CompensationRequired(Exception):
    pass


def new_appointment(request: AppointmentRequest) -> Appointment:
    return Appointment(
        appointment_id=str(uuid.uuid4()),
        status=AppointmentStatus.INIT,
        patient_id=request.patient_id,
        provider_id=request.provider_id,
        timeslot=request.timeslot,
        reason=request.reason,
        metadata=request.metadata.copy(),
    )
