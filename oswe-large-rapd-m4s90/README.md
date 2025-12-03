# Appointment Service v2 (Greenfield)

## Overview
- Idempotent appointment creation with unified state machine (INIT→PENDING→CONFIRMED/FAILED/CANCELLED/EXPIRED)
- Reliability patterns: retries with backoff+jitter, timeouts, circuit breaker, outbox/Saga compensation
- Structured JSON logging with request_id and masked PII

## Run
```bash
bash setup.sh   # optional; set SKIP_VENV=1 to skip venv
bash run_tests.sh
```

## Code Layout
- `src/` runtime (state machine, service, repository, circuit breaker, retry, logging)
- `mocks/` provider behaviors (immediate, pending, delayed/timeout)
- `data/` canonical test cases & expected outputs
- `tests/` integration tests (`test_post_change.py`)
- `logs/` structured logs (`log_post.txt`)
- `results/` test metrics
- `Shared/` comparison scripts & reports

## API Sketch
- `POST /v2/appointments` idempotent
- `GET /v2/appointments/{id}`
- `POST /v2/appointments/{id}/cancel`
- `POST /v2/appointments/{id}/reschedule`

## State Machine
```
INIT → PENDING → CONFIRMED
           └────→ FAILED
           └────→ CANCELLED
           └────→ EXPIRED
```

## Observability
```json
{"timestamp":"...","level":"INFO","event":"appointment_created","appointment_id":"...","request_id":"...","idempotency_key":"..."}
```
- Sensitive fields masked (`email`, `phone`, `ssn`).

## Testing
- Healthy path (immediate provider)
- Idempotency replay
- Retry/backoff (pending→success)
- Timeout/circuit breaker
- Compensation / outbox
- Audit & masking

## Acceptance (Given-When-Then)
- Given idempotency key, When duplicate POST, Then same `appointment_id`, status unchanged, exactly-once side effects.
- Given provider delay, When retries invoked, Then backoff applied and eventual success/span recorded.
- Given repeated timeouts, When threshold crossed, Then circuit breaker opens and failures are fast.

See `Shared/compare_report.md` for detailed analysis & rollout.
