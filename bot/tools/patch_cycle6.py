#!/usr/bin/env python3
"""patch_cycle6.py - the lessons: the base inner skill (基本内功, "force") to 39 before the rest goes on.  2026-12-09 12:20.

NOT IN ANY LOADED VERSION (E record 十八.ii): the premise is wrong.  The character betrayed a sect once, and
std/char/master.c prevent_learn lets a master teach a betrayer a skill only up to his own level less 20 -
柳淳风's force is 40, so his limit is 20 where the character's skill is 24.  He refused; the visit taught
nothing and the main loop asked for the next visit at once (106 empty visits in three minutes, 2026-12-09
12:37-12:40).  The file was put back to cycle5; what remains of the day is patch_cycle6b (a refused lesson
pauses the visits for half an hour).  Kept for the record only - do not run it.

    python3 -X utf8 bot/tools/patch_cycle6.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle6.py           # writes bot/tx_run.py (a backup first) - DO NOT

Why (E record 十八.hh): with the 衙役 x4 the stay is limited by the inner strength - the casts at the stop are what
the kee of a stay is made of, and the stop's seconds are spent waiting for the pool (gg (2)).  heal_up brings
`force` raw / 2 a tick (damage.c): 12 at 24, 19 at 39 - half a point more a level, and `exert recover` a sixth
of a kee more.  A level of the art (封山内功) gives a third of a kee a cast for the same potential (the level costs
the same square): until 2026-12-09 all the potential went to the art to 40.  Measured 2026-12-09 (gg, hp_series.py):
the pool grows 12 a tick of about 10.5 s, the body casts 2.5 times a cycle and waits about 7 s a stop for it.
柳淳风 teaches force to his own level less one (learn.c; daemon/class/swordsman/master.c: force 40), so 39 is
as far as lessons go here.
  * next_lesson: after the sword art, the base skill to 39 (as far as lessons are cheap: lesson_cost, hot), and
    only then the art to 40 as before; the art comes back when the base skill is at 39.  The "cheapest level"
    at the end counts the base skill up to 39 as well.
Nothing else changes: the sword skills come first where they lead (lesson_lead), the art still goes to 40 before
the exercise that precedes the duel.
On top of patch_cycle5 (2026-12-09).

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
STAMP = 'before-cycle6-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    art to 40 (the inner strength's cap is 220 + 2 x its level, and the kee a quarter of
    that: wanted before the exercise that precedes the duel, so it is bought from
    exercise_exp_min - 100,000 on whether it is cheap or not); nothing cheap: potential
    left unspent stops at 100, so the cheapest level goes.  招架 grows by itself, a point
""", """    art to 40 (the inner strength's cap is 220 + 2 x its level, and the kee a quarter of
    that: wanted before the exercise that precedes the duel, so it is bought from
    exercise_exp_min - 100,000 on whether it is cheap or not) - since 2026-12-09 after the
    base inner skill to 39 (patch_cycle6: heal_up brings force / 2 inner strength a tick,
    and the casts are what a stay is made of); nothing cheap: potential
    left unspent stops at 100, so the cheapest level goes.  招架 grows by itself, a point
""")
    s = sub1(s, """    if ff < min(40, top) and (afford(ff) or E >= mc['exercise_exp_min'] - 100000):
        return 'fonxanforce', min(40, top)
    # nothing is cheap: potential left unspent stops at 100, so the cheapest level goes
    left = [(x, min(top, x + 1)) for x in (F, S_, ff) if x < top and (x != ff or ff < 40)]
    if not left:
        return None
    x, goal = min(left, key=lambda t: (t[0] + 1) ** 2)
    return ('fonxansword' if x == F else 'sword' if x == S_ else 'fonxanforce'), goal
""", """    # the base inner skill to 39 first, as far as the master teaches it (learn.c: up to his own level less one;
    # daemon/class/swordsman/master.c: force 40).  heal_up brings force / 2 inner strength a tick - 12 at 24, 19 at
    # 39 - and `exert recover` a sixth of a kee more a level: three times what a level of the art gives for the same
    # potential, and the pool is what limits a stay (patch_cycle6, 2026-12-09 12:20; E record 十八.hh)
    if fo < min(39, top) and (afford(fo) or E >= mc['exercise_exp_min'] - 100000):
        return 'force', min(39, top)
    if ff < min(40, top) and (afford(ff) or E >= mc['exercise_exp_min'] - 100000):
        return 'fonxanforce', min(40, top)
    # nothing is cheap: potential left unspent stops at 100, so the cheapest level goes
    left = [(x, name) for x, name in ((F, 'fonxansword'), (S_, 'sword'), (ff, 'fonxanforce'), (fo, 'force'))
            if x < top and (name != 'fonxanforce' or ff < 40) and (name != 'force' or fo < 39)]
    if not left:
        return None
    x, name = min(left, key=lambda t: (t[0] + 1) ** 2)
    return name, min(top, x + 1)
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
