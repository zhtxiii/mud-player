#!/usr/bin/env python3
r"""patch_cycle10e.py - no cast of `exert regenerate` while the all-the-time exercise goes on, in every lesson path.

    python3 -X utf8 bot/tools/patch_cycle10e.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle10e.py           # writes bot/tx_run.py (a backup first)

Why (2026-12-10 13:00, E record 十八.qq (10) e).  The strength above its maximum is the exercise's own work
(exercise.c, heal_up), and every cast takes 20 of it.  The shuttle never cast while its exercise went on
(patch_cycle9b: regen_pot 101 for its hall visit); the main loop's own lesson_visit was protected only by
lesson_due's "the strength is above the maximum" (patch_cycle9h) - and with the exercise beside the bag the
maximum grows by one at every level and the strength is then exactly AT it, so a visit at that moment would
have cast the work away.  At 12:33 a hot key regen_pot 101 had to cover it by hand, and it would have had
to be removed by hand the moment the exercise was over (otherwise the shuttle's lessons through casts never
come).  So the rule goes into the code: regen_floor() - 101, no cast, while exercise_wanted(); regen_pot after
it.  Used by regenerate(), lessons_here, lesson_visit and the shuttle (which keeps its own line no longer).

On top of patch_cycle10d (2026-12-10).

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
STAMP = 'before-cycle10e-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the key's comment
    s = sub1(s, r'''    regen_pot=50,            # ... while this much potential is still unspent: lower, the inner
                            # strength is left for `exert recover` and practice in the bouts
''', r'''    regen_pot=50,            # ... while this much potential is still unspent: lower, the inner
                            # strength is left for `exert recover` and practice in the bouts; and none
                            # at all (101) while the all-the-time exercise goes on, in every lesson
                            # path (regen_floor, patch_cycle10e, 2026-12-10): the strength above the
                            # maximum is the exercise's own work
''')
    # 2. the floor and regenerate()
    s = sub1(s, r'''def regenerate(p, st, c):
    """`exert regenerate` at the teacher's: 20 inner strength for (基本内功/2 + 封山内功)/3 + 10
    gin (d/force/regenerate.c), repeated until the bar is back at 38 %, while at least regen_pot
    of potential is unspent - a lesson costs 12 gin, the bar grows back by 5 in 10 s and unspent
    potential is lost past 100.  The inner strength grows back by 基本内功 / 2 in 10 s (heal_up).
    Returns whether a lesson can go on now."""
    if not c['regenerate'] or not st.get('force'):
        return False
    for _ in range(8):
        if st['force'][0] < 20 or st['pot'][0] < c['regen_pot']:
            break
''', r'''def regen_floor(sk, st, c):
    """The unspent potential a cast of `exert regenerate` asks for: regen_pot - or 101, none, while the
    all-the-time exercise goes on (patch_cycle10e, 2026-12-10): the strength above its maximum is the
    exercise's own work (exercise.c, heal_up fills up to the maximum and no further) and every cast takes
    20 of it.  Until now the shuttle set regen_pot 101 for its hall visit alone, and the main loop's own
    lesson_visit was protected only while the strength was ABOVE the maximum (patch_cycle9h) - beside a
    bag the maximum grows by one at every level and the strength is then exactly AT it."""
    return 101 if exercise_wanted(sk, st, c) else c['regen_pot']


def regenerate(p, st, c, sk=None):
    """`exert regenerate` at the teacher's: 20 inner strength for (基本内功/2 + 封山内功)/3 + 10
    gin (d/force/regenerate.c), repeated until the bar is back at 38 %, while at least regen_pot
    of potential is unspent - a lesson costs 12 gin, the bar grows back by 5 in 10 s and unspent
    potential is lost past 100.  The inner strength grows back by 基本内功 / 2 in 10 s (heal_up).
    With `sk` (the lesson paths): regen_floor - no cast while the all-the-time exercise goes on.
    Returns whether a lesson can go on now."""
    if not c['regenerate'] or not st.get('force'):
        return False
    floor = regen_floor(sk, st, c) if sk is not None else c['regen_pot']
    for _ in range(8):
        if st['force'][0] < 20 or st['pot'][0] < floor:
            break
''')
    # 3. lessons_here passes the skills
    s = sub1(s, r'''            if not regenerate(p, st, c):
                break
''', r'''            if not regenerate(p, st, c, sk):
                break
''')
    # 4. lesson_visit's `strong`
    s = sub1(s, r'''        strong = c['regenerate'] and bool(st.get('force')) and st['force'][0] >= 20 and st['pot'][0] >= c['regen_pot']
''', r'''        strong = (c['regenerate'] and bool(st.get('force')) and st['force'][0] >= 20
                  and st['pot'][0] >= regen_floor(sk, st, c))      # no cast while the exercise goes on (patch_cycle10e)
''')
    # 5. the shuttle
    s = sub1(s, r'''                cs = dict(c, lesson_sword=False)      # the potential goes into the inner art and 封山剑法 (patch_cycle9c)
                if exercise_wanted(sk, st, c):
                    cs['regen_pot'] = 101
''', r'''                cs = dict(c, lesson_sword=False,      # the potential goes into the inner art and 封山剑法 (patch_cycle9c)
                          regen_pot=regen_floor(sk, st, c))   # ... and the exercise's strength is not cast away (patch_cycle10e)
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
