#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="${1:-$ROOT/backups}"
mkdir -p "$OUT"
chmod 700 "$OUT"
if [[ ! -f "$ROOT/var/chaoxing_web.db" ]]; then echo "Database not found: $ROOT/var/chaoxing_web.db"; exit 1; fi
archive="$OUT/chaoxing-webui-$STAMP.tar.gz"
tar -czf "$archive" -C "$ROOT" var/chaoxing_web.db var/users .env
chmod 600 "$archive"
echo "$archive"
