#!/usr/bin/env python3
"""reach_all.py - how many rooms a player can stand in (read-only), from reach_scan.json.

  python3 reach_all.py            counts, then every room that is not reached and who points at it
  python3 reach_all.py special    every room first reached by something else than a plain exit
  python3 reach_all.py path <room>  the chain of rooms and passages from the inn

Edge kinds. Four closures are computed one after another, each using the kinds before it too:
  exit    a static "dir": "file" exit (closed doors count: no door in this mudlib is locked)
  random  an exit whose target is chosen at run time (the pine wood and the caves)
  cond    a static exit with a condition a player must meet first (REQ: a bribe, exp, a school)
  act     a command the room defines itself, or an item / spell / death (the table SP below)
A passage that starts from '*' can be used anywhere. Exits marked WIZARD are never used.
"""
import json
import os
import re
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(HERE, 'reach_scan.json'), encoding='utf-8'))
R = data['rooms']
START = 'd/snow/inn'
NOT_ROOMS = {'std/room', 'std/room/bank', 'std/room/class_guild', 'std/room/hockshop', 'obj/roommaker'}

# (from, to, command, requirement) - 'act' edges, every line read in the code.
# Areas without any entrance (d/chuenyu, the stone forest, the lion's cave ...) are not listed here.
SP = [
    # 黄石隘口一带
    ('d/canyon/road', 'd/canyon/canyon1', 'climb chain', '精 −20 / 气 −30 / 神 −10'),
    ('d/canyon/canyon1', 'd/canyon/road', 'climb chain', '精 −30 / 气 −40 / 神 −20'),
    ('d/canyon/canyon4', 'd/canyon/blackmarket', 'swear 我爱东方故事II', '先混进将军营帐，给赫造基 800 文以上的东西'),
    # 乔阴县绝壁
    ('d/choyin/guyehill', 'd/choyin/craneroom', 'climb', ''),
    ('d/choyin/guyehill', 'd/choyin/halfhole', 'hold vine', '轻功 ≥ 30 必成'),
    ('d/choyin/guyehill', 'd/choyin/hollow', 'hold vine（轻功不到 30）', ''),
    ('d/choyin/hollow3', 'd/latemoon/bamboo', 'interject orchid', '单向'),
    # 骆云舟的桃林（2026-12-23 恢复了曼雩台2 往东的出口；进得去要他的记号，见 REQ）
    ('d/choyin/taolin', 'd/choyin/entrance', 'read note 后 go <字条缺的那个字的方向>，走对三次', ''),
    ('*', 'd/choyin/platform', 'tie crane（拿着缚仙绳，哪都行）', '缚仙绳在绝壁的山洞里；神 −50'),
    ('d/choyin/platform', 'd/choyin/stove', 'touch flag，1 秒内 down', ''),
    # 京师
    ('d/city/street3', 'd/city/wall', 'climb', ''),
    ('d/city/wall', 'd/city/shangshu/feiwu', 'jump', ''),
    ('d/city/wall', 'd/city/street3', 'jump', ''),
    ('d/city/jitan', 'd/city/midao1', 'turn button forward；turn button backward ×3；press button；down', '开 3 秒'),
    ('d/city/midao1', 'd/city/jitan', 'up', ''),
    # 死亡
    ('*', 'd/death/gate', '死一次（鬼魂）', ''),
    ('d/death/inn1', 'd/snow/temple', 'ask <自己的 id> about 回家', '鬼魂'),
    # 山烟寺
    ('d/green/closed', 'd/green/entrance', 'push', '内力、内力上限 ≥ 560，force_factor ≥ 40；三次里成一次'),
    # 晚月庄
    ('d/latemoon/latemoon8', 'd/latemoon/miroom', 'dancing yu-fong', ''),
    ('d/latemoon/latemoon8', 'd/latemoon/bamboo', 'dancing out', '单向'),
    ('d/latemoon/miroom', 'd/latemoon/bamboo', 'dancing', '单向'),
    ('*', 'd/latemoon/latemoon1', 'dancing home（拿着舞曲谱）', ''),
    ('*', 'd/snow/temple', 'pray start（戴着玛瑙手镯）', ''),
    # 老松林
    ('d/oldpine/clearing', 'd/oldpine/tree1', 'climb pine', ''),
    ('d/oldpine/epath2', 'd/oldpine/passage', 'hold vine', '轻功 ≥ 5 必成'),
    ('d/oldpine/epath2', 'd/oldpine/waterfall', 'hold vine（轻功不到 5）', ''),
    ('d/oldpine/path3', 'd/oldpine/stone', 'climb up', ''),
    ('d/oldpine/stone', 'd/oldpine/cave1', 'climb down', ''),
    ('d/oldpine/riverbank1', 'd/oldpine/cliff1', 'climb', ''),
    ('d/oldpine/cliff1', 'd/oldpine/cliffside', 'climb up', ''),
    ('d/oldpine/cliff1', 'd/oldpine/riverbank1', 'climb down', ''),
    ('d/oldpine/cliff2', 'd/oldpine/cliffdown', 'climb up', ''),
    ('d/oldpine/cliff2', 'd/oldpine/epath3', 'climb down', ''),
    ('d/oldpine/cliffdown', 'd/oldpine/cliff2', 'climb', ''),
    ('d/oldpine/cave5', 'd/oldpine/waterfall', 'bury skeleton（没砸出书的话）', ''),
    # 傅家坡
    ('d/village/road6', 'd/village/valley2', 'pushaside grass，再 west', '开 5 秒'),
    ('d/village/valley2', 'd/village/road6', 'east', ''),
    ('d/village/lakeside', 'd/village/lake', 'paddle', ''),
    ('d/village/lake', 'd/village/lakeside', 'paddle', ''),
    ('d/village/lake', 'd/village/lakebottom1', 'dive', ''),
    ('d/village/lakebottom1', 'd/village/lakebottom2', 'westup', ''),
    ('d/village/lakebottom2', 'd/village/valley1', 'westup', ''),
    # 雪亭镇
    ('d/snow/weapon_storage', 'd/snow/secret_storage', 'push left ×3，再 down', '开 10 秒'),
    ('d/snow/secret_storage', 'd/snow/weapon_storage', 'up', ''),
    # 法术（到不了新房间，列在这里备查）
    ('*', 'd/snow/temple', 'cast dun（遁术）', ''),
]

