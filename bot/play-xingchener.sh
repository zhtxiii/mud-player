#!/bin/bash
# play-xingchener.sh - 手动登录副本顾星尘二（xingchener）看它，一条命令：
#
#     bash /home/user/project/mud_player/mud-migration-20261130/bot/play-xingchener.sh
#
# 登录后先打一次 hp（看身体），再捡起城隍庙地上的东西（酒袋、牛皮盾、竹剑、鬼头刀、包子），
# 然后你直接敲游戏指令：score / skills / hp / enable / look …；分页时回车翻页、q 退出。
# 离开：回到城隍庙再 quit（Ctrl+C 也会自动替你 quit）。两条规矩，都是 2026-12-23 用一条命换来的：
#   1. 别处地上的东西会随房间刷新被清掉（晚月庄大厅里的整套装备就是这样没的）——装备只在城隍庙放。
#   2. 副本神的上限只有 100。晚月庄庄主蓝止萍切磋时会下火玫瑰毒（一次发作伤神 20，五次致命），
#      男角色进晚月庄的浴室、被庄里的雪玉或会使绍音掌法的人打中也会中毒（采花不会，2026-12-23 08:40 更正）；
#      中了毒不要退出（毒会跟着存档），等它过去，或到晚月庄湘园的翠嶂 `pick` 摘小花蕊、`eat pistil` 解毒。
# 只能在训练停着的时候登（mud-copy active 时这个脚本会拒绝）；也别在淳风武馆大厅 save。
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
if systemctl --user is-active --quiet mud-copy 2>/dev/null; then
    echo "mud-copy 还在跑：先 systemctl --user stop mud-copy，等它回城隍庙存盘退出（几十秒到几分钟）再登。" >&2
    exit 1
fi
exec python3 -X utf8 "$HERE/play.py" xingchener -- "hp" "get wineskin" "get wineskin" "get shield" "get sword" \
    "get blade" "get dumpling" "get dumpling" "get dumpling" "get dumpling"
