#!/bin/bash
# stop-mud.sh - Linux equivalent of stop-mud.ps1 (added 2026-12-05).
#
# Stops the MUD driver started by start-mud.sh: SIGTERM first (the driver shuts down),
# SIGKILL only if it is still there ten seconds later.
#
# Usage: run/stop-mud.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="$ROOT/run/mudos.pid"

if [[ ! -f "$PID_FILE" ]]; then
    echo "mudos.pid not found; MUD does not appear to be running."
    exit 0
fi
pid="$(cat "$PID_FILE")"
if ! kill -0 "$pid" 2>/dev/null; then
    echo "pid $pid is not running (stale pid file removed)."
    rm -f "$PID_FILE"
    exit 0
fi
if ! grep -qa "driver" "/proc/$pid/cmdline" 2>/dev/null && [[ "$(cat "/proc/$pid/comm" 2>/dev/null)" != driver ]]; then
    echo "pid $pid is not a running driver (comm: $(cat "/proc/$pid/comm" 2>/dev/null || echo '?')) - left alone."
    exit 1
fi
kill -TERM "$pid"
for _ in $(seq 1 20); do
    if ! kill -0 "$pid" 2>/dev/null; then
        break
    fi
    sleep 0.5
done
if kill -0 "$pid" 2>/dev/null; then
    echo "MUD driver $pid did not exit on SIGTERM - killing it."
    kill -KILL "$pid"
fi
rm -f "$PID_FILE"
echo "MUD stopped (pid $pid)."
