#!/bin/bash
# make_shots.sh - the terminal pictures of the report (2026-12-13), each replayed byte for byte from a raw
# session log by bot/tools/term_shot.py, plus the list of where each one came from (shots/manifest.tsv).
# Run from the project root:   bash report-20261213/make_shots.sh
# The line numbers are those of bot/tools/rawview.py (1-based, over the whole log).
set -u
cd "$(dirname "$0")/.." || exit 2
X=bot/logs/xingchen
T=bot/logs/xingchen/tx-setup-20261127-092833.raw.log
W=$X/session-20261213-083830.raw.log
OUT=report-20261213/shots
mkdir -p "$OUT"
M="$OUT/manifest.tsv"
printf 'picture\tlog\tfirst line\tlast line\twindow sha256\tscreen\n' > "$M"
shot() {   # shot <name> <log> <first> <last> <title> [cols]
        local cols="${6:-100}"
        python3 -X utf8 bot/tools/term_shot.py "$2" "$3" "$4" "$OUT/$1.png" --title "$5" --cols "$cols" | tee -a "$M"
}
rm -f "$OUT"/test-*.png
shot 01-birth        "$T"    3      14     "新东方故事Ⅱ（127.0.0.1:4000） · 2026-11-27 09:28 创建角色"                     86
shot 02-first-hp     "$T"    245    251    "顾星尘 · 第一次 hp · 2026-11-27 09:29"                                         72
shot 03-join-school  "$X/session-20261127-124208.raw.log" 328 341 "顾星尘 @ 淳风武馆 · 2026-11-27 12:42 改投封山剑派"     80
shot 04-robot-check  "$X/session-20261205-152201.raw.log" 966 988 "顾星尘 · 2026-12-05 15:22 那次登录之后 · 被反机器人检查踢下线" 88
shot 05-quest        "$X/session-20261205-184850.raw.log" 9776 9788 "顾星尘 @ 绮云镇 · 2026-12-05 晚 · 朱鸿雪的任务"       84
shot 06-bodyguard    "$W"    650    673    "顾星尘 @ 张百万家 · 2026-12-13 08:38 那次登录 · 与保镖切磋"                  84
shot 07-old-man      "$W"    14244  14269  "顾星尘 @ 青石峪 · 2026-12-13 · 与采药老者徒手切磋"                           84
shot 08-shield       "$X/session-20261211-163614.raw.log" 388 397 "顾星尘 @ 京师武器店 · 2026-12-11 16:36 那次登录 · 买下牛皮盾" 100
shot 09-hall         "$W"    296515 296526 "顾星尘 @ 水烟阁正厅 · 2026-12-13 15:18"                                    100
shot 10-the-bout     "$W"    296595 296623 "顾星尘 @ 水烟阁正厅 · 2026-12-13 15:18:50–15:18:57 · 与於兰天武比试"          84
shot 11-after-win-a  "$W"    296625 296649 "顾星尘 · 2026-12-13 15:19 赢了之后 · hp / skills"                       72
shot 11-after-win-b  "$W"    296651 296671 "顾星尘 · 2026-12-13 15:19 赢了之后 · i / enable"                         72
shot 12-score        "$W"    404    415    "顾星尘 · 2026-12-13 08:38 那次登录开头 · score"                                72
ls -la "$OUT" | awk 'NR>3 {print $5, $9}'
