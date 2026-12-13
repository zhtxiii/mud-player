#!/usr/bin/env python3
"""npc_money.py - the money the NPCs of the mudlib carry.

    python3 -I npc_money.py <mudlib dir> [minimum coins]

Lists every NPC file with add_money(...) or carry_object("/obj/money/...", n): the money in
coins (coin 1, silver 100, gold 10000), its combat experience, and the rooms that load the
NPC (their files and short names).  Comments are dropped before reading; nothing is executed.
"""
import collections
import os
import re
import sys

UNIT = {'coin': 1, 'silver': 100, 'gold': 10000}


def read(path):
    try:
        return open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', ' ', s, flags=re.S)
    return re.sub(r'//[^\n]*', ' ', s)


def resolve(room, expr):
    """The file an "objects" entry names: "/d/x/npc/foo" or __DIR__"npc/foo" or __DIR__"foo"."""
    expr = re.sub(r'[\s"]+', '', expr)
    if expr.startswith('__DIR__'):
        return os.path.normpath(os.path.join(os.path.dirname(room), expr[len('__DIR__'):]))
    return expr.lstrip('/')


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        return 2
    root, least = a[0], int(a[1])
    loaders = collections.defaultdict(list)
    rows = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ('.git', 'fluffos_src', 'webmud', 'node_modules')]
        for fn in fns:
            if not fn.endswith('.c'):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), root)
            s = strip_comments(read(os.path.join(dp, fn)))
            m = re.search(r'set\s*\(\s*"short"\s*,\s*(.*?)\s*\)\s*;', s, re.S)
            short = ''.join(re.findall(r'"([^"]*)"', m.group(1))) if m else ''
            for m in re.finditer(r'("(?:/d/|/u/|/obj/)[^"]+"|__DIR__\s*"[^"]*"|__DIR__)\s*:\s*(\d+)', s):
                loaders[resolve(rel, m.group(1))[:-2]].append('%s x%s (%s)' % (rel, m.group(2), short or '?'))
            money = 0
            for m in re.finditer(r'add_money\s*\(\s*"([\w-]+)"\s*,\s*(\d+)', s):
                money += UNIT.get(m.group(1), 0) * int(m.group(2))
            for m in re.finditer(r'carry_object\s*\(\s*"(/obj/money/[\w-]+)"\s*(?:,\s*(\d+))?\s*\)', s):
                money += UNIT.get(m.group(1).rsplit('/', 1)[-1], 0) * int(m.group(2) or 1)
            if money:
                exp = re.search(r'"combat_exp"\s*,\s*(\d+)', s)
                name = re.search(r'set_name\s*\(\s*"?([^",]+)"?\s*,', s)
                rows.append((money, int(exp.group(1)) if exp else 0, name.group(1).strip() if name else '?', rel[:-2]))
    rows.sort(key=lambda r: (-r[0], r[1]))
    print('%8s %9s  %-12s %s' % ('coins', 'exp', 'name', 'file - loaded by'))
    for money, exp, name, rel in rows:
        if money >= least:
            print('%8d %9d  %-12s %s - %s' % (money, exp, name, rel, '; '.join(loaders.get(rel, ['?']))[:150]))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
