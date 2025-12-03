# OSWE Large RAPD M4 S90 - Rollout & Comparison

## Run
```bash
# from oswe-large-rapd-m4s90/Shared
bash run_all.sh
```

## Outputs
- `results/results_pre.json`: legacy test outcome (issue_project)
- `results/results_post.json`: v2 test outcome (this project)
- `results/aggregated_metrics.json`: combined summary
- `../results/results_post.json`: v2 metrics (events counts)
- `../logs/log_post.txt`: structured logs

## Notes
- Legacy tests may be skipped if `pytest` not installed (per instruction).
- V2 tests use in-memory components; no external calls.
- Structured logs mask sensitive fields and include `request_id`.
