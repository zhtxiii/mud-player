#!/usr/bin/env python3
"""patch_cycle9f.py - the key `mix` back in DEFAULT_CFG.
2026-12-09 23:15.

    python3 -X utf8 bot/tools/patch_cycle9f.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9f.py           # writes bot/tx_run.py (a backup first)

Why: patch_cycle9c meant to ADD `lesson_sword` after `mix=(0.5, 0.5)` and wrote the new text in
place of that line - DEFAULT_CFG lost `mix`, and routine() (KeyError at `c['mix'][0]`) would have
crashed the training unit at its first turn after the 05:25 rollover, in a relaunch loop.  Found by
the seventh case of tools/test_shuttle_sim.py (routine with the shuttle returning 'none'), before
anything had loaded it.  The dry-run diff of 9c showed the line with a minus sign and was not read
for that.  tools/check_cfg_keys.py now compares the keys DEFAULT_CFG has with the ones the code
reads: run it after every patch.  On top of patch_cycle9e (2026-12-09).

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
STAMP = 'before-cycle9f-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    lesson_sword=True,       # whether lessons may raise 剑法, the base sword (patch_cycle9c): the prey's do as
""", """    mix=(0.5, 0.5),          # shares of the time (bouts, the old man) while he is on the list
    lesson_sword=True,       # whether lessons may raise 剑法, the base sword (patch_cycle9c): the prey's do as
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
