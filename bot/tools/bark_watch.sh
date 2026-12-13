#!/bin/bash
# bark_watch.sh - pushes to the user's phone (tools/bark.sh) when the training reaches its end or goes wrong:
#   * 顾星尘 has beaten 於兰天武 (the STOP file says "won", or long.out has "duel: WON in bout"): a 重要警告 whose
#     sound loops 30 seconds, three times 35 seconds apart, then the watch ends - this is what the user asked for
#     on 2026-12-13 ("任务完成了能否 bark 我 … 持续响铃的那种");
#   * killed in the hall ("duel: killed in bout" in long.out): one normal push per death;
#   * the gate opens ("the gate opens:" in run_events.log): one normal push;
#   * no tx_run.py process for a quarter of an hour without a win: one normal push, and the watch ends.
# Two instances may run (a transient systemd unit and one of the agent's background tasks): the directories
# logs/xingchen/bark-*.lock let only one of them send.
# Start it:   systemd-run --user --unit=mud-bark-watch bash "$PWD/bot/tools/bark_watch.sh"   (from the project root)
#           or as a background task:  bash bot/tools/bark_watch.sh
cd "$(dirname "$0")/../.." || exit 2
MY=bot/logs/xingchen
KILLED0=$(tail -n 3000 "$MY/long.out" 2>/dev/null | grep -a -c 'duel: killed in bout')
gone=0
while true; do
        if grep -aq '^won' "$MY/STOP" 2>/dev/null || tail -n 3000 "$MY/long.out" | grep -aq 'duel: WON in bout'; then
                if mkdir "$MY/bark-won.lock" 2>/dev/null; then
                        for i in 1 2 3; do
                                bash bot/tools/bark.sh "MUD：打赢了" "顾星尘打败了於兰天武（$i/3）。第 $i 声，共三声。" ring
                                [ "$i" -lt 3 ] && sleep 35
                        done
                fi
                date '+%F %T won - barked' >> "$MY/bark.log"
                exit 0
        fi
        KILLED=$(tail -n 3000 "$MY/long.out" | grep -a -c 'duel: killed in bout')
        if [ "$KILLED" -gt "$KILLED0" ]; then
                KILLED0=$KILLED
                if mkdir "$MY/bark-died-$KILLED.lock" 2>/dev/null; then
                        bash bot/tools/bark.sh "MUD：真打身死" "顾星尘在於兰天武手里死了，6 小时后再去（已死 $KILLED 次）。" \
                                | sed "s/^/$(date '+%F %T') died: /" >> "$MY/bark.log"
                fi
        fi
        if grep -aq 'the gate opens' "$MY/run_events.log" 2>/dev/null && mkdir "$MY/bark-gate.lock" 2>/dev/null; then
                bash bot/tools/bark.sh "MUD：闸门开了" "条件到了，顾星尘马上去打於兰天武。" | sed "s/^/$(date '+%F %T') gate: /" >> "$MY/bark.log"
        fi
        for p in $(pgrep -x python3); do
                tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | grep -q 'tx_run.py' && break
        done
        if tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | grep -q 'tx_run.py'; then
                gone=0
        else
                gone=$((gone + 1))
                if [ "$gone" -ge 90 ] && mkdir "$MY/bark-gone.lock" 2>/dev/null; then
                        bash bot/tools/bark.sh "MUD：训练停了" "已经 15 分钟没有训练进程，也没有打赢的记录。" \
                                | sed "s/^/$(date '+%F %T') gone: /" >> "$MY/bark.log"
                        exit 1
                fi
        fi
        sleep 10
done
