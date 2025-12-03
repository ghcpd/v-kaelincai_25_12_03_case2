import json
from src.app import AppointmentServiceV2


def test_audit_and_reconciliation_records():
    svc = AppointmentServiceV2()
    payloads = [
        {"user_id":"u400","time":"2025-12-04T13:00:00Z","idempotency_key":"key-a"},
        {"user_id":"u400","time":"2025-12-04T13:30:00Z","idempotency_key":"key-b"}
    ]
    for p in payloads:
        r = svc.process_request(p)
        assert 'idempotency_key' in r
    # Reconciliation: ensure stored keys match inputs
    for p in payloads:
        assert any(p['idempotency_key'] == k for k in svc.store)
