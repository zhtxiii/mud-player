#!/usr/bin/env python3
"""layout.py - print the rooms of one directory: short name, exits (with the target room's short name), NPCs loaded
(with exp and attitude).   python3 layout.py d/snow"""
import json
import os
import re
import sys
from collections import deque

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import routes_g as R

g = R.g if hasattr(R, 'g') else json.load(open(os.path.join(R.HERE, 'graph_g.json')))
rooms, npcs, loaders = g['rooms'], g['npcs'], g['loaders']
dist = {R.INN: 0}
dq = deque([R.INN])
while dq:
    u = dq.popleft()
    for v in R.edges.get(u, {}).values():
        if v in rooms and v not in dist:
            dist[v] = dist[u] + 1
            dq.append(v)


in_rooms = {}
for _n, _l in loaders.items():
    for _r, _c in _l:
        in_rooms.setdefault(_r, []).append((_n, _c))


def last(t, k):
    v = re.findall(r'set\s*\(\s*"%s"\s*,\s*"?([\w\-]+)"?' % k, t)
    return v[-1] if v else None


for pre in sys.argv[1:]:
    print('=====', pre)
    for f in sorted(rooms, key=lambda x: (dist.get(x, 9999), x)):
        if not f.startswith(pre):
            continue
        r = rooms[f]
        ex = ' '.join('%s→%s%s' % (d_, rooms[v]['short'] if v in rooms else '？', '(关)' if any(dd == d_ for dd, _n in r['closed_doors']) else '')
                      for d_, v in R.edges.get(f, {}).items() if not d_.startswith('随机'))
        miss = ' 断路:' + ','.join(r['missing']) if r['missing'] else ''
        who = []
        seen = set()
        for n, cnt in sorted(set(in_rooms.get(f, []))):
            if n in npcs and n not in seen:
                seen.add(n)
                t = open(os.path.join(R.ROOT, n + '.c'), encoding='utf-8', errors='replace').read()
                t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
                who.append('%s%s[%s]' % (npcs[n]['name'], '×%d' % cnt if cnt > 1 else '', last(t, 'combat_exp')))
        fl = ''.join(x for x, ok in (('武', r['no_fight']), ('法', r['no_magic']), ('存', r['startroom'])) if ok)
        print('%3s %-28s %s%s | %s | %s %s' % (dist.get(f, '-'), r['short'], fl, miss, ex, '、'.join(who), ''))
