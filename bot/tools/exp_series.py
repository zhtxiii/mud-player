#!/usr/bin/env python3
"""exp_series.py - the course of our experience (and potential) through a raw session log.

    python3 -I bot/tools/exp_series.py <session.raw.log> [--from 21800] [--step 40] [--per 600]

The raw log has no clock: the position of an hp block in the stream is printed instead (characters),
in units of 10,000 (about 1,600 of them a minute in the fight).  `--per N` lists the experience
gained per N hp blocks, to see where the stream of experience stopped or thinned.
"""
import re
import sys

ansi = re.compile(r'\x1b\[[0-9;]*m')
HP = re.compile(r'▼\s*【\s*剑\s+士\s*】.*?气：\s*(\d+)/\s*(\d+).*?食物：\s*(\d+)/.*?潜能：\s*(\d+)\s*\n.*?饮水：\s*(\d+).*?经验：\s*(\d+)', re.S)


def rows(path):
    t = ansi.sub('', open(path, encoding='utf-8', errors='replace').read())
    out = []
    for m in HP.finditer(t):
        out.append((m.start() // 10000, int(m.group(6)), int(m.group(4)), int(m.group(1)), int(m.group(3))))
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    frm, step, per = 0, 40, 0
    a = argv[2:]
    for i in range(0, len(a) - 1, 2):
        if a[i] == '--from':
            frm = int(a[i + 1])
        elif a[i] == '--step':
            step = int(a[i + 1])
        elif a[i] == '--per':
            per = int(a[i + 1])
    R = rows(argv[1])
    print('%s: %d hp blocks, exp %d .. %d' % (argv[1].split('/')[-1], len(R), R[0][1], R[-1][1]))
    if per:
        for i in range(0, len(R), per):
            g = R[i:i + per]
            print('  blocks %5d-%5d  exp %6d -> %6d  (%+d)  pot %3d -> %3d  kee %3d..%3d  food %3d..%3d' % (
                i, i + len(g), g[0][1], g[-1][1], g[-1][1] - g[0][1], g[0][2], g[-1][2],
                min(x[3] for x in g), max(x[3] for x in g), min(x[4] for x in g), max(x[4] for x in g)))
        return 0
    last = None
    for pos, exp, pot, kee, food in R:
        if exp >= frm and (last is None or exp - last >= step):
            print('  pos %5d  exp %6d  pot %3d  kee %3d  food %3d' % (pos, exp, pot, kee, food))
            last = exp
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