# static exits with a condition a player has to meet first: (room, direction) -> requirement; 'WIZARD' = never
REQ = {
    ('d/canyon/camp7', 'east'): '给大队长值 3,000 文以上的东西（记 marks/军营）',
    ('d/city/shangshu/gate', 'east'): '给门房 3 两黄金以上的东西（marks/尚书，过一次就消）',
    ('d/city/shangshu/road2', 'north'): '同上（小径里有两个护院，往北、往东要这个标记）',
    ('d/city/shangshu/road2', 'east'): '同上',
    ('d/choyin/entrance', 'east'): '先向骆云舟求师（apprentice master scholar），他放行（记 marks/书生）',
    ('d/green/entrance', 'east'): '经验 ≥ 100,000',
    ('d/green/outdoor', 'enter'): '绝尘子的弟子',
    ('d/temple/road2', 'enter'): '茅山派弟子',
    ('d/waterfog/entrance', 'north'): '手里不拿武器',
    ('d/wiz/entrance', 'west'): 'WIZARD',
    ('d/death/gateway', 'south'): 'WIZARD',
}

# exits whose target is picked at run time: room -> direction -> (targets)
RANDOM = {
    'd/oldpine/cave1': {'south': 'cave1-4', 'west': 'cave1-3', 'east': 'cave1-4'},
    'd/oldpine/cave2': {'south': 'cave1-4', 'north': 'cave1-4', 'west': 'cave1-3'},
    'd/oldpine/cave3': {'south': 'cave1-4', 'north': 'cave1-4', 'west': 'cave1-4', 'east': 'cave1-4'},
    'd/oldpine/cave4': {'south': 'cave1-4', 'north': 'cave1-4', 'east': 'cave1-4'},
    'd/oldpine/cliffdown': {'south': 'pine1-6', 'north': 'pine1-6', 'east': 'pine1-6', 'west': 'pine1-6'},
    'd/oldpine/pine1': {'south': 'pine2-6', 'north': 'pine2-6', 'east': 'pine2-6'},
    'd/oldpine/pine2': {'south': 'pine2-6', 'north': 'pine2-6', 'west': 'pine2-6'},
    'd/oldpine/pine3': {'south': 'pine2-6', 'north': 'pine2-6', 'west': 'pine2-6', 'east': 'pine2-6'},
    'd/oldpine/pine4': {'south': 'pine2-6', 'west': 'pine2-6', 'east': 'pine2-6'},
    'd/oldpine/pine5': {'south': 'pine2-6', 'west': 'pine2-6', 'east': 'pine2-6'},
    'd/oldpine/pine6': {'south': 'pine2-6', 'north': 'pine2-6', 'east': 'pine2-6'},
    'd/oldpine/pine7': {'south': 'pine2-6', 'north': 'pine2-6', 'west': 'pine2-6', 'east': 'pine2-6'},
}
for f in list(RANDOM):
    assert f in R, f

