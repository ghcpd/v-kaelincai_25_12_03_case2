#!/usr/bin/env bash
set -euo pipefail

# Run new-system integration test runner
python tests/run_local.py

# Try to run legacy project's tests (if pytest available)
if command -v pytest >/dev/null 2>&1; then
  echo "Running legacy tests in ../issue_project (pytest)"
  (cd ../issue_project && pytest tests/test_regression.py -q) || true
else
  echo "pytest not found; skipping legacy tests. To run them, install pytest and run: (cd ../issue_project && pytest tests/test_regression.py)"
fi

# Compare artifacts (post results already written by run_local.py)
python - <<'PY'
import json
from pathlib import Path
post=Path('results/results_post.json').read_text()
print('post results excerpt:\n', post[:1000])
PY
