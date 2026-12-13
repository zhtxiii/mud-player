#!/usr/bin/env python3
"""patch_cycle9h.py - the loop's own lesson visit keeps off the strength the exercise has piled up.
2026-12-10 06:40.

    python3 -X utf8 bot/tools/patch_cycle9h.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9h.py           # writes bot/tx_run.py (a backup first)

Why: a round of the shuttle ends when its time is over, the last leg cut short - and then the potential
is at 93 or so with the gin at 37 %, and lesson_due() (the main loop's own rule: pot >= lesson_pot_fast
and 20 strength in hand) sends the body to the teacher again at once: that visit casts (`exert
regenerate`), 2 or 3 times, for 12 .. 16 lessons.  MEASURED 12-10 00:25-06:27: 18 casts at the seven
round ends = 360 of strength taken out of the surplus the exercise had piled up above its maximum - a
fifth of what the exercise brought in those hours (88 rounds), for 90 lessons of the 941.  By the model
the levels of the inner strength's maximum are worth more than those lessons (E record 十八.pp (8)).
So: with the hot `shuttle` on and the strength ABOVE its maximum (an exercise's surplus in hand)
lesson_due() says no - the shuttle spends the potential at its next hall leg, on the gin alone.  Without
a surplus (the prey's stops cast the pool down to its maximum at once) the loop's visits are as before,
so no potential piles up unanswered when no bag pays.
Also: the shuttle's event line said "(N levels)" with N the levels since the login, not of the round - now
the round's.
On top of patch_cycle9g (2026-12-10).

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
STAMP = 'before-cycle9h-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the loop's own visit: not while the shuttle holds a surplus
    s = sub1(s, """    if time.time() < R.get('lesson_pause', 0):
        return False                     # a lesson was refused: half an hour, then the plan is asked again (patch_cycle6b)
    pot, gin = st['pot'][0], st['gin'][0]
""", """    if time.time() < R.get('lesson_pause', 0):
        return False                     # a lesson was refused: half an hour, then the plan is asked again (patch_cycle6b)
    force = st.get('force')
    if c.get('shuttle') and force and force[0] > force[1]:
        # the shuttle spends the potential itself (its next hall leg); a visit of the loop's own would cast the
        # strength into gin - the surplus the exercise has piled up above the maximum (patch_cycle9h): measured
        # 12-10 00:25-06:27, 18 casts at seven round ends = 360 of strength, a fifth of the exercise's work
        return False
    pot, gin = st['pot'][0], st['gin'][0]
""")
    # 2. the later use of the same reading
    s = sub1(s, """    force = st.get('force')               # near the cap with the gin low: worth a visit when 20 strength can be turned into 20 gin
    return c['regenerate'] and bool(force) and force[0] >= 20 and pot >= c['lesson_pot_fast']
""", """    return c['regenerate'] and bool(force) and force[0] >= 20 and pot >= c['lesson_pot_fast']   # near the cap, the gin low
""")
    # 3. the levels of the round, not since the login
    s = sub1(s, """    ex0, legs, blind = R.get('shuttle_ex', 0), 0, 0
""", """    ex0, g0, legs, blind = R.get('shuttle_ex', 0), R.get('shuttle_gained', 0), 0, 0
""")
    s = sub1(s, """        R.get('shuttle_gained', 0), f0, st['force'][1], (time.time() - t0) / 60.0, result))
""", """        R.get('shuttle_gained', 0) - g0, f0, st['force'][1], (time.time() - t0) / 60.0, result))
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
