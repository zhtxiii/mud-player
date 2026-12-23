#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build graph, BFS from start, connected components, routes. Read-only."""
import json, os, re
from collections import deque

MUD = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"

rooms = json.load(open(os.path.join(OUT, "rooms.json")))
byfile = {}
for r in rooms:
    byfile[r["file"].replace(".c", "")] = r

START = "/d/snow/temple".lstrip("/")

def normalize(p):
    p = p.strip()
    if p.endswith(".c"): p = p[:-2]
    return p

adj = {}
for f, r in byfile.items():
    ex = r.get("exits") or {}
    for d, t in ex.items():
        ts = [t] if isinstance(t, str) else t
        for tt in ts:
            tt = normalize(tt)
            adj.setdefault(f, {})[d] = tt

# BFS
def bfs(start):
    dist = {start: (None, None)}
    q = deque([start])
    while q:
        cur = q.popleft()
        for d, nxt in adj.get(cur, {}).items():
            if nxt not in dist and nxt in byfile:
                dist[nxt] = (cur, d)
                q.append(nxt)
    return dist

dist = bfs(START)
print("reachable from start:", len(dist), "of", len(byfile))

# components
seen = set(); comps = []
for f in byfile:
    if f in seen: continue
    # BFS ignoring direction
    comp = set([f]); q = deque([f])
    und = {}
    for ff, r in byfile.items():
        ex = r.get("exits") or {}
        lst = []
        for dd, tt in ex.items():
            ts = [tt] if isinstance(tt, str) else tt
            for t in ts: lst.append(normalize(t))
        und[ff] = [t for t in lst if t in byfile]
    while q:
        cur = q.popleft()
        for nxt in und.get(cur, []):
            if nxt not in comp:
                comp.add(nxt); q.append(nxt)
    seen |= comp
    comps.append(comp)
comps.sort(key=len, reverse=True)
print("components:", [len(c) for c in comps])
for c in comps[1:]:
    dirs = {}
    for f in c:
        dd = f.split("/")[1]
        dirs[dd] = dirs.get(dd, 0) + 1
    print("  comp:", dict(dirs), sorted(c)[:8])

# route printer
def route(dest):
    if dest not in dist:
        return None
    steps = []
    cur = dest
    while dist[cur][0] is not None:
        steps.append((dist[cur][1], cur))
        cur = dist[cur][0]
    steps.reverse()
    return steps

def show(dest, label):
    st = route(dest)
    if st is None:
        print("%s: UNREACHABLE" % label)
        return
    dirs = " ".join(s[0] for s in st)
    print("%s (%d steps): %s" % (label, len(st), dirs))
    return dirs

routes = {}
targets = {
    "snow_square": "/d/snow/square",
    "snow_inn": "/d/snow/inn",
    "snow_bank": "/d/snow/bank",
    "snow_school": "/d/snow/schoolhall",
    "snow_smithy": "/d/snow/smithy",
    "snow_crossroad": "/d/snow/crossroad",
    "snow_sroad5": "/d/snow/sroad5",
    "snow_eroad3": "/d/snow/eroad3",
    "choyin": "/d/choyin/n_gate",
    "latemoon": "/d/latemoon/latemoon1",
    "sanyen": "/d/sanyen/temple",
    "city": "/d/city/center",
    "oldpine": "/d/oldpine/entrance",
    "goathill": "/d/goathill/road1",
    "green": "/d/green/entrance",
    "village": "/d/village/entrance",
    "waterfog": "/d/waterfog/entrance",
    "canyon": "/d/canyon/entrance",
    "chuenyu": "/d/chuenyu/center",
    "temple": "/d/temple/road1",
    "temple_temple1": "/d/temple/temple1",
}
for k, v in targets.items():
    r = show(v, k)
    routes[k] = r

json.dump({k: route(v) for k, v in targets.items() if route(v) is not None},
          open(os.path.join(OUT, "routes.json"), "w"), ensure_ascii=False)

# print per-area room counts from full room list
cnt = {}
for f, r in byfile.items():
    dd = f.split("/")[1]
    cnt[dd] = cnt.get(dd, 0) + 1
print("room counts by dir:", dict(sorted(cnt.items())))
