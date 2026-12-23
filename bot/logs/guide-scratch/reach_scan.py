#!/usr/bin/env python3
"""reach_scan.py - every way the mudlib moves a living thing between rooms (read-only).

  python3 reach_scan.py universe   which files are rooms (by inheritance, not by the short name)
  python3 reach_scan.py exits      exits that are not a plain static "dir": "file" entry
  python3 reach_scan.py doors      create_door with its status flags
  python3 reach_scan.py actions    add_action of room files (verbs + whether the handler moves something)
  python3 reach_scan.py moves      ->move( calls whose destination is not this_object()
  python3 reach_scan.py refs       room paths named in non-room files (entry by other means)

Everything is written to reach_scan.json beside this script; the sub-commands print from it.
"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = '/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib'


def strip_comments(t):
    """remove // and /* */ comments outside string literals"""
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
    parts = dp[len(ROOT):].split(os.sep)
    if parts[:2] == ['', 'data'] or parts[:2] == ['', 'log'] or '/.' in dp:
        continue
    for f in fn:
        if f.endswith('.c'):
            p = os.path.join(dp, f)
            try:
                src[p[len(ROOT) + 1:-2]] = strip_comments(open(p, encoding='utf-8', errors='replace').read())
            except OSError:
                pass

defines = {}
for dp, dn, fn in os.walk(os.path.join(ROOT, 'include')):
    for f in fn:
        if f.endswith('.h'):
            for m in re.finditer(r'#define\s+(\w+)\s+"?(/[\w/\.\-]+)"?\s', open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()):
                defines.setdefault(m.group(1), m.group(2))


def inherits(f):
    out = []
    for name in re.findall(r'^\s*inherit\s+([\w/\.\-]+)\s*;', src[f], re.M):
        if name in defines:
            name = defines[name]
        if '/' in name:
            out.append(name.lstrip('/'))
    return out


def is_room(f, seen=None):
    """the file, or something it inherits, is std/room"""
    seen = seen or set()
    if f in seen or f not in src:
        return False
    seen.add(f)
    if f == 'std/room':
        return True
    return any(is_room(i, seen) for i in inherits(f))


def line_of(t, pos):
    return t.count('\n', 0, pos) + 1


def function_around(t, pos):
    """name of the function whose body contains pos (the last 'name(...)' header before it followed by '{')"""
    best = '?'
    for m in re.finditer(r'\n\s*(?:varargs\s+|static\s+|private\s+|nosave\s+|public\s+)*(?:void|int|string|mixed|object|mapping)\s+(\w+)\s*\([^;{]*\)\s*\{', t[:pos]):
        best = m.group(1)
    return best


data = {'rooms': {}, 'moves': [], 'refs': {}}

# ---------------------------------------------------------------- universe
for f, t in sorted(src.items()):
    if is_room(f):
        m = re.search(r'set\s*\(\s*"short"\s*,\s*(?:[\w\s]+)?"([^"]*)"', t)
        data['rooms'][f] = {'short': m.group(1) if m else '', 'inherits': inherits(f)}

# ---------------------------------------------------------------- per room
for f, r in data['rooms'].items():
    t = src[f]
    ex, dyn, doors, acts, vl = {}, [], [], [], []
    for m in re.finditer(r'set\s*\(\s*"exits"\s*,\s*\(\[(.*?)\]\)\s*\)', t, re.S):
        for d_, v in re.findall(r'"([\w\-]+)"\s*:\s*([^,\n]+)', m.group(1)):
            mm = re.match(r'\s*(__DIR__\s*)?"([^"]+)"\s*$', v)
            if mm:
                ex[d_] = os.path.normpath(os.path.dirname(f) + '/' + mm.group(2)) if mm.group(1) else mm.group(2).lstrip('/')
            else:
                dyn.append((d_, v.strip()))
    # any other use of the "exits" key
    for m in re.finditer(r'(set|set_temp|add|delete)\s*\(\s*"exits(/[^"]*)?"', t):
        if not re.match(r'set\s*\(\s*"exits"\s*,\s*\(\[', t[m.start():m.start() + 30]):
            dyn.append(('*', t[m.start():t.find(';', m.start())][:90].replace('\n', ' ')))
    for m in re.finditer(r'exits\s*\[[^\]]+\]\s*=[^;]*;', t):
        dyn.append(('*assign', m.group(0)[:90].replace('\n', ' ')))
    for m in re.finditer(r'create_door\s*\(', t):
        depth, i = 1, m.end()
        while i < len(t) and depth:
            depth += t[i] == '('
            depth -= t[i] == ')'
            i += 1
        doors.append((line_of(t, m.start()), ' '.join(t[m.end():i - 1].split())[:150]))
    for m in re.finditer(r'add_action\s*\(', t):
        depth, i = 1, m.end()
        while i < len(t) and depth:
            depth += t[i] == '('
            depth -= t[i] == ')'
            i += 1
        acts.append((line_of(t, m.start()), ' '.join(t[m.end():i - 1].split())[:90]))
    for m in re.finditer(r'^\s*int\s+valid_leave\s*\([^)]*\)\s*\{', t, re.M):
        end = t.find('\n}', m.end())
        vl.append(' '.join(t[m.end():end].split())[:300])
    r.update({'exits': ex, 'dyn': dyn, 'doors': doors, 'actions': acts, 'valid_leave': vl,
              'startroom': bool(re.search(r'set\s*\(\s*"valid_startroom"\s*,\s*1', t)),
              'has_init': bool(re.search(r'^\s*void\s+init\s*\(\s*\)\s*\{', t, re.M))})
    if not r['short']:
        r['no_short'] = True

