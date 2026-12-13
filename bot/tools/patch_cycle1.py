#!/usr/bin/env python3
"""patch_cycle1.py - less time outside the room of the prey between two stays.  2026-12-07 20:55.

    python3 -X utf8 bot/tools/patch_cycle1.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle1.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.w): with the 渔夫 a stay in the room lasts about 40 seconds (23 % of their blows land, the kee
runs out), and the log of 46 stays showed about 14 seconds outside for each: about seven of recovering (two or
three `exert recover` and a wait for inner strength) and about seven of pure overhead - a look after the step
out, two looks on the way back, an hp that repeated what rest() had just read, a look before every kill, 1.5
seconds of waiting after a leave, sleeps of five seconds where the inner strength was short.  Cut to about
five seconds in all:
  * leave() reads the room out of the answer to the step itself (the room header is in it) and looks only when
    the step did not lead anywhere; it waits half a second instead of one and a half;
  * rest() sleeps 2.5 seconds when the inner strength is short, not five;
  * after the stop for the kee the way back in is begun at once: rest() ended with a reading of its own and the
    body has not moved since, so the room is not looked at four times and nothing is read twice;
  * start_many looks at the room before the second kill (that is where the body fled on 2026-12-07 08:43) and
    whenever the last kill was not answered by the prey - not before every kill.
Nothing of the safety changes: a kill is still never sent on without the room having been seen, the line is
still lowered only once the body is seen (or read) to be out, the room is still entered with prey_back of the kee.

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
STAMP = 'before-cycle1-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    armed = [False]                    # the line stands at c['wimpy']: the session start set it so
""", """    armed = [False]                    # the line stands at c['wimpy']: the session start set it so
    fresh = [False]                    # rest() has just ended with a reading of its own and the body has not moved since
""")
    s = sub1(s, """        nonlocal active, t_act, lefts, fought
        for _ in range(3):
            ask(p, pt['out'], 0.3, 1.5)
            if p.room() != pt['room']:
                break
            time.sleep(1.0)
        if t_act is not None:
            fought += time.time() - t_act
            t_act = None
        active = False
        lefts += 1
        where = p.room()
        out = where != pt['room']                # (None: counted as out, as before)
        if where is not None and out:            # outside the room of the prey the line is the road's
            line_to(False)
        time.sleep(1.5)                           # its enemy list is cleaned in its next heartbeats
        return out
""", """        nonlocal active, t_act, lefts, fought
        where = None
        for _ in range(3):
            # the header of the room the step led to is in the answer itself; a look for it cost half a
            # second a stay (2026-12-07 20:40).  A step that led nowhere has no header in its answer: looked
            r = ask(p, pt['out'], 0.3, 1.5)
            m = re.search(r'▲\\s*(\\S+)', r)
            where = m.group(1) if m else p.room()
            if where != pt['room']:
                break
            time.sleep(1.0)
        if t_act is not None:
            fought += time.time() - t_act
            t_act = None
        active = False
        lefts += 1
        out = where != pt['room']                # (None: counted as out, as before)
        if where is not None and out:            # outside the room of the prey the line is the road's
            line_to(False)
        time.sleep(0.5)                           # its enemy list is cleaned in its next heartbeats
        return out
""")
    s = sub1(s, """            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
            else:
                time.sleep(5)
        return False
""", """            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                ask(p, 'exert recover', 0.2, 1.0)
            else:
                time.sleep(2.5)                  # was five: the inner strength grows about one a second, a long
        return False                            # sleep overshot the moment of the next recover
""")
    s = sub1(s, """        started, r, gone = 0, '', False
        for i in range(1, k + 1):
            if started and p.room() != pt['room']:
""", """        started, r, gone = 0, '', False
        for i in range(1, k + 1):
            # looked at before the second kill - that is where the body fled on 2026-12-07 08:43 - and whenever
            # the last kill was not answered by the prey; before every kill it cost a look of half a second
            if started and (i == 2 or '喝道' not in r) and p.room() != pt['room']:
""")
    s = sub1(s, """                log('prey: kee %d, food %d - out to recover' % (st['kee'][0], st['food'][0] if st.get('food') else -1))
                if not rest():
                    break
""", """                log('prey: kee %d, food %d - out to recover' % (st['kee'][0], st['food'][0] if st.get('food') else -1))
                if not rest():
                    break
                fresh[0] = True                 # its last line was an hp with kee and gin up to the marks
""")
    s = sub1(s, """        if not active:
            if p.room() != pt['room'] and pt.get('recover') and p.room() != pt['recover'] \\
                    and not go_to(p, pt['recover']):
                prey_lost(pt['room'])              # fled into another room: the way in begins next door all the same
                result = 'lost'
                break
            if p.room() != pt['room'] and not rested():
                if not rest():
                    break                          # the deadline, or the STOP file: not into the room unrested
                log('prey: rested next door before going in (kee %d)' % T.kee_now())
            if p.room() != pt['room'] and not go_to(p, pt['room']):
""", """        if not active:
            if fresh[0]:
                # the stop for the kee is over and rest() has just read kee and gin: the body has not moved
                # since, so the room is not looked at four times and nothing is read twice on the way back
                # (2026-12-07 20:40: of the fourteen seconds a stay took outside, about seven were such)
                fresh[0] = False
                here = 'out'                     # not the room of the prey (leave() made sure of that)
            else:
                here = p.room()
                if here != pt['room'] and pt.get('recover') and here != pt['recover'] and not go_to(p, pt['recover']):
                    prey_lost(pt['room'])          # fled into another room: the way in begins next door all the same
                    result = 'lost'
                    break
                if here != pt['room'] and not rested():
                    if not rest():
                        break                      # the deadline, or the STOP file: not into the room unrested
                    log('prey: rested next door before going in (kee %d)' % T.kee_now())
            if here != pt['room'] and not go_to(p, pt['room']):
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
