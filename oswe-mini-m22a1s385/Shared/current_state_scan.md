# Current-State Scan & Root-Cause Analysis

Summary: The visible `issue_project` demonstrates a functional regression (missing normalization) causing deterministic failures in predictions; for an appointment service scenario, we'll nominate analogous issues and provide categories, hypotheses, and fixes.

## Issue Table

| Category | Symptom | Likely Root Cause | Evidence / Needed Evidence |
|---|---|---|---|
| Functionality | Wrong predictions (model outputs incorrect labels) | Missing preprocessing line (`img = img / 255.0`) introduced in v1.1 | Code diff (KNOWN_ISSUE.md shows missing line); failing tests in `tests/test_regression.py` |
| Performance | N/A in this repo; hypothetical provider slow responses | Lack of timeouts/ retry/backoff when calling provider | Need production traces showing long latency | 
| Reliability | Duplicate bookings or non-idempotent retries | No idempotency keys or dedupe logic | Need payload samples + logs showing duplicates | 
| Security | Secrets in code or logs | Potential leakage - no secrets shown in repo | Need config and deployment manifests |
| Maintainability | Missing documentation and weak test coverage for integration points | Preprocessing logic not enough unit tests | Repo shows tests but changes removed crucial test coverage | 
| Cost | Unknown; possibly high retry/backoff causing provider costs | Unbounded retries or synchronous blocking | Need metrics of retry counts and provider billing data |


## High-priority issue hypotheses and validation methods

1) Functionality: Preprocessing regression
- Hypothesis: The `img = img / 255.0` line was removed in v1.1 causing magnitude mismatch and wrong predictions.
- Validation: Run failing unit tests; examine preprocessed max values (expected 1.0, seen 255.0).
- Fix Path: Reintroduce normalization; add unit tests and a regression test; roll forward.

2) Reliability (appointment analog): Missing idempotency keys
- Hypothesis: API accepts duplicate requests when client retries, creating duplicate appointments.
- Validation: Scan logs for repeated payloads or same user/time creating two records within milliseconds.
- Fix Path: Require idempotency_key at API boundary or use dedupe in persistence with unique constraint and transactional outbox.

3) Performance/Reliability: No timeouts for provider calls
- Hypothesis: A blocking call to external provider without timeout causes request threads to be tied up and system to degrade during provider slowness.
- Validation: Observe p50/p95 latencies and thread pool exhaustion during provider slowdowns.
- Fix Path: Add client-side timeout, retries with exponential backoff and circuit breaker.


## Suggested Immediate Tests
- Add unit test for preprocess_image range.
- Add integration test simulating duplicate request with same idempotency_key.
- Add test for provider timeout and retry behavior using `mocks/external_api.py`.


## Quick Fixes (if system is appointment scheduler)
- Idempotency: enforce `idempotency_key` or dedupe logic, return 200 for duplicates.
- Timeouts: add reasonable provider timeouts (e.g., 2s) and max retries (3) with exponential backoff.
- Circuit breaker: trip on sustained 5xx or timeouts and transition to graceful degradation.
- Saga/outbox: Persist appointment intent first then attempt provider booking using outbox to guarantee delivery and enable compensation.

