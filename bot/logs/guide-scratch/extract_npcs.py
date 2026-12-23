#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extract NPC stats: name, id, attitude, combat_exp, skills, special attacks. Read-only."""
import os, re, json

MUDLIB = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"

def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"//[^\n]*", " ", s)
    return s

def first_str(raw):
    m = re.search(r'"((?:[^"\\]|\\.)*)"', raw)
    return m.group(1) if m else None

def scan_npc(path):
    code = open(path, encoding='utf-8', errors='replace').read()
    c = strip_comments(code)
    rel = path[len(MUDLIB)+1:]
    rec = {"file": rel}
    m = re.search(r'set_name\s*\(\s*"([^"]+)"\s*(?:,\s*\(\{([^}]*)\}\))?', c)
    if m:
        rec["name"] = m.group(1)
        if m.group(2):
            ids = re.findall(r'"([^"]+)"', m.group(2))
            rec["ids"] = ids
    m = re.search(r'set\(\s*"short"\s*,\s*"([^"]*)"', c)
    if m and "short" not in rec: rec["short"] = m.group(1)
    m = re.search(r'set\(\s*"attitude"\s*,\s*"([^"]*)"', c)
    if m: rec["attitude"] = m.group(1)
    m = re.search(r'set\(\s*"combat_exp"\s*,\s*(\d+)', c)
    if m: rec["combat_exp"] = int(m.group(1))
    for k in ("str","con","int","dex","per","kar","spi","cps"):
        m = re.search(r'set\(\s*"%s"\s*,\s*(\d+)' % k, c)
        if m: rec.setdefault("attr", {})[k] = int(m.group(1))
    m = re.search(r'set\(\s*"vendetta_force"\s*,\s*(\d+)', c)
    if m: rec["vendetta_force"] = int(m.group(1))
    m = re.search(r'set\(\s*"gender"\s*,\s*"([^"]*)"', c)
    if m: rec["gender"] = m.group(1)
    # carry_object -> weapon/armor/money
    carries = re.findall(r'carry_object\s*\(\s*"?([^")\s]+)"?', c)
    if carries: rec["carry"] = carries
    # wield/wear
    wields = re.findall(r'(wield_weapon|wear_armor|use_equipment)\s*\(\s*"?([^")\s]+)"?', c)
    if wields: rec["wield"] = ["%s %s" % w for w in wields]
    m = re.search(r'carry_object\s*\(\s*"?([^")\s]+)"?\s*\)\s*->\s*wield', c)
    if m: rec["weapon"] = m.group(1)
    # money
    m = re.search(r'carry_object\s*\(\s*"([^"]*(?:coin|money|gold|silver)[^"]*)"', c)
    if m: rec["money_obj"] = m.group(1)
    # perform / skills
    perfs = re.findall(r'perform\s*\(\s*"([^"]+)"', c)
    if perfs: rec["perform"] = perfs
    m = re.search(r'set_skill\s*\(\s*"([^"]+)"\s*,\s*(\d+)', c)
    skills = {}
    for mm in re.finditer(r'set_skill\s*\(\s*"([^"]+)"\s*,\s*(\d+)', c):
        skills[mm.group(1)] = int(mm.group(2))
    if skills: rec["skills"] = skills
    # poison / conditions
    for pat, tag in [
        (r'apply_condition\s*\(\s*"([^"]+)"', 'poison/condition:%s'),
        (r'use_poison|poisoned', 'poison'),
        (r'"poison_attack"', 'poison_attack'),
        (r'do_fear|start_shout', 'shout'),
        (r'apply_condition\("poison"', 'apply_poison'),
    ]:
        pass
    m = re.findall(r'apply_condition\s*\(\s*"([^"]+)"', c)
    if m: rec["apply_condition"] = m
    if re.search(r'use_poison|poison_attack|apply_condition\(\s*"poison', c):
        rec["special"] = rec.get("special", []) + ["poison"]
    if re.search(r'perform\s*\(', c):
        rec["special"] = rec.get("special", []) + ["perform"]
    # heal / cure
    if re.search(r'cure|heal_up', c):
        rec["heal"] = True
    # killer flag
    if re.search(r'set\(\s*"killer"', c): rec["killer_flag"] = True
    return rec

def main():
    npcs = []
    for base in ("d", "u"):
        for root, dirs, files in os.walk(os.path.join(MUDLIB, base)):
            if "/npc" not in root and not root.endswith("/npc"):
                # also skip obj dirs
                continue
            for fn in files:
                if not fn.endswith(".c"): continue
                npcs.append(scan_npc(os.path.join(root, fn)))
    json.dump(npcs, open(os.path.join(OUT, "npc_stats.json"), "w"), ensure_ascii=False)
    print("npc files scanned:", len(npcs))

if __name__ == "__main__":
    main()
