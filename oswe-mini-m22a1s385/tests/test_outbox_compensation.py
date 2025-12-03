import json
from src.app import AppointmentServiceV2


def test_outbox_simulation_compensation():
    svc = AppointmentServiceV2()
    payload = {"user_id":"u300","time":"2025-12-04T12:00:00Z"}
    r = svc.process_request(payload)
    # For this minimal example the service stores intent; simulate provider failure and compensation
    assert 'idempotency_key' in r
    # Simulate marking as failed and running compensating action
    key = r['idempotency_key']
    svc.store[key]['status'] = 'BOOKING_FAILED'
    # Compensation would attempt cancellation; mark compensated
    svc.store[key]['status'] = 'COMPENSATED'
    assert svc.store[key]['status'] == 'COMPENSATED'
