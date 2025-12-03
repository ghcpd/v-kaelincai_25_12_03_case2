from __future__ import annotations
import uuid
from typing import Optional, Dict, Any
from datetime import datetime
from .models import Appointment, AppointmentStatus, OutboxMessage, RetryPolicy, CircuitBreakerConfig
from .repository import InMemoryRepository
from .state_machine import can_transition, next_state_on_provider_feedback
from .retry import retryable
from .circuit_breaker import CircuitBreaker, CircuitBreakerOpen
from .logging_utils import log_event


class TemporaryPending(Exception):
    def __init__(self, resp):
        self.resp = resp


class AppointmentService:
    def __init__(self, repository: Optional[InMemoryRepository] = None,
                 retry_policy: RetryPolicy = RetryPolicy(),
                 cb_config: CircuitBreakerConfig = CircuitBreakerConfig(),
                 provider=None):
        self.repo = repository or InMemoryRepository()
        self.retry_policy = retry_policy
        self.cb = CircuitBreaker(cb_config)
        self.provider = provider
        self.metrics = {
            "success": 0,
            "failures": 0,
            "retries": 0,
            "idempotent_hits": 0,
            "circuit_open_errors": 0,
        }

    def _emit_outbox(self, appt: Appointment, event_type: str, payload: Dict[str, Any]):
        msg = OutboxMessage(
            message_id=str(uuid.uuid4()),
            appointment_id=appt.appointment_id,
            event_type=event_type,
            payload=payload,
        )
        self.repo.add_outbox(msg)
        return msg

    def _call_provider(self, appt: Appointment):
        def _book():
            resp = self.provider.book(appt)
            from src.models import AppointmentStatus
            if getattr(resp, 'status', None) == AppointmentStatus.PENDING:
                raise TemporaryPending(resp)
            return resp
        return retryable(self.retry_policy, self.cb.call, _book)

    def create_appointment(self, user_id: str, provider_id: str, slot_start: datetime, slot_end: datetime,
                            idempotency_key: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> Appointment:
        metadata = metadata or {}
        if idempotency_key:
            existing = self.repo.get_by_idempotency(idempotency_key)
            if existing:
                self.metrics["idempotent_hits"] += 1
                log_event("idempotent_return", appointment_id=existing.appointment_id, idempotency_key=idempotency_key, request_id=existing.request_id)
                return existing

        appt = Appointment(
            appointment_id=str(uuid.uuid4()),
            user_id=user_id,
            provider_id=provider_id,
            slot_start=slot_start,
            slot_end=slot_end,
            idempotency_key=idempotency_key,
            metadata=metadata,
        )
        self.repo.save(appt)
        log_event("appointment_created", appointment_id=appt.appointment_id, idempotency_key=idempotency_key, request_id=appt.request_id, **metadata)

        try:
            provider_resp, attempts = self._call_provider(appt)
            if attempts > 1:
                self.metrics["retries"] += attempts - 1
            next_state = next_state_on_provider_feedback(appt.status, provider_resp.status.value)
            if can_transition(appt.status, next_state):
                appt.mark(next_state)
            else:
                appt.mark(AppointmentStatus.FAILED)
            self.repo.save(appt)
            if appt.status == AppointmentStatus.CONFIRMED:
                self.metrics["success"] += 1
                log_event("appointment_confirmed", appointment_id=appt.appointment_id, request_id=appt.request_id)
            elif appt.status == AppointmentStatus.PENDING:
                log_event("appointment_pending", appointment_id=appt.appointment_id, request_id=appt.request_id)
            else:
                self.metrics["failures"] += 1
                log_event("appointment_failed", appointment_id=appt.appointment_id, request_id=appt.request_id)
                self._emit_outbox(appt, "APPOINTMENT_COMPENSATION", {"reason": "provider_failure"})
            return appt
        except CircuitBreakerOpen:
            self.metrics["circuit_open_errors"] += 1
            appt.mark(AppointmentStatus.FAILED)
            self.repo.save(appt)
            self._emit_outbox(appt, "APPOINTMENT_COMPENSATION", {"reason": "circuit_open"})
            log_event("appointment_failed_circuit_open", appointment_id=appt.appointment_id, request_id=appt.request_id)
            return appt
        except Exception as exc:
            self.metrics["failures"] += 1
            appt.mark(AppointmentStatus.FAILED)
            self.repo.save(appt)
            self._emit_outbox(appt, "APPOINTMENT_COMPENSATION", {"reason": "exception", "error": str(exc)})
            log_event("appointment_failed_exception", appointment_id=appt.appointment_id, request_id=appt.request_id, error=str(exc))
            return appt

    def cancel_appointment(self, appointment_id: str):
        appt = self.repo.get_by_id(appointment_id)
        if not appt:
            return None
        if not can_transition(appt.status, AppointmentStatus.CANCELLED):
            return appt
        appt.mark(AppointmentStatus.CANCELLED)
        self.repo.save(appt)
        self._emit_outbox(appt, "APPOINTMENT_CANCELLED", {})
        log_event("appointment_cancelled", appointment_id=appt.appointment_id, request_id=appt.request_id)
        return appt

    def process_outbox(self):
        # In real system, publish to message bus
        for msg in self.repo.list_outbox_unprocessed():
            log_event("outbox_publish", message_id=msg.message_id, appointment_id=msg.appointment_id, event_type=msg.event_type)
            self.repo.mark_outbox_processed(msg.message_id)

    def metrics_snapshot(self):
        return dict(self.metrics)
