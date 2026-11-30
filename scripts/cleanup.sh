#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DAYS="${1:-30}"
[[ "$DAYS" =~ ^[0-9]+$ ]] || { echo "Usage: $0 [days]"; exit 2; }
find "$ROOT/var" -type f \( -name '*.log' -o -name '*.tar.gz' \) -mtime "+$DAYS" -print -delete
find "$ROOT/var/users" -type d -name 'run-*' -empty -mtime "+$DAYS" -print -delete 2>/dev/null || true
