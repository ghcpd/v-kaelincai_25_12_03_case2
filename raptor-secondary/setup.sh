#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python_cmd="${PYTHON_CMD:-python}"

cd "$SCRIPT_DIR"
$python_cmd -m pip install -r requirements.txt
