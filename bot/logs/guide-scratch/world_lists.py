#!/usr/bin/env python3
"""world_lists.py - lists for the guide's world chapter, all from graph_g.json (+ the random pine exits of routes_g.py):
aggressive / killer / pursuer NPCs with their rooms and the walk from the inn, start rooms, closed doors."""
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


def last(t, k):
    v = re.findall(r'set\s*\(\s*"%s"\s*,\s*"?([\w\-]+)"?' % k, t)
    return v[-1] if v else None


def where(f):
    rs = sorted(set(r for r, _n in loaders.get(f, [])), key=lambda r: dist.get(r, 9999))
    return '；'.join('%s%s' % (rooms[r]['short'], '' if dist.get(r) is None else '(%d)' % dist[r]) for r in rs[:6]) + \
        ('…' if len(rs) > 6 else '')


if __name__ == '__main__':
    print('== aggressive / killer NPCs (the last set() wins)')
    rows = []
    for f, v in npcs.items():
        t = open(os.path.join(R.ROOT, f + '.c'), encoding='utf-8', errors='replace').read()
        t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
        att = last(t, 'attitude')
        if att in ('aggressive', 'killer'):
            rs = [dist.get(r, 9999) for r, _n in loaders.get(f, [])] or [9999]
            rows.append((min(rs), v['name'], att, last(t, 'combat_exp'), v['vendetta'], f, where(f)))
    for d, name, att, exp, ven, f, w in sorted(rows, key=lambda x: (x[0], x[1])):
        print('%-10s %-10s exp=%-9s vendetta=%-8s %s | %s' % (name, att, exp, ven, f, w))
    print('\n== pursuer NPCs')
    for f, v in sorted(npcs.items()):
        t = open(os.path.join(R.ROOT, f + '.c'), encoding='utf-8', errors='replace').read()
        t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
        if re.search(r'set\s*\(\s*"pursuer"\s*,\s*1', t):
            print('  %s exp=%s %s | %s' % (v['name'], last(t, 'combat_exp'), f, where(f)))
    print('\n== valid_startroom')
    for f, r in sorted(rooms.items(), key=lambda kv: dist.get(kv[0], 9999)):
        if r['startroom']:
            print('  %-34s %-10s %s' % (f, r['short'], dist.get(f)))
    print('\n== closed doors')
    for f, r in sorted(rooms.items(), key=lambda kv: dist.get(kv[0], 9999)):
        for d, nm in r['closed_doors']:
            print('  %-12s %-12s %-8s %-40s %s' % (r['short'], d, nm, f, dist.get(f)))
    print('\n== no_fight / no_magic rooms')
    for f, r in sorted(rooms.items(), key=lambda kv: dist.get(kv[0], 9999)):
        if r['no_fight'] or r['no_magic']:
            print('  %-12s no_fight=%d no_magic=%d %-36s %s' % (r['short'], r['no_fight'], r['no_magic'], f, dist.get(f)))
