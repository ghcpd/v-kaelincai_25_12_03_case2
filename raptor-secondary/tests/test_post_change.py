import json
import os
import sys
import pathlib
import pytest

# Ensure src is on path
TEST_DIR = pathlib.Path(__file__).parent
PROJECT_ROOT = TEST_DIR.parent
SRC_PATH = PROJECT_ROOT / 'src'
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from src.domain import AppointmentStatus
from src.idempotency import IdempotencyStore
from src.outbox import Outbox
from src.circuit_breaker import CircuitBreaker
from src.logging_utils import JsonFileLogger
from src.service import AppointmentService
# Ensure mocks path is accessible
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from mocks.provider_api import MockProviderClient


def load_test_data():
    data_path = PROJECT_ROOT / 'data' / 'test_data.json'
    with data_path.open() as f:
        return json.load(f)


def load_expected():
    expected_path = PROJECT_ROOT / 'data' / 'expected_postchange.json'
    with expected_path.open() as f:
        return json.load(f)


def make_service(log_path: pathlib.Path, breaker_threshold: int = 2):
    provider = MockProviderClient()
    idempotency = IdempotencyStore()
    outbox = Outbox()
    breaker = CircuitBreaker(failure_threshold=breaker_threshold, recovery_timeout=0.1)
    logger = JsonFileLogger(str(log_path))
    service = AppointmentService(
        provider_client=provider,
        idempotency_store=idempotency,
        outbox=outbox,
        breaker=breaker,
        logger=logger,
    )
    return service, provider, idempotency, outbox, breaker, logger


@pytest.fixture(scope="function")
def log_path(tmp_path_factory):
    return tmp_path_factory.mktemp("logs") / "log.jsonl"


@pytest.fixture(scope="function")
def test_data():
    return load_test_data()


@pytest.fixture(scope="function")
def expected_data():
    return load_expected()


def build_request(entry):
    from src.domain import AppointmentRequest
    return AppointmentRequest(
        patient_id=entry["patient_id"],
        provider_id=entry["provider_id"],
        timeslot=entry["timeslot"],
        reason=entry.get("reason"),
        metadata=entry.get("metadata", {}),
        scenario=entry.get("scenario"),
    )


def read_logs(log_path):
    entries = []
    if log_path.exists():
        with open(log_path, 'r') as f:
            for line in f:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return entries


# 1) Healthy path

def test_happy_path(test_data, expected_data, log_path):
    data = {d['name']: d for d in test_data}
    entry = data['happy_path']
    service, provider, idem, outbox, breaker, _ = make_service(log_path)
    req = build_request(entry)
    resp = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-happy")

    assert resp['status'] == AppointmentStatus.CONFIRMED.value
    assert expected_data['happy_path']['expected_status'] == resp['status']
    assert len(outbox.list()) == 1
    assert outbox.list()[0].event_type == 'AppointmentConfirmed'

    logs = read_logs(log_path)
    # check masking
    masked_phone = None
    for e in logs:
        if e.get('message') == 'appointment_init':
            masked_phone = e.get('metadata', {}).get('phone')
    assert masked_phone is not None and masked_phone.endswith('***')


# 2) Idempotency

def test_idempotency_replay(test_data, expected_data, log_path):
    data = {d['name']: d for d in test_data}
    entry = data['idempotent_replay']
    service, provider, idem, outbox, breaker, _ = make_service(log_path)
    req = build_request(entry)
    resp1 = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-replay-1")
    resp2 = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-replay-2")

    assert resp1['appointment_id'] == resp2['appointment_id']
    assert service.metrics['idempotent_hits'] == 1


# 3) Retry with backoff

def test_retry_transient_then_success(test_data, expected_data, log_path):
    data = {d['name']: d for d in test_data}
    entry = data['transient_then_success']
    service, provider, idem, outbox, breaker, _ = make_service(log_path)
    req = build_request(entry)
    resp = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-transient")

    assert resp['status'] == AppointmentStatus.CONFIRMED.value
    assert provider.attempts[entry['idempotency_key']] >= 2
    assert len(outbox.list()) == 1


# 4) Timeout/Circuit breaker

def test_timeout_circuit_breaker(test_data, expected_data, log_path):
    data = {d['name']: d for d in test_data}
    entry = data['timeout_circuit']
    service, provider, idem, outbox, breaker, _ = make_service(log_path, breaker_threshold=2)
    req = build_request(entry)

    # first failure
    resp1 = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-timeout-1")
    # second failure opens breaker
    resp2 = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-timeout-2")
    # third should be blocked by circuit
    resp3 = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-timeout-3")

    assert resp3['status'] == AppointmentStatus.FAILED.value
    assert service.metrics['circuit_open'] >= 1
    assert breaker.state.value == 'OPEN'


# 5) Compensation / Saga

def test_compensation_outbox(test_data, expected_data, log_path):
    data = {d['name']: d for d in test_data}
    entry = data['compensation']
    service, provider, idem, outbox, breaker, _ = make_service(log_path)
    req = build_request(entry)
    resp = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-comp")

    assert resp['status'] == AppointmentStatus.COMPENSATED.value
    events = outbox.list()
    assert any(e.event_type == 'AppointmentCompensation' for e in events)


# 6) Pending then success

def test_pending_then_success(test_data, expected_data, log_path):
    data = {d['name']: d for d in test_data}
    entry = data['pending_then_success']
    service, provider, idem, outbox, breaker, _ = make_service(log_path)
    req = build_request(entry)
    resp = service.create_appointment(req, idempotency_key=entry['idempotency_key'], request_id="req-pending")

    assert resp['status'] == AppointmentStatus.CONFIRMED.value
    assert len(outbox.list()) == 1


# 7) Audit/Reconciliation (logs + outbox alignment)

def test_audit_reconciliation(log_path):
    service, provider, idem, outbox, breaker, _ = make_service(log_path)
    req = build_request({
        "patient_id": "patient-999",
        "provider_id": "provider-xyz",
        "timeslot": "2025-12-03T16:00:00Z",
        "scenario": "immediate_success",
        "metadata": {"email": "user@example.com"},
        "idempotency_key": "idem-audit"
    })
    resp = service.create_appointment(req, idempotency_key="idem-audit", request_id="req-audit")
    logs = read_logs(log_path)
    # Ensure request_id ties log entries and appointment
    msgs = {e.get('message'): e for e in logs}
    assert msgs.get('appointment_confirmed', {}).get('request_id') == "req-audit"
    # Ensure sensitive email masked
    assert msgs.get('appointment_init', {}).get('metadata', {}).get('email') == 'use***'


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
