#!/usr/bin/env bash
# Build the single-file executable for the current OS (Linux/macOS): dist/CPU-Scheduling-Simulator
set -euo pipefail
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/pyinstaller --noconfirm --clean scheduler_sim.spec
echo "Done: dist/CPU-Scheduling-Simulator"
