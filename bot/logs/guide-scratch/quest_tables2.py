#!/usr/bin/env python3
"""quest_tables2.py - the quest chapter's tables (read-only on the mudlib).

Every quest of every list of quest/qlist*.c, where the target is loaded, how many steps from 朱鸿雪's room
(/u/cloud/god2) over my own graph (graph_g.json: static exits + the scripted moves verified in graph_g.py), the
target's own experience, and a verdict:

    来得及   the walk (STEPS_A_SECOND steps a second) plus KILL_SECONDS fits the limit
    来不及   it does not
    靠运气   the only way in is a random exit of the old pine forest (松树林) - it exists, but not every time
    走不到   the target's room is not connected to 朱鸿雪's room in the graph
    做不成   no NPC of that name exists, or none is loaded by any room

Output: F-任务表.md next to this script.
"""
import json
import os
import re
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = '/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib'
STEPS_A_SECOND = 1.2          # my own estimate of a walking player, not the game's
KILL_SECONDS = 15             # the same
START = 'u/cloud/god2'        # 朱鸿雪's room
LEVELS = ["1000", "1500", "2000", "3000", "5000", "8000", "10000", "13000", "17000", "22000", "40000", "50000",
          "60000", "80000", "100000"]
CATS = ['来得及', '来不及', '靠运气', '走不到', '做不成']
# rooms a player cannot just walk into: what has to be done first (read in the code; reach_all.py)
GATED = {
    'd/canyon/camp7': '要先给小队长营帐2 的大队长 3,000 文以上的东西，不然一进去就被扔出来',
    'd/canyon/camp8': '要先给小队长营帐2 的大队长 3,000 文以上的东西才进得来',
    'd/canyon/blackmarket': '要先能进将军营帐，再给赫造基 800 文以上，回到隘口中道 swear 我爱东方故事II 才会被传进来',
}

g = json.load(open(os.path.join(HERE, 'graph_g.json')))
rooms, npcs, loaders = g['rooms'], g['npcs'], g['loaders']
short = {k: v['short'] for k, v in rooms.items()}


def walk(edges):
    dist = {START: 0}
    dq = deque([START])
    while dq:
        u = dq.popleft()
        for v in edges.get(u, {}).values():
            if v in rooms and v not in dist:
                dist[v] = dist[u] + 1
                dq.append(v)
    return dist


sure = walk(g['edges'])
lucky_edges = {k: dict(v) for k, v in g['edges'].items()}
for f in rooms:
    t = open(os.path.join(ROOT, f + '.c'), encoding='utf-8', errors='replace').read()
    for d_, base, a, b in re.findall(r'"(\w+)"\s*:\s*__DIR__\s*"(\w+)"\s*\+\s*\(\s*random\((\d+)\)\s*\+\s*(\d+)\)', t):
        for i in range(int(b), int(b) + int(a)):
            v = '%s/%s%d' % (os.path.dirname(f), base, i)
            if v in rooms:
                lucky_edges.setdefault(f, {})['随机:%s→%d' % (d_, i)] = v
maybe = walk(lucky_edges)


def exp_text(e):
    try:
        return format(int(e), ',')
    except (TypeError, ValueError):
        return '—'


