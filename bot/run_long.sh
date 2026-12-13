#!/bin/bash
# run_long.sh - keep the training of 顾星晨 running for days.
#
# The scheduler (tx_sched.py) is started again at once whenever it ends, so that a lost
# connection means a few seconds of link-death and then a reconnect to the same body.  A
# STOP file (logs/xingchen/STOP) lets the scheduler finish, and stops this loop too.
# Output: logs/xingchen/long.out (every launch adds a "supervisor: launch" line).
cd "$(dirname "$0")" || exit 1
OUT=logs/xingchen/long.out
N=0
while true; do
  if [ -f logs/xingchen/STOP ]; then
    echo "$(date +%H:%M:%S) supervisor: STOP file present - not relaunching" >> "$OUT"
    echo "exit=stopped" >> "$OUT"
    break
  fi
  N=$((N+1))
  echo "$(date +%H:%M:%S) supervisor: launch $N" >> "$OUT"
  T0=$(date +%s)
  python -X utf8 tx_sched.py 100000 >> "$OUT" 2>&1
  CODE=$?
  echo "exit=$CODE ($(date +%H:%M:%S))" >> "$OUT"
  # a run that ended at once is an error that would repeat: wait a little, but never long -
  # after 24 h of online time the body must be re-attached within 15 minutes
  if [ $(( $(date +%s) - T0 )) -lt 120 ]; then sleep 15; else sleep 4; fi
done
