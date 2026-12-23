#!/bin/bash
# copy_duel_run.sh <what copy_duel.py takes>   (2026-12-22)
# Stops the training unit mud-copy.service (the trainer closes its session: home, save, quit), runs
# bot/copy_duel.py with these arguments - the copy's bouts against 柳淳风 - and starts the training again,
# whatever came of the bouts.  The output of the bouts: logs/xingchener/duel-<time>.out and the log.
# A STOP file that says hold/won is not touched: then nothing is run.
cd "$(dirname "$0")/.." || exit 1
if [ -e logs/xingchener/STOP ] && grep -qi "hold\|^won" logs/xingchener/STOP; then
  echo "STOP file is final: $(head -c 120 logs/xingchener/STOP)"; exit 1
fi
systemctl --user stop mud-copy || { echo "the unit did not stop"; exit 1; }
out="logs/xingchener/duel-$(date +%Y%m%d-%H%M%S).out"
python3 -X utf8 copy_duel.py "$@" > "$out" 2>&1
rc=$?
systemctl --user start mud-copy
echo "$(date '+%F %T') copy_duel rc=$rc ($out)"
grep -a "duel" logs/xingchener/long.out | tail -n 25 | cut -c1-220
exit $rc
