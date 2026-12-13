#!/bin/bash
# wait_pot.sh <HH:MM deadline> ["launch N"] [HH:MM:SS since] - stays in the background while the old man is fought in
# cycles; returns when a pot event since <since> ends in anything but (pot) / (time), a lesson since then is refused,
# a stretch with ten or more of our blows landed and none paid (patch_potwarm),
# a CRASH line appears in long.out after the session's dated "supervisor: <launch N>" line, the status is stale for
# 25 minutes, or the deadline is past.  Prints status and the events since <since>.
# The deadline is today, or tomorrow when that time is already past (16:38 on 12-12: a "0030" was read as
# "1638 >= 0030" and the waiter returned at once); the events of tomorrow count too.
# (2026-12-12 08:34: long.out holds the Windows-era lines too - a "supervisor: launch 6" of 2026-11-28 is in it;
#  never look for a launch number or a time there without the date.)
cd "$(dirname "$0")/../.." || exit 2
LIM="$1"
MARK="${2:-launch 6}"
SINCE="${3:-08:37:00}"
D1=$(date +%F)
D2=$(date -d tomorrow +%F)
T=$(date -d "$D1 $LIM" +%s)
[ "$T" -le "$(date +%s)" ] && T=$(date -d "$D2 $LIM" +%s)
LOG=bot/logs/xingchen/run_events.log
stale() { local a b; a=$(stat -c %Y bot/logs/xingchen/status.txt 2>/dev/null || echo 0); b=$(date +%s); [ $((b - a)) -gt 1500 ]; }
since() { awk -v d1="$D1" -v d2="$D2" -v s="$SINCE" '($1 == d1 && $2 >= s) || $1 == d2' "$LOG"; }
while true; do
        E=$(since | awk '$3 == "pot"')
        if echo "$E" | grep -aq '(spent)$\|(down)$\|(fled)$\|(lost)$\|(stop)$'; then break; fi
        # (patch_potwarm) a stretch in which ten or more of our blows landed and not one was paid: our attack
        # power is above the copy's dodge power - the warm-up of a fresh copy (it must end within minutes)
        if echo "$E" | grep -aqE ': [0-9]+ bouts, ([1-9][0-9]+) of ours landed, [0-9]+ of his \([0-9]+/h\), \+0 exp \+0 pot '; then break; fi
        if since | awk '$3 == "lesson"' | grep -aq 'refused\|not taught'; then break; fi
        if tail -c 300000 bot/logs/xingchen/long.out | awk -v m="supervisor: $MARK" 'index($0, m) && $0 ~ /^[0-9][0-9][0-9][0-9]-/ {f=1} f' | grep -aq 'CRASH'; then break; fi
        if stale; then break; fi
        [ "$(date +%s)" -ge "$T" ] && break
        sleep 15
done
date '+%F %T'; cat bot/logs/xingchen/status.txt; echo ----
since | cut -c1-330 | tail -80
