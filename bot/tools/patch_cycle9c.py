#!/usr/bin/env python3
"""patch_cycle9c.py - the shuttle's lessons go into 封山剑法 alone, and it yields to the prey at the cap.
2026-12-09 22:50.

    python3 -X utf8 bot/tools/patch_cycle9c.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9c.py           # writes bot/tx_run.py (a backup first)

Why: next_lesson() was written for the prey phase, where potential is scarce and cannot be kept past
100: a level is bought while it costs lesson_cost lessons, and when nothing is cheap the cheapest level
goes.  In the shuttle the potential is in surplus and the GIN is what limits (about 150 lessons an
hour).  Two faults came of the old rule there:
  * from 封山剑法 54 on - level with the base sword - "the cheapest level" alternates between the two:
    half of the lessons would have gone into 剑法, the base sword, which the duel model (tx_duel.py,
    2026-12-09) hardly counts: 54 -> 80 is +0.006 of the bouts won first, a level of 封山剑法 about
    +0.002.  So: `lesson_sword` (default True; the prey's lessons are as before) - the shuttle passes
    False, and its lessons go into the inner art to 40 and then into 封山剑法.
  * at the cap (level^3 / 10 <= experience: cap_raw) nothing is left for them but the base sword.  The
    prey pays more there: its experience lifts the cap, a level of it in about three hours at 110 .. 125.
    So shuttle_open(): the shuttle runs while 封山剑法 is shuttle_lead levels below the cap; at the cap
    routine() goes on with the shares (the prey) until the cap has moved - the two phases alternate
    without a hand (hot `shuttle` stays on).
  * the art's own 40 is still bought first (the cheapest level while it is below 40), as before.
Hot keys (DEFAULT_CFG): lesson_sword True, shuttle_lead 1.  On top of patch_cycle9b (2026-12-09).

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
STAMP = 'before-cycle9c-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the keys
    s = sub1(s, """    mix=(0.5, 0.5),          # shares of the time (bouts, the old man) while he is on the list
""", """    lesson_sword=True,       # whether lessons may raise 剑法, the base sword (patch_cycle9c): the prey's do as
                             # before; the shuttle's never do - by the duel model 54 -> 80 is worth +0.006 of the
                             # bouts won first, a level of 封山剑法 about +0.002
""")
    s = sub1(s, """    shuttle_exercise=True,  # ... its exercise rounds: the maximum of the inner strength, and with it the kee's;
""", """    shuttle_lead=1,         # ... it runs while 封山剑法 is this many levels below what the experience allows
                            # (cap_raw).  At the cap its lessons would go into the base sword alone, and the prey
                            # pays more there: its experience lifts the cap, a level of it in about three hours,
                            # and the shuttle comes back by itself
    shuttle_exercise=True,  # ... its exercise rounds: the maximum of the inner strength, and with it the kee's;
""")
    # 2. the plan: the base sword only where it is wanted
    s = sub1(s, """    if S_ < top and S_ < F + lead and afford(S_):
        return 'sword', min(top, F + lead)
""", """    sword = (c or {}).get('lesson_sword', True)       # the shuttle's lessons leave the base sword alone (patch_cycle9c)
    if sword and S_ < top and S_ < F + lead and afford(S_):
        return 'sword', min(top, F + lead)
""")
    s = sub1(s, """    left = [(x, min(top, x + 1)) for x in (F, S_, ff) if x < top and (x != ff or ff < 40)]
""", """    left = [(x, min(top, x + 1)) for x in (F, S_, ff) if x < top and (x != ff or ff < 40) and (x != S_ or sword)]
""")
    # 3. the lessons of a hall leg: the art, then 封山剑法
    s = sub1(s, """                cs = dict(c, regen_pot=101) if exercise_wanted(sk, st, c) else c
""", """                cs = dict(c, lesson_sword=False)      # the potential goes into the inner art and 封山剑法 (patch_cycle9c)
                if exercise_wanted(sk, st, c):
                    cs['regen_pot'] = 101
""")
    # 4. when the shuttle has something to buy
    s = sub1(s, """def shuttle(p, sk, st, c, out, until):
""", """def shuttle_open(sk, st, c):
    \"\"\"Whether the shuttle has something to buy (patch_cycle9c): 封山剑法 at least shuttle_lead levels
    below what the experience allows (cap_raw, the rule of learn.c).  At the cap a lesson would go into
    the base sword, which the duel model hardly counts, while the prey lifts the cap - and the shuttle
    comes back by itself.  The exercise is not a reason to stay: the prey needs the kee whole.\"\"\"
    return min(T.cap_raw(st['exp'][0]), 129) - lv(sk, 'fonxansword') >= c.get('shuttle_lead', 1)


def shuttle(p, sk, st, c, out, until):
""")
    # 5. routine() asks it
    s = sub1(s, """    if c.get('shuttle'):
        # the shuttle (patch_cycle9, 2026-12-09): potential from the old man or a bag, spent at the hall,
""", """    if c.get('shuttle') and shuttle_open(sk, st, c):
        # the shuttle (patch_cycle9, 2026-12-09): potential from the old man or a bag, spent at the hall,
""")
    s = sub1(s, """        # 'stop' and 'time' go back to the loop like any block
""", """        # 'stop' and 'time' go back to the loop like any block; at the cap of 封山剑法 the prey is gone on
        # with instead (shuttle_open, patch_cycle9c)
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
