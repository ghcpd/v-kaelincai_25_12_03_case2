from __future__ import annotations
from typing import Tuple
from .models import AppointmentStatus


ALLOWED_TRANSITIONS = {
    AppointmentStatus.INIT: {AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED, AppointmentStatus.FAILED},
    AppointmentStatus.PENDING: {AppointmentStatus.CONFIRMED, AppointmentStatus.FAILED, AppointmentStatus.CANCELLED, AppointmentStatus.EXPIRED},
    AppointmentStatus.CONFIRMED: {AppointmentStatus.CANCELLED},
    AppointmentStatus.FAILED: set(),
    AppointmentStatus.CANCELLED: set(),
    AppointmentStatus.EXPIRED: set(),
}


def can_transition(current: AppointmentStatus, target: AppointmentStatus) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())


def next_state_on_provider_feedback(current: AppointmentStatus, provider_status: str) -> AppointmentStatus:
    provider_status = provider_status.upper()
    if provider_status in {"CONFIRMED", "SUCCESS"}:
        return AppointmentStatus.CONFIRMED
    if provider_status in {"PENDING", "PROCESSING"}:
        return AppointmentStatus.PENDING
    if provider_status in {"FAILED", "ERROR", "TIMEOUT"}:
        return AppointmentStatus.FAILED
    return current
