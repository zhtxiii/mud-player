#!/usr/bin/env python3
"""patch_cycle9b.py - the shuttle's lessons leave the inner strength alone while the exercise goes on.
2026-12-09 22:45.

    python3 -X utf8 bot/tools/patch_cycle9b.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9b.py           # writes bot/tx_run.py (a backup first)

Why: the simulation of the first shuttle (patch_cycle9) brought 57 lessons in three and a half game
minutes and no level of the inner strength in four exercise rounds.  The game's rules (cmds/std/exercise.c,
feature/damage.c heal_up): an exercise ADDS kee x 41 / 300 to the strength; the maximum grows by one only
when the strength is above TWICE the maximum at that moment, and is then set back to the maximum; heal_up
fills the strength up to the maximum and no further.  So the strength above the maximum - what the exercise
needs to pile up - comes from the exercise alone, and every `exert regenerate` between two rounds takes 20
of it (regenerate(): up to eight casts while 20 are left and regen_pot potential is unspent).  One round
brings 19 at the hall; three casts take 60: the surplus never grew, and no level would ever have come.
  * exercise_wanted(): the exercise goes on - its key is on and the maximum is below its goal.  Asked
    at the hall, and by bag_fight between two bouts.
  * shuttle(): while the exercise goes on the lessons run with regen_pot 101 - no potential is high enough
    for a cast - and live on the gin heal_up brings (the bar grows back by 5 in 10 s, a lesson takes 12:
    160 an hour at most, about 8 a leg).  Once the maximum is where it should be, the casts come back
    (215 .. 230 of potential an hour, patch_cycle9).
  What an hour pays, by the duel model (tx_duel.py: +10 of effective kee about +0.027, +10 levels of
  封山剑法 about +0.017): with the casts 215 of potential an hour and no exercise - 7,000 of potential in
  33 hours, and the exercise to a maximum of 200 afterwards in 60 hours more; without them about 150 an
  hour and the exercise at its full rate - the same potential in 47 hours, the maximum at 200 by then.
  So the casts are worth less than the strength they take as long as the exercise has not reached its goal.
On top of patch_cycle9 (2026-12-09).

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
STAMP = 'before-cycle9b-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the question "does the exercise go on", in one place
    s = sub1(s, r'''def exercise_round(p, sk, st, c):
    """One `exercise` with the kee that is spare''', r'''def exercise_wanted(sk, st, c):
    """Whether the shuttle's exercise goes on: its key is on and the maximum of the inner strength
    is still below its goal (patch_cycle9b)."""
    return bool(c.get('shuttle_exercise') and st.get('force')
                and st['force'][1] < (c.get('exercise_goal') or exercise_cap(sk)))


def exercise_round(p, sk, st, c):
    """One `exercise` with the kee that is spare''')
    # 2. exercise_round asks it
    s = sub1(s, r'''    if not c.get('shuttle_exercise') or not st.get('force') or not st.get('kee') \
            or len(st.get('gin') or ()) < 3 or len(st.get('sen') or ()) < 3:
        return False
    if st['force'][1] >= (c.get('exercise_goal') or exercise_cap(sk)):
        return False
''', r'''    if not exercise_wanted(sk, st, c) or not st.get('kee') \
            or len(st.get('gin') or ()) < 3 or len(st.get('sen') or ()) < 3:
        return False
''')
    # 3. bag_fight asks it between two bouts
    s = sub1(s, r'''            may = (c.get('shuttle_exercise') and len(st.get('gin') or ()) >= 3 and st['gin'][2] >= 75
                   and st.get('force') and st['force'][1] < (c.get('exercise_goal') or exercise_cap(sk)))
''', r'''            may = exercise_wanted(sk, st, c) and len(st.get('gin') or ()) >= 3 and st['gin'][2] >= 75
''')
    # 4. the hall: no casts while the exercise goes on
    s = sub1(s, r'''                # the hall: the exercise round with the kee of the way, then the lessons (the visit walks there itself)
                exercise_round(p, sk, st, c)
                if lesson_visit(p, sk, st, c, out) is None:
''', r'''                # the hall: the exercise round with the kee of the way, then the lessons (the visit walks there
                # itself).  While the exercise goes on no inner strength is turned into gin (patch_cycle9b): the
                # maximum grows only above twice itself (exercise.c), the strength above it comes from the
                # exercise alone (heal_up fills up to the maximum and no further), and every `exert
                # regenerate` takes 20 of it - with the casts between the rounds the strength never came
                # near twice the maximum in the simulation.  The lessons then live on the gin heal_up brings,
                # 160 an hour at most; once the maximum is where it should be, the casts come back
                cs = dict(c, regen_pot=101) if exercise_wanted(sk, st, c) else c
                exercise_round(p, sk, st, cs)
                if lesson_visit(p, sk, st, cs, out) is None:
''')
    # 5. what the shuttle is, in its own words
    s = sub1(s, r'''    then lessons until the gin and the inner strength are gone; and so back.  What this pays an hour is
    set by the lessons, not by the source: the body learns about ten lessons a minute while it stands at
    the hall (the gin by heal_up and every 20 of inner strength regenerated into 26 of gin), and the
    gin has to come back up to 80 % between two visits - about 215 .. 230 of potential an hour, where the
    mix of shares gave about a hundred (E record 十八.oo).  The exercise rides along at its full rate:
''', r'''    then lessons until the gin is gone - on the gin heal_up brings alone while the exercise goes on,
    for every `exert regenerate` would take 20 of the strength the exercise piles up above its
    maximum, and only above twice the maximum does the maximum grow (patch_cycle9b); and so back.
    What this pays an hour is set by the gin, not by the source: the bar grows back by 5 in 10 s, a
    lesson takes 12 of it, and it has to come back up to 80 % between two visits - about 150 of
    potential an hour, where the mix of shares gave about a hundred (E record 十八.oo); with the casts,
    once the exercise is over, 215 .. 230.  The exercise rides along at its full rate:
''')
    # 6. the key's comment
    s = sub1(s, r'''    shuttle_exercise=True,  # ... its exercise rounds: the maximum of the inner strength, and with it the kee's
''', r'''    shuttle_exercise=True,  # ... its exercise rounds: the maximum of the inner strength, and with it the kee's;
                            # while they go on (the maximum below its goal) no strength is turned into gin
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
