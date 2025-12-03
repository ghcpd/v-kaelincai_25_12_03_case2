# Shared Orchestration

## How to Run
```bash
./run_all.sh
```
PowerShell:
```powershell
./run_all.ps1
```

Artifacts:
- `results/results_pre.json` — legacy test JSON
- `results/results_post.json` — new test JSON
- `results/aggregated_metrics.json` — consolidated summary
- `logs/legacy_tests.log` — legacy run output

## Interpretation
- Legacy tests are expected to fail (regression intentionally present).
- New tests should pass; investigate `logs/log_post.txt` & structured logs for details.

## Limits
- No real persistence/HTTP; mocks only.
- Latency numbers are not representative; adjust when instrumented against real services.
