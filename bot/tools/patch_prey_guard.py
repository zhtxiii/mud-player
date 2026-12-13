#!/usr/bin/env python3
"""patch_prey_guard.py - the room of prey is entered rested; the fishers are not listed.  2026-12-07 05:30.

    python3 -X utf8 bot/tools/patch_prey_guard.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_prey_guard.py           # writes bot/tx_run.py (a backup first)

1. The prey remembers us and sets on us as we enter the room (「可恶，又是你！」).  On 2026-12-07 at 05:17:50
   the body came back from a lesson and two practices with 51 of 175 kee and 38 of 160 gin; the game's
   own wimpy (a quarter of kee, gin or sen) made it flee at the door of 瓜棚 at once, and again when the
   loop brought it back - at a kee where one blow would have knocked it out.  From now on the way into
   the room begins in the room next door (the new `recover` of a prey: where the kee was fetched all
   along), and it is entered only with prey_back of the kee and PREY_GIN (40 %) of the gin; rest() waits
   for the gin as well.

2. 渔夫 x3 of 玉螺湖畔 is not listed: its one trial (05:11-05:12) lasted 0.7 minutes and took the kee
   from 145 to 53; there is no measured rate to model it by.  The note stays for the day it is measured.

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves the
file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-prey-guard-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, "             out='east', back='west', eat=True, minutes=30, grow=15),   # the room to recover in (曲桥5: two 书生, peaceful) and the way back\n",
             "             out='east', back='west', recover='曲桥5', eat=True, minutes=30, grow=15),   # recover: the room next door\n             # (曲桥5: two 书生, peaceful), where the way in begins (2026-12-07)\n")
    s = sub1(s, "             cor=20, hit=26, out='north', back='south', chain=True, eat=True, stop=0.22, minutes=30, calib=0.48),\n",
             "             cor=20, hit=26, out='north', back='south', recover='军营入口', chain=True, eat=True, stop=0.22, minutes=30,\n             calib=0.48),\n")
    s = sub1(s, "        dict(room='瓜棚', id='meloner', name='瓜农', k=3, copies=3, A=29333, exp=8000, cor=26, hit=29,\n             out='northwest', back='southeast', chain=True, eat=True, minutes=30),\n",
             "        dict(room='瓜棚', id='meloner', name='瓜农', k=3, copies=3, A=29333, exp=8000, cor=26, hit=29,\n             out='northwest', back='southeast', recover='青石小路6', chain=True, eat=True, minutes=30)]\n")
    s = sub1(s, """        # less the 72 of dodge 30).  The way and the fight were measured: see the record.
""", """        # less the 72 of dodge 30).  Measured 2026-12-07 05:00-05:10: 27 fights, 7.7 min in the fight of
        # 10.0, +273 (2,124 an hour in the fight, 1,638 over the block); of 499 blows 47.5 % dodged, 42.1 %
        # turned aside, 10.4 % landed.  Its greeting ("要不要买个西瓜") is all the chat does.
""")
    i = s.index("        # 玉螺湖畔 (d/village/lakeside.c), two rooms on through 青石小路6: three 渔夫 (npc/fisher.c): int, cor\n")
    j = s.index("             out='east', back='west', chain=True, eat=True, minutes=30, calib=0.79)]\n")
    s = s[:i] + """        # 玉螺湖畔 (d/village/lakeside.c), two rooms on through 青石小路6, holds three 渔夫 (npc/fisher.c): int, cor
        # and str drawn 10..30 when the body is made, unarmed 120 without an art, exp 20,000: attack power
        # 92,000, so it would pay to 91,928 experience.  NOT LISTED (2026-12-07 05:12): its one trial
        # (`--test prey 6 渔夫`) lasted 0.7 minutes and took the kee from 145 to 53 - a quarter to a half of
        # their blows get through and each takes up to 30 -, and nothing else was measured.  To be measured
        # with `--test prey 10 渔夫` when its line comes (about 44,000 experience) before it is listed again.
""" + s[j + len("             out='east', back='west', chain=True, eat=True, minutes=30, calib=0.79)]\n"):]
    assert s.count('calib=0.79)]') == 0 and "dict(room='玉螺湖畔'" not in s
    s = sub1(s, """PREY_ARMOR = 46              # the boots and the helmet (R['armor']): a kill fight wounds with every blow that
                             # lands (do_attack: random(damage) > apply/armor), his are 19 at most
""", """PREY_ARMOR = 46              # the boots and the helmet (R['armor']): a kill fight wounds with every blow that
                             # lands (do_attack: random(damage) > apply/armor), his are 19 at most
PREY_GIN = 0.40                # the room of prey is entered with prey_back of the kee and this share of the gin, never
                             # with less: the body flees from a fight at a quarter of either (env/wimpy, std/char.c
                             # heart_beat).  2026-12-07 05:18: back from a lesson with 51 of 175 kee and 38 of 160
                             # gin it was made to flee at the door of 瓜棚, twice, between two blows.
""")
    s = sub1(s, """    if pt.get('chain'):
        beyond(p, c)
    if p.room() != pt['room'] and not go_to(p, pt['room']):
        prey_lost(pt['room'])
        return 'lost'
    T.shield_stance(p, sk)
""", """    if pt.get('chain'):
        beyond(p, c)
    # the way in begins next door (2026-12-07 05:18): the prey remembers us and sets on us as we enter
    if p.room() != pt['room'] and pt.get('recover') and p.room() != pt['recover'] \\
            and not go_to(p, pt['recover']):
        prey_lost(pt['room'])
        return 'lost'
    T.shield_stance(p, sk)
""")
    s = sub1(s, """        \"\"\"The kee back next door, by heal_up and `exert recover`, until prey_back or the deadline.  A body
""", """        \"\"\"The kee back next door, by heal_up and `exert recover`, until prey_back and PREY_GIN of the gin,
        or the deadline.  A body
""")
    s = sub1(s, """            if st['kee'][0] >= c['prey_back'] * eff / 100.0:
                return True
            if c['recover'] and st.get('force') and st['force'][0] >= 20:
""", """            if st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                return True                             # the gin as well: the body flees from a fight at a quarter of it
            if c['recover'] and st.get('force') and st['force'][0] >= 20:
""")
    s = sub1(s, """    def start_many():
        \"\"\"k bodies at once: "kill guard 1", "kill guard 2", ... - the numbers follow the order of the room.
""", """    def rested():
        \"\"\"Whether the room of the prey may be entered: the kee at prey_back, the gin at PREY_GIN.\"\"\"
        st = hp(p)
        T.kee_now(st)
        return st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]

    def start_many():
        \"\"\"k bodies at once: "kill guard 1", "kill guard 2", ... - the numbers follow the order of the room.
""")
    s = sub1(s, """            if here != pt['room']:                # fled by the body's own wimpy, or moved otherwise
                log('prey: not in %s but %s (kee %d) - back' % (pt['room'], here, st['kee'][0]))
""", """            if here != pt['room']:                # fled by the body's own wimpy, or moved otherwise
                if lefts or fought:                   # (not at the start, when the way in begins next door)
                    log('prey: not in %s but %s (kee %d) - back' % (pt['room'], here, st['kee'][0]))
""")
    s = sub1(s, """        if not active:
            if p.room() != pt['room'] and not go_to(p, pt['room']):
                prey_lost(pt['room'])
                result = 'lost'
                break
            forget_events()                         # nothing of the way back counts as an attack
""", """        if not active:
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
                prey_lost(pt['room'])
                result = 'lost'
                break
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
