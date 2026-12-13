#!/usr/bin/env python3
"""patch_ladder4.py - the body's own flee line raised while it fights prey.  2026-12-07 08:30.

    python3 -X utf8 bot/tools/patch_ladder4.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_ladder4.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.s): in a KILL fight a body knocked below zero kee is dead - heart_beat then calls
remove_all_enemy, but the NPC's remove_enemy refuses while it is killing us, COMBAT_D->fight strikes an
unconscious victim every beat, and the next blow (kee -1) makes the next heart_beat call die().  The only
guard of the game is env/wimpy: every second, before anything else, a body at or below that share of its
kee, sen or gin flees.  It stood at 25 %, and on 2026-12-07 08:17:48 six blows of the camp in fourteen
seconds took the kee from 153 to 29 - the line held by 16.  What the prey can land in ONE heartbeat is
bounded (three guards x 25 at most = 75 of 175 = 43 %), so a line above that bound makes a burst unable to
knock the body out at all: 50 % while the prey fight runs, and the room is left by walking at 60 %
(prey_keep) so that the walk comes first and the line stays what it is for - a backstop.

What: prey_fight sends `set wimpy <prey_wimpy>` before the block and `set wimpy <wimpy>` after it (hot keys
both); PREY_GIN 0.55, above the line - a body would flee at the first beat otherwise.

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
STAMP = 'before-ladder4-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    prey_back=85,            # ... and to come back from
""", """    prey_back=85,            # ... and to come back from
    prey_wimpy=50,           # the body's own flee line while it fights prey (`set wimpy`, for the block only): what the
                             # prey can land in ONE heartbeat must stay below it.  heart_beat looks at kee, sen or gin
                             # every second before anything else; a body knocked below zero in a KILL fight is dead
                             # (feature/attack.c remove_enemy refuses while it is killing us; COMBAT_D->fight hits an
                             # unconscious victim every beat).  2026-12-07 08:17: six blows of the camp in fourteen
                             # seconds took the kee from 153 to 29 - the line of 25 held by 16.
""")
    s = sub1(s, """PREY_GIN = 0.40                # the room of prey is entered with prey_back of the kee and this share of the gin, never
""", """PREY_GIN = 0.55                # the room of prey is entered with prey_back of the kee and this share of the gin, never
                             # (0.55 since 2026-12-07 08:30: above prey_wimpy, or the body would flee at the first beat; 0.40 before)
""")
    s = sub1(s, """    was = p.rushing
    p.rushing = True                 # the prey attacks to kill by design: "想杀死你" must not raise Danger
    try:
        return _prey_fight(p, sk, st, c, out, deadline, pt)
    finally:
        p.rushing = was
""", """    was = p.rushing
    p.rushing = True                 # the prey attacks to kill by design: "想杀死你" must not raise Danger
    # the body leaves by itself at this share of kee, sen or gin: the entry's line, or prey_wimpy
    ask(p, 'set wimpy %d' % pt.get('wimpy', c.get('prey_wimpy', 50)), 0.2, 1.0)
    try:
        return _prey_fight(p, sk, st, c, out, deadline, pt)
    finally:
        p.rushing = was
        try:
            ask(p, 'set wimpy %d' % c['wimpy'], 0.2, 1.0)      # the line of the bouts and of the road again
        except Exception:
            pass                                   # the connection is gone: the session start sets the line anew
""")
    s = sub1(s, """        dict(room='玉螺湖畔', id='fisher', name='渔夫', k=3, copies=3, A=92000, exp=20000, cor=20, hit=20,
             out='east', back='west', recover='青石小路6', chain=True, eat=True, minutes=30),
""", """        # Measured 2026-12-07 07:52-08:04 at 29.6k (`--test prey 12 渔夫`): 320 blows, 26.6 % got through (the model
        # 25.9), 26 .. 35 seconds of fight for 80 .. 90 of kee, 675 an hour over the block - too hard there; from about
        # 42k (a sixth get through) the better rung.  wimpy 40: its three can land at most 3 x 29 x 0.62 = 54 in one
        # heartbeat, below 40 % of 175 - and its room has a second exit (玉螺湖), so the line is kept lower than the
        # camp's and the walk (keep 60) is what ends the fights.
        dict(room='玉螺湖畔', id='fisher', name='渔夫', k=3, copies=3, A=92000, exp=20000, cor=20, hit=20,
             out='east', back='west', recover='青石小路6', chain=True, eat=True, minutes=30, wimpy=40),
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
