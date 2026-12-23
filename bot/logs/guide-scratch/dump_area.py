#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dump per-area readable summaries of rooms+NPCs to text files."""
import json, os, re
from collections import defaultdict

MUD = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"

rooms = json.load(open(OUT + "/rooms.json"))
npcs = json.load(open(OUT + "/npc_stats.json"))
npc_by_file = {n["file"]: n for n in npcs}
class_rooms = json.load(open(OUT + "/class_rooms.json"))

def norm(p):
    p = p.strip()
    if p.endswith(".c"): p = p[:-2]
    return p.lstrip("/") if p.startswith("/") else p

# only real rooms: inherit ROOM or has exits
real_rooms = []
for r in rooms:
    inh = r.get("inherit", "")
    if "ROOM" in inh or r.get("exits") or "short" in r and r.get("kw"):
        real_rooms.append(r)
byfile = {r["file"].replace(".c", ""): r for r in real_rooms}

per_area = defaultdict(list)
for f, r in sorted(byfile.items()):
    area = "/".join(f.split("/")[:2]) if f.startswith("u/") else f.split("/")[1]
    per_area[area].append(r)

os.makedirs(OUT + "/areas", exist_ok=True)
for area, rs in per_area.items():
    lines = []
    for r in rs:
        f = r["file"].replace(".c", "")
        name = r.get("short") or "?"
        ex = []
        for d, t in (r.get("exits") or {}).items():
            ts = [t] if isinstance(t, str) else t
            for tt in ts:
                tt = norm(tt)
                tn = byfile.get(tt, {}).get("short", tt)
                ex.append("%s->%s" % (d, tn if tn != "?" else tt))
        for a in r.get("add_actions", []) or []:
            ex.append("ACT:" + a)
        objs = []
        for o in (r.get("objs") or []):
            p = norm(o["path"])
            n = npc_by_file.get(p + ".c", None)
            if n is None and "CLASS_D" in o.get("_raw",""):
                pass
            if n is None:
                # try matching by suffix
                for k, v in npc_by_file.items():
                    if k[:-2].endswith(p) or p.endswith(k[:-2]):
                        n = v; break
            if n:
                s = n.get("name") or n.get("short") or "?"
                att = n.get("attitude", "")
                ex_ = n.get("combat_exp", "")
                sp = ",".join(n.get("special", []) or [])
                objs.append("%s(x%s)[%s exp=%s %s]" % (s, o["n"], att, ex_, sp))
            else:
                base = p.split("/")[-1]
                objs.append("%s(x%s)" % (base, o["n"]))
        flags = r.get("flags", {})
        fl = " ".join("%s=%s" % kv for kv in flags.items())
        line = "### %s | %s | %s" % (f, name, fl)
        if r.get("kw"): line += " | kw=%s" % ",".join(r["kw"])
        lines.append(line)
        if ex: lines.append("    exits: " + "  ".join(ex))
        if objs: lines.append("    npcs:  " + "  ".join(objs))
        if r.get("long_first"): lines.append("    long:  " + r["long_first"])
    open(OUT + "/areas/%s.txt" % area.replace("/", "_"), "w").write("\n".join(lines) + "\n")
print("areas written:", sorted(per_area.keys()))
for a, rs in sorted(per_area.items()):
    print(a, len(rs))
