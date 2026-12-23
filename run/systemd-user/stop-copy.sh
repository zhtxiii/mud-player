#!/bin/bash
# stop-copy.sh - ExecStop of mud-copy.service (run/systemd-user/): ask the training of the copy to
# finish the way its STOP file does, and wait for the supervisor to end, so that the trainer gets to
# close its session (walk home to 城隍庙, save, quit) before systemd would simply kill it.  The twin
# of stop-training.sh.
#
# The STOP written here is not final: its text asks to "quit", so the supervisor exits once the
# trainer has ended (copy_keep.py), and this script takes the file away again afterwards - the next
# start of the unit goes on training.  A STOP file that is already there ("won", "hold", a pause
# somebody asked for by hand) is left alone.  When no supervisor runs at all there is nothing to
# ask for and nothing is written.
#
# Usage: run/systemd-user/stop-copy.sh [seconds to wait, 180 by default]

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
STOP_FILE="$ROOT/bot/logs/xingchener/STOP"
LIMIT="${1:-180}"
MARK="quit: systemd stop $(date '+%Y-%m-%d %H:%M:%S')"

pgrep -f '[c]opy_keep\.py' >/dev/null || exit 0
if [[ ! -e "$STOP_FILE" ]]; then
    echo "$MARK" > "$STOP_FILE"
    MINE=1
fi

deadline=$((SECONDS + LIMIT))
while pgrep -f '[c]opy_keep\.py' >/dev/null && (( SECONDS < deadline )); do
    sleep 2
done

# Only the file this script wrote is taken away, and only if nobody wrote another text into it.
if [[ "${MINE:-0}" == 1 && "$(head -n 1 "$STOP_FILE" 2>/dev/null)" == "$MARK" ]]; then
    rm -f "$STOP_FILE"
fi
exit 0
