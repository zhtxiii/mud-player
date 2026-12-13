#!/usr/bin/env python3
"""patch_grow_watch3.py - the rate watch of the ladder made fit for what a cycle really looks like, and
the model's growth parameter set by what was measured.  2026-12-07 01:55.

    python3 -X utf8 bot/tools/patch_grow_watch3.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_grow_watch3.py           # writes bot/tx_run.py (a backup is made first)

Measured on 2026-12-07: three of the four visitors levelled after 59-71 min of unpaid fight, paid 1,230 in
about 31 min of it (01:01-01:33) and stopped together at experience 24,940 - our dodge power over theirs
again.  So one cycle is about 70 min of unpaid fight and 40 min of paid, and the rate counted from the first
pay dips at the END of every unpaid stretch: at four hours it could read about 680 - under the 900 it was
compared with - while the ladder was doing what it should.  The window is now six hours of fight and the line
700 an hour of fight (about 490 over the wall clock: below the camp's 584, where leaving really is better).

grow: prey_plan blends the pay of a prey that always pays with `grow`; 2000 was a guess, the cycle above is
about 900 over the wall clock, which is grow ≈ 1,200.

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves
the file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.path.dirname(HERE), 'tx_run.py')
BACKUP = os.path.join(os.path.dirname(HERE), 'backups', 'tx_run.py.before-grow-watch3-20261207')


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, '''GROW_SPAN, GROW_RATE = 4 * 3600, 900   # and the ladder must be worth its kee: from the first pay on, less than this
                             # an hour of fight over that much fight - out as well (the bouts brought 711-766 an
                             # hour on 2026-12-06 21:50-22:08, about 85 % of their time inside the bout: ≈ 880)
''', '''GROW_SPAN, GROW_RATE = 6 * 3600, 700   # and the ladder must be worth its kee: from the first pay on, less than this
                             # an hour of fight over that much fight - out as well.  Measured 2026-12-07 01:01-01:33:
                             # a cycle is about 70 min of unpaid fight and 40 of paid, so the rate counted from the
                             # first pay dips at the end of every unpaid stretch - at four hours about 680, under
                             # the 900 it was compared with.  Six hours and 700 (about 490 over the wall clock, less
                             # than the camp's 584) leave the ladder alone there; the bouts brought 711-766.
''')
    s = sub1(s, "             out='east', back='west', eat=True, minutes=30, grow=2000),",
             "             out='east', back='west', eat=True, minutes=30, grow=1200),")
    return s


def main(argv):
    dry = '--dry' in argv
    old = io.open(TARGET, encoding='utf-8').read()
    new = patch(old)
    diff = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'tx_run.py', 'tx_run.py (patched)', n=1))
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.write(''.join(diff))
        return 0
    assert os.path.exists(BACKUP) is False or io.open(BACKUP, encoding='utf-8').read() == old, 'the backup is not this version'
    if not os.path.exists(BACKUP):
        shutil.copy2(TARGET, BACKUP)
    io.open(TARGET, 'w', encoding='utf-8').write(new)
    print('patched %s (%d -> %d lines); backup %s' % (TARGET, old.count('\n'), new.count('\n'), BACKUP))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