ACT_FROM = {}
for a, b, cmd, need in SP:
    assert b in R and b not in NOT_ROOMS, b
    ACT_FROM.setdefault(a, []).append(('act', cmd, b, need))


def exit_kind(f, d_):
    req = REQ.get((f, d_)) or REQ.get((f, '*'))
    if req == 'WIZARD':
        return 'wizard'
    return 'cond' if req else 'exit'


def exits_of(f):
    """(kind, label, to, requirement) of every static exit that a player may ever use"""
    out = []
    for d_, v in R[f]['exits'].items():
        if v in R and v not in NOT_ROOMS:
            k = exit_kind(f, d_)
            if k != 'wizard':
                req = REQ.get((f, d_)) or REQ.get((f, '*')) or ''
                out.append((k, d_ + ('（%s）' % req if k == 'cond' else ''), v, req))
    return out


def random_of(f):
    out = []
    for d_, rng in RANDOM.get(f, {}).items():
        base, a, b = re.match(r'([a-z]+)(\d+)-(\d+)', rng).groups()
        for n in range(int(a), int(b) + 1):
            out.append(('random', d_, 'd/oldpine/%s%d' % (base, n), ''))
    return out


allrooms = set(R) - NOT_ROOMS
first = {START: (None, 'start', '', '')}
rounds = {}


def closure(kinds):
    """breadth first over the given kinds, starting from everything reached so far"""
    n0 = len(first)
    q = deque(f for f in first if first[f][1] != 'act')
    seen = set(first)
    while q:
        f = q.popleft()
        es = exits_of(f) + random_of(f)
        if 'act' in kinds:
            es = es + ACT_FROM.get(f, []) + ACT_FROM.get('*', [])
        for kind, label, to, req in es:
            if kind in kinds and to not in first:
                first[to] = (f, kind, label, req)
                q.append(to)
    kinds_name = '+'.join(sorted(kinds))
    rounds[kinds_name] = set(first) - (rounds_prev)
    return set(first)


rounds_prev = set()
ORDER = [('exit',), ('exit', 'random'), ('exit', 'random', 'cond'), ('exit', 'random', 'cond', 'act')]
by_round = []
for kinds in ORDER:
    before = set(first)
    closure(set(kinds))
    by_round.append(('+'.join(kinds), set(first) - before))
    rounds_prev = set(first)
reached = set(first)


def S(f):
    return re.sub('\x1b\\[[0-9;]*m', '', R[f]['short']) if f in R else f


def chain(f):
    """forward chain of how f was first reached"""
    parts = []
    while f is not None:
        frm, kind, label, req = first[f]
        parts.append((frm, kind, label, f))
        f = frm
    out = [S(parts[-1][3])]
    for frm, kind, label, to in reversed(parts[:-1]):
        out.append('%s[%s%s]' % (label, kind, '' if not req else '：' + req))
        out.append(S(to))
    return ' → '.join(out)


cmd = sys.argv[1] if len(sys.argv) > 1 else ''
cmd_cuts_list = '--list' in sys.argv
plain = set(by_round[0][1]) | {START}      # reached by plain exits alone


