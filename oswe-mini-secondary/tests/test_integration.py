import json
import time
import sys
import os
import pytest
from src import worker, store
from mocks.api_v2 import calendar_mock, notification_mock

# Use the in-memory DB connection for tests
CONN = store.init_db()


def clean_db():
    # Recreate in-memory DB for test isolation
    global CONN
    CONN = store.init_db()


@pytest.fixture(autouse=True)
def run_around_tests():
    clean_db()
    yield


def test_healthy_path():
    # Create appointment
    appt = store.create_appointment(CONN, 'user-1', '2025-12-10T10:00:00Z', '2025-12-10T10:30:00Z')
    appointment_id = appt['appointment_id']

    # There should be a pending outbox
    pending = store.fetch_pending_outbox(CONN)
    assert len(pending) == 1

    # Setup clients that succeed
    cal_client = calendar_mock.make_client(fail_first_n=0)
    notif_client = notification_mock.make_client(fail=False)
    clients = {'calendar': cal_client, 'notification': notif_client}

    results = worker.process_outbox(CONN, clients)
    # Should have successfully scheduled one event
    assert any(ok for (_, ok, _) in results)

    appt = store.get_appointment(CONN, appointment_id)
    assert appt['status'] == 'SCHEDULED'


def test_idempotency_key():
    payload = {"user_id": "user-2", "start_time": "2025-12-11T12:00:00Z", "end_time": "2025-12-11T12:30:00Z"}
    headers = {"idempotency-key": "abc-123"}

    a1 = store.create_appointment(CONN, payload['user_id'], payload['start_time'], payload['end_time'], idempotency_key='abc-123')
    a2 = store.create_appointment(CONN, payload['user_id'], payload['start_time'], payload['end_time'], idempotency_key='abc-123')
    assert a1['appointment_id'] == a2['appointment_id']


def test_retry_with_backoff():
    payload = {"user_id": "user-3", "start_time": "2025-12-12T09:00:00Z", "end_time": "2025-12-12T09:30:00Z"}
    _ = store.create_appointment(CONN, payload['user_id'], payload['start_time'], payload['end_time'])

    # make calendar fail first 2 times then succeed
    cal_client = calendar_mock.make_client(fail_first_n=2)
    notif_client = notification_mock.make_client(fail=False)
    clients = {'calendar': cal_client, 'notification': notif_client}

    # Run worker up to 5 times (simulate retries/backoff). Eventually the client should succeed
    success = False
    tries = 0
    for _ in range(5):
        tries += 1
        results = worker.process_outbox(CONN, clients, max_attempts=5)
        if any(ok for (_, ok, _) in results):
            success = True
            break

    assert success, 'Event did not succeed after retries'

    # Verify appointment scheduled
    # There should be no pending APPOINTMENT.CREATED.v1 entries
    pending = [r for r in store.fetch_pending_outbox(CONN) if r['event_type'] == 'APPOINTMENT.CREATED.v1']
    assert len(pending) == 0


def test_circuit_breaker_opens_after_threshold():
    # Create 4 appointments (hence 4 outbox entries)
    for i in range(4):
        store.create_appointment(CONN, f'cb-user-{i}', '2025-12-12T10:00:00Z', '2025-12-12T10:15:00Z')

    # Setup calendar client that always fails (no exceptions)
    cal_client = calendar_mock.make_client(fail_first_n=999)
    notif_client = notification_mock.make_client(fail=False)
    clients = {'calendar': cal_client, 'notification': notif_client}

    results = worker.process_outbox(CONN, clients, max_attempts=5)
    # Because cb threshold is 3, we expect the last entry to be 'circuit-open'
    has_circuit_open = any(res == 'circuit-open' for (_, ok, res) in results)
    assert has_circuit_open


def test_compensation_on_max_retries():
    payload = {"user_id": "user-5", "start_time": "2025-12-14T09:00:00Z", "end_time": "2025-12-14T09:30:00Z"}
    appt = store.create_appointment(CONN, payload['user_id'], payload['start_time'], payload['end_time'])
    appt_id = appt['appointment_id']

    # calendar always raises/timeout -> leads to failed -> appointment -> FAILED + notification
    cal_client = calendar_mock.make_client(timeout=True)
    notif_client = notification_mock.make_client(fail=False)
    clients = {'calendar': cal_client, 'notification': notif_client}

    # Run worker twice with max_attempts=2 to force failure and compensation
    worker.process_outbox(CONN, clients, max_attempts=2)
    worker.process_outbox(CONN, clients, max_attempts=2)

    # After second run, the outbox should be marked FAILED and appointment status should be FAILED
    appt = store.get_appointment(CONN, appt_id)
    assert appt is not None and appt['status'] == 'FAILED'

    # The FAILED outbox event should have been created for notifications
    pend = store.fetch_pending_outbox(CONN)
    assert any(p['event_type'] == 'APPOINTMENT.FAILED.v1' for p in pend)

    # Process again to send notification (notification client should succeed)
    results = worker.process_outbox(CONN, {'calendar': calendar_mock.make_client(timeout=True), 'notification': notification_mock.make_client(fail=False)})
    assert any(ok for (_, ok, _) in results)
