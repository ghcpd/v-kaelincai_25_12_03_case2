# Compare Report — Pre vs Post (Greenfield v2)

This report summarizes correctness, latency and reliability differences between the legacy `issue_project` (pre-change) and the new `oswe-mini-secondary` prototype (post-change). Because legacy test runs are environment-dependent, we recorded a post-change results summary from the local test harness.

## 1) Summary
- Pre-change (legacy): Known regression — missing normalization produced incorrect predictions. Target system lacked idempotency, outbox/Saga patterns and instrumentation for retries/backoff.
- Post-change (v2): Appointment microservice prototype demonstrates robust patterns: idempotent create, outbox, retry + backoff simulation, circuit-breaker, compensation/Saga and test harness.

## 2) Correctness
- v2 tests (integration) pass for the following scenarios: healthy path, idempotency, retry/backoff, circuit-breaker, compensation/saga.
- See `results/results_post.json` and `results/aggregated_metrics.json` for per-test results and totals.

## 3) Observed metrics (sample)
- Total tests: 5
- Passed: 5
- Failed: 0
- p50/p95 latencies: For this micro-prototype run, per-test durations are negligible (< 5 ms) — realistic p50/p95 require running under load with production hardware.

## 4) Errors and Retries
- Retries were simulated using the calendar mock; the store tracks `tries` per outbox message.
- Worker supports retry attempts and marks events FAILED after exhausting max attempts.
- Compensation event `APPOINTMENT.FAILED.v1` is emitted and retried to notifications.

## 5) Rollout guidance
1. Shadow mode: deploy v2, write to both legacy and v2 outbox (dual-write), validate states.
2. Canary reads: route small percentage of reads to v2 and check parity.
3. Canary writes: route small write percentage to v2; verify side-effects (calendar entries, notifications) appear correctly.
4. Full cutover: route all reads/writes to v2 and monitor error budget; keep legacy running to allow rollback.

## 6) Next steps
- Add persistent durable outbox (DB-backed, optional message bus)
- Add observability (metrics endpoints, tracing headers, `request_id`/`appointment_id` correlation)
- Hard SLOs: e.g., 99.9% success for scheduling, p95 latency < 200ms for scheduling path.

---

Files of interest:
- `results/results_post.json` — pass/fail and timing per test
- `results/aggregated_metrics.json` — simple aggregation
- `design/greenfield_design.md` — architecture and migration plan
