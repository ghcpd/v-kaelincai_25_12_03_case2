# Greenfield Analysis — Legacy `issue_project`

This document summarizes artifact collection, assumptions, the background reconstruction and a current-state scan / root-cause analysis.

---

## 1) Missing data and assumptions (clarifications)

If you want a precise migration / replacement plan, I need the following missing data or to confirm these assumptions:

- Missing data / questions
  - Logs or run-time traces from production or CI (stack traces, p99 latency, test durations).
  - Traffic and load profile (requests per second, concurrency, and data size distribution).
  - Backing storage details (long-term archival, DB schemas)—the sample repo is local-file model/data only.
  - Security / compliance constraints (PII handling, masking rules, RBAC requirements).
  - SLO targets for latency and accuracy vs. cost constraints for hosted infra.
  - Any service-level integrations (APIs, event stream, monitoring dashboards) that depend on this classifier in the real product.

- Working assumptions (if not provided, I will use these)
  - This repository is a *small local demo* and therefore the workload is low (batch or low-QPS inference).
  - Model is single-process, local-file based; no external DB or infra is currently required.
  - Primary business use-case is prediction correctness and simple pipelines (no online training).
  - Security requirements are minimal (no PII) but we will follow best-practice for masking audit logs.

---

## 2) Collection checklist (recommended items to collect from legacy environment)

The checklist helps to gather all artifacts necessary for a thorough migration:

- Code and tests
  - Source code repository and history (to understand regressions and commit-level cause)
  - Unit & integration tests + CI config

- Runtime data and artifacts
  - Example requests and responses (payloads) for the classifier
  - Any logs, stack traces, error traces, and debug files
  - Model artifacts (weights, versions) and training metadata
  - Test data / gold labels used for validation

- Traffic & operations
  - Traffic profiles / request rates & burst patterns
  - Error rate metrics by endpoint
  - Latency distribution (p50/p95/p99) for inference paths

- Storage and data store snapshots
  - DB schema snapshots and sample rows (if used)
  - Filesystem inputs used for model inference

- Observability / monitoring
  - Application logs format, severity levels, correlation keys
  - Monitoring dashboards and key metrics (request rate, errors, latency)

- Security & policy
  - Secrets management / location (if any)
  - Data access / retention policies

---

## 3) Background reconstruction (from repo artifacts)

From `issue_project` (src, tests, generate_test_data.py, README.md, KNOWN_ISSUE.md) I infer the following:

- Business context & purpose
  - This is a small demo/learning project that models an ML-based classifier for hand-written digits (MNIST). The purpose appears educational (showing how a regression/bug can break inference), or an intentionally simplified microservice.

- Core flows & boundaries
  - Inputs: single grayscale image (28×28) files on disk
  - Preprocess: resize -> grayscale -> flatten -> normalize (expected, but removed in v1.1)
  - Model: a small feed-forward network weights stored in a .npy file (local artifact)
  - Outputs: predicted digit and confidence (softmax over 10 classes)

- Dependencies
  - Python, NumPy, Pillow, Pytest
  - Local model files and test images; used only by local scripts / tests

- Observed correctness requirement
  - The model expects normalized input values in [0,1]; missing normalization leads to 255× incorrect scale used in inference.

- Key artifacts / evidence
  - `src/mnist_classifier.py` — code with missing normalization
  - `tests/test_regression.py` — failing regression tests that explicitly assert normalization and consistent predictions
  - `KNOWN_ISSUE.md` — detailed write-up identifying the missing normalization
  - `generate_test_data.py` — demonstrates model creation and expectations (explicitly states "expects normalized inputs")

- Major uncertainties
  - Whether this system is intended to be used as a real service or is purely demonstrative.
  - Real traffic characteristics, deployment targets, and SLOs.

---

## 4) Current-state scan & root-cause (summary table)

Category | Symptom | Likely Root Cause | Evidence / Needed Evidence
---|---:|---|---
Functionality | Predictions incorrect for many inputs; wrong class and low confidence | Missing pixel normalization before model inference (input scale mismatch) | `src/mnist_classifier.py` missing `img = img / 255.0`; failing tests in `tests/test_regression.py`; `KNOWN_ISSUE.md` describes the regression
Performance | No serious perf problems reported; single-process CPU-bound matrix mul | Small weights; no batching or concurrency; potential slowdowns when scaled | Profiling / p50/p95 timings missing; collect runtime latency and throughput
Reliability | Tests fail and indicate regression (3/7 tests failing); unhandled input validation | Lack of precondition checks on input; no circuit breakers or retries (not applicable to local process) | Tests & code show no validation of input ranges and no defensive programming
Security | No direct data security issues in demo; logs might not mask sensitive fields (if used in production) | No handling for secrets or access control; local file paths used — not secure for real deployment | No security docs; need threat model if used in production
Maintainability | Low test coverage for pre-processing/edge cases; single-file model; tight coupling | Critical data-path logic lacks unit tests and code review guard-rails | Tests exist but targeted; missing test for normalization earlier (but added now); code comments show removal of normalization
Cost | Very low (local). If scaled, naive approach leads to compute cost per request (no batching, no model server) | No scaling strategy; naive single-process inference would be inefficient for load | Missing cost/ops estimates; need infra architecture to estimate

---

### High-priority issue: Missing normalization

Hypothesis chain (why the bug breaks the system):
- H1: Model trained with input in [0,1].
- H2: v1.1 preprocess removed normalization => model receives inputs in [0,255].
- H3: Network activations are ~255× higher causing nonlinearities (ReLU saturation), wrong softmax distribution and incorrect predictions.

Validation methods:
- Unit: Call preprocess_image() and assert max pixel value ≤1.0 — `tests/test_preprocessing_output_range` covers this.
- Integration: Run `predict()` and `predict_with_confidence()` on pre-generated images and assert expected label/confidence.
- Re-run `generate_test_data.py` and compare behavior between fixed vs. bugged preprocessors.

Fix path & causal chain to verify fix:
- Add `img = img / 255.0` back to `preprocess_image()`.
- Re-run tests (unit + integration) — expected to pass.
- Add a guard assertion in `preprocess_image()` to panic/fail early if scale is outside [0,1] range to prevent future regressions.

---

## 5) Short recommendation

Because the root cause is a single missing line, a minimal fix is possible, but relying on a local single-file design for real systems is brittle. For a greenfield replacement, we should design a small, testable, service-based architecture with:

- Explicit validation & contract for inputs (schema/field constraints and test harness)
- Idempotent APIs, strong correlation IDs
- Observability: structured logs, metrics (errors, latencies), and tracing
- Resilience: timeouts/circuit breakers for external calls, retries with backoff where needed
- Migration plan: allow dual-write / shadow testing and canary deployment

---

End of analysis. Next step: design a greenfield replacement with service decomposition, interfaces, state-machine, migration plan, and acceptance tests.
