#!/usr/bin/env bash
# Run tests and collect results
pytest -q tests --disable-warnings --maxfail=1 || true
python -c "import json; print(json.dumps({'note':'collect metrics manually'}, indent=2))"
