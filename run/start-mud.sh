#!/bin/bash
# start-mud.sh - Linux equivalent of start-mud.ps1 (added 2026-12-05, the move to this machine).
#
# Generates the FluffOS runtime config from the repo's bin/config.ES2.in (the same
# substitution start-mud.ps1 does: __ROOT__ -> repository root) and launches the Linux
# driver (the official FluffOS build of the same version, 2026.1101) as a detached
# process listening on 0.0.0.0:4000 (every interface, i.e. the whole LAN; until 2026-12-26: 127.0.0.1).
#
# Nothing inside the MUD-ES2 repository is modified by this script.
#
# Usage: run/start-mud.sh            detached driver; prints "MUD server is ready" once port 4000
#                                    is listening (about two seconds)
#        MUD_FOREGROUND=1 run/start-mud.sh   the same driver in the foreground (for systemd)
# When the user units of run/systemd-user/ are installed the server is started by them
# (systemctl --user start mud-server.service); this script then only says that it runs.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO="$ROOT/MUD-ES2"
DRIVER="$ROOT/_downloads/fluffos-2026.1101/linux-static/extracted/driver"
PID_FILE="$ROOT/run/mudos.pid"
OUT_LOG="$ROOT/run/driver.out.log"
ERR_LOG="$ROOT/run/driver.err.log"
DEBUG_LOG="$ROOT/run/log/debug.log"
CONFIG="$ROOT/run/config.linux"
PORT=4000

if [[ -f "$PID_FILE" ]]; then
    old="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [[ -n "$old" ]] && kill -0 "$old" 2>/dev/null; then
        echo "MUD already running (pid $old)."
        exit 0
    fi
    rm -f "$PID_FILE"
fi

if [[ ! -x "$DRIVER" ]]; then
    echo "driver not found or not executable: $DRIVER" >&2
    exit 1
fi

# A port in use by somebody else must not be taken over (somebody may be playing).
if ss -ltn 2>/dev/null | awk '{print $4}' | grep -qE "[:.]${PORT}\$"; then
    echo "port $PORT is already in use by another process - not starting (see: ss -ltnp 'sport = :$PORT')." >&2
    exit 1
fi

mkdir -p "$ROOT/run/log"

# The official Linux build of this driver version carries only ICU's 64-byte stub data
# table, so the first text that is not pure ASCII (explode() on the Chinese config files
# in /adm/daemons/natured) crashes it.  ICU recognises the stub and falls back to a data
# file found through ICU_DATA: icudt73l.dat of the ICU 73.2 release.
ICU_DIR="$ROOT/_downloads/fluffos-2026.1101/linux-static/icu-data"
if compgen -G "$ICU_DIR/icudt*.dat" > /dev/null; then
    export ICU_DATA="$ICU_DIR"
else
    echo "WARNING: no ICU data file in $ICU_DIR - the driver will crash while loading natured." >&2
fi

# The same substitution as bin/startmud and start-mud.ps1: __ROOT__ -> repository root.
# (The template has Windows line endings; they are dropped here.)
sed -e "s%__ROOT__%$REPO%g" "$REPO/bin/config.ES2.in" | tr -d '\r' > "$CONFIG"

# Keep the previous generation of the logs instead of overwriting it.
for f in "$OUT_LOG" "$ERR_LOG" "$DEBUG_LOG"; do
    [[ -f "$f" ]] && mv -f "$f" "$f.old"
done
: > "$OUT_LOG"
: > "$ERR_LOG"

# The working directory is run/: the driver opens "log/debug.log" relative to it.
cd "$ROOT/run"

# MUD_FOREGROUND=1 (the unit run/systemd-user/mud-server.service): the driver replaces this
# shell, so that systemd watches the driver itself and starts it again after a crash or a
# reboot; its output goes where the unit sends it.  The pid file keeps stop-mud.sh working
# (the unit removes it afterwards).
if [[ "${MUD_FOREGROUND:-0}" == 1 ]]; then
    echo $$ > "$PID_FILE"
    exec "$DRIVER" "$CONFIG"
fi

# Detached from this terminal and this session: the server outlives the shell that started it.
setsid nohup "$DRIVER" "$CONFIG" >>"$OUT_LOG" 2>>"$ERR_LOG" </dev/null &
echo $! > "$PID_FILE"

# Wait (up to two minutes) until the driver listens.
t=0
while [[ $t -lt 240 ]]; do
    if ss -ltn 2>/dev/null | awk '{print $4}' | grep -qE "[:.]${PORT}\$"; then
        echo "MUD server is ready on 0.0.0.0:$PORT (pid $(cat "$PID_FILE"), about $((t / 2)) seconds)."
        echo "Logs: $OUT_LOG, $DEBUG_LOG"
        exit 0
    fi
    if ! kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
        echo "The MUD driver exited at once - see $ERR_LOG and $OUT_LOG:" >&2
        tail -n 15 "$ERR_LOG" "$OUT_LOG" >&2 2>/dev/null || true
        rm -f "$PID_FILE"
        exit 1
    fi
    sleep 0.5
    t=$((t + 1))
done

echo "The MUD driver did not open port $PORT in time. See $ERR_LOG and $OUT_LOG." >&2
exit 1
