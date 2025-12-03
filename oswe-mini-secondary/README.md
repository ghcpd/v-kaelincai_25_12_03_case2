# oswe-mini-secondary — Appointment Service Prototype (v2)

This directory contains a greenfield, testable appointment microservice prototype demonstrating robust patterns (idempotent creates, outbox, retry/backoff, circuit-breakers, compensation/Saga). The project is intentionally small and uses a SQLite in-memory store for tests.

Quick run (dev/test):

1. Create a virtualenv and install deps:

```powershell
pip install -r requirements.txt
```

2. Run tests (one-click):

```powershell
./run_tests.sh
```

Files and directories
- src/  — core service: `app.py`, `store.py`, `worker.py`
- mocks/api_v2 — fake downstream services (calendar, notification) used by tests
- tests/ — integration tests exercising idempotency, retries, circuit breaker, compensation
- results/ — test run output
- logs/ — example logs

Design artifacts: `design/greenfield_design.md` and `analysis/analysis_current_state.md` in repo root.
