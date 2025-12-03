#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -f .venv/bin/activate ]]; then
  source .venv/bin/activate
fi

# run pytest and tee logs
pytest tests/test_post_change.py -q --disable-warnings 2>&1 | tee logs/log_post.txt

PYTEST_EXIT=${PIPESTATUS[0]}

python - <<'PY'
import json, pathlib
log_path = pathlib.Path('logs/log_post.txt')
events = {}
if log_path.exists():
    for line in log_path.read_text().splitlines():
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        evt = obj.get('event') or 'unknown'
        events[evt] = events.get(evt, 0) + 1
result = {
    'summary': 'completed',
    'events': events,
}
pathlib.Path('results/results_post.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
PY

exit ${PYTEST_EXIT}
