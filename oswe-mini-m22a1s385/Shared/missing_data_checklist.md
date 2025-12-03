# Missing Data & Collection Checklist ✅

## Missing Items (high priority)
- Access to production logs (last 30 days) including request/response payloads and stack traces.
- Schemas for input payloads and persistence model (DB schema, migrations).
- Traffic volumes: requests/sec, burst patterns, peak retention windows.
- Downstream provider SLAs and error modes (timeouts, 5xx, rate limits).
- Authentication and authorization mechanics (tokens, scopes, rotation schedule).
- Database connection details, backup snapshots, retention policy.
- Current circuit-breaker or retry middleware configuration in prod.

## Assumptions (document these and confirm)
- Legacy system implements appointment booking with external provider (calendar API).
- Idempotency often missing leading to duplicate bookings.
- External provider may return 5xx errors and occasional slow responses.
- Single-region deployment with on-prem DB; migration will be to managed DB or cloud.

## Checklist for data collection
- [ ] Pull 30 days of logs (annotated by request ID) and sample payloads
- [ ] Export DB snapshot (schema + sample rows for appointments, audit table)
- [ ] Identify relevant feature flags and toggles
- [ ] Record current SLOs (p99 latency, error budget)
- [ ] Gather runbooks and incident postmortems for outages in last 12 months

## How to provide files
Place redacted logs and DB export under `oswe-mini-m22a1s385/Shared/evidence/` and update this checklist.
