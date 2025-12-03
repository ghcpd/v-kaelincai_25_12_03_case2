#!/usr/bin/env bash
# Run pytest suite and collect results
pytest -q tests --maxfail=1
RET=$?
python - << 'PY'
import json, glob
res = {'retcode': %d}
print(json.dumps(res, indent=2))
PY
exit $RET
