#!/usr/bin/env python3
"""patch_cycle9e.py - next_lesson's "cheapest level" tells the skills apart by name, not by number.
2026-12-09 23:05.

    python3 -X utf8 bot/tools/patch_cycle9e.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9e.py           # writes bot/tx_run.py (a backup first)

Why: patch_cycle9c left the base sword out of "the cheapest level" with `x != S_` - a test by NUMBER.
With 封山剑法 level with the base sword (54 = 54) that dropped 封山剑法 as well, and the plan answered
None: found by an offline check of the pure functions (next_lesson at sword 54 / 封山剑法 54 with
lesson_sword False -> None), before anything had run with it.  The old line had the same fault for the
inner art (`x != ff`): with 封山剑法 40 = 封山内功 40 its entry was dropped and a lesson would have gone
into the base sword.  So the candidates are kept with their names and filtered by name; the order
(封山剑法, 剑法, 封山内功) and with it the tie are as before.
On top of patch_cycle9d (2026-12-09).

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
STAMP = 'before-cycle9e-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    # nothing is cheap: potential left unspent stops at 100, so the cheapest level goes
    left = [(x, min(top, x + 1)) for x in (F, S_, ff) if x < top and (x != ff or ff < 40) and (x != S_ or sword)]
    if not left:
        return None
    x, goal = min(left, key=lambda t: (t[0] + 1) ** 2)
    return ('fonxansword' if x == F else 'sword' if x == S_ else 'fonxanforce'), goal
""", """    # nothing is cheap: potential left unspent stops at 100, so the cheapest level goes - the candidates
    # are kept with their names and left out by name, not by number: a test by number dropped 封山剑法 too
    # whenever it was level with the base sword, and whenever it was level with the inner art (patch_cycle9e)
    left = [(F, 'fonxansword'), (S_, 'sword'), (ff, 'fonxanforce')]
    left = [(x, name) for x, name in left if x < top and (name != 'sword' or sword) and (name != 'fonxanforce' or ff < 40)]
    if not left:
        return None
    x, name = min(left, key=lambda t: (t[0] + 1) ** 2)      # of equals the first: 封山剑法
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
