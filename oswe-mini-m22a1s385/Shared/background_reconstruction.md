# Background Reconstruction - Inferred Legacy Context

## What I found (from `issue_project`)
- The `issue_project` contains an MNIST classifier with a known *preprocessing regression* (missing normalization) causing prediction failures.
- This repo is a small ML-driven service used for classification; core flows include model loading, image preprocessing, prediction, and test-driven verification.
- Dependencies: `numpy`, `Pillow`, `pytest` and a pre-trained model file `mnist_model.npy`.

## Hypothesized Legacy Business Context (appointment scenario)
- The user's request emphasized an appointment scheduling system; this suggests the `issue_project` is an example artifact and the real legacy system may be an external appointment service.
- Core flows for appointment service likely include: CreateAppointment, GetAppointment, CancelAppointment, and NotifyProvider.
- External dependencies: provider calendar API, auth provider, DB for persistence, eventing to notify downstream systems.

## Boundaries & Dependencies
- Public API boundary: REST endpoints for clients to request appointments
- Internal boundary: Orchestration between API, persistence, and provider adapters
- External dependencies: calendar/provider APIs, authentication token service, persistent DB, monitoring/event storage

## Key Uncertainties
- Is the legacy system the MNIST classifier or an appointment scheduler? The visible repo only shows classifier assets.
- Lack of logs, traffic patterns, DB schema, and production runbooks.
- Unknown current SLOs and operational constraints.

## Next Validation Steps
- Confirm which system is the migration target (classifier vs appointment scheduler).
- Collect production logs and DB snapshots.
- Collect API schema and provider error modes.

> If provided with request/traffic logs and DB schema I will map exact failure modes and make targeted proposals for idempotency, retries, and sagas.
