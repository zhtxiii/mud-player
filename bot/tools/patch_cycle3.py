#!/usr/bin/env python3
"""patch_cycle3.py - the stop next door: a sip of water there, and one log line that says where its seconds go.  2026-12-09 09:00.

    python3 -X utf8 bot/tools/patch_cycle3.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle3.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ee): the stop next door is what limits the 衙役 x4 rung (a stay of 32 s, a stop of 11 s).
  * A sip at the stop: the loop left the room for water eight times an hour (water below 70: `out - water`,
    about 12 s each, about 3 % of the hour).  rest() now drinks when the water is below `prey_drink` (hot, default
    0 = off; 80 in run_cfg.json from the load on): the stops for the kee come every 40 s and the water falls about
    7 a minute, so the sip lands on one stop in seven and costs a second or two; the loop's own line stays at 70.
  * The log line: rest() notes its seconds, its casts and whether the floor (prey_back_min) ended it; the rest
    after a stop for the kee adds them to the block's count; the way back in after such a stop (go_to and
    start_many) counts its seconds; the block logs once "prey: a stop next door took X s of rest (Y casts, Z of N
    ended by the floor) and W s on the way in; a stay S s" - the next savings (fewer looks on the way in, two
    casts without a reading between them) are to be read off it.  The line goes to the session log only
    (long.out), not to run_events.log: the watcher's parsing of the event line is untouched.
On top of patch_backmin (2026-12-09).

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
STAMP = 'before-cycle3-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    prey_back_min=85,        # hot (2026-12-09 08:30): rest() also ends here when no cast is to be had without
                             # waiting - fewer than 20 inner strength left (see rest(); E record 十八.ee)
""", """    prey_back_min=85,        # hot (2026-12-09 08:30): rest() also ends here when no cast is to be had without
                             # waiting - fewer than 20 inner strength left (see rest(); E record 十八.ee)
    prey_drink=0,            # hot (2026-12-09 09:00): at a stop for the kee a sip of water when the water is below this
                             # (0: off) - the loop need not leave the room for it (see rest(); E record 十八.ee)
""")
    s = sub1(s, """    fresh = [False]                    # rest() has just ended with a reading of its own and the body has not moved since
""", """    fresh = [False]                    # rest() has just ended with a reading of its own and the body has not moved since
    cyc = dict(rest=0.0, way=0.0, casts=0, floor=0, n=0)   # the stops for the kee, measured (2026-12-09 09:00): their rest,
    t_way = [0.0]                      # casts and the way back in are logged once per block - where the time outside goes
    one = dict(t=0.0, casts=0, floor=0)   # the rest() that is running: its seconds, its casts, whether the floor ended it
    t_sip = [0.0]                      # when the last sip of water was taken at a stop
""")
    s = sub1(s, """        nonlocal nofood
        while time.time() < deadline and not stopped():
""", """        nonlocal nofood
        t0 = time.time()
        one.update(t=0.0, casts=0, floor=0)
        while time.time() < deadline and not stopped():
""")
    s = sub1(s, """                    log('prey: eat -> %r (in %s)' % (r.strip()[-50:], p.room()))
            if st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                return True                             # the gin as well: the body flees from a fight at a quarter of it
            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
            elif st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \\
                    and st['gin'][0] >= PREY_GIN * st['gin'][1]:
""", """                    log('prey: eat -> %r (in %s)' % (r.strip()[-50:], p.room()))
            if st.get('water') and st['water'][0] < c.get('prey_drink', 0) and time.time() - t_sip[0] >= 50:
                t_sip[0] = time.time()               # a sip at the stop: the loop below need not leave the room for it
                T.water(p, pt.get('recover') or p.room())   # (2026-12-09: eight ways out an hour for water, twelve seconds
                                                            # each; rest() runs where the body rests, next door)
            if st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                one['t'] = time.time() - t0
                return True                             # the gin as well: the body flees from a fight at a quarter of it
            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
                one['casts'] += 1
            elif st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \\
                    and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                one['t'] = time.time() - t0
                one['floor'] = 1
""")
    s = sub1(s, """                fresh[0] = True                 # its last line was an hp with kee and gin up to the marks
""", """                fresh[0] = True                 # its last line was an hp with kee and gin up to the marks
                t_way[0] = time.time()               # the way back in begins here (patch_cycle3)
                cyc['rest'] += one['t']             # only the rests after a stop for the kee are counted
                cyc['casts'] += one['casts']
                cyc['floor'] += one['floor']
""")
    s = sub1(s, """                    time.sleep(3)
                continue
            r = ask(p, 'kill %s' % pt['id'], 0.2, 1.0)
""", """                    time.sleep(3)
                if t_way[0]:                         # the way in after a stop for the kee (not after a flee or practice)
                    cyc['way'] += time.time() - t_way[0]
                    cyc['n'] += 1
                    t_way[0] = 0.0
                continue
            r = ask(p, 'kill %s' % pt['id'], 0.2, 1.0)
""")
    s = sub1(s, """    event('prey', '%s: %d fights, %.1f min in the fight of %.1f, out %d times, kee low %d %%, %d practices, %+d exp (%.0f/h in the fight; %s%s)' % (
""", """    if cyc['n']:                                     # where the time outside went (2026-12-09 09:00; the session log only)
        log('prey: a stop next door took %.1f s of rest (%.1f casts, %d of %d ended by the floor) and %.1f s on the way in; a stay %.1f s' % (
            cyc['rest'] / cyc['n'], cyc['casts'] / float(cyc['n']), cyc['floor'], cyc['n'], cyc['way'] / cyc['n'],
            fought / 60.0 * 60.0 / max(lefts, 1)))
    event('prey', '%s: %d fights, %.1f min in the fight of %.1f, out %d times, kee low %d %%, %d practices, %+d exp (%.0f/h in the fight; %s%s)' % (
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
