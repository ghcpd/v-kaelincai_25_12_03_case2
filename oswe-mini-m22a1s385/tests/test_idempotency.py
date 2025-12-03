import uuid
from src.app import handle_payload


def test_idempotency_duplicate_returns_same_key():
    payload = {"user_id":"u100","time":"2025-12-04T09:00:00Z","idempotency_key":"dup-key-100"}
    r1 = handle_payload(payload)
    r2 = handle_payload(payload)
    assert r1['idempotency_key'] == r2['idempotency_key']
    assert r2['message'] == 'duplicate'


def test_missing_idempotency_generated():
    payload = {"user_id":"u101","time":"2025-12-04T10:00:00Z"}
    r = handle_payload(payload)
    assert 'idempotency_key' in r
