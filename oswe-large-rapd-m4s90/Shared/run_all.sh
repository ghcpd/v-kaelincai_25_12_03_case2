#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PRE_DIR="${ROOT}/../../issue_project"
POST_DIR="${ROOT}/.."
RESULTS_DIR="${ROOT}/results"
mkdir -p "${RESULTS_DIR}"

# Run pre (legacy)
PRE_RESULT="${RESULTS_DIR}/results_pre.json"
if [[ -d "${PRE_DIR}" ]]; then
  pushd "${PRE_DIR}" >/dev/null
  if python - <<'PY' >/dev/null 2>&1
import importlib.util
import sys
spec = importlib.util.find_spec('pytest')
sys.exit(0 if spec else 1)
PY
  then
    echo "[run_all] Running legacy tests..."
    if python -m pytest tests/test_regression.py -q >/tmp/pre_log 2>&1; then
      echo '{"summary": "passed"}' > "${PRE_RESULT}"
    else
      echo '{"summary": "failed"}' > "${PRE_RESULT}"
    fi
    cp /tmp/pre_log "${RESULTS_DIR}/pre_log.txt" || true
  else
    echo '{"summary": "skipped", "reason": "pytest not installed"}' > "${PRE_RESULT}"
  fi
  popd >/dev/null
else
  echo '{"summary": "skipped", "reason": "legacy project not found"}' > "${PRE_RESULT}"
fi

# Run post (v2)
POST_RESULT="${RESULTS_DIR}/results_post.json"
pushd "${POST_DIR}" >/dev/null
if [[ -x run_tests.sh ]]; then
  ./run_tests.sh || true
else
  echo "[run_all] run_tests.sh not executable; attempting bash run"
  bash run_tests.sh || true
fi
cp results/results_post.json "${POST_RESULT}" || echo '{"summary": "missing"}' > "${POST_RESULT}"
popd >/dev/null

# Aggregated metrics
python - <<'PY'
import json, pathlib
root = pathlib.Path('${RESULTS_DIR}')
def load(p):
    try:
        return json.loads(pathlib.Path(p).read_text())
    except Exception:
        return {"summary": "unavailable"}
pre = load(root / 'results_pre.json')
post = load(root / 'results_post.json')
agg = {
    'pre': pre,
    'post': post,
}
(root / 'aggregated_metrics.json').write_text(json.dumps(agg, indent=2))
print(json.dumps(agg, indent=2))
PY
