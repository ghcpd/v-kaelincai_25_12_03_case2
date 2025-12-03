from __future__ import annotations
from typing import Dict, Optional, List
from datetime import datetime
from .models import Appointment, OutboxMessage


class InMemoryRepository:
    def __init__(self):
        self.appointments: Dict[str, Appointment] = {}
        self.idempotency_index: Dict[str, str] = {}  # idempotency_key -> appointment_id
        self.outbox: Dict[str, OutboxMessage] = {}

    def get_by_id(self, appointment_id: str) -> Optional[Appointment]:
        return self.appointments.get(appointment_id)

    def get_by_idempotency(self, idempotency_key: str) -> Optional[Appointment]:
        appt_id = self.idempotency_index.get(idempotency_key)
        if not appt_id:
            return None
        return self.appointments.get(appt_id)

    def save(self, appt: Appointment):
        self.appointments[appt.appointment_id] = appt
        if appt.idempotency_key:
            self.idempotency_index[appt.idempotency_key] = appt.appointment_id
        return appt

    def add_outbox(self, msg: OutboxMessage):
        self.outbox[msg.message_id] = msg
        return msg

    def list_outbox_unprocessed(self) -> List[OutboxMessage]:
        return [m for m in self.outbox.values() if m.processed_at is None]

    def mark_outbox_processed(self, message_id: str):
        if message_id in self.outbox:
            self.outbox[message_id].processed_at = datetime.utcnow()

    def clear(self):
        self.appointments.clear()
        self.idempotency_index.clear()
        self.outbox.clear()
