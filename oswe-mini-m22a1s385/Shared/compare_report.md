# Compare Report and Rollout Guidance

This initial report covers the greenfield scaffold run (no real provider) and lists what to collect for full evaluation.

Metrics to gather after running with provider in staging:
- pre/post success rate (>= 99.9% correctness)
- p50/p95 latency comparison
- errors and retries counts
- idempotency hit rate

Rollout guidance:
1. Canary: 1% production traffic for 24 hours
2. Shadow traffic: mirror 10% of production traffic to v2
3. Dual-write: only when idempotency and reconciliation are robust
4. Cutover window with rollback to v1 and rollback runbooks
