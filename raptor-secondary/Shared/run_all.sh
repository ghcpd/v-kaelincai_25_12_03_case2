#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_CMD="${PYTHON_CMD:-python}"
LEGACY_DIR="$ROOT_DIR/../issue_project"
NEW_DIR="$ROOT_DIR/../raptor-secondary"
RESULTS_DIR="$ROOT_DIR/results"
mkdir -p "$RESULTS_DIR" "$ROOT_DIR/logs"

# Legacy tests
cd "$LEGACY_DIR"
$PYTHON_CMD -m pytest tests/test_regression.py --json-report --json-report-file "$RESULTS_DIR/results_pre.json" 2>&1 | tee "$ROOT_DIR/logs/legacy_tests.log" || true

# New system tests
cd "$NEW_DIR"
./run_tests.sh || true

# Copy post results
if [ -f "$NEW_DIR/results/results_post.json" ]; then
  cp "$NEW_DIR/results/results_post.json" "$RESULTS_DIR/results_post.json"
fi

# Aggregated metrics
cd "$ROOT_DIR"
$PYTHON_CMD - <<'PYCODE'
import json, pathlib
root = pathlib.Path(__file__).resolve().parent
pre = root / 'results' / 'results_pre.json'
post = root / 'results' / 'results_post.json'
out = root / 'results' / 'aggregated_metrics.json'

def load(path):
    if not path.exists():
        return {}
    return json.loads(path.read_text())

pre_data = load(pre).get('summary', {})
post_data = load(post).get('summary', {})
metrics = {
    'legacy': pre_data,
    'new': post_data,
    'delta_passed': post_data.get('passed', 0) - pre_data.get('passed', 0),
    'delta_failed': post_data.get('failed', 0) - pre_data.get('failed', 0),
}
out.write_text(json.dumps(metrics, indent=2))
PYCODE
