#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_cmd="${PYTHON_CMD:-python}"
cd "$SCRIPT_DIR"
mkdir -p results logs

# Run pytest with JSON report
$python_cmd -m pytest tests --maxfail=1 --json-report --json-report-file results/results_post.json 2>&1 | tee logs/log_post.txt

# Derive simple metrics
$python_cmd - <<'PYCODE'
import json, pathlib
report_path = pathlib.Path('results/results_post.json')
out_path = pathlib.Path('results/results_post_summary.json')
if report_path.exists():
    data = json.loads(report_path.read_text())
    summary = {
        "total": data.get("summary", {}).get("total", 0),
        "passed": data.get("summary", {}).get("passed", 0),
        "failed": data.get("summary", {}).get("failed", 0),
        "skipped": data.get("summary", {}).get("skipped", 0),
        "duration": data.get("summary", {}).get("duration", 0),
    }
    out_path.write_text(json.dumps(summary, indent=2))
PYCODE
