#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG="$ROOT/var/webui.log"
touch "$LOG"
tail -n 100 -f "$LOG"
