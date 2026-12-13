#!/bin/bash
# test_round.sh - measure prey in the game with the training unit stopped (one character, one connection).
#
#   bash bot/tools/test_round.sh <tag>            from the project root; the unit must be inactive
#
# What it does: while the tests run, status.txt is sampled every two seconds into
# logs/xingchen/status_trace_<tag>.txt (time, exp, kee, gin, water, inner strength, room); then
#   --test prey 20 小兵 , --test prey 12 渔夫 , --test prey 8 衙役   (k of each: run_cfg.json's prey_k)
# each with its log in logs/xingchen/test_prey_<camp|fisher|yayi>_<tag>.out, and the event line of
# every block in run_events.log.  Written 2026-12-07 (E record 十八.q).
cd "$(dirname "$0")/.." || exit 1
T=${1:?tag}
MY=logs/xingchen
if [ -f $MY/STOP ]; then echo "STOP file present - remove it first (a hold in it stops the training for good)"; exit 1; fi
if [ "$(systemctl --user is-active mud-training)" = active ]; then echo "the training unit is active - stop it first"; exit 1; fi
( while true; do
    echo "$(date +%T) $(tr '\n' ' ' < $MY/status.txt | grep -o 'exp=[0-9]*\|kee=[0-9]*/[0-9]*\|gin=[0-9]*%\|water=[0-9]*\|force=[0-9]*/[0-9]*\|room=[^ ]*' | tr '\n' ' ')"   # the room column was garbled by sed back-references beyond \9 (2026-12-07)
    sleep 2
  done ) > $MY/status_trace_$T.txt &
SAMPLER=$!
for spec in "20 小兵 camp" "12 渔夫 fisher" "8 衙役 yayi"; do
    set -- $spec
    python3 -X utf8 tx_run.py --test prey "$1" "$2" > $MY/test_prey_$3_$T.out 2>&1
    echo "$3: rc=$? $(tail -n 1 $MY/test_prey_$3_$T.out | cut -c1-160) | $(date +%T)"
    sleep 5
done
kill $SAMPLER 2>/dev/null
echo "done $(date +%T)"
