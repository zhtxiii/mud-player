#!/usr/bin/env python3
"""patch_cycle9g.py - the shuttle's count of hall legs without a lesson is its own.
2026-12-09 23:45.

    python3 -X utf8 bot/tools/patch_cycle9g.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9g.py           # writes bot/tx_run.py (a backup first)

Why: patch_cycle9d made a hall leg that taught nothing count as a leg without potential (blind) and
end the round at the second - but blind is set to 0 at the head of every hall leg, so the count never
reached two and the body was carried between the bag and the hall until the round's time was over.
Found by the seventeenth case of tools/test_shuttle_sim.py (a teacher that answers nothing at all:
'time' after ten game minutes instead of 'none' after two legs).  So the count is its own (`deaf`):
raised by a hall leg without a lesson, set back by one with, and the round ends at two in a row.
On top of patch_cycle9f (2026-12-09).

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
STAMP = 'before-cycle9g-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    ex0, legs, blind = R.get('shuttle_ex', 0), 0, 0
""", """    ex0, legs, blind = R.get('shuttle_ex', 0), 0, 0
    deaf = 0                                        # hall legs in a row without a lesson (patch_cycle9g)
""")
    s = sub1(s, """                if R['lessons'] == taught:       # nothing taught, and no refusal that pauses: the potential would
                    blind += 1                    # only be carried to and fro - the second such leg ends the round
                    if blind >= 2:
                        result = 'none'
                        break
""", """                deaf = deaf + 1 if R['lessons'] == taught else 0
                if deaf >= 2:                     # two hall legs in a row without a lesson, and no refusal that
                    result = 'none'               # pauses: the potential would only be carried to and fro
                    break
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
