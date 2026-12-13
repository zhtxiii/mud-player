#!/usr/bin/env python3
r"""patch_duel_lab_corpse.py - the helper reads the room from inside before `update`; the hall is let go before
anything that waits.

    python3 -I bot/tools/patch_duel_lab_corpse.py          (from anywhere; run once)

Why (2026-12-10 22:00, the duel lab, E record 十八.qq (18) e).  Three things went wrong in the evening:

  * users() leaves out a body whose connection is gone, and ulist is users(): a character knocked out in the hall
    whose session ended over it (it could not quit) was not seen by the helper's check, the room was made anew over
    it, and the body stood in the VOID 最後乐园 (试剑己 21:32, 试剑甲 21:41; the next session found it there and
    crashed on "no route").  Now the helper goes into the room and `look`s: a body is listed whatever its
    connection, and so is a corpse or a skeleton - which holds what the dead one is coming back for.
  * the lab's "spare" handling dropped the armor that was WORN (`drop armor` takes the first it finds): from 21:02
    to 21:41 twenty bouts went in boots alone, with the helmet alone, or bare of both (the helper's reading of our
    dodge said so: 31 / 12 / 26 for 17).  The pieces are taken off before any is dropped and put on again, and no
    bout is fought (none counted) unless apply/armor reads 46 or more before the first bout of a session.
  * a body that is down after a lost bout is waited for (it comes round in 30 - 112 s, feature/damage.c) and walks
    out: the session no longer ends over it.
  * the hall's lock is let go before anything that waits (the ghost of a dead one, a body that is down): what
    still lies there the helper reads.  A death cost the other characters five minutes of the hall before.

Applied in place before this script was written (the script reproduces it on the file as it stood at 21:49,
md5 b37a657aa7cc8766e617a15a817fb442): backup backups/duel_lab.py.before-corpse-20261210.
"""
import io
import os
import py_compile
import sys

BOT = sys.argv[1] if len(sys.argv) > 1 else '.'
PATH = os.path.join(BOT, 'tools', 'duel_lab.py')
s = io.open(PATH, encoding='utf-8').read()
n0 = len(s)


def swap(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:90])
    s = s.replace(old, new)


Q = '"' * 3

swap(r"""WATCHED = ('xingchen',)                     # users() leaves out a body whose connection is gone (ulist does not show it:""",
     r"""TITLES = {'hall': '水烟阁正厅', 'storage': '兵器储藏室'}   # as `look` names the two rooms
HOLDERS = ('试剑', '顾星尘', '尸体', '骸骨', 'corpse', 'skeleton')   # what keeps the helper from making a room anew: a
                                           # lab character, the character being trained (a body whose connection is gone
                                           # too - `look` shows it where users() does not), a corpse or skeleton with what
                                           # the dead one is coming back for (2026-12-10 22:00)
WATCHED = ('xingchen',)                     # users() leaves out a body whose connection is gone (ulist does not show it:""")

swap("def do_refresh(X, p, req, cid, probe_him=True):\n    " + Q + "One request: the room made anew, nobody in it; for the hall then what he is (probe_him)." + Q + "\n",
     "def room_holds(X, p, target, title):\n"
     "    " + Q + "What of HOLDERS stands in the room `target`: the helper goes in, `look`s, and goes home.  The room not\n"
     "    read (its title missing): what users_in says, so that nothing is made anew on a reading that failed." + Q + "\n"
     "    X.ask(p, 'goto ' + target, 0.5, 2.5)\n"
     "    try:\n"
     "        t = X.ANSI.sub('', X.ask(p, 'look', 0.3, 2.0))\n"
     "    finally:\n"
     "        X.ask(p, 'goto /d/snow/temple', 0.5, 2.5)\n"
     "    found = [h for h in HOLDERS if h in t]\n"
     "    if title not in t:\n"
     "        found += users_in(X, p, REFRESHER, target)\n"
     "    return found\n"
     "\n"
     "\n"
     "def do_refresh(X, p, req, cid, probe_him=True):\n"
     "    " + Q + "One request: the room made anew, nobody (and no corpse) in it; for the hall then what he is (probe_him)." + Q + "\n")

