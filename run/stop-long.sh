#!/bin/bash
# stop-long.sh - Linux equivalent of stop-long.ps1 (added 2026-12-05): ask the long
# training to stop (its STOP file lets the scheduler finish cleanly and stops the
# supervisor), then wait for the processes to end.
#
# Usage: run/stop-long.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BOT="$ROOT/bot"
PID_FILE="$ROOT/run/long.pid"
STOP_FILE="$BOT/logs/xingchen/STOP"

echo "hold: stop-long.sh $(date '+%Y-%m-%d %H:%M:%S')" > "$STOP_FILE"
deadline=$((SECONDS + 90))
while (( SECONDS < deadline )); do
    if ! pgrep -f '[t]x_keep\.py|[t]x_sched\.py|[t]x_run\.py' >/dev/null; then
        break
    fi
    sleep 3
done
rm -f "$PID_FILE"
echo 'long training stopped'