# ---------------------------------------------------------------- moves (anywhere)
for f, t in sorted(src.items()):
    for m in re.finditer(r'(\b[\w]*(?:\(\))?)\s*->\s*move\s*\(', t):
        i = m.end()
        depth = 1
        while i < len(t) and depth:
            depth += t[i] == '('
            depth -= t[i] == ')'
            i += 1
        who, where = m.group(1), ' '.join(t[m.end():i - 1].split())
        if where in ('this_object()', 'this_object()', 'TO', 'ob') and who in ('ob', 'obj', 'item', 'inv'):
            continue
        if re.match(r'^(ob|obj|item|weapon|armor|book|money|corpse|sheet|buf|bell|flag|thing)\b', who) and where == 'this_object()':
            continue
        data['moves'].append({'file': f, 'line': line_of(t, m.start()), 'who': who, 'where': where[:120],
                              'func': function_around(t, m.start()), 'room': f in data['rooms']})

# ---------------------------------------------------------------- refs to rooms from non-room files
room_re = re.compile(r'["\'](/?(?:d|u|quest)/[\w\-/]+(?:/[\w\-]+)+)(?:\.c)?["\']')
for f, t in sorted(src.items()):
    for m in room_re.finditer(t):
        path = m.group(1).lstrip('/')
        if path in data['rooms']:
            data['refs'].setdefault(path, []).append((f, line_of(t, m.start()), 'abs'))
    # relative references: __DIR__"name" or __DIR__"sub/name"
    for m in re.finditer(r'__DIR__\s*"([\w/\.\-]+)"', t):
        path = os.path.normpath(os.path.dirname(f) + '/' + m.group(1))
        if path in data['rooms'] and path != f:
            data['refs'].setdefault(path, []).append((f, line_of(t, m.start()), 'rel'))

json.dump(data, open(os.path.join(HERE, 'reach_scan.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

cmd = sys.argv[1] if len(sys.argv) > 1 else 'universe'
R = data['rooms']
if cmd == 'universe':
    print('rooms by inheritance:', len(R), '| without a short name:', sum(1 for r in R.values() if not r['short']))
    bydir = {}
    for f in R:
        bydir.setdefault('/'.join(f.split('/')[:2]), []).append(f)
    for k, v in sorted(bydir.items()):
        print('  %-16s %3d' % (k, len(v)))
    old = json.load(open(os.path.join(HERE, 'graph_g.json'), encoding='utf-8'))['rooms']
    print('in graph_g.json but not a room by inheritance:', sorted(set(old) - set(R)))
    print('rooms by inheritance but not in graph_g.json:')
    for f in sorted(set(R) - set(old)):
        print('  ', f, R[f]['short'])
    print('direct inherits of rooms:', sorted({' '.join(r['inherits']) for r in R.values()}))
elif cmd == 'exits':
    for f, r in sorted(R.items()):
        if r['dyn']:
            print(f, r['short'], '|', r['dyn'])
elif cmd == 'doors':
    for f, r in sorted(R.items()):
        for ln, d in r['doors']:
            print('%s:%d %s | %s' % (f, ln, r['short'], d))
elif cmd == 'actions':
    for f, r in sorted(R.items()):
        if r['actions']:
            print(f, r['short'], '|', ' ; '.join('%d:%s' % a for a in r['actions']))
elif cmd == 'moves':
    for m in data['moves']:
        print('%s%s:%d [%s] %s->move(%s)' % ('R ' if m['room'] else '  ', m['file'], m['line'], m['func'], m['who'], m['where']))
elif cmd == 'refs':
    for p, lst in sorted(data['refs'].items()):
        print(p, R[p]['short'], '|', ' '.join('%s:%d' % x for x in lst))
elif cmd == 'valid':
    for f, r in sorted(R.items()):
        if r['valid_leave']:
            print(f, r['short'], '|', ' || '.join(r['valid_leave']))
elif cmd == 'room':
    # python3 reach_scan.py room <path>... : exits (-> short name), doors, dynamic exits, valid_leave
    for p in sys.argv[2:]:
        p = p.lstrip('/')
        if p.endswith('.c'):
            p = p[:-2]
        r = R.get(p)
        if not r:
            print(p, 'NOT A ROOM')
            continue
        ex = ', '.join('%s→%s' % (d_, (R[v]['short'] if v in R else v) if '/' in v else v) for d_, v in r['exits'].items())
        print('%s %s | %s' % (p, r['short'], ex))
        if r['dyn']:
            print('    dyn:', r['dyn'])
        if r['doors']:
            print('    doors:', r['doors'])
        if r['valid_leave']:
            print('    valid_leave:', ' || '.join(x[:200] for x in r['valid_leave']))
elif cmd == 'who':
    # python3 reach_scan.py who <room>... : every file that names the room (absolute or __DIR__-relative)
    for p in sys.argv[2:]:
        p = p.lstrip('/')
        if p.endswith('.c'):
            p = p[:-2]
        lst = sorted(set(data['refs'].get(p, [])))
        ins = sorted(g for g in R if p in R[g]['exits'].values())
        print(p, R[p]['short'] if p in R else '(not a room)', '| exits in from:', ', '.join(g for g in ins) or '-')
        for f, ln, kind in lst:
            if f in ins:
                continue
            tag = 'ROOM ' if f in R else '     '
            print('   %s%s:%d' % (tag, f, ln))