def gate(f):
    """the first step on the way from the inn that is not a plain exit: (key, kind, text) or None"""
    steps = []
    while first[f][0] is not None:
        frm, kind, label, req = first[f]
        steps.append((frm, kind, label, req, f))
        f = frm
    for frm, kind, label, req, to in reversed(steps):
        if frm not in plain or kind != 'exit':
            key = (frm, kind, label)
            return key, kind, '%s --%s--> %s' % (S(frm) if frm != '*' else '随处', label, S(to)) + ('（%s）' % req if req else '')
    return None


gates = {}
for f in reached - plain:
    g = gate(f)
    if g:
        gates.setdefault(g[0], [g[1], g[2], []])[2].append(f)
    else:
        gates.setdefault(('?', '?', '?'), ['?', '?', []])[2].append(f)


def entrance_only(f):
    """no plain exit leads into f from a plainly walked room"""
    return not any(f in R[g]['exits'].values() and exit_kind(g, [d_ for d_, v in R[g]['exits'].items() if v == f][0]) != 'wizard'
                   for g in plain)


if cmd == '':
    print('房间文件 %d 个（不算 std/room 的四个基类和巫师工具 obj/roommaker）；从 %s 出发' % (len(allrooms), S(START)))
    print('只靠普通出口（含随手可开的门）：%d' % len(plain))
    n = len(plain)
    for name, new in by_round[1:]:
        n += len(new)
        print('  + %s：%d 间新房间 → 累计 %d' % (name, len(new), n))
    print('到不了：%d' % len(allrooms - reached))
    print('普通出口到不了的房间：%d（各自的入口见下表）' % len(reached - plain))
    print('其中入口就是一条特殊通道/有条件出口、本身没有别的普通出口可进的：%d' % sum(1 for f in reached - plain if entrance_only(f)))
    print()
    print('特殊通道各把守多少间房（按第一次离开普通出口区的通道算）:')
    for key, (kind, text, rooms) in sorted(gates.items(), key=lambda kv: -len(kv[1][2])):
        print('  %3d  %-6s %s' % (len(rooms), kind, text))
elif cmd == 'special':
    for key, (kind, text, rooms) in sorted(gates.items(), key=lambda kv: -len(kv[1][2])):
        print('%3d %-6s %s' % (len(rooms), kind, text))
        print('      ' + '、'.join(S(f) for f in sorted(rooms)))
elif cmd == 'onlyin':
    for f in sorted(f for f in reached if f not in plain and entrance_only(f)):
        g = gate(f)
        print('%-34s %-14s %s' % (f, S(f), g[1] if g else ''))
elif cmd == 'path':
    for p in sys.argv[2:]:
        p = p.lstrip('/')
        if p.endswith('.c'):
            p = p[:-2]
        print(chain(p) if p in first else p + ' NOT REACHED')
elif cmd == 'table':
    print('| 从哪 | 怎么走 | 到哪 | 条件 |')
    print('|---|---|---|---|')
    for a_, b_, c_, need in SP:
        cmdtxt = c_ if c_.startswith('（') else '`%s`' % c_.replace('，再 ', '`，再 `').replace('（', '`（').replace('）', '）`')
        print('| %s | %s | %s | %s |' % (S(a_) if a_ != '*' else '随处', cmdtxt, S(b_), need))
