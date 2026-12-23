#!/usr/bin/env python3
"""graph_g.py - my own room graph of the mudlib (read-only), for the guide's world chapter and the quest tables.

Nodes are room files (d/**, u/**) with their short name. Edges are
  * static exits  (set("exits", ([ ... ])) - resolved, only targets that exist)
  * ACT edges     (scripted moves verified by reading the code: climb chain, push shelf, hold vine ...), each with
                  the command a player types; the list ACT below is the only place they are defined
Doors that start closed are recorded per room (the direction must be `open`ed first).

Output: graph_g.json next to this script.
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = '/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib'

# (from, to, what the player types, note)
ACT = [
    ('d/canyon/road', 'd/canyon/canyon1', 'climb chain', '扣精20/气30/神10'),
    ('d/canyon/canyon1', 'd/canyon/road', 'climb chain', '扣精30/气40/神20'),
    ('d/snow/weapon_storage', 'd/snow/secret_storage', 'push shelf ×3，再 down', '开 10 秒'),
    ('d/snow/secret_storage', 'd/snow/weapon_storage', 'up', ''),
    ('d/oldpine/clearing', 'd/oldpine/tree1', 'climb pine', ''),
    ('d/oldpine/epath2', 'd/oldpine/passage', 'hold vine', '轻功 5 以上必成'),
    ('d/oldpine/epath2', 'd/oldpine/waterfall', 'hold vine（轻功不到 5 失败）', ''),
    ('d/oldpine/path3', 'd/oldpine/stone', 'climb up', ''),
    ('d/oldpine/stone', 'd/oldpine/cave1', 'climb down', '进山洞群，出口每次刷新随机'),
    ('d/oldpine/riverbank1', 'd/oldpine/cliff1', 'climb', ''),
    ('d/oldpine/riverbank2', 'd/oldpine/cliff1', 'climb', ''),
    ('d/oldpine/cliff1', 'd/oldpine/cliffside', 'climb up', ''),
    ('d/oldpine/cliff1', 'd/oldpine/riverbank1', 'climb down', ''),
    ('d/oldpine/cliff2', 'd/oldpine/cliffdown', 'climb up', ''),
    ('d/oldpine/cliff2', 'd/oldpine/epath3', 'climb down', ''),
    ('d/oldpine/cliffdown', 'd/oldpine/cliff2', 'climb', ''),
    ('d/village/road6', 'd/village/valley2', 'pushaside grass，再 west', '开 5 秒'),
    ('d/village/valley2', 'd/village/road6', 'east', ''),
    ('d/village/lakeside', 'd/village/lake', 'paddle', '要先上船（west）'),
    ('d/village/lake', 'd/village/lakeside', 'paddle', ''),
    ('d/village/lake', 'd/village/lakebottom1', 'dive', '湖底有冰龙'),
    ('d/village/lakebottom1', 'd/village/lakebottom2', 'westup', ''),
    ('d/village/lakebottom2', 'd/village/valley1', 'westup', ''),
    ('d/choyin/guyehill', 'd/choyin/craneroom', 'climb tree', ''),
    ('d/choyin/guyehill', 'd/choyin/halfhole', 'hold vine', '轻功 30 以上必成'),
    ('d/choyin/guyehill', 'd/choyin/hollow', 'hold vine（轻功不到 30 失败）', '掉进寒谷'),
    ('d/choyin/hollow3', 'd/latemoon/bamboo', 'interject orchid', '单向：晚月庄竹林出不去'),
    ('d/latemoon/latemoon8', 'd/latemoon/miroom', 'dancing yu-fong', ''),
    ('d/latemoon/latemoon8', 'd/latemoon/bamboo', 'dancing out', '单向：竹林出不去'),
    ('d/city/street3', 'd/city/wall', 'climb', ''),
    ('d/city/wall', 'd/city/shangshu/feiwu', 'jump', ''),
    ('d/city/wall', 'd/city/street3', 'jump', ''),
    ('d/city/jitan', 'd/city/midao1', 'turn button forward；turn button backward ×3；press button；down', '开 3 秒'),
    ('d/city/midao1', 'd/city/jitan', 'up', ''),
    ('d/canyon/canyon4', 'd/canyon/blackmarket', 'swear 我爱东方故事II', '要先被军营里的副将惹到'),
    ('d/death/inn1', 'd/snow/temple', 'ask …… about ……（鬼魂）', ''),
]

def strip_comments(t):
    """remove // and /* */ comments outside string literals ( LPC sources mix both styles )"""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        if c == '"':
            j = i + 1
            while j < n and t[j] != '"':
                j += 2 if t[j] == '\\' else 1
            out.append(t[i:j + 1])
            i = j + 1
        elif t.startswith('//', i):
            j = t.find('\n', i)
            i = n if j < 0 else j
        elif t.startswith('/*', i):
            j = t.find('*/', i)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


