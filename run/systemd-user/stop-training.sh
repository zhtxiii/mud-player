#!/bin/bash
# stop-training.sh - ExecStop of mud-training.service (run/systemd-user/): ask the training to
# finish the way its STOP file does, and wait for the supervisor to end, so that the scheduler
# gets to close its session (walk home, save, quit) before systemd would simply kill it.
#
# The STOP written here is not final: its text asks to "quit", so the supervisor exits once the
# scheduler has ended (tx_keep.py), and this script takes the file away again afterwards - the
# next start of the unit goes on training.  A STOP file that is already there ("won", "hold",
# a pause somebody asked for by hand) is left alone.  When no supervisor runs at all (the unit's
# process ended by itself, or crashed) there is nothing to ask for and nothing is written.
#
# Usage: run/systemd-user/stop-training.sh [seconds to wait, 180 by default]
#        (systemd passes 150, inside the unit's TimeoutStopSec)

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
STOP_FILE="$ROOT/bot/logs/xingchen/STOP"
LIMIT="${1:-180}"
MARK="quit: systemd stop $(date '+%Y-%m-%d %H:%M:%S')"

pgrep -f '[t]x_keep\.py' >/dev/null || exit 0
if [[ ! -e "$STOP_FILE" ]]; then
    echo "$MARK" > "$STOP_FILE"
    MINE=1
fi

deadline=$((SECONDS + LIMIT))
while pgrep -f '[t]x_keep\.py' >/dev/null && (( SECONDS < deadline )); do
    sleep 2
done

# Only the file this script wrote is taken away, and only if nobody wrote another text into it.
if [[ "${MINE:-0}" == 1 && "$(head -n 1 "$STOP_FILE" 2>/dev/null)" == "$MARK" ]]; then
    rm -f "$STOP_FILE"
fi
exit 0