elif cmd == 'cuts':
    # for every special passage and conditional exit: how many reached rooms need it (unreachable without it)
    def reach_without(excl):
        seen, q = {START}, deque([START])
        while q:
            f = q.popleft()
            es = [(k, f, l, t, r) for k, l, t, r in exits_of(f) + random_of(f)]
            es += [('act', f, l, t, r) for k, l, t, r in ACT_FROM.get(f, [])]
            es += [('act', '*', l, t, r) for k, l, t, r in ACT_FROM.get('*', [])]
            for kind, src, label, to, req in es:
                if to in seen or (excl and (kind, src, to, label) in excl):
                    continue
                seen.add(to)
                q.append(to)
        return seen
    edges = []
    for f in allrooms:
        for kind, label, to, req in exits_of(f):
            if kind == 'cond':
                edges.append((f, kind, label, to, req))
    for a_, b_, c_, need in SP:
        edges.append((a_, 'act', c_, b_, need))
    out = []
    for f, kind, label, to, req in edges:
        cut = reached - reach_without({(kind, f, to, label)})
        out.append((len(cut), kind, f, label, to, req, sorted(cut)))
    groups = [('尚书府的三处门禁（要 marks/尚书）', [e for e in edges if e[4].startswith('给门房') or e[4].startswith('同上')]),
              ('晚月庄竹林的两个入口', [e for e in edges if S(e[3]) == '竹林3' and e[1] == 'act']),
              ('老松林小石桥的两条藤蔓', [e for e in edges if e[2].startswith('hold vine') and e[0] == 'd/oldpine/epath2'])]
    rand = [(f, 'random', d_, to, '') for f in RANDOM for (k, d_, to, r) in random_of(f)]
    groups.append(('老松林松树林和山洞的随机出口（全去掉）', rand))
    out.sort(key=lambda x: -x[0])
    for name, es in groups:
        cut = reached - reach_without({(e[1], e[0], e[3], e[2]) for e in es})
        print('%3d 组   %s：%s' % (len(cut), name, '；'.join('%s --%s--> %s' % (S(e[0]), e[2], S(e[3])) for e in es)))
        if cmd_cuts_list:
            print('      ' + '、'.join(S(x) for x in sorted(cut)))
    for n, kind, f, label, to, req, cut in out:
        print('%3d %-4s %s --%s--> %s%s' % (n, kind, S(f) if f != '*' else '随处', label, S(to), ('（%s）' % req) if req else ''))
        if cmd_cuts_list and n > 1:
            print('      ' + '、'.join(S(x) for x in cut))
elif cmd == 'unreached':
    # clusters of unreached rooms joined by their own exits
    un = allrooms - reached
    adj = {f: set(v for v in R[f]['exits'].values() if v in un) for f in un}
    for f in un:
        for g, vs in adj.items():
            if f in vs:
                adj[f].add(g)
    seen = set()
    clusters = []
    for f in sorted(un):
        if f in seen:
            continue
        comp, q = set(), [f]
        while q:
            g = q.pop()
            if g in comp:
                continue
            comp.add(g)
            q.extend(adj[g] - comp)
        seen |= comp
        outs = sorted({v for g in comp for v in R[g]['exits'].values() if v in reached})
        clusters.append((sorted(comp), outs))
    clusters.sort(key=lambda c: (-len(c[0]), c[0][0]))
    for comp, outs in clusters:
        dirs = sorted({'/'.join(f.split('/')[:-1][-1:]) for f in comp})
        print('%d 间：%s' % (len(comp), '、'.join(S(f) for f in comp)))
        print('      目录 %s | 出得去（单向）：%s' % (' '.join(sorted({'/'.join(f.split('/')[:-1]) for f in comp})), '、'.join(S(o) for o in outs) or '无'))
elif cmd == 'path':
    for p in sys.argv[2:]:
        p = p.lstrip('/')
        if p.endswith('.c'):
            p = p[:-2]
        print(chain(p) if p in first else p + ' NOT REACHED')
elif cmd == 'table':
    print('| 房间 | 方向 | 条件 |')
    print('|---|---|---|')
    for (f, d_), req in sorted(REQ.items(), key=lambda x: (x[0][0], x[0][1])):
        if req != 'WIZARD':
            to = [v for k, v in R[f]['exits'].items() if k == d_ or d_ == '*']
            print('| %s | %s | %s |' % (S(f), d_, req))
    print()
    print('| 从哪 | 怎么走 | 到哪 | 条件 |')
    print('|---|---|---|---|')
    for a, b, c, need in SP:
        print('| %s | `%s` | %s | %s |' % (S(a) if a != '*' else '随处', c.replace('；', '`；`').replace('，再 ', '`，再 `') + '`' if not c.startswith('（') else c, S(b), need))
elif cmd == 'list':
    for f in sorted(reached):
        frm, kind, label, req = first[f]
        print('%s\t%s\t%s\t%s\t%s' % (f, S(f), kind, label, req))
json.dump({f: {'from': v[0], 'kind': v[1], 'label': v[2], 'req': v[3]} for f, v in first.items()},
          open(os.path.join(HERE, 'reach_all.json'), 'w', encoding='utf-8'), ensure_ascii=False)
