#!/usr/bin/env bash
# Setup Python environment and install requirements (UNIX-like shells)
python -m venv .venv; . .venv/bin/activate; pip install -r requirements.txt

echo "Setup complete"