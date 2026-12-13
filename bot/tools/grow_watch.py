#!/usr/bin/env python3
"""grow_watch.py - is a prey that grows (PREY[0]: the visitors of 曲桥3) really growing?  Read a raw session log.

    python3 -I bot/tools/grow_watch.py <session.raw.log> [--name 游客] [--per 400] [--dodge 29] [--armor]

The blows of the prey are paired with their result as in blow_shares.py, but listed in the order of the
stream, `per` blows to a row: where our experience stood, how many of them we dodged, parried, took,
and the attack power the share of dodges implies (we dodge with md / (md + ap), md = experience + the
cube of dodge/2 - 3 with the armor on).  What says the growth works: the implied power climbs from
23,290 (or whatever the file says) while the experience stands still, and the experience moves in steps
once it is above our dodge power.  The raw log has no clock: a row is `per` blows, about `per` / 3
seconds with four attackers.
"""
import bisect
import collections
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;]*m')
HP = re.compile(r'▼\s*【\s*剑\s+士\s*】.*?气：\s*(\d+)/\s*(\d+).*?潜能：\s*(\d+)\s*\n.*?经验：\s*(\d+)', re.S)
MOVE = re.compile(r'移动|注视|盯著|想杀死你|喝道|死了|倒|破绽|仇人|一眼')


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    name, per, dodge, armor = '游客', 400, 29, True
    a = argv[2:]
    for i in range(0, len(a) - 1, 2):
        if a[i] == '--name':
            name = a[i + 1]
        elif a[i] == '--per':
            per = int(a[i + 1])
        elif a[i] == '--dodge':
            dodge = int(a[i + 1])
    t = ANSI.sub('', open(argv[1], encoding='utf-8', errors='replace').read())
    hp = [(m.start(), int(m.group(4)), int(m.group(3))) for m in HP.finditer(t)]
    keys = [h[0] for h in hp]
    lines = [(m.start(), m.group(0).strip('> \n')) for m in re.finditer(r'[^\n]+', t)]

    def exp_at(pos):
        i = bisect.bisect_right(keys, pos) - 1
        return hp[i] if i >= 0 else hp[0]

    blows = []
    for i, (pos, l) in enumerate(lines[:-1]):
        if l.startswith(name) and l.endswith('！') and '你' in l and not MOVE.search(l):
            res = lines[i + 1][1]
            if re.match(r'^(结果被你|但是被你)(挡开|格开)', res):
                k = 'parry'
            elif res.startswith('但是'):
                k = 'dodge'
            elif res.startswith('结果'):
                k = 'hit'
            else:
                k = '?'
            blows.append((pos, k))
    lv = max(0, dodge // 2 - (3 if armor else 0))
    cube = lv ** 3 // 3 // 100 * 100
    print('%s: %d blows of %s, %d to a row (dodge %d -> power of the cube %d)' % (argv[1].split('/')[-1], len(blows), name, per, dodge, cube))
    tot = collections.Counter()
    for n0 in range(0, len(blows), per):
        part = blows[n0:n0 + per]
        c = collections.Counter(k for _p, k in part)
        tot.update(c)
        n = len(part)
        e0, pot0 = exp_at(part[0][0])[1:]
        e1, pot1 = exp_at(part[-1][0])[1:]
        pd = c['dodge'] / float(n)
        md = e0 + cube
        print('  row %2d  blows %4d  exp %6d -> %6d (%+d)  pot %+d | dodge %.3f parry %.3f hit %.3f | his attack power about %6.0f' % (
            n0 // per + 1, n, e0, e1, e1 - e0, pot1 - pot0,
            pd, c['parry'] / float(n), c['hit'] / float(n), md * (1 - pd) / pd if pd else 0))
    n = len(blows)
    if n:
        print('  all: dodge %.3f parry %.3f hit %.3f' % (tot['dodge'] / float(n), tot['parry'] / float(n), tot['hit'] / float(n)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
