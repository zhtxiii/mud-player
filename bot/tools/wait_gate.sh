#!/bin/bash
# wait_gate.sh <HH:MM deadline> [floor] - stays in the background until the duel gate is near: returns when the
# gate's model (tools/gate_probe.py, from status.txt) gives us at least <floor> (0.89 unless given) of the decided
# bouts, when the gate would open now, when a 'duel' event is in run_events.log, when the status is stale for 25
# minutes, or at the deadline (today, or tomorrow when that time is already past).
cd "$(dirname "$0")/../.." || exit 2
LIM="$1"
FLOOR="${2:-0.89}"
T=$(date -d "$(date +%F) $LIM" +%s)
[ "$T" -le "$(date +%s)" ] && T=$(date -d "$(date -d tomorrow +%F) $LIM" +%s)
SINCE="$(date '+%F %T')"                     # a 'duel' event counts only from now on
stale() { local a b; a=$(stat -c %Y bot/logs/xingchen/status.txt 2>/dev/null || echo 0); b=$(date +%s); [ $((b - a)) -gt 1500 ]; }
while true; do
        V=$(cd bot && python3 -X utf8 tools/gate_probe.py watch 2>/dev/null)
        [ "$V" = open ] && break
        F=$(cd bot && python3 -X utf8 tools/gate_probe.py value 2>/dev/null)
        [ -n "$F" ] && awk -v f="$F" -v l="$FLOOR" 'BEGIN { exit !(f >= l) }' && break
        awk -v s="$SINCE" '$1 " " $2 >= s && $3 == "duel"' bot/logs/xingchen/run_events.log | grep -q . && break
        stale && break
        [ "$(date +%s)" -ge "$T" ] && break
        sleep 60
done
date '+%F %T'; cd bot && python3 -X utf8 tools/gate_probe.py; echo ----
awk '$3 == "duel" || $3 == "shuttle" || $3 == "lesson"' logs/xingchen/run_events.log | tail -12 | cut -c1-300
