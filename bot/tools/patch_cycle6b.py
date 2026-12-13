#!/usr/bin/env python3
"""patch_cycle6b.py - a lesson the teacher refuses is logged and the visits pause for half an hour.  2026-12-09 12:55.

    python3 -X utf8 bot/tools/patch_cycle6b.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle6b.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ii): patch_cycle6 (12:08 on 2026-12-09) made the plan ask for `force` 25 of 柳淳风.  He refused -
std/char/master.c prevent_learn: a betrayer is taught a skill only up to the teacher's level less 20, and his
force is 40, so his limit is 20 where the character's is 24 - and his answer ("师父能教你的都教了…不愿意教你这项
技能") comes before the "请教有关" line, so nothing was logged; lessons_here returned 0, the visit ended, and since
the potential stood at 85 the main loop asked for the next visit at once: 106 empty visits between 12:37:36 and
12:40:44, until lesson_pot was put to 101 by hand.  (The code was then put back to cycle5 and the unit restarted.)
  * lessons_here: an answer that is not a lesson and has no "请教有关" in it is a refusal: logged with its
    last words, and R['lesson_pause'] is set to half an hour ahead (saved).
  * lesson_due: False while that time is ahead - every way to the teacher (the bouts, the prey block, the
    main loop) goes through it.
On top of patch_cycle5 (2026-12-09).  patch_cycle6 itself is NOT in the file: the base inner skill cannot be
bought here (see ii).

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
STAMP = 'before-cycle6b-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    pot, gin = st['pot'][0], st['gin'][0]
    if pot < c['lesson_pot'] // 4 or (sk is not None and not next_lesson(sk, st, c)):
        return False                     # less than a batch: the gin bar may sit full, nothing is lost
""", """    if time.time() < R.get('lesson_pause', 0):
        return False                     # a lesson was refused: half an hour, then the plan is asked again (patch_cycle6b)
    pot, gin = st['pot'][0], st['gin'][0]
    if pot < c['lesson_pot'] // 4 or (sk is not None and not next_lesson(sk, st, c)):
        return False                     # less than a batch: the gin bar may sit full, nothing is lost
""")
    s = sub1(s, """        if '有些心得' not in t:
            if '请教有关' in t:
                log('lesson %s not taught: %r' % (need[0], t.strip()[-90:]))
            break                           # too tired, or nothing offered
""", """        if '有些心得' not in t:
            if '请教有关' in t:
                log('lesson %s not taught: %r' % (need[0], t.strip()[-90:]))
            elif t.strip():
                # refused before the lesson began - "不愿意教你这项技能" and the like (learn.c and std/char/master.c
                # answer before the "请教有关" line).  A betrayer is taught a skill only up to the teacher's level
                # less 20, and on 2026-12-09 12:37 a plan that asked for force 25 of a master whose limit is 20 drew
                # 106 empty visits in three minutes.  Logged, and the visits pause for half an hour (lesson_due;
                # patch_cycle6b)
                log('lesson %s refused: %r' % (need[0], t.strip()[-120:]))
                R['lesson_pause'] = time.time() + 1800
                save_state()
            break                           # too tired, or nothing offered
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
