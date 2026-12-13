#!/usr/bin/env python3
"""hp_series.py - the hp readings of a raw session log, one line each, in order.  2026-12-09 11:30.

    python3 -I -X utf8 bot/tools/hp_series.py bot/logs/xingchen/session-YYYYMMDD-HHMMSS.raw.log [last N] [-a]

The raw log has no clock (the session log, long.out, has), so the readings are what tells a stay from a
stop: kee falling in the room of the prey, kee and inner strength rising next door.  Consecutive readings
that are alike are printed once (-a prints every one); `last N` prints the last N lines only.  Between two
readings the commands the body sent are counted: kills (`kill ...`) and exerts (`exert ...`), as far as the
log shows them.

Reads the log only; touches nothing.
"""
import io
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;]*m')
GIN = re.compile(r'精：\s*(\d+)/\s*(\d+)')
KEE = re.compile(r'气：\s*(\d+)/\s*(\d+)')
POOL = re.compile(r'内力：\s*(\d+)/\s*(\d+)')
FOOD = re.compile(r'食物：\s*(\d+)/\s*(\d+)')
WATER = re.compile(r'饮水：\s*(\d+)/\s*(\d+)')
POT = re.compile(r'潜能：\s*(\d+)')
EXP = re.compile(r'经验：\s*(\d+)')


def series(path):
    """[(gin, gin max, kee, kee max, pool, pool max, food, water, pot, exp, kills before, exerts before)]"""
    rows, cur = [], {}

    def flush():
        nonlocal cur
        if all(k in cur for k in ('gin', 'kee', 'pool', 'exp')):
            g, k, f = cur['gin'], cur['kee'], cur['pool']
            rows.append((g[0], g[1], k[0], k[1], f[0], f[1], cur.get('food', -1), cur.get('water', -1),
                         cur.get('pot', -1), cur['exp'], cur.get('kills', 0), cur.get('exerts', 0)))
        cur = {}

    for line in io.open(path, encoding='utf-8', errors='replace'):
        s = ANSI.sub('', line)
        if re.search(r'(^|[\s>])kill \S+ \d', s) or '喝道' in s[:80]:
            cur['kills'] = cur.get('kills', 0) + 1
        if re.search(r'(^|[\s>])exert \S+', s):
            cur['exerts'] = cur.get('exerts', 0) + 1
        m = GIN.search(s)
        if m:
            flush()
            cur['gin'] = (int(m.group(1)), int(m.group(2)))
            continue
        if not cur:
            continue
        m = KEE.search(s)
        if m:
            cur['kee'] = (int(m.group(1)), int(m.group(2)))
        m = POOL.search(s)
        if m:
            cur['pool'] = (int(m.group(1)), int(m.group(2)))
        m = FOOD.search(s)
        if m:
            cur['food'] = int(m.group(1))
        m = WATER.search(s)
        if m:
            cur['water'] = int(m.group(1))
        m = POT.search(s)
        if m:
            cur['pot'] = int(m.group(1))
        m = EXP.search(s)
        if m:
            cur['exp'] = int(m.group(1))
            flush()
    return rows


def main(argv):
    args = [a for a in argv if not a.startswith('-')]
    every = '-a' in argv
    last = None
    if len(args) >= 2 and args[1].isdigit():
        last = int(args[1])
    rows = series(args[0])
    shown, prev = [], None
    for i, r in enumerate(rows):
        if not every and prev is not None and r[:10] == prev[:10]:
            continue
        prev = r
        shown.append((i, r))
    if last:
        shown = shown[-last:]
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print('%s: %d readings' % (args[0], len(rows)))
    for i, r in shown:
        gin, gmax, kee, kmax, pool, pmax, food, water, pot, exp, kills, exerts = r
        extra = ('  kill x%d' % kills if kills else '') + ('  exert x%d' % exerts if exerts else '')
        print('%5d  gin %3d/%d  kee %3d/%d  pool %2d/%d  food %3d  water %3d  pot %3d  exp %d%s' % (
            i, gin, gmax, kee, kmax, pool, pmax, food, water, pot, exp, extra))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
