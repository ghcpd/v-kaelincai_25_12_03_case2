from __future__ import annotations
import uuid
from typing import Dict
from src.domain import (
    ProviderResponse,
    AppointmentStatus,
    TransientError,
    PermanentError,
    TimeoutError,
)


class MockProviderClient:
    def __init__(self):
        self.attempts: Dict[str, int] = {}
        self.pending_tokens: Dict[str, str] = {}

    def schedule(self, request, idempotency_key: str):
        scenario = getattr(request, "scenario", None) or getattr(request, "metadata", {}).get("scenario")
        attempt = self.attempts.get(idempotency_key, 0) + 1
        self.attempts[idempotency_key] = attempt

        if scenario in (None, "immediate_success", "happy_path"):
            return ProviderResponse(status=AppointmentStatus.CONFIRMED, appointment_id=str(uuid.uuid4()))

        if scenario == "transient_failure_then_success":
            if attempt == 1:
                raise TransientError("Transient failure - retry")
            return ProviderResponse(status=AppointmentStatus.CONFIRMED, appointment_id=str(uuid.uuid4()))

        if scenario == "timeout":
            raise TimeoutError("Provider timeout")

        if scenario == "pending_then_success":
            token = self.pending_tokens.get(idempotency_key)
            if not token:
                token = str(uuid.uuid4())
                self.pending_tokens[idempotency_key] = token
            return ProviderResponse(status=AppointmentStatus.PENDING, provider_token=token)

        if scenario == "partial_failure_compensate":
            return ProviderResponse(status=AppointmentStatus.COMPENSATING)

        if scenario == "permanent_failure":
            raise PermanentError("Permanent failure")

        if scenario == "always_fail":
            raise TransientError("Always failing")

        # default
        return ProviderResponse(status=AppointmentStatus.CONFIRMED, appointment_id=str(uuid.uuid4()))

    def poll(self, token: str):
        # For simplicity, always confirm pending tokens
        if token in self.pending_tokens.values():
            return ProviderResponse(status=AppointmentStatus.CONFIRMED, appointment_id=str(uuid.uuid4()))
        return ProviderResponse(status=AppointmentStatus.FAILED)
