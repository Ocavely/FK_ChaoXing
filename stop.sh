#!/usr/bin/env bash
set -euo pipefail
SESSION="chaoxing-webui"
if tmux has-session -t "$SESSION" 2>/dev/null; then
  tmux kill-session -t "$SESSION"
  echo "Chaoxing WebUI stopped."
else
  echo "Chaoxing WebUI is not running."
fi
