#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json, os
from collections import deque

OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"
rooms = json.load(open(OUT + "/rooms.json"))
byfile = {r["file"].replace(".c", ""): r for r in rooms}

fwd = {}
for f, r in byfile.items():
    ex = r.get("exits") or {}
    lst = []
    for dd, tt in ex.items():
        ts = [tt] if isinstance(tt, str) else tt
        for t in ts:
            t = t[:-2] if t.endswith(".c") else t
            if t in byfile: lst.append(t)
    fwd[f] = set(lst)

# symmetric closure for weak components
und = {f: set() for f in byfile}
for f, ts in fwd.items():
    for t in ts:
        und[f].add(t); und[t].add(f)

seen = set(); comps = []
for f in sorted(byfile):
    if f in seen: continue
    comp = {f}; q = deque([f])
    while q:
        cur = q.popleft()
        for n in und[cur]:
            if n not in comp: comp.add(n); q.append(n)
    seen |= comp
    comps.append(comp)
comps.sort(key=len, reverse=True)
print("weak comps:", len(comps), "sum", sum(len(c) for c in comps))
import collections
for i, c in enumerate(comps):
    cnt = collections.Counter(f.split("/")[1] for f in c)
    if i < 8 or len(c) > 2:
        print(i, len(c), dict(cnt))

# directed reachability from start
START = "d/snow/temple"
dist = {START}; q = deque([START])
while q:
    cur = q.popleft()
    for n in fwd.get(cur, ()):
        if n not in dist: dist.add(n); q.append(n)
print("directed reachable from start:", len(dist))

# which weak comps are fully/partially reachable
for i, c in enumerate(comps[:10]):
    rd = len(c & dist)
    print("comp", i, "len", len(c), "directed-reachable", rd)

# find bridges between comps (pairs of rooms a->b across comps)
print("=== bridges between weak comps ===")
idx = {}
for i, c in enumerate(comps):
    for f in c: idx[f] = i
br = []
for f, ts in fwd.items():
    for t in ts:
        if idx[f] != idx[t]:
            br.append((idx[f], idx[t], f, t))
agg = collections.Counter((a, b) for a, b, _, _ in br)
for (a, b), n in sorted(agg.items()):
    print("comp %d -> comp %d : %d edges" % (a, b, n))
for a, b, f, t in br[:60]:
    print("   ", f, "->", t)
