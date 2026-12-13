#!/bin/bash
# duel_lab_run.sh <id> <bouts a session may last> <minutes a session may last> <sessions at most>
# Runs tools/duel_lab.py run, session after session: at most <bouts> bouts and <minutes> minutes each; a death
# ends a session.  Every session begins with the save of `make` put back (duel_lab.py does that itself before the
# login), so the figures are those of the profile throughout.  Everything of the character goes to
# logs/duel-lab/<id>/; this script prints one line a session.
# To stop: write logs/duel-lab/<id>/STOP (the session that is on ends cleanly) and, that no further one begins,
# logs/duel-lab/<id>/STOP-ALL.  A session that did not end cleanly (rc not 0 or 3) is the last.
# From the fifth argument on every one is passed on (blank separated), e.g. --after-death --stop-when-wounded.
# --after-death: a death does not end the session - after_death() runs in the loop and the
# character fights on in that session with what death left (as 顾星尘's loop would), those bouts counted apart.
# The fifth argument is a list, blank separated: --after-death as above, and --stop-when-wounded: the session
# ends as soon as the character is wounded or dead (the hall is made anew before every bout by the helper,
# tools/duel_lab.py refresh) - the next session begins with the save of `make` put back, whole.
cd "$(dirname "$0")/.." || exit 1
id=$1; bouts=${2:-40}; minutes=${3:-120}; sessions=${4:-1}; extra="${@:5}"   # every argument from the fifth on
mkdir -p "logs/duel-lab/$id"
for ((r = 1; r <= sessions; r++)); do
  if [ -e "logs/duel-lab/$id/STOP-ALL" ]; then
    echo "$(date '+%F %T') STOP-ALL is there: session $r not begun"
    break
  fi
  out="logs/duel-lab/$id/run-$(date +%Y%m%d-%H%M%S).out"
  python3 -X utf8 tools/duel_lab.py run "$id" "$bouts" "$minutes" $extra > "$out" 2>&1
  rc=$?
  echo "$(date '+%F %T') session $r rc=$rc $(grep -a 'lab: [0-9]* bouts, ' "$out" | tail -n 1 | cut -c1-160)"
  if [ $rc -ne 0 ] && [ $rc -ne 3 ]; then
    echo "$(date '+%F %T') rc=$rc: not a clean end - no further session (see $out)"
    break
  fi
done
