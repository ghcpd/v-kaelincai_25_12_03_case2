import time
import json
from typing import Callable, Dict
from .store import fetch_pending_outbox, increment_outbox_tries, mark_outbox_sent, set_appointment_status, mark_outbox_failed, add_outbox


class CircuitBreaker:
    def __init__(self, threshold=3, cooldown_seconds=5):
        self.threshold = threshold
        self.cooldown_seconds = cooldown_seconds
        self.failures = 0
        self.opened_at = None

    def record_failure(self):
        self.failures += 1
        if self.failures >= self.threshold and not self.is_open():
            self.opened_at = time.time()

    def record_success(self):
        self.failures = 0
        self.opened_at = None

    def is_open(self):
        if self.opened_at is None:
            return False
        if time.time() - self.opened_at > self.cooldown_seconds:
            # half-open
            self.failures = 0
            self.opened_at = None
            return False
        return True


# Clients should be mapping {destination_name: callable(outbox_event) -> (success_bool, response)}

def process_outbox(conn, clients: Dict[str, Callable], max_attempts=5):
    outbox_entries = fetch_pending_outbox(conn, limit=20)
    results = []

    # A very simple per-destination circuit breaker map
    cb_map = {name: CircuitBreaker() for name in clients}

    for row in outbox_entries:
        outbox_id = row['outbox_id']
        event_type = row['event_type']
        payload = json.loads(row['payload']) if row['payload'] else {}

        destination = 'calendar' if 'SCHEDULED' in event_type or 'CREATED' in event_type else 'notification'

        client = clients.get(destination)
        if client is None:
            # no client configured
            results.append((outbox_id, False, 'no client'))
            continue

        cb = cb_map[destination]
        if cb.is_open():
            results.append((outbox_id, False, 'circuit-open'))
            continue

        # Simple try/call with incremental tries
        increment_outbox_tries(conn, outbox_id)

        try:
            ok, resp = client(row)
        except Exception as e:
            ok = False
            resp = str(e)

        if ok:
            mark_outbox_sent(conn, outbox_id)
            cb.record_success()
            # Successful scheduling — update appointment status to SCHEDULED or keep as requested
            if row['event_type'] == 'APPOINTMENT.CREATED.v1':
                set_appointment_status(conn, row['appointment_id'], 'SCHEDULED')
        else:
            cb.record_failure()
            # If we've tried too many times, mark outbox FAILED and emit a compensation event
            if row['tries'] + 1 >= max_attempts:
                mark_outbox_failed(conn, outbox_id)
                # mark appointment failed and emit failure notification event
                set_appointment_status(conn, row['appointment_id'], 'FAILED')
                add_outbox(conn, row['appointment_id'], 'APPOINTMENT.FAILED.v1', {'reason': 'max_retries_exhausted'})
        results.append((outbox_id, ok, resp))

    return results
