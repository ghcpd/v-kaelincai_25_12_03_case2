# Structured Logging Schema

All logs MUST be JSON structured, keys:
- timestamp: ISO8601 UTC
- request_id: UUID
- idempotency_key: string|null
- client_id: string|null
- service: string (e.g., appointment-service)
- level: INFO|WARN|ERROR|DEBUG
- step: string (e.g., validate, persist_intent, provider_call)
- duration_ms: integer
- outcome: OK|ERROR|RETRY|COMPENSATED
- error_code: optional provider error code

Sensitive fields:
- `auth_token`, `credit_card` must be masked or excluded

Example:
{
  "timestamp":"2025-12-03T12:34:56Z",
  "request_id":"...",
  "idempotency_key":"...",
  "client_id":"client-123",
  "service":"appointment-service",
  "level":"INFO",
  "step":"persist_intent",
  "duration_ms":12,
  "outcome":"OK"
}
