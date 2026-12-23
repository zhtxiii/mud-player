#!/usr/bin/env python3
"""quest_tables.py - the quest chapter's tables (read-only on the mudlib): every quest of every list of
quest/qlist*.c, where the target is loaded, how many steps from 朱鸿雪's room (/u/cloud/god2) over
bot/logs/world_graph.json, and a verdict:

    来得及   the walk (STEPS_A_SECOND steps a second) plus KILL_SECONDS fits the limit
    来不及   it does not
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
GRAPH = '/home/user/project/mud_player/mud-migration-20261130/bot/logs/world_graph.json'
STEPS_A_SECOND = 1.2          # my own estimate of a walking player, not the game's
KILL_SECONDS = 15             # the same
START = '/u/cloud/god2'       # 朱鸿雪's room
LEVELS = ["1000", "1500", "2000", "3000", "5000", "8000", "10000", "13000", "17000", "22000", "40000", "50000",
          "60000", "80000", "100000"]

g = json.load(open(GRAPH))
short = {k: v['short'] for k, v in g.items()}
dist = {START: 0}
dq = deque([START])
while dq:
    u = dq.popleft()
    for w in g[u]['exits'].values():
        if w in g and w not in dist:
            dist[w] = dist[u] + 1
            dq.append(w)

npc, loaders = {}, {}
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        if not f.endswith('.c'):
            continue
        p = os.path.join(dp, f)[len(ROOT) + 1:]
        try:
            t = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        m = re.search(r'set_name\(\s*"([^"]+)"\s*,\s*\(\{\s*([^}]*)\}\s*\)', t)
        if m and ('inherit NPC' in t or '/std/char/npc' in t):
            npc.setdefault(m.group(1), []).append((p[:-2], re.findall(r'"([^"]+)"', m.group(2)), t))
        d = os.path.dirname(p)
        for m in re.finditer(r'(__DIR__\s*"|"|)([\w/\-\.]*npc/[\w\-\.]+?)(\.c)?"\s*:\s*(\d+)', t):
            path = m.group(2)
            if m.group(1).startswith('__DIR__'):
                path = path if path.startswith('/') else d + '/' + path
            elif not path.startswith('/'):
                path = '/' + path
            loaders.setdefault(path.lstrip('/'), []).append(p[:-2])

summary = ['| 经验档 | 张数 | 来得及 | 来不及 | 走不到 | 做不成 |', '|---|---|---|---|---|---|']
tiers = []
total = {'来得及': 0, '来不及': 0, '走不到': 0, '做不成': 0}
for lv in LEVELS:
    t = open(os.path.join(ROOT, 'quest', 'qlist%s.c' % lv), encoding='utf-8', errors='replace').read()
    qs = re.findall(r'"quest"\s*:\s*"([^"]+)"\s*,\s*"quest_type"\s*:\s*"([^"]+)"\s*,\s*"time"\s*:\s*(\d+)\s*,'
                    r'\s*"exp_bonus"\s*:\s*(\d+)\s*,\s*"pot_bonus"\s*:\s*(\d+)\s*,\s*"score"\s*:\s*(\d+)', t)
    tiers.append('\n### 经验 %s 以上（%d 张）\n' % (format(int(lv), ','), len(qs)))
    tiers.append('| 目标 | 时限 | 奖励 经验/潜能/评价 | 目标在哪 | 从朱鸿雪单程 | 判断 |')
    tiers.append('|---|---|---|---|---|---|')
    cnt = {'来得及': 0, '来不及': 0, '走不到': 0, '做不成': 0}
    for name, typ, tm, e, po, sc in qs:
        files = npc.get(name, [])
        best, where, note = None, [], []
        for f, ids, body in files:
            rooms = loaders.get(f) or []
            att = (re.search(r'set\("attitude"\s*,\s*"(\w+)"', body) or [None, '-'])[1]
            if re.search(r'set\("vendetta_mark"\s*,\s*"\w+"', body):
                note.append('会记仇（vendetta）：这一类人从此见了你就动手')
            if att in ('aggressive', 'killer'):
                note.append('会主动攻击' if att == 'aggressive' else '嗜杀：会杀死昏倒的人')
            rs = []
            for r in rooms:
                k = '/' + r.lstrip('/')
                d = dist.get(k)
                rs.append((d if d is not None else 9999, '%s(%s)' % (short.get(k, os.path.basename(k)),
                                                                     ('%d 步' % d) if d is not None else '走不到')))
            rs.sort()
            if rs:
                best = rs[0][0] if best is None else min(best, rs[0][0])
                where.append('、'.join(x[1] for x in rs[:3]) + ('…' if len(rs) > 3 else ''))
        if not files:
            where = ['【找不到这个名字的 NPC】']
        elif best is None:
            where = ['【游戏里没有出现这个 NPC：没有任何房间加载它】']
        if best is None:
            verdict = '做不成'
        elif best >= 9999:
            verdict = '走不到'
        else:
            verdict = '来得及' if best / STEPS_A_SECOND + KILL_SECONDS < int(tm) else '来不及'
        cnt[verdict] += 1
        tiers.append('| %s | %s 秒 | %s/%s/%s | %s | %s | %s |' % (
            name, tm, e, po, sc, '；'.join(where),
            ('%d 步' % best) if best is not None and best < 9999 else ('走不到' if best is not None else '—'),
            verdict + ('；' + '；'.join(sorted(set(note))) if note else '')))
    summary.append('| %s 以上 | %d | %d | %d | %d | %d |' % (format(int(lv), ','), len(qs), cnt['来得及'], cnt['来不及'],
                                                           cnt['走不到'], cnt['做不成']))
    for k in total:
        total[k] += cnt[k]
summary.append('| **合计** | **%d** | **%d** | **%d** | **%d** | **%d** |' % (
    sum(total.values()), total['来得及'], total['来不及'], total['走不到'], total['做不成']))
open(os.path.join(HERE, 'F-任务表.md'), 'w', encoding='utf-8').write('\n'.join(summary + tiers) + '\n')
print('朱鸿雪的房间:', short.get(START), '| 城隍庙到那里 %d 步' % dist.get('/d/snow/temple', -1))
print('张数：' + '，'.join('%s %d' % (k, v) for k, v in total.items()))
