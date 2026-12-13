#!/bin/bash
# session_check.sh <YYYY-MM-DD day> <HH:MM:SS since> - the check at a session change (run it in the background a few
# minutes before the end): waits for the dated "supervisor: launch N" line of <day> at or after <since> in long.out,
# then up to three minutes for the login's `gear: armor` line, and prints what is to be verified: the supervisor
# lines, the first lines of the new session, the model line, the processes with their start times, the code on disk
# (md5 and modification times), run_state and the status.
# (long.out holds the Windows-era lines too: a launch number or a time alone means nothing - always the date with it.)
cd "$(dirname "$0")/../.." || exit 2
DAY="$1"
SINCE="$2"
L=bot/logs/xingchen/long.out
until awk -v d="$DAY" -v s="$SINCE" '$1 == d && $2 >= s && /supervisor: launch/' "$L" | grep -q .; do sleep 5; done
n=0
until awk -v d="$DAY" -v s="$SINCE" '($1 == d && $2 >= s && /supervisor: launch/) {f=1} f' "$L" | grep -aq 'gear: armor' \
        || [ "$n" -ge 36 ]; do sleep 5; n=$((n + 1)); done
date '+%F %T'
echo "== supervisor lines of $DAY since $SINCE"
awk -v d="$DAY" -v s="$SINCE" '$1 == d && $2 >= s && /supervisor:/' "$L" | tail -4
echo "== the new session's first lines (after its launch line)"
awk -v d="$DAY" -v s="$SINCE" '($1 == d && $2 >= s && /supervisor: launch/) {f=1} f' "$L" | grep -a -v '^$' | head -45 | cut -c1-230
echo "== model line of the new session"
awk -v d="$DAY" -v s="$SINCE" '($1 == d && $2 >= s && /supervisor: launch/) {f=1} f' "$L" | grep -a 'model (tx_duel.py' | head -2 | cut -c1-260
echo "== CRASH lines since the launch: $(awk -v d="$DAY" -v s="$SINCE" '($1 == d && $2 >= s && /supervisor: launch/) {f=1} f' "$L" | grep -a -c 'CRASH')"
echo "== processes"
for p in $(pgrep -x python3); do
        if tr '\0' ' ' < "/proc/$p/cmdline" | grep -q 'tx_run.py\|tx_keep.py'; then
                echo "$p started $(ps -o lstart= -p "$p") :: $(tr '\0' ' ' < "/proc/$p/cmdline" | cut -c1-140)"
        fi
done
echo "== code on disk"
md5sum bot/tx_run.py bot/tx_duel.py bot/tx_keep.py | cut -c1-90
stat -c '%y %n' bot/tx_run.py bot/tx_duel.py bot/tx_keep.py | cut -c1-70
wc -l bot/tx_run.py
echo "== run_state"
python3 -I - <<'EOF'
import json, time
r = json.load(open('bot/logs/xingchen/run_state.json', encoding='utf-8'))
t = lambda k: time.strftime('%m-%d %H:%M:%S', time.localtime(r[k])) if r.get(k) else '-'
print({k: r.get(k) for k in ('armor', 'deaths', 'duel_deaths', 'bad_rooms', 'bag_lost', 'bel', 'lessons')})
print('pot_spent_t %s, pot_end_t %s, shield_after %s, duel_after %s' % (t('pot_spent_t'), t('pot_end_t'), t('shield_after'), t('duel_after')))
EOF
echo "== status"
cat bot/logs/xingchen/status.txt
