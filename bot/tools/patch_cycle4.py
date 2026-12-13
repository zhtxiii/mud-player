#!/usr/bin/env python3
"""patch_cycle4.py - the stop next door without the readings between its casts, and without `set wimpy` when the
line next door is the prey's own.  2026-12-09 10:30.

    python3 -X utf8 bot/tools/patch_cycle4.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle4.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ff): the first block of patch_cycle3 logged its stops (2026-12-09 09:51): "a stop next door
took 7.2 s of rest (2.5 casts, 4 of 6 ended by the floor) and 3.8 s on the way in; a stay 37.4 s".  The rest is
hp, cast, hp, cast, hp ... - every reading half a second to a second - and the way in and the way out each send a
`set wimpy`.  The kee economy itself is what it is (the pool refills in the room, the casts are what it gives);
the commands around it are about a fifth of a cycle.
  * rest(): every cast the reading allows is sent at once, one after the other, and when the kee they give is
    known to be enough (at prey_back_min, or at prey_back: the pool only grows, a cast gives 10 + (base force /
    2 + art) / 3 kee - recover.c and query_skill - and the kee is capped at the effective maximum) the rest ends
    without another reading.  A cast that is not answered as one ends the count: the next reading tells what
    happened.  At most as many casts as bring the kee to the back line are sent.
  * line_to(): the flee line next door is hot `prey_wimpy_out` (0 = the road's line, as before).  Where it is
    the prey's own line (45 with the 衙役, whose door room is a street), nothing is sent there: the line changes
    on the way in only.  (The first way in still sets it: the session start left the road's line.)
Nothing of the safety changes: the prey's line is set before the room is entered, and on the road the line is
what it was.
On top of patch_cycle3b (2026-12-09).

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
STAMP = 'before-cycle4-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    prey_drink=0,            # hot (2026-12-09 09:00): at a stop for the kee a sip of water when the water is below this
                             # (0: off) - the loop need not leave the room for it (see rest(); E record 十八.ee)
""", """    prey_drink=0,            # hot (2026-12-09 09:00): at a stop for the kee a sip of water when the water is below this
                             # (0: off) - the loop need not leave the room for it (see rest(); E record 十八.ee)
    prey_wimpy_out=0,        # hot (2026-12-09 10:30): the body's flee line next door to the prey; 0 = the road's (wimpy).
                             # The prey's own line there saves two `set wimpy` a stop (see line_to; E record 十八.ff)
""")
    s = sub1(s, """    line = pt.get('wimpy', c.get('prey_wimpy', 50))   # the body's own flee line in the room of the prey
""", """    line = pt.get('wimpy', c.get('prey_wimpy', 50))   # the body's own flee line in the room of the prey
    out_line = c.get('prey_wimpy_out', 0) or c['wimpy']   # ... and next door (patch_cycle4)
    heal = (lv(sk, 'force') // 2 + lv(sk, 'fonxanforce')) // 3 + 10   # the kee of one `exert recover` (recover.c, query_skill)
""")
    s = sub1(s, """        if armed[0] != in_room:
            ask(p, 'set wimpy %d' % (line if in_room else c['wimpy']), 0.2, 1.0)
            armed[0] = in_room
""", """        if armed[0] != in_room:
            # next door the prey's line may stand too (hot `prey_wimpy_out`, patch_cycle4): then nothing is sent
            # there - the line is set on the way in alone (2026-12-09: two commands and about a second a stop)
            if in_room or out_line != line:
                ask(p, 'set wimpy %d' % (line if in_room else out_line), 0.2, 1.0)
            armed[0] = in_room
""")
    s = sub1(s, """            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
                one['casts'] += 1
            elif st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \\
""", """            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                # every cast the reading allows, one after the other without a reading between them, and none after
                # the last one when the kee they give is known to be enough (patch_cycle4; 2026-12-09 09:51: a rest
                # took 7.2 s for 2.5 casts, a reading costs half a second to a second).  A cast gives `heal` kee, the
                # pool only grows and the kee is capped at the effective maximum - all known after the reading.  A
                # cast that is not answered as one ends the count: the next reading tells what happened then.
                # No more casts than bring the kee to the back line.
                want = c['prey_back'] * eff / 100.0 - st['kee'][0]
                n = min(max(1, int(st['force'][0] // 20)), int(-((-want) // heal)))
                kee = st['kee'][0]
                for _ in range(n):
                    if '脸色看起来好多了' not in ask(p, 'exert recover', 0.2, 1.0):
                        break
                    one['casts'] += 1
                    kee = min(eff, kee + heal)
                else:
                    if kee >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \\
                            and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                        one['t'] = time.time() - t0
                        one['floor'] = int(kee < c['prey_back'] * eff / 100.0)
                        return True
            elif st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \\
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
