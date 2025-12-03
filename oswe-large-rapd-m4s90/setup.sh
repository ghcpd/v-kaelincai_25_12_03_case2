#!/usr/bin/env bash
set -euo pipefail
if [[ -n "${SKIP_VENV:-}" ]]; then
  echo "[setup] SKIP_VENV set; skipping venv creation"
else
  python -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
fi
