#!/usr/bin/env bash
set -euo pipefail
SESSION="chaoxing-webui"
if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "running"
  tmux list-panes -t "$SESSION" -F 'pid=#{pane_pid} command=#{pane_current_command}'
else
  echo "stopped"
  exit 1
fi
