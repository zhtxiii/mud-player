#!/usr/bin/env python3
"""patch_ladder5.py - no kill outside the room of the prey; the body's flee line there only.  2026-12-07 09:40.

    python3 -X utf8 bot/tools/patch_ladder5.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_ladder5.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.t): an NPC remembers a killer by name for good - feature/attack.c keeps the ids in
`killer`, nothing cleans them but the NPC's own death - and sets on us whenever we enter its room
(init: is_killing).  On 2026-12-07 08:43 and 08:44 the body fled the tent at its first beat (the gin
stood below the line then), and the two kills still queued in start_many were carried out at the camp's
gate, where two soldiers called 小兵 stand: they have attacked us on sight since.  Their blade has no
art, so nothing of it strikes (do_attack: no actions) - but every stay at the gate is a fight now, and
the flee line of the prey (50 %) held there too: a body below it is thrown out of any of the four
exits at random (go.c do_flee).  Once the body came to the gate at a third of its gin and was thrown
east.  So:
  * start_many looks at the room before every kill after the first, and stops when the body is gone;
  * the line is the prey's inside the room of the prey only, and the road's (wimpy) everywhere else -
    raised when the room is entered, and lowered as soon as the body is seen to be out (a leave can
    fail, a flee can fail: the line never drops while the blows may still fall);
  * the minutes of a fight that ended in a flee are counted where the flee is seen (they were dropped
    whenever the next start came before the next reading: 99 fights of a block showed 9 minutes in the
    fight instead of about seventeen).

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
STAMP = 'before-ladder5-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    # the body leaves by itself at this share of kee, sen or gin: the entry's line, or prey_wimpy
    ask(p, 'set wimpy %d' % pt.get('wimpy', c.get('prey_wimpy', 50)), 0.2, 1.0)
    try:
""", """    # the body leaves by itself at this share of kee, sen or gin: the entry's line, or prey_wimpy - in
    # the room of the prey only (line_to in _prey_fight, 2026-12-07 09:40)
    try:
""")
    s = sub1(s, """    keep = pt.get('keep', c['prey_keep'])          # percent of the kee the room is left at
""", """    keep = pt.get('keep', c['prey_keep'])          # percent of the kee the room is left at
    line = pt.get('wimpy', c.get('prey_wimpy', 50))   # the body's own flee line in the room of the prey
    armed = [False]                    # the line stands at c['wimpy']: the session start set it so

    def line_to(in_room):
        \"\"\"The body's flee line: `line` in the room of the prey only, c['wimpy'] everywhere else.  The line
        is what keeps a burst of blows from knocking the body out - but a flee goes out of ANY exit at
        random (go.c do_flee), and the room of the prey is the one room whose exit is ours.  (2026-12-07:
        the soldiers at the camp's gate remember us as killers since two queued kills fell on them there,
        so every stay at the gate is a fight - with the prey's line a body below it was thrown out of
        one of the four exits.)\"\"\"
        if armed[0] != in_room:
            ask(p, 'set wimpy %d' % (line if in_room else c['wimpy']), 0.2, 1.0)
            armed[0] = in_room

    def line_down():
        \"\"\"The road's line again - only once the body is SEEN to be out of the room of the prey: a leave
        can fail and a flee can fail (busy), and then the blows still fall.\"\"\"
        where = p.room()                          # None (no room header in the look): not known to be out
        if where is not None and where != pt['room']:
            line_to(False)

""")
    s = sub1(s, """        active = False
        lefts += 1
        time.sleep(1.5)                           # its enemy list is cleaned in its next heartbeats
        return p.room() != pt['room']
""", """        active = False
        lefts += 1
        where = p.room()
        out = where != pt['room']                # (None: counted as out, as before)
        if where is not None and out:            # outside the room of the prey the line is the road's
            line_to(False)
        time.sleep(1.5)                           # its enemy list is cleaned in its next heartbeats
        return out
""")
    s = sub1(s, """        started, r = 0, ''
        for i in range(1, k + 1):
            r = ask(p, 'kill %s %d' % (pt['id'], i), 0.15, 0.6)
""", """        started, r, gone = 0, '', False
        for i in range(1, k + 1):
            if started and p.room() != pt['room']:
                # the body fled between two kills (2026-12-07 08:43: the gin below the line at the first
                # beat, and the kills still queued fell on the soldiers at the camp's gate, who remember
                # a killer by name for good - feature/attack.c): the rest would fall on whoever is there
                gone = True
                break
            r = ask(p, 'kill %s %d' % (pt['id'], i), 0.15, 0.6)
""")
    s = sub1(s, """        fights += started
        fails = 0
        active, t_act = True, time.time()
        if started < k:
""", """        fights += started
        fails = 0
        if gone:
            log('prey: the body left %s between the kills (%d of %d %s set on us) - back' % (
                pt['room'], started, k, pt['name']))
            return True                 # not active: the loop sees where the body is and begins next door
        active, t_act = True, time.time()
        if started < k:
""")
    s = sub1(s, """        if w == 'fled':
            log('prey: %s fled' % label)
            active = False
""", """        if w == 'fled':
            log('prey: %s fled' % label)
            if t_act is not None:
                # the fight is over here and now: the next start may come before the next reading below,
                # which was the only place that counted the time of a fled fight (2026-12-07: 99 fights
                # of a block showed 9 minutes instead of about seventeen)
                fought += time.time() - t_act
                t_act = None
            active = False
            line_down()                # at once (once the body is seen to be out): it is at any share of its kee
""")
    s = sub1(s, """            if here != pt['room']:                # fled by the body's own wimpy, or moved otherwise
""", """            if here is not None:                 # a look without a room header leaves the line where it is
                line_to(here == pt['room'])       # the prey's line in its room only
            if here != pt['room']:                # fled by the body's own wimpy, or moved otherwise
""")
    s = sub1(s, """            if p.room() != pt['room'] and not go_to(p, pt['room']):
                prey_lost(pt['room'])
                result = 'lost'
                break
            forget_events()                         # nothing of the way back counts as an attack
""", """            if p.room() != pt['room'] and not go_to(p, pt['room']):
                prey_lost(pt['room'])
                result = 'lost'
                break
            line_to(True)                           # the prey's line from here to the door
            forget_events()                         # nothing of the way back counts as an attack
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
