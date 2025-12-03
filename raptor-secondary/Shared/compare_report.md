# Compare Report — Legacy vs Greenfield (Raptor Secondary)

## 1) Clarifications & Assumptions
- Legacy domain inferred from MNIST demo; **target domain = appointment booking**.
- No prod logs/traffic/DB snapshots available; using supplied tests & mocks.
- Idempotency scope: `create_appointment` only; other operations out-of-scope for this slice.

**Collection checklist**
| Artifact | Status |
| --- | --- |
| Codebase | ✅ `issue_project` (legacy), `raptor-secondary` (new) |
| Tests | ✅ legacy regression tests; ✅ new integration tests |
| Run logs | ✅ generated via `run_all.sh` |
| Traffic samples | ❌ (not provided) |
| DB snapshots | ❌ (not provided) |

---

## 2) Background Reconstruction
- **Legacy**: Simple classifier; regression due to missing normalization in `preprocess_image()`.
- **Core flow** (legacy analogue): load model → preprocess input → forward pass → predict.
- **Dependencies**: `numpy`, `Pillow`. No retries/idempotency/outbox.
- **Uncertainties**: Domain mismatch (vision demo vs scheduling); no persistence or API layers.

---

## 3) Current-State Scan & Root Causes (Legacy)
| Category | Symptom | Likely Root Cause | Evidence / Needed |
| --- | --- | --- | --- |
| Functionality | Wrong predictions | Missing normalization | Tests `test_preprocessing_output_range` fail (max=255) |
| Reliability | No idempotency/retries | Not implemented | Code inspection; no guards |
| Maintainability | Tight coupling | Preprocess & model coupled | Single class; no layering |
| Observability | Minimal logging | No structured logs | None present |
| Security | N/A (demo) | N/A | N/A |
| Cost | N/A | N/A | N/A |

High-priority hypotheses:
- **H1**: Normalization absent → activation blow-up → bad logits. Validate by re-adding normalization and rerunning tests (not applied here per instructions).

---

## 4) Target State (Greenfield)
- **Boundaries**: `AppointmentService` orchestrates booking; external `ProviderClient` behind retry+breaker; outbox for events; idempotency at service edge.
- **State machine**: `INIT → IN_PROGRESS|PENDING → CONFIRMED`, `FAILED`, `COMPENSATING → COMPENSATED`.
- **Idempotency**: key required per create; store result and short-circuit replays.
- **Retries/Backoff**: Exponential on transient/timeout.
- **Circuit breaker**: Opens after threshold; half-open after timeout.
- **Compensation**: Emits `AppointmentCompensation` event when partial failure detected.
- **Structured logging**: JSON, `request_id`, `appointment_id`, masked sensitive fields.

ASCII diagram in `raptor-secondary/README.md`.

---

## 5) Migration & Parallel Run
- **Shadow traffic** to v2 with idempotency keys; compare outputs.
- **Dual-write/dual-read** phased cutover with feature flag.
- **Backfill** legacy appointments → v2 store; emit outbox events for reconciliation.
- **Rollback**: breaker-triggered auto-fallback when error-rate > SLO.

---

## 6) Testing & Acceptance
Tests derived from risks (see `raptor-secondary/tests/test_post_change.py`):
1. Healthy path → CONFIRMED; outbox event; logs masked.
2. Idempotency replay → same appointment_id; metric `idempotent_hits`.
3. Retry/backoff → transient failure then success; attempts ≥2.
4. Timeout/circuit → breaker opens after failures; response FAILED.
5. Compensation/Saga → COMPENSATED; `AppointmentCompensation` event.
6. Pending→success → poll confirms.
7. Audit/reconciliation → logs correlate via `request_id`; masking works.

**Acceptance (sample)**
- Given a valid request & idempotency key, when `create_appointment` is called, then response is idempotent and emits a confirmation event; SLO p95≤200ms, error-rate<1% (mock).

---

## 7) Results Snapshot (from `Shared/run_all.sh`)
| Suite | Passed | Failed | Notes |
| --- | --- | --- | --- |
| Legacy (`issue_project`) | TBD (see `results_pre.json`) | TBD | Regression expected |
| New (`raptor-secondary`) | TBD (see `results_post.json`) | TBD | Integration tests |

`aggregated_metrics.json` consolidates summaries.

---

## 8) Rollout Guidance
- Start with shadow mode; monitor `circuit_open`, `retries`, `compensations` metrics.
- Gate write-path cutover with fast rollback switch.
- Ensure persistent idempotency store & outbox before production.

---

## 9) Follow-ups
- Add real persistence & HTTP transport.
- Implement polling/backoff jitter & tracing.
- Extend state machine for reschedules/cancellations.
