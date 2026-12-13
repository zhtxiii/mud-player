#!/usr/bin/env python3
"""patch_cycle9d.py - the shuttle ends its round when there is nothing left to learn.
2026-12-09 23:00.

    python3 -X utf8 bot/tools/patch_cycle9d.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9d.py           # writes bot/tx_run.py (a backup first)

Why: a round of the shuttle lasts up to shuttle_minutes (45).  封山剑法 reaches what the experience
allows in the middle of one (certain at the change from the shuttle to the prey - thirteen times in
the plan of E record 十八.pp (7)): next_lesson() is None from then on, the lessons teach nothing, the
potential stays at its cap, and the body is carried between the bag and the hall every forty-five
seconds until the round is over.  Two ways out, both 'none' (routine() goes on with the shares, and
shuttle_open keeps the shuttle off until the experience has grown):
  * after a hall leg: nothing left to learn -> the round ends at once;
  * a hall leg that taught nothing, without a refusal that pauses (patch_cycle6b, cycle8), counts as
    a leg without potential (blind): the second such leg ends the round.
On top of patch_cycle9c (2026-12-09).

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
STAMP = 'before-cycle9d-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """                exercise_round(p, sk, st, cs)
                if lesson_visit(p, sk, st, cs, out) is None:
                    result = 'lost'               # no way to the hall: lesson_pause is set
                    break
                st = hp(p)
                T.kee_now(st)
        else:
""", """                taught = R['lessons']
                exercise_round(p, sk, st, cs)
                if lesson_visit(p, sk, st, cs, out) is None:
                    result = 'lost'               # no way to the hall: lesson_pause is set
                    break
                st = hp(p)
                T.kee_now(st)
                if not next_lesson(sk, st, cs):
                    result = 'none'               # 封山剑法 at its cap: nothing to buy until the experience has grown
                    break
                if R['lessons'] == taught:       # nothing taught, and no refusal that pauses: the potential would
                    blind += 1                    # only be carried to and fro - the second such leg ends the round
                    if blind >= 2:
                        result = 'none'
                        break
        else:
""")
    # what the shuttle is, in its own words
    s = sub1(s, """    keeps off by itself (bag_lost, bad_rooms, pot_end_t, pot_spent_t); two legs without potential end
    the phase with 'none', and routine() then goes on with the shares; no way to the hall sets
    lesson_pause and ends with 'lost'.  Returns 'time', 'stop', 'none' or 'lost'.\"\"\"
""", """    keeps off by itself (bag_lost, bad_rooms, pot_end_t, pot_spent_t); two legs without potential end
    the phase with 'none', and routine() then goes on with the shares; no way to the hall sets
    lesson_pause and ends with 'lost'; nothing left to learn ends it at once (patch_cycle9d).
    Returns 'time', 'stop', 'none' or 'lost'.\"\"\"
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
