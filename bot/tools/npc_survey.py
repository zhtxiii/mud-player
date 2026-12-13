#!/usr/bin/env python3
"""npc_survey.py - every NPC of the mudlib with its combat numbers, ranked by dodge power.

    python3 -I npc_survey.py <mudlib dir> <world_graph.json> [--min-dp N] [--ap N] [--name 关键词] [--all]

Why (2026-12-05 evening): combatd.c do_attack gives +1 experience, +1 potential and +1
point of the base attack skill for every blow of ours that lands on a victim whose DODGE
power is above our ATTACK power (ap < dp, 75 % a landed blow with int 24 and the gin bar
full).  Potential is what skill levels are bought with (learn.c), quests bring 5 .. 19 of
it a time, so the question is which NPCs with a dodge power above ours can be fought
without dying.  The powers follow skill_power (combatd.c): experience + (base / 2 +
mapped art)^3 / 3; an NPC with no level in a skill has half its experience there.

Nothing is executed; the LPC sources are only read.  Attributes an NPC file does not set
are drawn at random (10 .. 30) when the game makes it - the middle is assumed, as in the
PARTNERS table of tx_run.py.
"""
import json
import os
import re
import sys

SKIP_DIRS = {'fluffos_src', 'webmud', '.git', 'command_analysis', 'node_modules'}
HOME = '/d/snow/schoolhall'            # 淳风武馆大厅
FILES = {}                             # every source of the mudlib, by relative path (survey() fills it)


def read(path):
    try:
        return open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', ' ', s, flags=re.S)
    s = re.sub(r'//[^\n]*', ' ', s)
    return s


