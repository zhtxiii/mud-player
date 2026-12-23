#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Graph v2: static exits + scripted moves as conditional pseudo-exits. Routes from start."""
import json, os
from collections import deque

OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"
rooms = json.load(open(OUT + "/rooms.json"))
moves = json.load(open(OUT + "/moves.json"))
byfile = {r["file"].replace(".c", ""): r for r in rooms}

def norm(p):
    p = p.strip()
    if p.endswith(".c"): p = p[:-2]
    return p if not p.startswith("/") else p.lstrip("/")

fwd = {}  # f -> {dir: target}
cond = {}  # (f,dir,target) -> condition note
for f, r in byfile.items():
    ex = r.get("exits") or {}
    for dd, tt in ex.items():
        ts = [tt] if isinstance(tt, str) else tt
        for t in ts:
            t = norm(t)
            if t in byfile:
                fwd.setdefault(f, {})[dd] = t

# scripted moves
KNOWN_COND = {
    ("d/canyon/road", "d/canyon/canyon1"): "climb chain（扣精气血）",
    ("d/canyon/canyon1", "d/canyon/road"): "climb chain",
    ("d/city/street3", "d/city/wall"): "climb",
    ("d/choyin/hollow3", "d/latemoon/bamboo"): "interject（对暗号）",
    ("d/choyin/lionroom", "u/cloud/biaoju"): "smell（密道）",
    ("d/choyin/w_street1", "d/choyin/lionroom"): "lift 石板",
    ("d/green/closed", "d/green/entrance"): "push",
    ("d/latemoon/latemoon8", "d/latemoon/miroom"): "dancing（密门）",
    ("d/latemoon/miroom", "d/latemoon/bamboo"): "dancing/get（垂花门）",
    ("d/chuenyu/center", "d/chuenyu/tunnel1"): "pull（绳索）",
    ("d/village/lake", "d/village/lakebottom1"): "dive",
    ("d/village/lake", "d/village/lakeside"): "paddle",
    ("d/village/lakeside", "d/village/lake"): "paddle",
    ("d/oldpine/cave5", "d/oldpine/waterfall"): "bury(?)",
    ("d/oldpine/clearing", "d/oldpine/tree1"): "climb tree",
    ("d/oldpine/cliff1", "d/oldpine/cliffside"): "climb",
    ("d/oldpine/cliff1", "d/oldpine/riverbank1"): "climb down",
    ("d/oldpine/cliff2", "d/oldpine/cliffdown"): "climb",
    ("d/oldpine/riverbank1", "d/oldpine/cliff1"): "climb",
    ("d/oldpine/cliffdown", "d/oldpine/cliff2"): "climb",
    ("d/oldpine/stone", "d/oldpine/cave1"): "climb",
    ("d/oldpine/path3", "d/oldpine/stone"): "climb",
    ("d/choyin/guyehill", "d/choyin/craneroom"): "climb",
    ("d/choyin/guyehill", "d/choyin/hollow"): "hold",
    ("d/choyin/guyehill", "d/choyin/halfhole"): "hold",
    ("d/chuenyu/east_castle", "d/chuenyu/east_garden"): "climb",
    ("d/chuenyu/east_garden", "d/chuenyu/east_castle"): "climb",
    ("d/chuenyu/west_castle", "d/chuenyu/west_garden"): "climb",
    ("d/chuenyu/west_garden", "d/chuenyu/west_castle"): "climb",
    ("d/chuenyu/rope_bridge", "d/chuenyu/base_b_m"): "climb",
    ("d/chuenyu/gate_castle", "d/chuenyu/high_b_mtn2"): "climb?",
}
for rel, v in moves.items():
    f = norm(rel)
    for t in v["move_targets"]:
        if t.startswith("DYN:"): continue
        t = norm(t)
        if t in byfile and t != f:
            key = (f, t)
            note = KNOWN_COND.get(key, "add_action 命令")
            dd = "ACT:" + (v["add_actions"][0][1] if v["add_actions"] else note)
            # avoid overwriting static exit
            if dd not in fwd.get(f, {}):
                fwd.setdefault(f, {})[dd] = t
                cond[(f, dd, t)] = note

# directed reach from start
START = "d/snow/temple"
dist = {START: (None, None)}
q = deque([START])
while q:
    cur = q.popleft()
    for dd, t in fwd.get(cur, {}).items():
        if t not in dist:
            dist[t] = (cur, dd)
            q.append(t)
print("directed reachable from temple (with scripted moves):", len(dist), "/", len(byfile))

unreach = sorted(set(byfile) - set(dist))
cnt = {}
for f in unreach:
    d = f.split("/")[1]
    cnt[d] = cnt.get(d, 0) + 1
print("unreachable by dir:", dict(sorted(cnt.items())))

def route(dest):
    if dest not in dist: return None
    steps = []
    cur = dest
    while dist[cur][0] is not None:
        steps.append((dist[cur][1], cur))
        cur = dist[cur][0]
    steps.reverse()
    return steps

targets = {
    "雪亭镇中心广场": "d/snow/square",
    "雪亭镇客栈": "d/snow/inn",
    "雪亭镇钱庄": "d/snow/bank",
    "淳风武馆": "d/snow/schoolhall",
    "铁匠铺": "d/snow/smithy",
    "十字路口": "d/snow/crossroad",
    "南街5": "d/snow/sroad5",
    "东街3": "d/snow/eroad3",
    "乔阴县北门": "d/choyin/n_gate",
    "晚月庄入口": "d/latemoon/entrance",
    "山烟寺": "d/sanyen/temple",
    "京师天桥": "d/city/bridge",
    "京师北驿道": "d/city/nroad2",
    "老松林入口": "d/oldpine/entrance",
    "野羊山": "d/goathill/road1",
    "青石村": "d/green/entrance",
    "村入口": "d/village/entrance",
    "水烟阁": "d/waterfog/entrance",
    "黄石隘口": "d/canyon/canyon1",
    "纯阳宫": "d/chuenyu/center",
    "庙街": "d/temple/road1",
    "茅山庙": "d/temple/temple1",
    "云区镖局": "u/cloud/biaoju",
    "卧龙岗": "d/temple/road1",
}
routes = {}
for k, v in targets.items():
    st = route(v)
    if st is None:
        print("%-12s UNREACHABLE (%s)" % (k, v))
        continue
    dirs = " ".join(s[0].replace("ACT:", "") for s in st)
    via = " > ".join(s[1].split("/")[1] for s in st)
    print("%-12s %3d 步: %s" % (k, len(st), dirs))
    routes[k] = {"n": len(st), "dirs": dirs, "rooms": [s[1] for s in st]}

json.dump({"routes": routes, "cond": {f"{a}|{b}|{c}": v for (a, b, c), v in cond.items()}},
          open(OUT + "/routes.json", "w"), ensure_ascii=False, indent=1)
