#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find add_action commands in ROOM files that move the player to another room."""
import os, re, json

MUD = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"

def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"//[^\n]*", " ", s)
    return s

results = {}
for base in ("d", "u"):
    for root, dirs, files in os.walk(os.path.join(MUD, base)):
        if "/npc" in root or "/obj" in root: continue
        for fn in files:
            if not fn.endswith(".c"): continue
            p = os.path.join(root, fn)
            rel = p[len(MUD)+1:]
            code = open(p, encoding='utf-8', errors='replace').read()
            c = strip_comments(code)
            if "add_action" not in c and "->move(" not in c and "move_player" not in c: continue
            acts = re.findall(r'add_action\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"', c)
            # find move targets: me->move(...), this_player()->move(...), ob->move(...)
            moves = re.findall(r'->\s*move\s*\(\s*([^)]+)\)', c)
            dests = []
            for m in moves:
                m = m.strip()
                mm = re.match(r'__DIR__\s*"([^"]+)"', m)
                if mm:
                    dests.append(os.path.dirname(rel) + "/" + mm.group(1))
                    continue
                mm = re.match(r'"([^"]+)"', m)
                if mm:
                    s2 = mm.group(1)
                    if s2.startswith("/"):
                        dests.append(s2.lstrip("/"))
                    else:
                        dests.append(os.path.dirname(rel) + "/" + s2)
                    continue
                dests.append("DYN:" + m)
            # command keywords registered in item_desc or write hints
            results[rel] = {"add_actions": acts, "move_targets": dests}

json.dump(results, open(OUT + "/moves.json", "w"), ensure_ascii=False)
print("files with scripted moves:", len(results))
for k, v in sorted(results.items()):
    print(k, v["add_actions"], "->", v["move_targets"])