swap(r"""    t_stop, inside = time.time() + 10, None        # no longer: who wants the room asks again (2026-12-10 21:15 - one
    while time.time() < t_stop and not X.stopped():  # character standing in 兵器储藏室 held the helper for four minutes)
        inside = users_in(X, p, cid, target)
        if not inside:
            break
        time.sleep(5)
    if inside:
        d['text'] = 'somebody is in the room: %s' % ', '.join(sorted(set(inside)))
        return d
""", r"""    inside = room_holds(X, p, target, TITLES[room])   # answered at once: who wants the room asks again (2026-12-10
    if inside:                                        # 21:15: waiting for a body to leave held the helper four minutes)
        d['text'] = 'in the room: %s' % ', '.join(sorted(set(inside)))
        return d
""")

swap(r"""                    for _ in range(12):                      # somebody standing in the hall: asked again, five seconds on
""", r"""                    for _ in range(72):                      # somebody, or a corpse, in the hall: asked again, five seconds
                                                            # on - a corpse lies five minutes, then what it held is loose
""")

swap(r"""                    if eff_after is None:                    # the body is down (unconscious: nothing is answered): it
                        X.log('lab: the body is down - waiting for it to come round (30 - 112 s, feature/damage.c)')
                        eff_after = come_round(X, p, time.time() + 240)
""", r"""                    if eff_after is None:                    # the body is down (unconscious: nothing is answered): it
                        X.log('lab: the body is down - waiting for it to come round (30 - 112 s, feature/damage.c)')
                        free_hall()                           # the helper reads the room before `update`: the body is safe
                        eff_after = come_round(X, p, time.time() + 240)
""")

swap(r"""                    if not leave_hall(X, T, p):
                        X.log('lab: cannot leave the hall - the session ends here')
                        break                         # the hall stays ours to the end of the session: freed there
                    hall_write(hall, last=time.time())
                    hall_release(hall)
                    hall = None
""", r"""                    if not leave_hall(X, T, p):
                        X.log('lab: cannot leave the hall - the session ends here')
                        break                         # the hall stays ours to the end of the session: freed there
                    free_hall()
""")

swap(r"""                        X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; '
                              'it is %s' % acc['name'])
                        X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
                        deaths += 1
                        hall_write(hall, last=time.time())
                        hall_release(hall)
                        hall = None
""", r"""                        free_hall()                           # the corpse lies there: the helper reads the room
                        X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; '
                              'it is %s' % acc['name'])
                        X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
                        deaths += 1
""")

swap(r"""        if pending:
            X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; it is %s'
                  % acc['name'])
            try:
                X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
""", r"""        free_hall()                             # before the wait for the ghost: the helper reads the room
        if pending:
            X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; it is %s'
                  % acc['name'])
            try:
                X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
""")

swap(r"""        txlib.write_record('R-实验室.txt', out)
        if hall is not None:                         # the session ended with the hall still ours (a death before
            hall_write(hall, last=time.time())       # after_death(), a body that would not come): free again
            hall_release(hall)
        os.remove(lock)                             # the session is over: the next may begin
""", r"""        txlib.write_record('R-实验室.txt', out)
        free_hall()
        os.remove(lock)                             # the session is over: the next may begin
""")

swap(r"""    hall = None                                   # the hall's lock while this character holds it (freed in the end)
    code = 0
""", r"""    hall = None                                   # the hall's lock while this character holds it (freed in the end)

    def free_hall():                               # let go as soon as nothing of ours needs the lock: what still lies
        nonlocal hall                              # there - a body that is down, a corpse - the helper reads (room_holds)
        if hall is not None:
            hall_write(hall, last=time.time())
            hall_release(hall)
            hall = None

    code = 0
""")

with io.open(PATH, 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH, doraise=True)
print('patched tools/duel_lab.py (%d -> %d); it compiles' % (n0, len(s)))
