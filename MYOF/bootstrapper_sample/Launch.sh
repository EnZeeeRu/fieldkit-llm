#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -x ".venv/bin/python" ]; then
  exec ".venv/bin/python" bootstrapper.py "$@"
fi
PY_CMD="$(command -v python3 || command -v python || true)"
if [ -z "$PY_CMD" ]; then
  echo "[FORK BOOTSTRAPPER] Python 3.10+ not found."
  exit 1
fi
exec "$PY_CMD" bootstrapper.py "$@"
