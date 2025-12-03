from __future__ import annotations
from typing import Dict, Any
from dataclasses import dataclass
from src.models import AppointmentStatus, ProviderResponse


@dataclass
class FakeProvider:
    mode: str = "immediate_success"
    call_count: int = 0

    def book(self, appointment) -> ProviderResponse:
        self.call_count += 1
        if self.mode == "immediate_success":
            return ProviderResponse(status=AppointmentStatus.CONFIRMED, payload={"provider_status": "CONFIRMED"})
        if self.mode == "pending_then_success":
            if self.call_count == 1:
                return ProviderResponse(status=AppointmentStatus.PENDING, payload={"provider_status": "PENDING"}, retry_after=0.01)
            return ProviderResponse(status=AppointmentStatus.CONFIRMED, payload={"provider_status": "CONFIRMED"})
        if self.mode == "always_fail":
            return ProviderResponse(status=AppointmentStatus.FAILED, payload={"provider_status": "FAILED"})
        if self.mode == "timeout":
            raise TimeoutError("provider timeout")
        return ProviderResponse(status=AppointmentStatus.FAILED, payload={"provider_status": "UNKNOWN"})
