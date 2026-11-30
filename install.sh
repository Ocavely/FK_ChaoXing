#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || {
  echo "python3 is not installed. Install Python 3.11-3.13 first."
  exit 1
}
command -v tmux >/dev/null 2>&1 || {
  echo "tmux is not installed. On Debian/Ubuntu run: apt update && apt install -y tmux"
  exit 1
}

if [[ ! -d venv ]]; then
  "$PYTHON" -m venv venv
fi
./venv/bin/python -m pip install --upgrade pip setuptools wheel
./venv/bin/pip install -r requirements.txt
mkdir -p var
chmod 700 var

if [[ ! -f .env ]]; then
  ./venv/bin/python setup.py
else
  echo ".env already exists; keeping current configuration."
fi

echo "Installation complete. Run ./start.sh"
