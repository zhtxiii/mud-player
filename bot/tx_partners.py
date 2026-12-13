# -*- coding: utf-8 -*-
"""tx_partners.py - candidate sparring partners (bare-handed attackers), straight from the NPC sources.

A partner is worth bouts when his attack power (exp + (unarmed/2 + mapped art)^3/3) is above
our dodge power (exp/2) and his blows do little harm: bare hands (no weapon -> no wounds),
a low strength, no combat chat (no spells or performances).  Read-only.
Usage:  python -X utf8 tx_partners.py [min attack power]
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
os.chdir(ROOT)
min_ap = int(sys.argv[1]) if len(sys.argv) > 1 else 3000


def strip(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


def power(level, exp):
    return (level ** 3 // 3 // 100) * 100 + exp if level > 0 else exp // 2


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
        for npc, cnt in re.findall(r'([A-Za-z_"][^:\n]*?\.c|[A-Z_]+\("[a-z]+"\)\s*\+\s*\([^)]*\)|[A-Z_]+\("[a-z]+"\)\s*\+\s*"[^"]+")\s*:\s*(\d+)', om.group(1)):
            npc = npc.strip()
            mm = re.match(r'__DIR__"([^"]+)"', npc)
            if mm:
                path = os.path.normpath(os.path.join(base, mm.group(1))).replace('\\', '/').lstrip('.')
            else:
                mm2 = re.search(r'"(/[a-z]/[^"]+)"', npc)
                path = mm2.group(1) if mm2 else npc
            placed.setdefault(path, []).append('%s x%s' % (m.group(1), cnt))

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
        if re.search(r'carry_object\([^)]*\)\s*->\s*wield\(\)|->wield\(\)', t):
            continue                                   # holds a weapon: wounds on us
        exp = int(me.group(1))
        att = re.search(r'set\("attitude",\s*"(\w+)"', t)
        att = att.group(1) if att else 'peaceful'
        skills = dict((a, int(b)) for a, b in re.findall(r'set_skill\("([a-z-]+)",\s*(\d+)\)', t))
        mapped = dict(re.findall(r'map_skill\("([a-z-]+)",\s*"([a-z-]+)"', t))
        ids = re.search(r'set_name\([^,]+,\s*\(\{([^}]*)\}\)', t)
        lvl = skills.get('unarmed', 0) // 2 + (skills.get(mapped['unarmed'], 0) if 'unarmed' in mapped else 0)
        ap = power(lvl, exp)
        if ap < min_ap or att in ('aggressive', 'killer', 'friendly') or 'kill_ob(' in t:
            continue
        g = lambda k, d=None: (re.search(r'set\("%s",\s*(\d+)\)' % k, t) or [None, d])[1] if re.search(r'set\("%s",\s*(\d+)\)' % k, t) else d
        kee = re.search(r'set\("max_kee",\s*(\d+)\)', t)
        ff = re.search(r'set\("force_factor",\s*(\d+)\)', t)
        rows.append((ap, name.group(1), exp, lvl, g('str'), g('cor'), g('con'), kee.group(1) if kee else '-',
                     ff.group(1) if ff else '-', att, 'chat_msg_combat' in t,
                     ','.join(x.strip().strip('"') for x in ids.group(1).split(',')) if ids else '?',
                     '; '.join(placed.get('/' + path.replace('\\', '/').lstrip('.'), [])) or '-',
                     path.replace('\\', '/')))
rows.sort()
for r in rows:
    print('ap=%-7d %-8s exp=%-7d lvl=%-3d str=%-3s cor=%-3s con=%-3s kee=%-5s ff=%-2s %-9s chat=%d ids={%s} | %s | %s' % r)
print('%d bare-handed candidates with attack power >= %d' % (len(rows), min_ap))
