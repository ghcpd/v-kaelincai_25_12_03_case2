# Raptor Secondary (Preview) — Appointment Service v2

## 🎯 Purpose
Greenfield replacement for legacy `issue_project` (MNIST demo) modeled as an **appointment booking** service with idempotency, retries/backoff, circuit breaker, transactional outbox/Saga, and structured logging.

---

## 🚦 Quickstart

```bash
# Install deps
./setup.sh

# Run tests & produce results JSON
./run_tests.sh
```

Windows PowerShell:
```powershell
./run_tests.ps1
```

Artifacts:
- `results/results_post.json` & `results_post_summary.json` — test outcomes
- `logs/log_post.txt` — test run & structured log excerpts

---

## 🏗️ Architecture

```
                +---------------------------+
                |  Appointment API / Caller |
                +-------------+-------------+
                              |
                              v
                   +----------+----------+
                   |  AppointmentService |
                   |  - state machine    |
                   |  - idempotency      |
                   |  - retry/backoff    |
                   |  - circuit breaker  |
                   |  - outbox/Saga      |
                   +----+-----------+----+
                        |           |
                        |           v
                        |      Outbox (events)
                        v
                 ProviderClient (mock)
             (immediate | pending | delayed
              | transient fail | timeout)
```

### Unified State Machine
```
INIT -> IN_PROGRESS -> CONFIRMED
   \       |
    \      v
     \-> PENDING -> CONFIRMED
              \
               v
             FAILED <-> COMPENSATING -> COMPENSATED
```
- **Idempotency key** guards replays at `create_appointment` boundary.
- **Retries**: exponential backoff (no real sleep in tests) on `TransientError`/`TimeoutError`.
- **Circuit breaker**: opens after threshold failures; half-opens after recovery timeout.
- **Outbox/Saga**: `AppointmentConfirmed` and `AppointmentCompensation` events appended to in-memory outbox.

### Key Modules
- `src/service.py` — orchestrates state machine, idempotency, retries, breaker, outbox
- `src/domain.py` — core models & statuses
- `src/idempotency.py` — in-memory idempotency store (pluggable)
- `src/circuit_breaker.py` — simple breaker
- `src/outbox.py` — transactional outbox
- `src/logging_utils.py` — JSON structured logging with masking
- `mocks/provider_api.py` — /api/v2 mock (immediate/pending/delayed/failure)

---

## 📑 Structured Logging Schema
```json
{
  "timestamp": "2025-12-03T10:00:00.000Z",
  "message": "appointment_confirmed",
  "request_id": "<uuid>",
  "appointment_id": "<uuid>",
  "status": "CONFIRMED",
  "metadata": {"phone": "+15***"},
  "outbox_event_id": "<uuid>"
}
```
- **Masking**: `phone`, `phone_number`, `email` masked by `logging_utils.mask_sensitive`.
- **Correlation**: `request_id` required; include `idempotency_key` in logs if extending.

---

## 📦 Data & Tests
- `data/test_data.json` — ≥6 canonical scenarios (happy path, idempotent replay, retry, timeout/circuit, compensation, pending)
- `data/expected_postchange.json` — expected statuses per scenario
- `tests/test_post_change.py` — integration tests covering:
  - Healthy path ✅
  - Idempotency ✅
  - Retry with backoff ✅
  - Timeout & circuit breaking ✅
  - Compensation/Saga ✅
  - Audit/reconciliation & masking ✅

---

## 🔌 Mocks (/api/v2)
`mocks/provider_api.py` scenarios (via `AppointmentRequest.scenario`):
- `immediate_success` / `happy_path`
- `transient_failure_then_success`
- `pending_then_success`
- `timeout`
- `always_fail` (trips breaker)
- `partial_failure_compensate`
- `permanent_failure`

---

## 🔁 Migration & Parallel Run (high-level)
- **Shadow traffic**: mirror create requests to v2 with idempotency keys; compare outcomes.
- **Read path**: start dual-read; prefer v2 when `CONFIRMED` else fallback to legacy.
- **Write path cutover**: enable dual-write; gate v2 confirmation events via feature flag; rollback by disabling flag.
- **Backfill**: import legacy appointments into v2 store; generate outbox `AppointmentConfirmed` for reconciliation.
- **Rollback**: circuit-breaker w/ health SLO (e.g., error rate >2% over 5 min) triggers automatic fallback.

---

## ✅ Acceptance & Observability
- **Given** a request with `idempotency_key`, **When** `create_appointment` is called, **Then** the response is stable across retries and emits appropriate outbox events.
- **SLO** (example): p95 latency ≤ 200ms (mocked), error rate < 1%, idempotency replay rate tracked.
- **Metrics**: `service.metrics` exposes `retries`, `idempotent_hits`, `timeouts`, `circuit_open`, `compensations`.
- **Logs**: correlated by `request_id`; sensitive fields masked.

---

## 🛡️ Notes / Extensibility
- Replace in-memory stores with DB/Redis; enforce unique `(idempotency_key, route)` constraint.
- Persist outbox with atomic DB transaction; dispatch via background worker.
- Consider `httpx`/`FastAPI` for real transport; keep retry/backoff and breaker at client edge.
- Add `Compare` job to diff `results_pre.json` vs `results_post.json` (see `Shared/run_all.sh`).
