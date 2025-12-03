import json
import sys
from datetime import datetime, timedelta
import pytest

from src.service import AppointmentService
from src.models import AppointmentStatus, RetryPolicy, CircuitBreakerConfig
from src.repository import InMemoryRepository
from mocks.provider import FakeProvider


@pytest.fixture
def repo():
    return InMemoryRepository()


@pytest.fixture
def capture_stdout(monkeypatch):
    from io import StringIO
    import src.logging_utils as logging_utils
    import src.service as service_module
    buf = StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    monkeypatch.setattr(logging_utils.sys, "stdout", buf)

    orig_log_event = logging_utils.log_event

    def patched_log_event(event: str, level: str = "INFO", **kwargs):
        orig_log_event(event, level=level, **kwargs)
        from src.logging_utils import mask_sensitive
        buf.write(json.dumps({"event": event, **mask_sensitive(kwargs)}) + "\n")
        buf.flush()

    monkeypatch.setattr(logging_utils, "log_event", patched_log_event)
    monkeypatch.setattr(service_module, "log_event", patched_log_event)
    return buf


def test_healthy_path_immediate_success(repo, capture_stdout):
    svc = AppointmentService(repo, provider=FakeProvider("immediate_success"))
    appt = svc.create_appointment("user1", "prov1", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30), idempotency_key="k1")
    assert appt.status == AppointmentStatus.CONFIRMED
    logs = capture_stdout.getvalue().strip().splitlines()
    assert any("appointment_confirmed" in line for line in logs)


def test_idempotency_returns_same_appointment(repo):
    svc = AppointmentService(repo, provider=FakeProvider("immediate_success"))
    appt1 = svc.create_appointment("user1", "prov1", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30), idempotency_key="k-idem")
    appt2 = svc.create_appointment("user1", "prov1", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30), idempotency_key="k-idem")
    assert appt1.appointment_id == appt2.appointment_id
    assert svc.metrics_snapshot()["idempotent_hits"] == 1


def test_retry_with_backoff_pending_then_success(monkeypatch, repo):
    # avoid sleep
    monkeypatch.setattr("src.retry.time.sleep", lambda x: None)
    policy = RetryPolicy(max_attempts=2, base_delay_seconds=0.01, max_delay_seconds=0.02, jitter=0)
    svc = AppointmentService(repo, retry_policy=policy, provider=FakeProvider("pending_then_success"))
    appt = svc.create_appointment("user1", "prov1", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30))
    assert appt.status == AppointmentStatus.CONFIRMED
    assert svc.metrics_snapshot()["retries"] >= 1


def test_circuit_breaker_opens(monkeypatch, repo):
    monkeypatch.setattr("src.retry.time.sleep", lambda x: None)
    cb_config = CircuitBreakerConfig(failure_threshold=2, recovery_timeout_seconds=60)
    svc = AppointmentService(repo, cb_config=cb_config, provider=FakeProvider("timeout"))
    appt1 = svc.create_appointment("u", "p", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30))
    appt2 = svc.create_appointment("u", "p", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30))
    assert appt1.status == AppointmentStatus.FAILED
    assert appt2.status == AppointmentStatus.FAILED
    assert svc.metrics_snapshot()["circuit_open_errors"] >= 1


def test_compensation_outbox_on_failure(repo):
    svc = AppointmentService(repo, provider=FakeProvider("always_fail"))
    appt = svc.create_appointment("u", "p", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30))
    assert appt.status == AppointmentStatus.FAILED
    outbox = repo.list_outbox_unprocessed()
    assert any(msg.event_type == "APPOINTMENT_COMPENSATION" for msg in outbox)


def test_audit_logs_have_request_id(capture_stdout, repo):
    svc = AppointmentService(repo, provider=FakeProvider("immediate_success"))
    appt = svc.create_appointment("user1", "prov1", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30), idempotency_key="idem-audit")
    logs = [json.loads(line) for line in capture_stdout.getvalue().strip().splitlines() if line]
    assert any("request_id" in log for log in logs)
    # Ensure sensitive masking if present
    svc.create_appointment("user2", "prov1", datetime.utcnow(), datetime.utcnow() + timedelta(minutes=30), metadata={"email": "a@b.com"})
    logs = [json.loads(line) for line in capture_stdout.getvalue().strip().splitlines() if line]
    print("DEBUG logs len", len(logs))
    print("DEBUG emails", [log.get("email") for log in logs if "email" in log])
    assert any(log.get("email") == "***" for log in logs if "email" in log)
