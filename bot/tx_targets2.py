# -*- coding: utf-8 -*-
"""tx_targets2.py - harmless bout targets that HOLD a weapon (so they never strike back),
straight from the NPC sources, with the rooms they are placed in.

Read-only.  Usage:  python -X utf8 tx_targets2.py [min dodge power]
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
os.chdir(ROOT)
min_dp = int(sys.argv[1]) if len(sys.argv) > 1 else 1200


def strip(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


def power(level, exp):
    return (level ** 3 // 3 // 100) * 100 + exp if level > 0 else exp // 2


# which room files place which NPC file
placed = {}
for root, ds, fs in os.walk('.'):
    for f in fs:
        if not f.endswith('.c'):
            continue
        p = os.path.join(root, f)
        t = strip(open(p, encoding='utf-8', errors='replace').read())
        m = re.search(r'set\("short",\s*"([^"]+)"', t)
        om = re.search(r'set\("objects",\s*\(\[(.*?)\]\)', t, flags=re.S)
        if not m or not om:
            continue
        base = os.path.dirname(p).replace('\\', '/')
        for npc, cnt in re.findall(r'([A-Za-z_"][^:\n]*?\.c|[A-Z_]+\("[a-z]+"\)\s*\+\s*"[^"]+")\s*:\s*(\d+)', om.group(1)):
            npc = npc.strip()
            mm = re.match(r'__DIR__"([^"]+)"', npc)
            path = os.path.normpath(os.path.join(base, mm.group(1))).replace('\\', '/') if mm else None
            if path and path.startswith('.'):
                path = path[1:]
            placed.setdefault(path, []).append((m.group(1), int(cnt)))

rows = []
for root, ds, fs in os.walk('.'):
    for f in fs:
        if not f.endswith('.c') or ('\\npc' not in root and '\\class' not in root):
            continue
        path = os.path.join(root, f)
        t = strip(open(path, encoding='utf-8', errors='replace').read())
        name = re.search(r'set_name\("([^"]+)"', t)
        me = re.search(r'set\("combat_exp",\s*(\d+)\)', t)
        if not name or not me:
            continue
        exp = int(me.group(1))
        att = re.search(r'set\("attitude",\s*"(\w+)"', t)
        att = att.group(1) if att else 'peaceful'
        skills = dict((a, int(b)) for a, b in re.findall(r'set_skill\("([a-z-]+)",\s*(\d+)\)', t))
        mapped = dict(re.findall(r'map_skill\("([a-z-]+)",\s*"([a-z-]+)"', t))
        ids = re.search(r'set_name\([^,]+,\s*\(\{([^}]*)\}\)', t)
        wielded = re.findall(r'carry_object\([^)]*\)\s*->\s*wield\(\)', t)
        wskill = None
        for w in wielded:
            fw = re.search(r'carry_object\(\s*(?:"([^"]+)"|__DIR__"([^"]+)"|__DIR__\s*"([^"]+)")', w)
            if not fw:
                continue
            rel = fw.group(1) or fw.group(2) or fw.group(3)
            wp = rel if rel.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(path), rel)).replace('\\', '/')
            wp = wp.lstrip('/')
            if not os.path.exists(wp + '.c'):
                m2 = re.search(r'weapon/(\w+)', wp)
                wskill = m2.group(1) if m2 else '?'
                continue
            wt = strip(open(wp + '.c', encoding='utf-8', errors='replace').read())
            m = re.search(r'"skill_type",\s*"([a-z-]+)"', wt)
            if not m:
                m = re.search(r'init_(\w+)\(', wt)
            wskill = m.group(1) if m else '?'
        harmless = wskill is not None and wskill not in mapped and 'unarmed' not in mapped and 'kill_ob(' not in t
        if not harmless or att in ('aggressive', 'killer') or 'int accept_fight(' in t:
            continue
        dodge_l = skills.get('dodge', 0) // 2 + (skills.get(mapped['dodge'], 0) if 'dodge' in mapped else 0)
        parry_l = skills.get('parry', 0) // 2 + (skills.get(mapped['parry'], 0) if 'parry' in mapped else 0)
        dp = power(dodge_l, exp)
        pp = power(parry_l, exp)
        if dp < min_dp:
            continue
        kee = re.search(r'set\("max_kee",\s*(\d+)\)', t)
        rooms = placed.get('/' + path.replace('\\', '/').lstrip('.'), [])
        rows.append((dp, pp, name.group(1), exp, kee.group(1) if kee else '-', att, wskill,
                     ','.join(x.strip() for x in ids.group(1).split(',') if x.strip()) if ids else '?',
                     '; '.join('%s x%d' % r for r in rooms), path))

rows.sort()
for dp, pp, name, exp, kee, att, wskill, ids, rooms, path in rows:
    print('dp=%-7d pp=%-7d kee=%-5s %-8s exp=%-7d %-9s %-7s ids={%s} | %s | %s' % (
        dp, pp, kee, name, exp, att, wskill, ids, rooms, path))
print('%d harmless, weapon-holding NPCs with dodge power >= %d' % (len(rows), min_dp))
