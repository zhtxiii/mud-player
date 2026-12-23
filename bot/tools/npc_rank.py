#!/usr/bin/env python3
"""Rank the game's NPCs by what decides a bout: attack, dodge and parry levels (2026-12-22).

feature/skill.c query_skill: an effective level is the base skill's half plus the art mapped on it (nothing
without an art); combatd.c skill_power: its cube over three.  For every NPC file given (or under the
directories given) the levels of each attack skill it has an art on, its dodge and its parry are printed,
with what a `look` at the file tells of its attitude and its experience.  Read-only.

    python3 -X utf8 tools/npc_rank.py <mudlib dir> <dir under it> [...]   -> the strongest 40
"""
import re
import sys
from pathlib import Path

ATTACK = ('sword', 'blade', 'unarmed', 'staff', 'whip', 'dagger', 'hammer', 'axe', 'fork', 'move', 'throwing')


def load(p):
    b = p.read_bytes()
    for enc in ('utf-8-sig', 'gbk'):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode('utf-8', 'replace')


def one(t):
    skills = {m.group(1): int(m.group(2)) for m in re.finditer(r'set_skill\("([a-z-]+)",\s*(\d+)\)', t)}
    mapped = dict(re.findall(r'map_skill\("([a-z-]+)",\s*"([a-z-]+)"\)', t))
    if not skills:
        return None
    atk = {}
    for s in ATTACK:
        if s in skills:
            art = mapped.get(s)
            atk[s] = skills[s] // 2 + (skills.get(art, 0) if art else 0)
    best = max(atk.values()) if atk else 0
    dodge = skills.get('dodge', 0) // 2 + skills.get(mapped.get('dodge'), 0) if 'dodge' in skills else 0
    parry = skills.get('parry', 0) // 2 + skills.get(mapped.get('parry'), 0) if 'parry' in skills else 0
    name = re.search(r'set_name\("([^"]+)"', t)
    att = re.search(r'set\("attitude",\s*"([a-z]+)"', t)
    exp = re.search(r'set\("combat_exp",\s*(\d+)\)', t)
    fam = re.search(r'create_family\("([^"]+)",\s*(\d+),\s*"([^"]+)"', t)
    return dict(best=best, atk=atk, dodge=dodge, parry=parry, name=name.group(1) if name else '?',
                attitude=att.group(1) if att else '-', exp=int(exp.group(1)) if exp else 0,
                family='%s%s' % (fam.group(1), fam.group(3)) if fam else '')


def main():
    root = Path(sys.argv[1])
    rows = []
    for d in sys.argv[2:]:
        for p in sorted((root / d).rglob('*.c')):
            try:
                t = load(p).replace('\r', '')
            except OSError:
                continue
            if 'set_skill(' not in t or 'set_name(' not in t:
                continue
            r = one(t)
            if r:
                r['file'] = str(p.relative_to(root))
                rows.append(r)
    rows.sort(key=lambda r: -(r['best'] ** 3 + r['dodge'] ** 3 + r['parry'] ** 3))
    print('%-10s %-5s %-4s %-4s %-9s %-9s %s' % ('name', 'atk', 'dodge', 'parry', 'attitude', 'exp', 'file  (attack skill: level)'))
    for r in rows[:40]:
        print('%-10s %-5d %-4d %-4d %-9s %-9d %s  %s' % (r['name'], r['best'], r['dodge'], r['parry'], r['attitude'], r['exp'], r['file'],
                                                       ' '.join('%s:%d' % kv for kv in sorted(r['atk'].items(), key=lambda kv: -kv[1])[:2])))


if __name__ == '__main__':
    main()
