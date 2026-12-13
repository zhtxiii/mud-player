#!/bin/bash
# wait_duel.sh <HH:MM deadline> - returns when the first real duel is near (2026-12-13): the experience within 700 of
# duel_exp_min (status.txt), or the gate would open now (tools/gate_probe.py watch), or a 'duel' event is in
# run_events.log since this watch began, or the status is stale for 25 minutes, or at the deadline (a time already
# past means tomorrow).  Then read long.out for the "duel:" lines - the visit, every bout, the end.
cd "$(dirname "$0")/../.." || exit 2
LIM="$1"
NEAR="${2:-700}"
T=$(date -d "$(date +%F) $LIM" +%s)
[ "$T" -le "$(date +%s)" ] && T=$(date -d "$(date -d tomorrow +%F) $LIM" +%s)
SINCE="$(date '+%F %T')"
MY=bot/logs/xingchen
stale() { local a b; a=$(stat -c %Y $MY/status.txt 2>/dev/null || echo 0); b=$(date +%s); [ $((b - a)) -gt 1500 ]; }
while true; do
        X=$(grep -o 'exp=[0-9]*' $MY/status.txt 2>/dev/null | head -1 | cut -d= -f2)
        if [ -n "$X" ] && [ "$X" -ge 189300 ]; then echo "experience $X: within $NEAR of 190,000"; break; fi
        V=$(cd bot && python3 -X utf8 tools/gate_probe.py watch 2>/dev/null)
        if [ "$V" = open ]; then echo "the gate would open now"; break; fi
        if awk -v s="$SINCE" '$1 " " $2 >= s && $3 == "duel"' $MY/run_events.log | grep -q .; then echo "a duel event"; break; fi
        if stale; then echo "status stale"; break; fi
        [ "$(date +%s)" -ge "$T" ] && echo "deadline" && break
        sleep 30
done
date '+%F %T'; cat $MY/status.txt; echo ----
awk -v s="$SINCE" '$1 " " $2 >= s' $MY/run_events.log | cut -c1-300 | tail -12
echo ---- duel lines in long.out:
grep -a 'duel' $MY/long.out | tail -20 | cut -c1-300
