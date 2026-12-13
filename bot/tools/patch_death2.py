#!/usr/bin/env python3
r"""patch_death2.py - after_death(): the ghost is brought back at once by the 小店 of the dead, not waited for.

    python3 -I bot/tools/patch_death2.py          (from anywhere; run once)

Why (2026-12-10 22:30, the duel lab, E record 十八.qq (18) e).  patch_death1 made after_death() wait for the body
to be alive again before it takes back what the corpse holds - 300 s at most - and the game brings a ghost back by
白无常, who stands in 鬼门关: five messages five seconds apart, then reincarnate() and 城隍庙 (d/death/npc/
wgargoyle.c).  But his death_stage() ends as soon as the ghost is not in his room (`!present(ob)`), and his chat
(15 in 100 heartbeats, one of three a random move) sends him out of 鬼门关; the sequence does not go on when he
comes back - only the ghost's walking into his room starts it again.  Six deaths in the lab up to 21:51: three
ghosts were back in half a minute, three waited the five minutes the corpse lasts, and the helmet, the boots and
the cloth were lost with it (armor 30, armor 0, and one "cannot reach 水烟阁正厅 (in 鬼门关)").  A ghost whose
keeper is the wizard helper stayed a ghost for eighteen minutes (22:07 - 22:25) - wgargoyle.c passes wizards over.

The 小店 of the dead (d/death/inn1.c) does the same by a command: there `ask <our id> about 回家` calls
reincarnate() and moves the body to /d/snow/temple.  The way from 鬼门关: north (酆都城门, where 黑无常 stands -
the same five messages for a user who stays, d/death/npc/bgargoyle.c; his valid_leave keeps a user from going
south again, north is free), north (鬼门大道2), west (小店).  So ghost_home() walks that way first, whatever the
two are doing; failing it, back to 酆都城门 and 黑无常 waited for (60 s); failing that, the old wait.

The corpse is only "a character" (what it wears can be taken off) in its first 120 s, and exists for 300 s: by the
小店 the body is back some 10 s after the blow instead of 26 s at best.

Applied to tx_run.py as it stood at 22:30 (md5 84e35e9f6cc698f50aa0ef70022ca78a); backup
backups/tx_run.py.before-death2-20261210.  Checked by tools/test_death_sim.py (cases A, A0, A1, K, L) through
tools/sim_isolated.py; then by real deaths in the lab (--after-death runs this very after_death()).
"""
import io
import os
import py_compile
import sys

BOT = sys.argv[1] if len(sys.argv) > 1 else '.'
PATH = os.path.join(BOT, 'tx_run.py')
s = io.open(PATH, encoding='utf-8').read()
n0 = len(s)

