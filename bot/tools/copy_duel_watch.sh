#!/bin/bash
# copy_duel_watch.sh - the end of the copy's goal (2026-12-22): the bouts against 柳淳风 once it is trained for them.
#   * waits for logs/xingchener/DUEL_READY, which copy_run.py writes when 招架, 剑法 and 轻功 are at what the
#     experience allows (and at least 126) - the user's order “招架，剑法，轻功”, their goal “通过练级后打败他”;
#   * meanwhile, every ten minutes: is the training running?  mud-copy inactive for half an hour without a final
#     STOP file, or a STOP that says hold / won: one plain push, and the watch ends;
#   * then a push, and the bouts: tools/copy_duel_run.sh 20 stops the training for them and starts it again
#     (bot/copy_duel.py: twenty accepted bouts at most in one visit; the visit ends earlier when the body has no
#     wounds to spare - the effective kee below 800, some twenty lost bouts, for a wound closes by one point a
#     heal_up);
#   * until at least DUEL_MIN bouts are fought since then and one of them is won: at most DUEL_RUNS visits,
#     DUEL_GAP seconds apart (the bouts of every visit count);
#   * a bout won - the goal: a 重要警告 with ringing; otherwise a plain push.  logs/xingchener/DUEL_DONE ends the
#     watch, duel_watch.log tells what happened.
# Start it from the project root:
#   systemd-run --user --unit=mud-copy-duel-watch bash "$PWD/bot/tools/copy_duel_watch.sh"
# or as a background task:  bash bot/tools/copy_duel_watch.sh
cd "$(dirname "$0")/../.." || exit 2
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
MY=bot/logs/xingchener
DUEL="evidence/於兰天武/copy-duel"
MIN=${DUEL_MIN:-20}
RUNS=${DUEL_RUNS:-6}
GAP=${DUEL_GAP:-7200}
log() { echo "$(date '+%F %T') $*" >> "$MY/duel_watch.log"; }

gone=0
while [ ! -e "$MY/DUEL_READY" ]; do
        if [ -e "$MY/STOP" ] && grep -qi "hold\|^won" "$MY/STOP"; then
                log "the training is stopped for good: $(head -c 120 "$MY/STOP")"
                bash bot/tools/bark.sh "副本：训练停了，比试没有进行" "顾星尘二的训练停住了（$(head -c 80 "$MY/STOP")），没有去和柳淳风比试。看 bot/logs/xingchener/long.out。"
                exit 1
        fi
        if systemctl --user is-active --quiet mud-copy; then
                gone=0
        else
                gone=$((gone + 1))
                if [ "$gone" -ge 3 ]; then
                        log "mud-copy inactive for half an hour"
                        bash bot/tools/bark.sh "副本：训练停了，比试没有进行" "mud-copy 半小时没有在跑，去比试的守候结束。看 systemctl --user status mud-copy。"
                        exit 1
                fi
        fi
        sleep 600
done
READY=$(cat "$MY/DUEL_READY")
log "ready: $READY"
START=$(date '+%F %T')
bash bot/tools/bark.sh "副本：开始和柳淳风比试" "顾星尘二 练到了：$READY。现在去淳风武馆比试，至少 20 场，结果另报。"
run=0
n=0
w=0
while [ "$run" -lt "$RUNS" ]; do
        run=$((run + 1))
        bash bot/tools/copy_duel_run.sh "$MIN" > "$MY/duel_run_$run.out" 2>&1
        rc=$?
        n=$(awk -F'\t' -v s="$START" '$1 >= s && $2 ~ /^[0-9]+$/ && $3 != "refused"' "$DUEL/bouts.tsv" | grep -c .)
        w=$(awk -F'\t' -v s="$START" '$1 >= s && $2 ~ /^[0-9]+$/ && $3 == "win"' "$DUEL/bouts.tsv" | grep -c .)
        log "run $run: copy_duel rc=$rc - since the ready mark $n bouts, $w won ($(tail -n 1 "$MY/duel_run_$run.out" | cut -c1-120))"
        if [ "$n" -ge "$MIN" ] && [ "$w" -ge 1 ]; then
                break
        fi
        [ "$run" -lt "$RUNS" ] && sleep "$GAP"
done
if [ "$w" -ge 1 ]; then
        log "won: $w of $n bouts"
        bash bot/tools/bark.sh "副本：打败了柳淳风" "顾星尘二 在与柳淳风的 $n 场比试里赢了 $w 场（模型估计每场约一到两成）。$READY。证据在 evidence/於兰天武/copy-duel/。" ring
else
        log "no win in $n bouts"
        bash bot/tools/bark.sh "副本：没能赢柳淳风" "顾星尘二 与柳淳风比了 $n 场，没有赢下一场。$READY。看 bot/logs/xingchener/duel_watch.log。"
fi
echo "$(date '+%F %T') bouts $n, won $w; $READY" > "$MY/DUEL_DONE"
exit 0
