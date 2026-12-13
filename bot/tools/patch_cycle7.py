#!/usr/bin/env python3
"""patch_cycle7.py - the other ways the main loop takes at once get a pause each: the teacher, the exercise, the duel.  2026-12-09 13:30.

    python3 -X utf8 bot/tools/patch_cycle7.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle7.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ii (7c), jj): on 2026-12-09 12:37 a lesson the teacher refused drew 106 empty visits in three
minutes, because the main loop asks again as soon as a visit ends and nothing had told it not to.  The other
visits the main loop makes were read for the same fault (bag and the old man have their pauses: bad_rooms,
bag_lost, pot_end_t, pot_spent_t):
  * lesson_visit: no way to the hall - R['lesson_pause'] ten minutes ahead (lesson_due asks no more till then);
  * exercise_visit: no way to the hall, or the sword art cannot be readied - R['exercise_pause'] a quarter of an
    hour ahead, and exercise_due is False till then (until now both returned 0 at once, and before
    exercise_exp_min nothing kept the loop from asking again);
  * duel(): a visit that ends 'notready' (no way to the hall, the art cannot be readied, he is not there) is not
    asked for again for a quarter of an hour, one without a win for five minutes (duel_after; until now only a
    death paused the visits, so a hall that cannot be reached, or a wait_whole that gives up at once, would have
    turned the end of the training into a loop without one bout of rest).
On top of patch_cycle6b (2026-12-09).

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
STAMP = 'before-cycle7-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    if p.room() != HALL and not go_to(p, HALL):
        return None
    deadline = time.time() + c['lesson_minutes'] * 60
""", """    if p.room() != HALL and not go_to(p, HALL):
        # no way to the hall: not asked for again at once (patch_cycle7, 2026-12-09) - ten minutes
        R['lesson_pause'] = time.time() + 600
        log('lesson: no way to %s (in %s) - ten minutes' % (HALL, p.room()))
        save_state()
        return None
    deadline = time.time() + c['lesson_minutes'] * 60
""")
    s = sub1(s, """    cap, E = c.get('exercise_goal') or exercise_cap(sk), st['exp'][0]   # exercise_goal: a stage of it before the cap
    if st['force'][1] >= cap or duel_ready(st, sk, c):
        return False
""", """    cap, E = c.get('exercise_goal') or exercise_cap(sk), st['exp'][0]   # exercise_goal: a stage of it before the cap
    if time.time() < R.get('exercise_pause', 0):
        return False                          # no way to the hall, or no sword art: a quarter of an hour (patch_cycle7)
    if st['force'][1] >= cap or duel_ready(st, sk, c):
        return False
""")
    s = sub1(s, """    if p.room() != HALL and not go_to(p, HALL):
        return 0
    if not T.sword_stance(p, sk, force=True):       # 封山内功 mapped: what exercise asks for
        return 0
""", """    if p.room() != HALL and not go_to(p, HALL):
        R['exercise_pause'] = time.time() + 900     # not asked for again at once (patch_cycle7, 2026-12-09)
        log('exercise: no way to %s (in %s) - a quarter of an hour' % (HALL, p.room()))
        save_state()
        return 0
    if not T.sword_stance(p, sk, force=True):       # 封山内功 mapped: what exercise asks for
        R['exercise_pause'] = time.time() + 900
        log('exercise: the sword art cannot be readied in %s - a quarter of an hour' % p.room())
        save_state()
        return 0
""")
    s = sub1(s, """        R['duel_progress_t'] = time.time()
        save_state()
    return r


def main():""", """        R['duel_progress_t'] = time.time()
        save_state()
    elif r == 'notready':
        # no way to the hall, the art cannot be readied, or he is not there: not asked for again at once
        # (patch_cycle7, 2026-12-09) - a quarter of an hour
        R['duel_after'] = time.time() + 15 * 60
        save_state()
    elif r == 'nowin':
        R['duel_after'] = time.time() + 5 * 60      # a visit without a win: five minutes before the next is asked for
        save_state()
    return r


def main():""")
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
