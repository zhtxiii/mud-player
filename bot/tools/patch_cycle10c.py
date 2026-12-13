#!/usr/bin/env python3
r"""patch_cycle10c.py - a bag leg is left at shuttle_gin_ex of the gin while the exercise goes on; the round
where the leg ends takes what healed since.

    python3 -X utf8 bot/tools/patch_cycle10c.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle10c.py           # writes bot/tx_run.py (a backup first)

Why (2026-12-10 10:40, E record 十八.qq (8)).  In the shuttle the lessons an hour are set by the gin alone: heal_up
brings it back by con/3 (five) a tick, a lesson at 柳淳风's takes about eleven, so about 140 lessons an hour
whatever the length of a leg - a longer leg has fewer walks in it and nothing else.  And `exercise` asks for 70 %
of the gin (cmds/std/exercise.c), while the hall's lessons leave the bar at 38 % and a leg starts at about 40 %:
the kee is whole again a minute into the leg and everything it heals after that is lost until the gin has
climbed past 70 % - with a leg ending at 80 % that is the last forty seconds (about 240 .. 290 points of inner
strength an hour, measured 2026-12-10).  A leg that ends at 95 % has the last 110 seconds of it, and costs no
lesson: about 480 an hour (the estimate; the live figures are in the record).
So: bag_fight ends a leg at shuttle_gin_ex (95) while exercise_wanted, at shuttle_gin (80) once the exercise is
over - then the casts are back and a shorter leg pays.  The old man's stretch keeps shuttle_gin: he has to be
taken up again at once, so no round is made there.  And the round where the leg ends asks for 30 of kee that is
spare, not 60: after a round between two bouts (patch_cycle10b) what is left at the end of the leg is what
healed in the last thirty seconds or so.
On top of patch_cycle10b (2026-12-10).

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
STAMP = 'before-cycle10c-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the key
    s = sub1(s, r'''                            # experience does not, so the wait is taken at the source and not at the hall
''', r'''                            # experience does not, so the wait is taken at the source and not at the hall
    shuttle_gin_ex=95,       # ... the same while the shuttle's exercise goes on (patch_cycle10c, 2026-12-10).  The lessons an
                            # hour are set by the gin's healing alone (about five a tick, eleven a lesson: 140 .. 150), whatever
                            # the length of a leg; `exercise` asks for 70 % of the gin and a leg starts at 40 % of the bar, so
                            # the kee that heals before the gin is up there is lost: the last 40 seconds of a leg can be
                            # turned into inner strength at 80, the last 110 at 95 (240 .. 290 points an hour, about 480)
''')
    # 2. bag_fight: the gin a leg ends at (the part of the file from bag_fight on; pot_fight has the same two lines)
    head, sep, tail = s.partition('def bag_fight(')
    assert sep
    tail = sub1(tail, r'''and st['gin'][2] < c['shuttle_gin']):''', r'''and st['gin'][2] < leg_gin(sk, st, c)):''')
    s = head + sep + tail
    # 3. exercise_round: the least kee that is spare is the caller's
    s = sub1(s, r'''def exercise_round(p, sk, st, c, gin=75):
''', r'''def leg_gin(sk, st, c):
    """The share of the gin (percent) at which a leg with a bag ends (patch_cycle10c, 2026-12-10):
    shuttle_gin_ex while the shuttle's exercise goes on, shuttle_gin once it is over - the lessons
    an hour do not depend on the length of a leg (they are set by the gin's healing), the kee that
    can be turned into inner strength does: only from 70 % of the gin up."""
    return c['shuttle_gin_ex'] if exercise_wanted(sk, st, c) else c['shuttle_gin']


def exercise_round(p, sk, st, c, gin=75, floor=60):
''')
    s = sub1(s, r'''    every stance (tx_sched.map_force).  `gin`: the share of the gin the caller allows (75; 72 between two bouts
    with a bag, patch_cycle10b - exercise.c asks for 70)."""
''', r'''    every stance (tx_sched.map_force).  `gin`: the share of the gin the caller allows (75; 72 between two bouts
    with a bag, patch_cycle10b - exercise.c asks for 70).  `floor`: the least kee that is spare for a round
    to be made (60; 30 where a shuttle leg has ended - what healed since a round between two bouts goes
    as well, patch_cycle10c)."""
''')
    s = sub1(s, r'''    if spare < 60 or st['sen'][2] < 75 or st['gin'][2] < gin:
        return False
    k = int(min(spare, 250))
''', r'''    if spare < floor or st['sen'][2] < 75 or st['gin'][2] < gin:
        return False
    k = int(min(spare, 250))
''')
    # 4. shuttle: the round where the leg ends takes what is left
    s = sub1(s, r'''                taught = R['lessons']
                exercise_round(p, sk, st, cs)
''', r'''                taught = R['lessons']
                exercise_round(p, sk, st, cs, floor=30)     # what is left since a round between two bouts goes as well (patch_cycle10c)
''')
    # 5. the shuttle's docstring
    s = sub1(s, r'''    at shuttle_gin; then an exercise round with the kee that is spare, and the hall, where the
''', r'''    at shuttle_gin (shuttle_gin_ex while the exercise goes on: from 70 % of the gin up the kee that heals
    can be turned into inner strength between two bouts, patch_cycle10b/c, and the lessons an hour stay the
    same); then an exercise round with the kee that is spare, and the hall, where the
''')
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