def c_files(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith('.c'):
                yield os.path.join(dp, fn)


def setting(s, key):
    m = re.search(r'\bset\s*\(\s*"' + re.escape(key) + r'"\s*,\s*([^;]*?)\)\s*;', s, re.S)
    return m.group(1).strip() if m else None


def num(s, key, default=None):
    v = setting(s, key)
    if v is None:
        return default
    m = re.match(r'^\s*(-?\d+)', v)
    return int(m.group(1)) if m else default


def short_of(s):
    m = re.search(r'set\s*\(\s*"short"\s*,\s*(.*?)\s*\)\s*;', s, re.S)
    if not m:
        return None
    t = re.sub(r'[A-Z_]{2,}\s*"|"\s*[A-Z_]{2,}|@LONG.*?LONG', '', m.group(1))
    return ''.join(re.findall(r'"([^"]*)"', t)) or t.strip()[:30]


def inherit_target(m, rel):
    t = re.sub(r'\s+', '', m.group(1))
    if t.startswith('__DIR__'):
        return os.path.normpath(os.path.join(os.path.dirname(rel), t[len('__DIR__'):].strip('"')))
    if t.startswith('/'):
        return t.lstrip('/')
    return t


def merged(root, files, rel, depth=0):
    """The NPC file with what it inherits (a child's settings win)."""
    s = strip_comments(files.get(rel, ''))
    if depth > 3:
        return s
    for m in re.finditer(r'\binherit\s+([^;]+);', s):
        base = inherit_target(m, rel)
        for cand in (base, base + '.c'):
            if cand in files and 'set_name' in strip_comments(files[cand]):
                return merged(root, files, cand, depth + 1) + '\n' + s
    return s


WEAPON_KINDS = {'SWORD': 'sword', 'BLADE': 'blade', 'DAGGER': 'dagger', 'FORK': 'fork', 'HAMMER': 'hammer',
                'STAFF': 'staff', 'WHIP': 'whip', 'THROWING': 'throwing', 'AXE': 'axe'}


def weapon_facts(rel, depth=0):
    """(skill_type, damage, name) of a weapon file: the kind is the base it inherits (SWORD, BLADE ...,
    include/weapon.h), the damage the argument of init_sword(30) and the like."""
    w = strip_comments(FILES.get(rel, ''))
    if not w:
        return None
    name = re.search(r'set_name\s*\(\s*"([^"]+)"', w)
    kind = setting(w, 'skill_type')
    dmg = num(w, 'weapon_prop/damage') or num(w, 'apply/damage')
    for m in re.finditer(r'\binherit\s+([A-Z_]+|/[^;]+|__DIR__[^;]+)\s*;', w):
        t = m.group(1).strip()
        if t in WEAPON_KINDS:
            kind = kind or WEAPON_KINDS[t]
        elif depth < 2 and (t.startswith('/') or t.startswith('__DIR__')):
            base = inherit_target(m, rel)
            if base in FILES:
                f = weapon_facts(base, depth + 1)
                if f:
                    kind, dmg = kind or f[0], dmg or f[1]
    m = re.search(r'init_\w+\s*\(\s*(\d+)', w)
    if m:
        dmg = dmg or int(m.group(1))
    return (kind, dmg, name.group(1) if name else '?') if kind or dmg else None


def weapon_of(root, rel, s):
    """The wielded weapon: (file, skill_type, damage, name) or None."""
    for m in re.finditer(r'carry_object\s*\(\s*([^)]*?)\s*\)\s*(->\s*(\w+)\s*\([^)]*\))?', s):
        if (m.group(3) or '') != 'wield':
            continue
        t = re.sub(r'\s+', '', m.group(1))
        if t.startswith('__DIR__'):
            path = os.path.normpath(os.path.join(os.path.dirname(rel), t[len('__DIR__'):].strip('"')))
        else:
            path = t.strip('"').lstrip('/')
        for cand in (path, path + '.c'):
            f = weapon_facts(cand) if cand in FILES else None
            if f:
                return (cand,) + f
    return None


def survey(root):
    files = {}
    for path in c_files(root):
        files[os.path.relpath(path, root)] = read(path)
    FILES.clear()
    FILES.update(files)
    loaders = {}                      # npc file (without .c) -> [(room file, count, short)]
    rooms = {}
    for rel, src in files.items():
        s = strip_comments(src)
        if 'set("short"' in s or 'set("exits"' in s:
            rooms[rel] = s
        m = re.search(r'set\s*\(\s*"objects"\s*,\s*\(\[(.*?)\]\)\s*\)\s*;', s, re.S)   # ([ ... ]) );
        if not m:
            continue
        body = m.group(1)
        for e in re.finditer(r'(__DIR__\s*"[^"]*"|"[^"]+")\s*:\s*(\d+)', body):
            t = re.sub(r'\s+', '', e.group(1))
            if t.startswith('__DIR__'):
                target = os.path.normpath(os.path.join(os.path.dirname(rel), t[len('__DIR__'):].strip('"')))
            else:
                target = t.strip('"').lstrip('/')
            if target.endswith('.c'):
                target = target[:-2]
            loaders.setdefault(target, []).append((rel[:-2], int(e.group(2))))
    out = []
    for rel in files:
        if 'set_name' not in strip_comments(files[rel]):
            continue
        s = merged(root, files, rel)
        m = re.search(r'set_name\s*\(\s*"([^"]+)"\s*,\s*\(\s*\{\s*([^}]*)\}', s)
        if not m:
            continue
        skills = dict((a, int(b)) for a, b in re.findall(r'set_skill\s*\(\s*"([^"]+)"\s*,\s*(\d+)', s))
        smap = dict((a, b) for a, b in re.findall(r'map_skill\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"', s))
        exp = num(s, 'combat_exp', 0) or 0
        weapon = weapon_of(root, rel, s)
        attack_skill = (weapon[1] if weapon and weapon[1] else 'unarmed')

        def level(base):
            lv = skills.get(base, 0)
            lv = (lv + 1) // 2 if lv else 0
            return lv + skills.get(smap.get(base, ''), 0)

        def power(base):
            lv = level(base)
            return (exp // 2 if not lv else exp + lv ** 3 // 3)

        # copies of the same file in one room count as several bodies: keep the max per room
        loaded = []
        for room, n in loaders.get(rel[:-2], []):
            loaded.append((room, n, short_of(rooms.get(room + '.c', '')) or '?'))
        out.append(dict(
            name=m.group(1), ids=re.findall(r'"([^"]+)"', m.group(2)), file=rel, exp=exp,
            cor=num(s, 'cor', 20), cps=num(s, 'cps', 20), str=num(s, 'str', 20), con=num(s, 'con', 20),
            attitude=setting(s, 'attitude') or '-', kee=num(s, 'max_kee') or num(s, 'kee'),
            A=power(attack_skill), dp=power('dodge'), pp=power('parry'), levels=(level(attack_skill), level('dodge'), level('parry')),
            attack_skill=attack_skill, weapon=weapon, skills=skills, smap=smap,
            own_accept=bool(re.search(r'\bint\s+accept_fight\s*\(', s)),
            chat=num(s, 'chat_chance_combat', 0),
            chat_fight=bool(re.search(r'chat_msg_combat', s)),
            ff=num(s, 'force_factor', 0), force=num(s, 'force', 0),
            loaded=loaded))
    return out


def reachable(graph, start):
    seen, stack = {start}, [start]
    while stack:
        k = stack.pop()
        for v in (graph.get(k, {}).get('exits') or {}).values():
            if v not in seen and v in graph:
                seen.add(v)
                stack.append(v)
    return seen


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    root, graph_path = argv[1], argv[2]
    opts = dict(min_dp=0, ap=None, name=None, all=False, unknown=True)
    i = 3
    while i < len(argv):
        a = argv[i]
        if a == '--min-dp':
            opts['min_dp'] = int(argv[i + 1]); i += 2
        elif a == '--ap':
            opts['ap'] = int(argv[i + 1]); i += 2
        elif a == '--name':
            opts['name'] = argv[i + 1]; i += 2
        elif a == '--all':
            opts['all'] = True; i += 1
        elif a == '--known':
            opts['unknown'] = False; i += 1
        elif a == '--reach':
            opts['all'] = 'reach'; i += 1
        else:
            i += 1
    graph = json.load(open(graph_path, encoding='utf-8'))
    seen = reachable(graph, HOME)
    rows = survey(root)
    for r in rows:
        r['reach'] = any('/' + room in seen for room, n, sh in r['loaded'])
        r['known'] = any('/' + room in graph for room, n, sh in r['loaded'])
    rows.sort(key=lambda r: -r['dp'])
    shown = 0
    for r in rows:
        if r['dp'] < opts['min_dp']:
            continue
        if opts['name'] and opts['name'] not in r['name'] and opts['name'] not in r['file']:
            continue
        if opts['all'] == 'reach' and not r['reach']:
            continue
        if not opts['all'] and not (r['reach'] or (opts['unknown'] and r['known'])):
            continue
        w = r['weapon']
        rooms = '; '.join('%s x%d%s' % (sh, n, '' if '/' + room in seen else '(未通)') for room, n, sh in r['loaded'][:4])
        print('%-10s %-28s exp=%-8d cor=%-3d cps=%-2d str=%-2d A=%-8d dp=%-8d pp=%-8d lv=%s att=%-9s wpn=%s' % (
            r['name'], r['file'], r['exp'], r['cor'], r['cps'], r['str'], r['A'], r['dp'], r['pp'], r['levels'], r['attitude'],
            ('%s/%s/%s' % (w[1], w[2], w[3])) if w else '-'))
        print('           skills=%s map=%s own_accept=%s combat_chat=%s%s rooms=%s' % (
            ','.join('%s%d' % (k, v) for k, v in sorted(r['skills'].items(), key=lambda t: -t[1])),
            ','.join('%s>%s' % t for t in sorted(r['smap'].items())), 'y' if r['own_accept'] else '-',
            r['chat'], '!' if r['chat_fight'] else '', rooms))
        shown += 1
    print('%d of %d NPCs; %d rooms reachable from %s (graph has %d)' % (shown, len(rows), len(seen), HOME, len(graph)), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv))
