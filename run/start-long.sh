#!/bin/bash
# start-long.sh - Linux equivalent of start-long.ps1 (added 2026-12-05): the supervisor of
# the long training (bot/tx_keep.py) as a detached process, so that it survives the end of
# the shell or agent session that started it.  The training bot is an ordinary telnet
# client of the local MUD (127.0.0.1:4000).  Stop it with run/stop-long.sh or with the
# STOP file (bot/logs/xingchen/STOP).  Starting it removes the STOP file - so a supervisor
# that is still shutting down because of that file is waited for first.
#
# Usage: run/start-long.sh

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BOT="$ROOT/bot"
PID_FILE="$ROOT/run/long.pid"
STOP_FILE="$BOT/logs/xingchen/STOP"
PY="${PYTHON:-python3}"

supervisors() { pgrep -f '[t]x_keep\.py' || true; }

deadline=$((SECONDS + 60))
while [[ -n "$(supervisors)" ]]; do
    if [[ ! -f "$STOP_FILE" ]]; then
        echo "long run already running (pid $(supervisors | tr '\n' ',' | sed 's/,$//'))"
        exit 0
    fi
    (( SECONDS < deadline )) || break
    sleep 2              # it is shutting down because of the STOP file
done
if [[ -n "$(supervisors)" ]]; then
    echo "long run still shutting down (pid $(supervisors | tr '\n' ',' | sed 's/,$//')); try again" >&2
    exit 1
fi

rm -f "$PID_FILE" "$STOP_FILE"
mkdir -p "$BOT/logs/xingchen"
cd "$BOT"
setsid nohup "$PY" -X utf8 tx_keep.py >>logs/xingchen/keep.out.log 2>>logs/xingchen/keep.err.log </dev/null &
echo $! > "$PID_FILE"
sleep 1
if ! kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    echo "the supervisor exited at once - see $BOT/logs/xingchen/keep.err.log" >&2
    rm -f "$PID_FILE"
    exit 1
fi
echo "long training supervisor started (pid $(cat "$PID_FILE"))"
