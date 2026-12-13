#!/usr/bin/env python3
"""patch_backmin.py - rest() ends when no cast is to be had without waiting.  2026-12-09 08:30.

    python3 -X utf8 bot/tools/patch_backmin.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_backmin.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ee): with the 衙役 x4 the stop next door waited for a third `exert recover`.  Measured
2026-12-09 06:24-06:54 at prey_back 85: a stay of 30.5 s (kee 183 -> 125) and a stop of 18.2 s - 60 % of the
time in the fight, 950 an hour.  The two casts that the inner strength refilled in the room gives are done at
once; the third has 7 s of waiting for, for 20 kee.  Measured 07:48-08:03 with prey_back 80 instead (hot,
practice off as well): a stay of 32 s, a stop of 11 s, 74 % - 1,386 an hour.
But prey_back 80 is only right while a cast gives 20 kee (封山内功 20): at 25 kee (封山内功 33) two casts give
what three gave, and prey_back 85 pays more again (a longer stay at the same stop).  So the stop is not bound to
one line any more: rest() ends when the kee is at prey_back as before, OR when fewer than 20 inner strength are
left (no cast without waiting) and the kee is at `prey_back_min` (hot, default = prey_back: nothing changes
until run_cfg.json sets it; 80 there).
The fight inside refills the inner strength (about 1.2 a second), so nothing is lost by going in with the pool
spent: the two casts of the next stop come out of what the stay brings.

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
STAMP = 'before-backmin-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    prey_back=85,            # ... and to come back from
""", """    prey_back=85,            # ... and to come back from
    prey_back_min=85,        # hot (2026-12-09 08:30): rest() also ends here when no cast is to be had without
                             # waiting - fewer than 20 inner strength left (see rest(); E record 十八.ee)
""")
    s = sub1(s, """            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
            else:
                time.sleep(2.5)                  # was five: the inner strength grows about one a second, a long
        return False                            # sleep overshot the moment of the next recover
""", """            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
            elif st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \\
                    and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                # no cast to be had without waiting (fewer than 20 inner strength left): the room is entered
                # all the same (2026-12-09 08:30).  With the 衙役 x4 the stop at prey_back 85 waited seven
                # seconds for a third cast of 20 kee - a stay of 30.5 s and a stop of 18.2 s, 60 % of the time
                # in the fight; without that wait 32 s and 11 s, 74 %.  The fight inside refills the inner
                # strength (about 1.2 a second): the two casts of the next stop come out of what the stay brings
                return True
            else:
                time.sleep(2.5)                  # was five: the inner strength grows about one a second, a long
        return False                            # sleep overshot the moment of the next recover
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
