# -*- coding: utf-8 -*-
"""tx_gen_questtable.py (v3) - the full quest-target table with normalised path keys."""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
os.chdir(ROOT)
WORLD = json.load(open(r'C:\Users\project\mud\bot\logs\world_graph.json', encoding='utf-8'))
TITLES = {}
for f, v in WORLD.items():
    TITLES[v.get('short', '?')] = f
BS = chr(92)


def strip(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


def norm(path):
    """A normalised absolute mudlib path without the .c suffix."""
    p = path.replace(BS, '/')
    if not p.startswith('/'):
        p = '/' + p.lstrip('./')
    if p.endswith('.c'):
        p = p[:-2]
    if '/mudlib/' in p:
        p = p.split('/mudlib/', 1)[1]
        p = '/' + p
    return p


# 1) every room file: resolve its object placements to normalised npc paths
placed = {}
for root, ds, fs in os.walk('.'):
    if 'data' in root or '.git' in root:
        continue
    for f in fs:
        if not f.endswith('.c'):
            continue
        p = os.path.join(root, f)
        try:
            t = strip(open(p, encoding='utf-8', errors='replace').read())
        except OSError:
            continue
        om = re.search(r'set\("objects",\s*\(\[(.*?)\]\)', t, flags=re.S)
        sm = re.search(r'set\("short",\s*"([^"]+)"', t)
        if not om or not sm:
            continue
        base = os.path.dirname(p)
        for m2 in re.finditer(r'(__DIR__\s*"([^"]+)"|"(/[A-Za-z0-9_/.]+)")\s*:\s*(\d+)', om.group(1)):
            rel, cnt = (m2.group(2) or m2.group(3)), int(m2.group(4))
            if m2.group(2) is not None:
                full = norm(os.path.join(base, rel))
            else:
                full = norm(rel)
            placed.setdefault(full, []).append((sm.group(1), cnt))

# 2) every kill-target: npc file -> placed reachable room
targets = set()
for f in os.listdir('quest'):
    if f.startswith('qlist'):
        t = open('quest/' + f, encoding='utf-8', errors='replace').read()
        for q in re.findall(r'"quest":\s*"([^"]+)",\s*"quest_type":\s*"杀"', t):
            targets.add(q)

rows, missing = [], []
for name in sorted(targets):
    npc_file, hit = None, None
    for root, ds, fs in os.walk('.'):
        if 'data' in root or '.git' in root:
            continue
        for f in fs:
            if not f.endswith('.c'):
                continue
            p = os.path.join(root, f)
            try:
                t = open(p, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            if re.search(r'set_name\("((\\n|\s)*)?' + name, t):
                npc_file, hit = p, t
                break
        if npc_file:
            break
    if not npc_file:
        missing.append(name + '(nofile)')
        continue
    t = strip(hit)
    ids = re.search(r'set_name\([^,]+,\s*\(\{([^}]*)\}\)', t)
    if not ids:
        missing.append(name + '(noids)')
        continue
    idlist = [x.strip().strip('"') for x in ids.group(1).split(',') if x.strip()]
    kid = next((i for i in idlist if ' ' not in i and len(i) <= 14), idlist[0])
    exp = re.search(r'set\("combat_exp",\s*(\d+)\)', t)
    exp_v = int(exp.group(1)) if exp else 0
    skills = dict((a, int(b)) for a, b in re.findall(r'set_skill\("([a-z-]+)",\s*(\d+)\)', t))
    mapped = dict(re.findall(r'map_skill\("([a-z-]+)",\s*"([a-z-]+)"', t))
    armed = 'wield()' in t
    unarmed_l = skills.get('unarmed', 0) // 2 + (skills.get(mapped.get('unarmed', ''), 0) if 'unarmed' in mapped else 0)
    placements = placed.get(norm(npc_file))
    if not placements:
        missing.append(name + '(noroom:' + norm(npc_file) + ')')
        continue
    room_title = next((r for r, c in placements if r in TITLES), None)
    if not room_title:
        missing.append(name + '(unreachable:' + ','.join(r for r, c in placements)[:60] + ')')
        continue
    cls = 'safe' if (armed and 'unarmed' not in mapped) else ('risky' if (not armed and unarmed_l >= 30) or exp_v >= 20000 else 'bare')
    rows.append((cls, exp_v, name, room_title, kid))

rows.sort(key=lambda r: (r[0], r[1]))
print('QUEST_TARGETS = {')
for cls, exp_v, name, room, kid in rows:
    kid_esc = kid.replace("'", '')
    print("    '%s': ('%s', '%s'),   # %s exp %d" % (name, room, kid_esc, cls, exp_v))
print('}')
print('/* missing:', missing, '*/')