src = {}
for dp, dn, fn in os.walk(ROOT):
    if '/.' in dp or '/data' in dp or '/log' in dp:
        continue
    for f in fn:
        if f.endswith('.c'):
            p = os.path.join(dp, f)
            try:
                src[p[len(ROOT) + 1:-2]] = strip_comments(open(p, encoding='utf-8', errors='replace').read())
            except OSError:
                pass


def block(t, key):
    m = re.search(r'set\s*\(\s*"%s"\s*,\s*\(\[(.*?)\]\)\s*\)' % re.escape(key), t, re.S)
    return m.group(1) if m else ''


def resolve(cur, val):
    val = val.strip()
    m = re.match(r'(__DIR__\s*)?"([^"]+)"', val)
    if not m:
        return None
    v = m.group(2)
    if m.group(1):
        return os.path.normpath(os.path.dirname(cur) + '/' + v)
    return v.lstrip('/')


rooms = {}
for f, t in sorted(src.items()):
    if not re.search(r'set\s*\(\s*"short"\s*,', t) or not re.search(r'set\s*\(\s*"(long|exits)"\s*,', t):
        continue
    m = re.search(r'set\s*\(\s*"short"\s*,\s*(?:[\w\s]+)?"([^"]*)"', t)
    exits, dyn = {}, []
    for d_, v in re.findall(r'"([\w\-]+)"\s*:\s*([^,\n]+(?:\([^\n]*?\))?[^,\n]*)', block(t, 'exits')):
        r = resolve(f, v)
        if r is None:
            dyn.append((d_, v.strip()))
        else:
            exits[d_] = r
    doors = []
    for dm in re.finditer(r'create_door\(\s*"([^"]+)"\s*,\s*"([^"]*)"', t):
        args = t[dm.end():t.find(')', dm.end())]
        if 'CLOSED' in args.upper():
            doors.append((dm.group(1), dm.group(2)))
    rooms[f] = {'short': m.group(1), 'exits': exits, 'dyn': dyn, 'closed_doors': doors,
                'startroom': bool(re.search(r'set\s*\(\s*"valid_startroom"\s*,\s*1', t)),
                'no_fight': bool(re.search(r'set\s*\(\s*"no_fight"\s*,\s*"?1', t)),
                'no_magic': bool(re.search(r'set\s*\(\s*"no_magic"\s*,\s*"?1', t))}

edges = {}
for f, r in rooms.items():
    for d_, v in r['exits'].items():
        if v in rooms:
            edges.setdefault(f, {})[d_] = v
    r['missing'] = sorted(set(r['exits'].values()) - set(rooms))
for a, b, cmd, note in ACT:
    assert a in rooms and b in rooms, (a, b)
    edges.setdefault(a, {})['ACT:' + cmd] = b

npcs = {}
for f, t in sorted(src.items()):
    m = re.search(r'set_name\(\s*"([^"]+)"\s*,\s*\(\{\s*([^}]*)\}\s*\)', t)
    if not m or not re.search(r'inherit\s+NPC|/std/char/npc', t):
        continue
    g = lambda k, dv=None: (re.search(r'set\s*\(\s*"%s"\s*,\s*"?([\w\-]+)"?' % k, t) or [None, dv])[1]
    npcs[f] = {'name': m.group(1), 'ids': re.findall(r'"([^"]+)"', m.group(2)), 'exp': g('combat_exp'),
               'attitude': g('attitude'), 'vendetta': g('vendetta_mark')}
loaders = {}
for f, t in sorted(src.items()):
    for m in re.finditer(r'(__DIR__\s*"|"|)([\w/\-\.]*?(?:/|\b)npc/[\w\-\.]+?|[\w/\-\.]*?(?:/|\b)obj/[\w\-\.]+?)(\.c)?"\s*:\s*(\d+)', t):
        path = m.group(2)
        if m.group(1).startswith('__DIR__'):
            path = os.path.normpath(os.path.dirname(f) + '/' + path)
        else:
            path = path.lstrip('/')
        loaders.setdefault(path, []).append((f, int(m.group(4))))

json.dump({'rooms': rooms, 'edges': edges, 'npcs': npcs, 'loaders': {k: v for k, v in loaders.items() if k in npcs}},
          open(os.path.join(HERE, 'graph_g.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('rooms', len(rooms), '| npcs', len(npcs), '| npc files loaded by some room',
      sum(1 for k in loaders if k in npcs))
print('exits pointing to files that are not rooms:')
for f, r in rooms.items():
    if r['missing']:
        print('  ', f, r['short'], r['missing'])
