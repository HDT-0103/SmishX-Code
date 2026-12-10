#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON_EXE="${PYTHON_EXE:-python}"
"$PYTHON_EXE" scripts/audit_data.py
"$PYTHON_EXE" -m pytest tests -q
"$PYTHON_EXE" scripts/preflight.py
if [[ "${1:-}" == "--smoke" ]]; then
  "$PYTHON_EXE" -m experiments.run --config experiments/configs/Q1.json --split dev --limit 10 --max-calls 30 --max-total-tokens 300000 --run-tag operator-smoke
fi
