# Compare Report

## 3.1 Clarifications & Assumptions
- Missing data: production logs, traffic patterns, DB schema, SLAs/SLOs, incident history, cost metrics.
- Assumptions: appointment domain needs idempotent Create, cancel/reschedule flows, external provider integration with eventual confirmation, reliability over throughput, P99 < 1s for immediate bookings.
- Checklist: code, logs, traffic samples, DB snapshots, error rates, retry policies, timeout settings, circuit breaker thresholds, audit trail format.

## 3.2 Background Reconstruction
- Legacy context (mnist classifier proxy): monolithic, synchronous inference, missing preprocessing step caused regression.
- Inferred business core: request -> preprocess -> model/provider -> response; no idempotency, weak observability.
- Dependencies: model file / provider; state persisted in-memory.
- Uncertainties: real appointment provider APIs, SLAs, data volume, PII handling requirements.

## 3.3 Current-State Scan & Root-Cause Analysis

| Category | Symptom | Likely Root Cause | Evidence / Needed Evidence |
| --- | --- | --- | --- |
| Functionality | Wrong predictions / bookings fail | Missing normalization / no idempotency | Tests, Known issue doc; need prod logs |
| Performance | High latency under retries | No backoff/timeout | Benchmark under load |
| Reliability | Flaky confirmations | No circuit breaker | Incident logs, retry stats |
| Security | PII exposed in logs | No masking | Log samples |
| Maintainability | Tight coupling | Monolith, no interfaces | Code review |
| Cost | Wasted retries | No jitter/backoff | Cloud billing traces |

### High-priority hypotheses
- H1: Missing preprocessing/idempotency causes inconsistent outcomes; validate via unit/integ tests.
- H2: Retries without backoff hammer provider; validate via synthetic load.
- H3: Lack of circuit breaker propagates timeouts; validate with forced timeouts.

## 3.4 Target Architecture (Greenfield)
**Capabilities & Boundaries**
- API: `POST /v2/appointments` (idempotent), `GET /v2/appointments/{id}`, `POST /v2/appointments/{id}/cancel`, `POST /v2/appointments/{id}/reschedule`.
- Services: API Gateway, Appointment Orchestrator, Provider Adapter(s), Outbox Publisher, Audit/Logging, Reconciliation Worker.
- Unified State Machine: INIT → PENDING → CONFIRMED | FAILED | CANCELLED | EXPIRED.
- Idempotency: key header; dedupe at orchestrator; persisted.
- Reliability patterns: retries w/ exponential backoff + jitter; timeouts; circuit breaker; outbox for async events; Saga compensations for cancellations.

```
Client
  │ POST /v2/appointments (idempotent-key)
  ▼
API Gateway ──► Orchestrator ──► Provider Adapter ──► Provider API
  │                │                    │              │
  │                ├─ Outbox ─► Publisher┘              │
  │                └─ State Store                       │
  │                     │                               │
  │               Reconciliation Worker ◄──── Shadow Read
```

**Interfaces (JSON)**
- Create Appointment Request:
```json
{
  "user_id": "string", "provider_id": "string",
  "slot_start": "iso-datetime", "slot_end": "iso-datetime",
  "idempotency_key": "uuid", "metadata": {"notes": "..."}
}
```
- Response:
```json
{"appointment_id": "uuid", "status": "PENDING|CONFIRMED", "request_id": "uuid"}
```
- Outbox Event:
```json
{"event_type": "APPOINTMENT_CONFIRMED", "appointment_id": "uuid", "request_id": "uuid", "timestamp": "..."}
```

**Fault handling**
- Timeouts: Provider calls timeout in 500ms; propagate request_id; mark PENDING or FAILED.
- Circuit breaker: failure_threshold=3, recovery_timeout=30s.
- Compensation: Saga step enqueues cancellation on failure.

**Data**
- Store: appointments (id, user_id, provider_id, slot_start/end, status, idempotency_key, request_id, timestamps), outbox (message_id, event_type, payload, created_at, processed_at).

## 3.5 Testing & Acceptance

### Integration Tests (>=5)
1) **Idempotency**: same key returns same appointment_id; no duplicate side effects. 
2) **Retry with backoff**: pending_then_success provider succeeds within 2 attempts; backoff applied.
3) **Timeout & Circuit Breaker**: repeated timeouts open breaker; subsequent calls fail fast.
4) **Compensation / Outbox**: provider failure enqueues compensation event; outbox published.
5) **Audit & Masking**: logs include request_id, mask PII; reconciliation job sees consistent states.
6) **Healthy path**: immediate success workflow.

_See `tests/test_post_change.py` for executable cases._

### Acceptance Criteria
- Given idempotent-key, When duplicate POST, Then same appointment_id and status; side effects exactly once.
- SLA: p50 < 200ms, p95 < 800ms for immediate providers; error rate < 1% under normal load.
- Retries: exponential backoff (100ms base, jitter 50ms), max attempts=3.
- Circuit breaker: opens after 3 consecutive failures, recovers after 30s cool-down.
- Outbox delivery: at-least-once; reconciliation job empties outbox within 1m.

## Metrics & Rollout
- Pre (legacy) vs Post (v2):

| Metric | Pre (legacy) | Post (v2) |
| --- | --- | --- |
| Idempotency | None | Supported |
| p50 / p95 | N/A | TBD (target <200/<800 ms) |
| Error rate | High under bug | <1% target |
| Logging | Unstructured | Structured JSON with masking |
| Retries | None | Exponential w/ jitter |
| Circuit breaker | None | Yes |

**Rollout**
- Shadow traffic → dual write → cutover; rollback by disabling v2 route.
- Backfill appointments to v2 store; reconcile daily.

