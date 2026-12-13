#!/usr/bin/env python3
r"""masters_survey.py - who can take apprentices in this mudlib, how high their 内功 is, where they stand.

    python3 -I bot/tools/masters_survey.py            (from anywhere; reads MUD-ES2/mudlib only)

Why (2026-12-11 07:40): the user asked “你把能拜师的查一下，有内功特别高的，是不是有的还可以自己练内功？” after ruling that
cmds/std/ask.c is not to be fixed (E record 十八.qq (18) l).  顾星尘 is a betrayer once (betrayer 1): std/char/master.c
prevent_learn lets a betrayer learn a skill only up to the master's level less betrayer x 20, and from a senior of the
family who is not his own master only up to a third of that senior's level; betraying again (apprentice to a master of
another family: betrayer + 1, score 0) makes it master less 40.  So 基本内功 40 needs a master of 60 (betrayer 1) or 80
(betrayer 2), or a family head (privs -1) of 120.

Printed, by 内功 descending: the level, the NPC's name and file, its family and generation, the 内功 art it maps and
that art's level, which of the four master functions the file defines, where the file is placed (rooms whose
"objects" list it; UNPLACED when none does).  The requirements inside attempt_apprentice / recognize_apprentice are
not read here - read the file for those."""
import os
import re
import sys

LIB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'MUD-ES2', 'mudlib')
os.chdir(LIB)


def rd(p):
    return open(p, encoding='utf-8', errors='replace').read()


def walk():
    for root, dirs, files in os.walk('.'):
        dirs[:] = [d for d in dirs if d not in ('data', 'log', 'logs', 'doc', 'help', 'open', 'tmp', '.git')]
        for fn in files:
            if fn.endswith('.c'):
                yield os.path.join(root, fn)


# every file that has a family, takes apprentices, or is written as a master
cands = {}
for p in walk():
    s = rd(p)
    if ('create_family' in s or 'inherit F_MASTER' in s or 'recognize_apprentice' in s
            or 'attempt_apprentice' in s or 'accept_apprentice' in s):
        cands[p] = s

# which rooms place what: the "objects" mapping of a room
place = {}
for p in walk():
    s = rd(p)
    i = s.find('set("objects"')
    if i < 0:
        continue
    short = re.search(r'set\("short",\s*([^)]*?)\)\s*;', s)
    title = re.sub(r'[A-Z_]{3,}\s*|\+|"|NOR|HI[WRGYBCM]|\x1b', '', short.group(1)).strip() if short else '?'
    block = s[i:i + 1200]
    block = block[:block.find('])') + 2] if '])' in block else block
    for m in re.finditer(r'([A-Za-z_][\w/\.\-]*|__DIR__"[\w/\.\-]*"|CLASS_D\("[\w]+"\)\s*\+\s*"[\w/\.\-]*"|__DIR__\s*\+\s*"[\w/\.\-]*")\s*:\s*1\b', block):
        place.setdefault(m.group(1), []).append((p, title))


def rooms_of(p):
    base = p[2:-2]                                   # the file without "./" and ".c"
    hits = []
    for ref, lst in place.items():
        tail = re.sub(r'^(CLASS_D\("\w+"\)|__DIR__)\s*\+?\s*"?', '', ref).strip('"')
        if not tail:
            continue
        tail = tail.rstrip('/')
        if base.endswith(tail) or tail.endswith(base):
            hits += lst
    return sorted(set(hits))


rows = []
for p, s in sorted(cands.items()):
    name = re.search(r'set_name\(\s*(?:[A-Z]+\s*)?"([^"]*)"', s)
    fam = re.search(r'create_family\(\s*"([^"]*)"\s*,\s*([^,)]*)\s*,\s*"([^"]*)"', s)
    skills = dict((k, int(v)) for k, v in re.findall(r'set_skill\(\s*"([\w\-]+)"\s*,\s*(\d+)\s*\)', s))
    art = re.findall(r'map_skill\(\s*"force"\s*,\s*"([\w\-]+)"\s*\)', s)
    art = art[0] if art else None
    kinds = [k for k in ('attempt_apprentice', 'accept_apprentice', 'recognize_apprentice', 'prevent_learn')
             if re.search(r'\b%s\b' % k, s)]
    rows.append((skills.get('force', 0), p, name.group(1) if name else '?', fam.groups() if fam else None,
                 skills.get(art, 0) if art else 0, art, kinds, rooms_of(p), bool(re.search(r'inherit +F_MASTER', s))))
rows.sort(reverse=True)
print('%d files with a family or master functions; by 内功 (force) level:' % len(rows))
for force, p, name, fam, artlv, art, kinds, rooms, fm in rows:
    print('%3d  %-8s %-40s %-30s %-14s %3d  %-34s %s' % (
        force, name, p, ('%s 第%s代 %s' % fam) if fam else '-', art or '-', artlv,
        ','.join(k.replace('_apprentice', '').replace('apprentice', 'acc') for k in kinds) or '-',
        '; '.join('%s[%s]' % (os.path.basename(r)[:-2], t) for r, t in rooms[:4]) or 'UNPLACED'))
