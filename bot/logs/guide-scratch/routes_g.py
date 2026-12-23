#!/usr/bin/env python3
"""routes_g.py - routes and reachability over graph_g.json (made by graph_g.py).

Besides the static exits and the verified ACT edges it adds the random exits of the old pine forest (松树林) and
its caves: every direction that the code sends to "pine" + random(...) is an edge to every room that draw can
reach, marked 随机. A route through such an edge is marked; it exists in the game only with luck.

    python3 routes_g.py reach            reachability from the inn, unreachable rooms by directory
    python3 routes_g.py route FILE...    shortest route from the inn to each room file
"""
import json
import os
import re
import sys
from collections import Counter, deque

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = '/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib'
INN = 'd/snow/inn'
g = json.load(open(os.path.join(HERE, 'graph_g.json')))
rooms, edges = g['rooms'], {k: dict(v) for k, v in g['edges'].items()}

# random exits (old pine forest and caves)
for f in list(rooms):
    t = open(os.path.join(ROOT, f + '.c'), encoding='utf-8', errors='replace').read()
    for d_, base, a, b in re.findall(r'"(\w+)"\s*:\s*__DIR__\s*"(\w+)"\s*\+\s*\(\s*random\((\d+)\)\s*\+\s*(\d+)\)', t):
        for i in range(int(b), int(b) + int(a)):
            v = '%s/%s%d' % (os.path.dirname(f), base, i)
            if v in rooms:
                edges.setdefault(f, {})['随机:%s→%d' % (d_, i)] = v


def bfs(start):
    prev = {start: None}
    dq = deque([start])
    while dq:
        u = dq.popleft()
        for d_, v in edges.get(u, {}).items():
            if v not in prev:
                prev[v] = (u, d_)
                dq.append(v)
    return prev


def route(prev, dest):
    if dest not in prev:
        return None
    st = []
    while prev[dest]:
        st.append((prev[dest][1], dest))
        dest = prev[dest][0]
    return st[::-1]


def show(dest, start=INN):
    prev = bfs(start)
    st = route(prev, dest)
    if st is None:
        return '走不到  %s' % dest
    words = []
    for d_, v in st:
        if d_.startswith('ACT:') or d_.startswith('随机:'):
            words.append('【%s】' % d_.split(':', 1)[1])
        else:
            dd = d_
            for dd0, nm in rooms[prev_room(prev, v)][0]['closed_doors'] if False else []:
                pass
            words.append(dd)
    return '%3d 步  %s   (终点：%s)' % (len(st), ' '.join(words), rooms[st[-1][1]]['short'])


def prev_room(prev, v):
    return prev[v]


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'reach':
        prev = bfs(INN)
        un = sorted(set(rooms) - set(prev))
        print('从饮风客栈走得到 %d / %d 间' % (len(prev), len(rooms)))
        print('走不到的，按目录：', dict(sorted(Counter('/'.join(x.split('/')[:2]) for x in un).items())))
        for x in un:
            print('   ', x, rooms[x]['short'])
    elif cmd == 'route':
        for f in sys.argv[2:]:
            print(show(f))
