from __future__ import annotations
import dataclasses
from typing import Callable, Dict, Any

from .domain import (
    AppointmentRequest,
    AppointmentStatus,
    new_appointment,
    TransientError,
    PermanentError,
    TimeoutError,
    CompensationRequired,
)
from .idempotency import IdempotencyStore
from .outbox import Outbox
from .retry import retry_with_backoff
from .circuit_breaker import CircuitBreaker, guard_breaker, CircuitOpenError
from .logging_utils import log_event


class AppointmentService:
    def __init__(self, *, provider_client, idempotency_store: IdempotencyStore, outbox: Outbox, breaker: CircuitBreaker, logger: Callable[[str], None]):
        self.provider_client = provider_client
        self.idempotency_store = idempotency_store
        self.outbox = outbox
        self.breaker = breaker
        self.logger = logger
        self.metrics: Dict[str, Any] = {
            "retries": 0,
            "idempotent_hits": 0,
            "timeouts": 0,
            "circuit_open": 0,
            "compensations": 0,
        }

    def _to_dict(self, appt):
        return dataclasses.asdict(appt)

    def create_appointment(self, request: AppointmentRequest, *, idempotency_key: str, request_id: str, max_attempts: int = 3):
        # Idempotency check
        existing = self.idempotency_store.get(idempotency_key)
        if existing and existing.get("status") == "SUCCESS":
            self.metrics["idempotent_hits"] += 1
            log_event(self.logger, "idempotency_hit", request_id=request_id, appointment_id=existing.get("appointment", {}).get("appointment_id"))
            return existing["appointment"]

        appt = new_appointment(request)
        log_event(self.logger, "appointment_init", request_id=request_id, appointment_id=appt.appointment_id, status=appt.status.value, metadata=request.metadata)
        self.idempotency_store.put(idempotency_key, {"status": "IN_PROGRESS", "appointment": self._to_dict(appt)})

        def call_provider(attempt: int):
            res = self.provider_client.schedule(request, idempotency_key=idempotency_key)
            return res

        try:
            res = guard_breaker(
                self.breaker,
                lambda: retry_with_backoff(
                    call_provider,
                    max_attempts=max_attempts,
                    backoff_base=0.01,
                    retry_on=(TransientError, TimeoutError),
                    sleep=lambda s: None,  # no real sleep for tests
                ),
            )
        except CircuitOpenError:
            self.metrics["circuit_open"] += 1
            appt.transition(AppointmentStatus.FAILED)
            self.idempotency_store.put(idempotency_key, {"status": "FAILED", "appointment": self._to_dict(appt)})
            log_event(self.logger, "circuit_open", request_id=request_id, appointment_id=appt.appointment_id)
            return self._to_dict(appt)
        except PermanentError as exc:
            appt.transition(AppointmentStatus.FAILED)
            self.idempotency_store.put(idempotency_key, {"status": "FAILED", "appointment": self._to_dict(appt)})
            log_event(self.logger, "permanent_error", request_id=request_id, appointment_id=appt.appointment_id, error=str(exc))
            return self._to_dict(appt)
        except TransientError as exc:
            self.metrics["retries"] += 1
            appt.transition(AppointmentStatus.FAILED)
            self.idempotency_store.put(idempotency_key, {"status": "FAILED", "appointment": self._to_dict(appt)})
            log_event(self.logger, "transient_error_exhausted", request_id=request_id, appointment_id=appt.appointment_id, error=str(exc))
            return self._to_dict(appt)
        except TimeoutError as exc:
            self.metrics["timeouts"] += 1
            appt.transition(AppointmentStatus.FAILED)
            self.idempotency_store.put(idempotency_key, {"status": "FAILED", "appointment": self._to_dict(appt)})
            log_event(self.logger, "timeout", request_id=request_id, appointment_id=appt.appointment_id, error=str(exc))
            return self._to_dict(appt)

        # handle provider response
        if res.status == AppointmentStatus.CONFIRMED:
            appt.transition(AppointmentStatus.CONFIRMED)
            event = self.outbox.add("AppointmentConfirmed", {"appointment_id": appt.appointment_id, "request_id": request_id})
            log_event(self.logger, "appointment_confirmed", request_id=request_id, appointment_id=appt.appointment_id, outbox_event_id=event.event_id)
            self.idempotency_store.put(idempotency_key, {"status": "SUCCESS", "appointment": self._to_dict(appt)})
            return self._to_dict(appt)

        if res.status == AppointmentStatus.PENDING:
            appt.transition(AppointmentStatus.PENDING)
            log_event(self.logger, "appointment_pending", request_id=request_id, appointment_id=appt.appointment_id, provider_token=res.provider_token)
            # For simplicity, attempt one poll
            poll_res = self.provider_client.poll(res.provider_token)
            if poll_res.status == AppointmentStatus.CONFIRMED:
                appt.transition(AppointmentStatus.CONFIRMED)
                event = self.outbox.add("AppointmentConfirmed", {"appointment_id": appt.appointment_id, "request_id": request_id})
                log_event(self.logger, "appointment_confirmed", request_id=request_id, appointment_id=appt.appointment_id, outbox_event_id=event.event_id)
                self.idempotency_store.put(idempotency_key, {"status": "SUCCESS", "appointment": self._to_dict(appt)})
                return self._to_dict(appt)
            else:
                appt.transition(AppointmentStatus.FAILED)
                self.idempotency_store.put(idempotency_key, {"status": "FAILED", "appointment": self._to_dict(appt)})
                log_event(self.logger, "pending_failed", request_id=request_id, appointment_id=appt.appointment_id)
                return self._to_dict(appt)

        if res.status == AppointmentStatus.IN_PROGRESS:
            appt.transition(AppointmentStatus.IN_PROGRESS)
            self.idempotency_store.put(idempotency_key, {"status": "IN_PROGRESS", "appointment": self._to_dict(appt)})
            log_event(self.logger, "appointment_in_progress", request_id=request_id, appointment_id=appt.appointment_id)
            return self._to_dict(appt)

        # compensation scenario
        if res.status == AppointmentStatus.COMPENSATING:
            appt.transition(AppointmentStatus.COMPENSATING)
            event = self.outbox.add("AppointmentCompensation", {"appointment_id": appt.appointment_id, "request_id": request_id})
            self.metrics["compensations"] += 1
            log_event(self.logger, "compensation_triggered", request_id=request_id, appointment_id=appt.appointment_id, outbox_event_id=event.event_id)
            # mark appointment as compensated for now
            appt.transition(AppointmentStatus.COMPENSATED)
            self.idempotency_store.put(idempotency_key, {"status": "COMPENSATED", "appointment": self._to_dict(appt)})
            return self._to_dict(appt)

        # fallback - treat as failure
        appt.transition(AppointmentStatus.FAILED)
        self.idempotency_store.put(idempotency_key, {"status": "FAILED", "appointment": self._to_dict(appt)})
        log_event(self.logger, "unknown_status", request_id=request_id, appointment_id=appt.appointment_id, status=res.status.value)
        return self._to_dict(appt)
