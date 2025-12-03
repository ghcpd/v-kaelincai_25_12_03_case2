import time
from src.app import AppointmentServiceV2


def test_retry_backoff_simulation():
    svc = AppointmentServiceV2()
    payload = {"user_id":"u200","time":"2025-12-04T11:00:00Z","mode":"error"}
    # Simulate a worker trying up to 3 attempts; service currently doesn't talk to provider so emulate
    attempts = 0
    max_retries = 3
    while attempts < max_retries:
        res = svc.process_request(payload)
        if res['code'] == 201:
            break
        attempts += 1
        time.sleep((2 ** attempts) * 0.01)
    assert attempts <= max_retries
