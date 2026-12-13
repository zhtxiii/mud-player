#!/usr/bin/env python3
"""patch_cycle5.py - after a visit to the teacher the gin is refilled next door with `exert regenerate`, not waited for.  2026-12-09 10:55.

    python3 -X utf8 bot/tools/patch_cycle5.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle5.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ff (8), gg): combatd.c pays a blow of theirs that we turn aside only when
`random(gin in percent + int) > 50` - the pay of the fight falls with the gin's bar.  A visit to the teacher
spends that bar: 17 lessons at 12 gin (learn.c: 150 / the teacher's int + 150 / ours) take it from 200 to
72-92.  What the body did then (readings of 2026-12-09 09:52-10:00): it stood next door with a full pool
(58-62 of inner strength) reading hp until the gin had crawled back to PREY_GIN (55 %: 92 -> 107 in about two
minutes), went in at 56 % and reached the full bar about five minutes later.  Every block after a visit paid
1,478-1,599 an hour in the fight where the others paid 1,720-1,866.
`exert regenerate` is 20 inner strength for 10 + (base force / 2 + art) / 3 gin (d/skill/force/regenerate.c),
22 today - the same as a `recover` gives kee - and busy only in a fight.  So in rest():
  * when the gin is below hot `prey_gin_fill` (0 = off) of its bar and the kee is up to its line (the kee's
    casts come first, as before), every 20 of inner strength carried is turned into gin at once - none is
    waited for.  At the first stop after a visit the pool is full: three casts, 36 % -> 69 %, and the room is
    entered at once.  The pool the fight refills is left to the kee's casts as before.
  * the block logs "prey: the gin refilled at N stops with M regenerate" (the session log only).
On top of patch_cycle4 (2026-12-09).

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves the file
untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-cycle5-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    prey_wimpy_out=0,        # hot (2026-12-09 10:30): the body's flee line next door to the prey; 0 = the road's (wimpy).
                             # The prey's own line there saves two `set wimpy` a stop (see line_to; E record 十八.ff)
""", """    prey_wimpy_out=0,        # hot (2026-12-09 10:30): the body's flee line next door to the prey; 0 = the road's (wimpy).
                             # The prey's own line there saves two `set wimpy` a stop (see line_to; E record 十八.ff)
    prey_gin_fill=0,         # hot (2026-12-09 11:00): at a stop next door, the gin below this share of its bar and the
                             # kee up to its line: `exert regenerate` for the inner strength carried, none waited for
                             # (0: off; see rest(); E record 十八.gg) - combatd.c pays by the gin's percentage
""")
    s = sub1(s, """    cyc = dict(rest=0.0, way=0.0, casts=0, floor=0, n=0)   # the stops for the kee, measured (2026-12-09 09:00): their rest,
""", """    cyc = dict(rest=0.0, way=0.0, casts=0, floor=0, n=0, ginstops=0, regens=0)   # the stops for the kee, measured (2026-12-09 09:00): their rest,
""")
    s = sub1(s, """    eat_fails = [0]                     # bites of a bun that came to nothing (patch_cycle3b)
""", """    eat_fails = [0]                     # bites of a bun that came to nothing (patch_cycle3b)
    gin_fill = [0]                      # rounds of `exert regenerate` in the rest() that is running (patch_cycle5)
""")
    s = sub1(s, """        one.update(t=0.0, casts=0, floor=0)
        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            if pt.get('eat') and not nofood and st.get('food') and st['food'][0] < 40:
""", """        one.update(t=0.0, casts=0, floor=0)
        gin_fill[0] = 0
        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            if pt.get('eat') and not nofood and st.get('food') and st['food'][0] < 40:
""")
    s = sub1(s, """            if st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                one['t'] = time.time() - t0
                return True                             # the gin as well: the body flees from a fight at a quarter of it
""", """            if c.get('prey_gin_fill', 0) and gin_fill[0] < 3 and c['recover'] and st.get('force') \\
                    and st['force'][0] >= 20 and st['gin'][0] < c['prey_gin_fill'] * st['gin'][1] \\
                    and st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0:
                # the gin low and the kee up to its line - after a visit to the teacher (17 lessons, about 130 gin;
                # hot `prey_gin_fill`, patch_cycle5): `exert regenerate`, 20 inner strength for as much gin as a
                # recover gives kee (regenerate.c; busy in a fight only), for every 20 carried - none waited for.
                # combatd.c pays a turned-aside blow only when random(gin in percent + int) > 50, and until
                # 2026-12-09 the body stood here with a full pool, reading hp, while the gin crawled back to
                # PREY_GIN (09:52: 92 -> 107 in about two minutes, 58-62 of inner strength carried).  The kee's
                # casts keep the first claim on the pool in the branch below; three rounds at most per rest.
                gin_fill[0] += 1
                cyc['ginstops'] += int(gin_fill[0] == 1)
                for _ in range(int(st['force'][0] // 20)):
                    if '活力多了' not in ask(p, 'exert regenerate', 0.2, 1.0):
                        break
                    cyc['regens'] += 1
                continue                                # the next reading tells what it gave
            if st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                one['t'] = time.time() - t0
                return True                             # the gin as well: the body flees from a fight at a quarter of it
""")
    s = sub1(s, """    if cyc['n']:                                     # where the time outside went (2026-12-09 09:00; the session log only)
""", """    if cyc['regens']:                                # the gin after a visit to the teacher (patch_cycle5; the session log only)
        log('prey: the gin refilled at %d stops with %d regenerate' % (cyc['ginstops'], cyc['regens']))
    if cyc['n']:                                     # where the time outside went (2026-12-09 09:00; the session log only)
""")
    return s


def main(argv):
    dry = '--dry' in argv
    path = os.path.join(BOT, 'tx_run.py')
    old = io.open(path, encoding='utf-8').read()
    new = patch(old)
    backup = os.path.join(BOT, 'backups', 'tx_run.py.%s' % STAMP)
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), path, path + ' (patched)', n=1))
        return 0
    assert os.path.exists(backup) is False or io.open(backup, encoding='utf-8').read() == old, 'the backup is not this version'
    if not os.path.exists(backup):
        shutil.copy2(path, backup)
    io.open(path, 'w', encoding='utf-8').write(new)
    print('patched %s (%d -> %d lines); backup %s' % (path, old.count('\n'), new.count('\n'), backup))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
