#!/usr/bin/env python3
"""hit_tiers.py - the experience of the NPC that hits us, read off the damage messages.

    python3 -I bot/tools/hit_tiers.py <raw log> [--name 游客] [--per 400]

How it works (adm/daemons/combatd.c do_attack and damage_msg): a bare-handed, art-less NPC hits for
(str + random(str))/2 = 10..19 at str 20, and that is cut by a third while random(OUR exp) > ITS exp - the
first cut passes with the chance 1 - his/ours, a second one with 1 - 2 his/ours.  A hit that shows the
lightest message ("轻轻地碰到" / "勉强造成一处轻微…") was cut at least once (damage < 10); the share s of
light messages among his hits is therefore 1 - 2.2x + 1.2x² with x = his exp / ours, the root of which is
x = (2.2 - sqrt(4.84 - 4.8(1 - s))) / 2.4.  With n hits the share is good to ±0.49/sqrt(n), x to a quarter
of that, so 400 hits place his exp to about ±300 - enough to watch a climb of hundreds.

Written 2026-12-07 to see whether the visitors of 曲桥3 gain experience faster than the source seemed to
allow (E record 十八.9.d).
"""
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;]*m')
EXP = re.compile(r'经验：\s*(\d+)')
LIGHT = ('轻轻地碰到', '勉强造成一处轻微')
NOT_A_HIT = ('结果被你挡开', '结果被你格开')


def main(argv):
    path, name, per = argv[0], '游客', 400
    if '--name' in argv:
        name = argv[argv.index('--name') + 1]
    if '--per' in argv:
        per = int(argv[argv.index('--per') + 1])
    rows, exp, start, light, pending = [], None, None, 0, False
    with open(path, encoding='utf-8', errors='replace') as f:
        for raw in f:
            line = ANSI.sub('', raw).strip()
            m = EXP.search(line)
            if m:
                exp = int(m.group(1))
                continue
            if line.startswith(name) and '你' in line:          # his blow - the next "结果" line is its outcome
                pending = True
                continue
            if pending and line.startswith('结果'):
                pending = False
                if any(k in line for k in NOT_A_HIT):
                    continue
                if start is None:
                    start, light, n = exp, 0, 0
                n += 1
                if any(k in line for k in LIGHT):
                    light += 1
                if n >= per:
                    rows.append((start, exp, n, light))
                    start = None
    if start is not None:
        rows.append((start, exp, n, light))
    print('%s: %d hits of %s, %d to a row' % (path, sum(r[2] for r in rows), name, per))
    print('  row  hits   our exp        light   his/ours   his exp (±%d)')
    for i, (a, b, n, k) in enumerate(rows, 1):
        s = float(k) / n
        disc = 4.84 - 4.8 * (1.0 - s)
        if disc <= 0:
            print('  %4d  %4d  %6d -> %6d   %.3f      -          -' % (i, n, a, b, s))
            continue
        x = (2.2 - disc ** 0.5) / 2.4
        mid = (a + b) / 2.0 if a and b else (a or b)
        err = 0.49 / n ** 0.5 / 1.65 * mid if mid else 0
        print('  %4d  %4d  %6d -> %6d   %.3f    %.3f    %6d (±%d)' % (i, n, a or 0, b or 0, s, x, round(x * mid) if mid else 0, err))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
