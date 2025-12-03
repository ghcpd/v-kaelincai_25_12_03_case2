# Greenfield Replacement — Appointment Microservice (v2)

This design describes a small, robust appointment scheduling microservice intended to replace brittle legacy logic. It focuses on lifecycle mapping (init → in-progress → success/failure), idempotency, retry/backoff, timeouts, circuit-breaking, compensation/Saga patterns and migration strategy.

Goals
- Replace legacy system with testable, observable, and resilient microservice.
- Support appointment lifecycle: requested -> scheduled -> confirmed -> executed -> completed/failed -> cancelled.
- Provide idempotent API operations and retries with exponential backoff where needed.
- Use transactional outbox and Sagas for cross-service consistency (calendar, notifications, payments).
- Provide integrated testing harness and migration plan for dual-write / canary rollout.

Quick summary of components
- API: HTTP JSON endpoints (FastAPI) that expose appointment lifecycle operations.
- Worker: Background worker for outbox dispatch (deliver events to downstream services) with retry & backoff.
- Mock services: Calendar API and Notification API (to simulate external dependencies) for testing.
- Storage: A local file-backed or in-memory SQLite DB to hold appointment state + outbox for tests.
- Observability: Structured logs and metrics (request_id, appointment_id, masked fields).

Architecture & Decomposition
1. Appointment API (front door)
  - POST /appointments  (idempotent create)  -> returns appointment_id + status
  - GET /appointments/{id}
  - PATCH /appointments/{id} (update/cancel/confirm)

2. Appointment State Machine (single source of truth)
  - States: INIT -> PENDING -> SCHEDULED -> CONFIRMED -> EXECUTING -> COMPLETED | FAILED | CANCELLED
  - Transitions are driven by API calls and background events

3. Outbox & Sagas
  - All state-changing transactions write an outbox row (immutable): {id, appointment_id, event_type, payload, tries, status}
  - Outbox worker reads and dispatches events to downstream systems (calendar, notification) and handles retries/backoff
  - For multi-service changes (e.g., scheduling + payment), use Saga orchestration with compensation steps written as events

4. Idempotency & Concurrency
  - Create operation accepts an `Idempotency-Key` header and the API enforces de-duplication.
  - Writes are transactional — DB + outbox update in single transaction.
  - Each event contains unique `request_id` and `appointment_id` for correlation.

5. Timeouts & Circuit-breakers
  - Downstream client wrappers enforce timeouts and circuit state.
  - On transient remote errors, retry with exponential backoff; if repeated errors, switch to circuit-open and alert.

Data Model (JSON example)
- Appointment Summary
{
  "appointment_id": "uuid",
  "user_id": "user-123",
  "start_time": "2025-12-10T10:00:00Z",
  "end_time": "2025-12-10T10:30:00Z",
  "status": "PENDING", // INIT | PENDING | SCHEDULED | CONFIRMED | EXECUTING | COMPLETED | FAILED | CANCELLED
  "metadata": {...}
}

- Field constraints:
  - appointment_id: UUID string, required
  - user_id: string, required
  - start_time/end_time: ISO8601, start < end, required
  - status: enum string

Validation
- Strong validation for payloads (schema) to avoid silent failures
- Input sanitation and strict checks for scheduling window

Interfaces & Contracts
- API contract is JSON over HTTP
- Events in outbox are JSON with type and version:
{
  "request_id": "uuid",
  "appointment_id": "uuid",
  "event_type": "APPOINTMENT.SCHEDULED.v1",
  "payload": { ... },
  "timestamp": "..."
}

Migration plan / parallel run
1. Shadow writes: new service starts shadow-writing to new DB and local outbox while still writing to legacy system. No read/serve from v2 yet.
2. Dual-read: some percentage of reads served by v2 for verification while primary continues to be legacy.
3. Canary write: send low percentage of traffic to v2 for real scheduling actions, while keeping monitoring and rollback capabilities.
4. Full cutover: switch traffic to v2 reads+writes after verification; backfill any missing historical events from outbox.
5. Rollback: stop writing to v2, drain outbox and continue serving with legacy until another attempt.

Testing & Acceptance
- Unit tests for each state transition and validations
- Integration tests for idempotency, retry/backoff, timeout propagation, circuit-breaker opening, compensation flows
- E2E tests using mocks for calendar/notification

Next: implement a simple runnable prototype (FastAPI) + worker + mocks + tests in `oswe-mini-secondary` to validate these patterns and provide a one-click test harness.