OLD_HEAD = '''def after_death(p, out):
    """What death leaves: the ghost is led back by 白无常 within half a minute (d/death),
    the mappings are gone, exp -10 %, each skill a level.  Everything we carried lies in the
    corpse where we fell: taken back first (salvage, patch_death1).  Recorded, then on."""
'''
NEW_HEAD = '''# (patch_death2, 2026-12-10) the dead's way back.  feature/damage.c die(): a user's ghost is put in 鬼门关.
# 白无常 there brings it back - five messages five seconds apart, then reincarnate() and a move to 城隍庙
# (1 kee, the effective values full) - and his sequence ends whenever he is not in the room: his chat sends him
# out, and only the ghost's walking into his room starts it again.  The 小店 of the dead (d/death/inn1.c) does it
# by a command: `ask <our id> about 回家`.
DEATH_ROOM = '鬼门关'                 # where die() puts a user's ghost (include/login.h DEATH_ROOM, d/death/gate.c)
DEATH_AREA = (('north', '酆都城门'), ('north', '鬼门大道2'), ('west', '小店'))   # the way to the 小店: the step, the room it leads to
GATE = '酆都城门'                     # 黑无常 stands there: the same five messages for a user who stays
TO_GATE = {DEATH_ROOM: ('north',), '鬼门大道2': ('south',), '小店': ('east', 'south')}   # back to 酆都城门
REVIVE_ROOM = '城隍庙'                 # where the dead come back to (include/login.h REVIVE_ROOM)
REVIVE_TRIES = 100                    # the old wait, 3 s each, when neither way brings the ghost back


def ghost_home(p, out):
    """A ghost out of 鬼门关 and back to life in 城隍庙 - by the 小店 of the dead at once (patch_death2).
    Why not 白无常, who was waited for before: he brings a ghost back in 25 s when he is in 鬼门关 and stays,
    but his chat (15 in 100 heartbeats, one of three a random move) sends him out, the sequence stops then and
    does not go on when he returns; in the duel lab three ghosts of six waited as long as the corpse lasts, and
    the helmet and the boots were lost with it.  The way: 鬼门关 -north- 酆都城门 -north- 鬼门大道2 -west- 小店,
    there `ask <our id> about 回家` (d/death/inn1.c: reincarnate(), a move to 城隍庙) - some ten seconds after
    the blow, whatever the two are doing.
    '小店': back that way.  GATE: that way failing, and 黑无常 brought us back (he is in 酆都城门 and does
    the same for a user who stays there; a user cannot go south from it - waited for 60 s at most).  False: the
    body was not in 鬼门关 (nothing sent), or neither worked - after_death() waits as before then."""
    room = p.room()                   # die() moves the ghost there in the heartbeat after the blow
    if room is None:
        time.sleep(2)
        room = p.room()
    if room != DEATH_ROOM:
        return False
    for step, title in DEATH_AREA:
        r = ask(p, step, 0.3, 1.5)
        out.extend(['', '> ' + step, r.strip()])
        room = p.room()
        if room != title:
            log('death: the ghost could not go %s to %s (in %s)' % (step, title, room))
            break
    else:
        cmd = 'ask %s about 回家' % txlib.CID
        r = ask(p, cmd, 0.5, 2.5)
        out.extend(['', '> ' + cmd, r.strip()])
        if p.room() == REVIVE_ROOM:
            log('death: back to life by the 小店')
            return '小店'
        log('death: the 小店 did not send us back: %r' % r.strip()[-80:])
    for step in TO_GATE.get(room, ()):     # 黑无常: his five messages bring a ghost back when he stays
        ask(p, step, 0.3, 1.5)
    if p.room() != GATE:
        log('death: not back to %s either (in %s)' % (GATE, p.room()))
        return False
    for _ in range(20):                # his 25 s, and room for a message that was late
        time.sleep(3)
        if p.room() == REVIVE_ROOM:
            log('death: back to life by 黑无常')
            return GATE
    log('death: 黑无常 is not in %s, or does not stay' % GATE)
    return False


def after_death(p, out):
    """What death leaves: the ghost comes back at once by the 小店 of the dead (ghost_home, patch_death2;
    failing that 黑无常 or 白无常, who take half a minute when they are there and stay), the mappings are
    gone, exp -10 %, each skill a level.  Everything we carried lies in the corpse where we fell: taken
    back first (salvage, patch_death1).  Recorded, then on."""
'''
assert s.count(OLD_HEAD) == 1, s.count(OLD_HEAD)
s = s.replace(OLD_HEAD, NEW_HEAD)

OLD_LOOP = '''    for _ in range(100):               # 白无常 takes 25 s; then one heal_up tick (5 .. 14 s) - the corpse
        time.sleep(3)                  # that wears our helmet and boots is only a character for two minutes
        st = hp(p)
        if st['kee'][0] > 2:
            break
'''
NEW_LOOP = '''    way = ghost_home(p, out)
    if way:
        st = hp(p)                     # back with 1 kee: enough to walk and to take things out of the corpse
    else:
        for _ in range(REVIVE_TRIES):  # neither way: 白无常 where we fell, if he is there and stays (25 s), and
            time.sleep(3)              # one heal_up tick (5 .. 14 s) more - the corpse that wears our helmet
            st = hp(p)                 # and boots is only a character for two minutes
            if st['kee'][0] > 2:
                break
'''
assert s.count(OLD_LOOP) == 1, s.count(OLD_LOOP)
s = s.replace(OLD_LOOP, NEW_LOOP)

with io.open(PATH, 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH, doraise=True)
print('patched tx_run.py (%d -> %d); it compiles' % (n0, len(s)))
