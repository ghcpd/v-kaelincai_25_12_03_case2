# Greenfield Replacement - Design Document

## Target State (Appointment Service)
- REST API gateway for client requests
- Appointment service (stateless) for validation, idempotency, and orchestration
- Persistence: transactional DB for appointment intents and final state
- Outbox/Worker: reliable delivery to external providers (provider adapter) with retries and compensation
- Provider Adapter(s): encapsulate provider-specific calls with timeout and retry strategy
- Observability: structured logging, metrics, tracing and audit table

## Service Decomposition
- api-gateway (ingress) - validates requests, authenticates, enforces quotas
- appointment-service (orchestrator) - applies business rules, idempotency guard, writes appointment intent, emits outbox event
- outbox-worker - reads outbox table, calls provider adapter, records provider_id and attempts; on repeated failure marks for manual review
- provider-adapter - handles provider HTTP calls, with timeouts/circuit breaker
- audit-service - supports reconciliation and repair tasks

## Key Non-Functional Requirements
- Idempotency: required for CreateAppointment requests; dedupe by idempotency_key
- SLOs: p95 end-to-end latency < 500ms for fast provider; p99 < 3s; availability 99.95%
- Retry policy: exponential backoff with jitter; max 3 retries for transient provider errors
- Circuit Breaker: open after threshold of failures within window (e.g., 5 failures in 1 minute)

## Unified State Machine (Appointment lifecycle)
- INIT -> INTENT_CREATED -> BOOKING_IN_PROGRESS -> BOOKED -> NOTIFIED
- FAIL states: BOOKING_FAILED -> COMPENSATING -> COMPENSATED or MANUAL_REVIEW
- Idempotent transitions keyed by request_id / idempotency_key

## ASCII Architecture Diagram

Client -> API Gateway -> Appointment Service -> DB (Appointments + Outbox)
                                      |-> Outbox Worker -> Provider Adapter -> Provider API

## Idempotency Pattern
- API: require `idempotency_key` or generate server-side if absent; store with unique constraint on (client_id, idempotency_key)
- On duplicate: return existing appointment record with 200 and idempotency_key

## Retry / Backoff
- Use immediate retry with fixed small delay for next worker runs: backoff=t * 2^n + jitter; max_retries=3
- For API-level provider calls, circuit breaker and short timeout (e.g., 2s)

## Saga / Outbox
- Use transactional outbox: write appointment intent and outbox event in single DB transaction; outbox_worker reads and sends to provider.
- Compensating action: if provider succeeded but later failed during notification, use compensation to cancel provider booking.

## Migration Plan
- Shadow-traffic & dual-read mode: Start by sending read-only traffic to v2 (compare responses to v1)
- Dual-write: write to both v1 and v2 for a period and compare results offline
- Cutover: switch clients to v2 for writes once success rate meets threshold (e.g., 99.9% correctness)
- Rollback path: switch back to v1; use idempotency_key to avoid duplicates
- Backfill: scan pre-images and generate outbox events for missed provider bookings

## API Schema Examples

POST /v1/appointments
{
  "client_id": "string",          // required
  "start_time": "ISO8601",
  "end_time": "ISO8601",
  "provider_id": "string",       // optional
  "idempotency_key": "string",   // recommended
  "metadata": {"string":"string"} // optional
}

Response 201
{
  "appointment_id": "uuid",
  "idempotency_key": "string",
  "status": "INTENT_CREATED"
}

Field constraints:
- client_id: max 255 chars
- idempotency_key: UUID or client-generated string; TTL 7 days
- start_time/end_time: ISO8601 UTC, start_time < end_time

## Observability & Logging Schema
- Structured logs with fields: request_id, idempotency_key, client_id, step, duration_ms, outcome, provider_error_code
- Mask PII: do not log full tokens, SSNs or credit card numbers

## Security
- Auth: JWT or API keys with scope restrictions
- Audit: immutable audit table and append-only logs

## Rollout Safety
- Feature flags for canaries
- Monitoring dashboards for success rate, retry counts, idempotency hits, circuit-breaker state

