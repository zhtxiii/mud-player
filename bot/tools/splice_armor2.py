#!/usr/bin/env python3
"""splice_armor2.py - put the staged kill_bandits into tx_run.py (between `def kill_bandits(` and
`def armor_trip(`), add BANDIT_LOOK and the upkeep after the wait.  Run once; prints a diff."""
import difflib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
TARGET = os.path.join(BOT, 'tx_run.py')
BLOCK = os.path.join(BOT, 'backups', 'kill_bandits_20261206b.txt')


def main():
    with open(TARGET, encoding='utf-8') as fh:
        old = fh.read()
    with open(BLOCK, encoding='utf-8') as fh:
        block = fh.read()
    lines = old.split('\n')
    a = next(i for i, l in enumerate(lines) if l.startswith('def kill_bandits('))
    b = next(i for i, l in enumerate(lines) if l.startswith('def armor_trip('))
    new_lines = lines[:a] + block.rstrip('\n').split('\n') + ['', ''] + lines[b:]
    new = '\n'.join(new_lines)
    anchor = "BANDITS = dict(room='卧龙岗', id='gangster', name='卧龙岗强盗')\n"
    assert new.count(anchor) == 1
    if 'BANDIT_LOOK = ' not in new:
        new = new.replace(anchor, anchor + "BANDIT_LOOK = 60                # seconds between two looks while the room's reset is waited for\n")
    old_call = ("        got = kill_bandits(p, sk, st, c, out, min(deadline, time.time() + 1200))\n"
                "        have = money(p)\n")
    assert new.count(old_call) == 1, new.count(old_call)
    new = new.replace(old_call,
                      "        got = kill_bandits(p, sk, st, c, out, min(deadline, time.time() + 1500))\n"
                      "        st = upkeep(p, hp(p), c, BANK)       # after as much as 25 minutes: water and food for the road\n"
                      "        have = money(p)\n")
    old_doc = "    象皮战靴 and 紫铜战盔 worn.  `--test armor 40`.  Returns 'done', 'part' (not everything\n"
    assert new.count(old_doc) == 1
    new = new.replace(old_doc, "    象皮战靴 and 紫铜战盔 worn.  `--test armor 60`.  Returns 'done', 'part' (not everything\n")
    diff = list(difflib.unified_diff(old.split('\n'), new.split('\n'), 'tx_run.py', 'tx_run.py (new)', lineterm='', n=1))
    if len(sys.argv) > 1 and sys.argv[1] == '--dry':
        for l in diff:
            print(l)
    else:
        tmp = TARGET + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write(new)                  # the new text, never the diff (2026-12-06 05:2x: the diff was written over the module)
        os.replace(tmp, TARGET)
        print('written, %d diff lines' % len(diff))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