summary = ['| 经验档 | 张数 | ' + ' | '.join(CATS) + ' |', '|---|---|' + '---|' * len(CATS)]
tiers = []
total = dict.fromkeys(CATS, 0)
for lv in LEVELS:
    t = open(os.path.join(ROOT, 'quest', 'qlist%s.c' % lv), encoding='utf-8', errors='replace').read()
    qs = re.findall(r'"quest"\s*:\s*"([^"]+)"\s*,\s*"quest_type"\s*:\s*"([^"]+)"\s*,\s*"time"\s*:\s*(\d+)\s*,'
                    r'\s*"exp_bonus"\s*:\s*(\d+)\s*,\s*"pot_bonus"\s*:\s*(\d+)\s*,\s*"score"\s*:\s*(\d+)', t)
    tiers.append('\n### 经验 %s 以上（%d 张）\n' % (format(int(lv), ','), len(qs)))
    tiers.append('| 目标 | 目标自己的经验 | 时限 | 奖励 经验/潜能/评价 | 目标在哪 | 从朱鸿雪单程 | 判断 |')
    tiers.append('|---|---|---|---|---|---|---|')
    cnt = dict.fromkeys(CATS, 0)
    for name, typ, tm, e, po, sc in qs:
        files = npcs and {f: v for f, v in npcs.items() if v['name'] == name}
        best, where, note, exps = None, [], [], []
        for f, v in sorted(files.items()):
            exps.append(exp_text(v['exp']))
            if v['vendetta']:
                note.append('会记仇（vendetta）：这一类人从此见了你就动手')
            if v['attitude'] in ('aggressive', 'killer'):
                note.append('会主动攻击' if v['attitude'] == 'aggressive' else '嗜杀：会杀死昏倒的人')
            rs = []
            for r, _n in loaders.get(f, []):
                d = sure.get(r)
                d2 = maybe.get(r)
                if d is None and d2 is not None:
                    rs.append((d2, '%s(%d 步，要钻松树林迷宫)' % (short.get(r, os.path.basename(r)), d2), True))
                elif d is not None:
                    rs.append((d, '%s(%d 步%s)' % (short.get(r, os.path.basename(r)), d, '；' + GATED[r] if r in GATED else ''), False))
                else:
                    rs.append((9999, '%s(走不到)' % short.get(r, os.path.basename(r)), False))
            rs.sort()
            if rs:
                lucky = any(x[2] for x in rs)
                best = rs[0][0] if best is None else min(best, rs[0][0])
                where.append('、'.join(x[1] for x in rs[:3]) + ('…' if len(rs) > 3 else ''))
                if lucky and best == rs[0][0]:
                    best_lucky = True
        lucky = any('迷宫' in w for w in where) and all(('走不到' in w) or ('迷宫' in w) for w in where)
        strong = [x for x in exps if x != '—' and int(x.replace(',', '')) >= 10 * int(lv)]
        if strong:
            note.insert(0, '远强于刚够这一档的人（目标经验是门槛的 %d 倍以上），别硬拼' % (
                min(int(x.replace(',', '')) for x in strong) // int(lv)))
        if not files:
            where = ['【找不到这个名字的 NPC】']
        elif best is None:
            where = ['【游戏里没有出现这个 NPC：没有任何房间加载它】']
        if best is None:
            verdict = '做不成'
        elif best >= 9999:
            verdict = '走不到'
        elif lucky:
            verdict = '靠运气'
        else:
            verdict = '来得及' if best / STEPS_A_SECOND + KILL_SECONDS < int(tm) else '来不及'
        cnt[verdict] += 1
        tiers.append('| %s | %s | %s 秒 | %s/%s/%s | %s | %s | %s |' % (
            name, '、'.join(sorted(set(exps))) or '—', tm, e, po, sc, '；'.join(where),
            ('%d 步' % best) if best is not None and best < 9999 else ('走不到' if best is not None else '—'),
            verdict + ('；' + '；'.join(sorted(set(note))) if note else '')))
    summary.append('| %s 以上 | %d | %s |' % (format(int(lv), ','), len(qs), ' | '.join(str(cnt[c]) for c in CATS)))
    for k in total:
        total[k] += cnt[k]
summary.append('| **合计** | **%d** | %s |' % (sum(total.values()), ' | '.join('**%d**' % total[c] for c in CATS)))
open(os.path.join(HERE, 'F-任务表.md'), 'w', encoding='utf-8').write('\n'.join(summary + tiers) + '\n')
print('朱鸿雪的房间:', short.get(START), '| 城隍庙到那里 %d 步' % sure.get('d/snow/temple', -1),
      '| 饮风客栈到那里 %d 步' % sure.get('d/snow/inn', -1))
print('张数：' + '，'.join('%s %d' % (k, v) for k, v in total.items()))
