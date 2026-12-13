#!/usr/bin/env python3
"""patch_grow_prey.py - prey that grows (the four visitors of 曲桥3 at once), and the dodge the armor takes; 2026-12-06 night.

    python3 -X utf8 bot/tools/patch_grow_prey.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_grow_prey.py           # writes bot/tx_run.py (a backup is made first)

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves
the file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.path.dirname(HERE), 'tx_run.py')
BACKUP = os.path.join(os.path.dirname(HERE), 'backups', 'tx_run.py.before-grow-prey-20261206')


def sub1(s, old, new, regex=False):
    if regex:
        s2, n = re.subn(old, new, s, flags=re.M)
    else:
        n = s.count(old)
        s2 = s.replace(old, new)
    assert n == 1, (n, old[:70])
    return s2


def patch(s):
    # 1. powers(): the dodge the armor takes
    s = sub1(s, '''def powers(sk, E):
    """(attack power with the sword, dodge power, parry power with a weapon in hand)."""
''', '''def dodge_apply():
    """apply/dodge of the armor worn (found 2026-12-06 22:30).  The helmet of 紫铜战盔 carries armor_prop/dodge
    -8 and the boots of 象皮战靴 +5 (d/city/npc/obj/armor1.c, xiang_boot.c); wear() adds every armor_prop
    into apply (feature/equip.c) and query_skill counts apply/dodge (feature/skill.c).  With both on the
    dodge level of the fight is dodge/2 - 3: 11, not 14, at dodge 29 - the power 400, not 900.  That was
    the visitor paying up to 22,890 where the model, counting 900, put the end at 22,300."""
    return -3 if R.get('armor', 1) >= 46 else 0


def powers(sk, E):
    """(attack power with the sword, dodge power, parry power with a weapon in hand)."""
''')
    s = sub1(s, "    md = E + cube(lv(sk, 'dodge') // 2)\n",
             "    md = E + cube(max(0, lv(sk, 'dodge') // 2 + dodge_apply()))\n")

    # 2. the visitor: the comment and the entry
    s = sub1(s, r"# A of the visitor: the first reading of the file \(exp 5,000 \+ 38\^3/3 = 23,290\) put the end of its pay at\n"
             r"# experience 22,390 [\s\S]*?"
             r"out='east', back='west'\),       # the room to recover in \(曲桥5: two 书生, peaceful\) and the way back\n",
             '''# The visitor (E record 十五 and 十八).  His attack power is what the file says: exp 5,000 + 38^3/3 = 23,290
# (unarmed 76 without an art, so the level is 38).  The first model put the end of his pay at 22,390
# because it gave our dodge power the level dodge/2 = 14; the armor takes 3 off that (dodge_apply), so it
# is experience + 400 and the end was 22,890 - the fight paid 1,510 an hour up to 22,761 on 2026-12-06
# 21:33-21:50, as it should.
# Past that line combatd.c do_attack turns the fight around: an NPC that fails to hit while HIS attack
# power is below our dodge power gains experience, and his attack skill grows with every blow of his we
# turn aside (improve_skill(unarmed, random(int)); a level of the base skill every 77^2 = 5,900 points,
# two of them are +1 of the level in his attack power = about +1,500: half an hour at int 20, an hour at
# int 10 - int is drawn 10..30 when the body is made).  While he is below our line nothing is paid; once
# he is above it again, every blow turned aside is paid until our experience has climbed his gain, and
# then he grows again.  So all four of 曲桥3 are set on at once (k): they grow side by side in the unpaid
# time, and the paid time pays four fights.  `grow` is what his attack power gains an hour of fight, in
# experience of ours; prey_plan makes the steady state of the two.  The game's own rule for NPCs at
# work: nothing in the mudlib is changed, the client only sends `kill visitor N`.
# He is the lightest prey there is (str 20: 10 .. 19 a blow), so the kee lasts longest here; with four
# it still runs out, hence the stops next door with a bite (eat), as with the camp.
PREY = [dict(room='曲桥3', id='visitor', name='游客', copies=4, k=4, A=23290, exp=5000, cor=50, hit=19,
             out='east', back='west', eat=True, minutes=30, grow=3500),   # the room to recover in (曲桥5: two 书生, peaceful) and the way back
''', regex=True)

    # 3. the watch of a prey that grows
    s = sub1(s, '''                             # the model has been wrong once, see A of the visitor); the sim shortens the seconds
''', '''                             # the model has been wrong once, see A of the visitor); the sim shortens the seconds.
                             # Not for prey that grows: its fight is unpaid by design for a time.
GROW_WATCH = 100 * 60        # prey that grows: this many seconds of fight without one point of experience mean
                             # the growth does not work as read - out, and the room is left alone for six hours
''')

    # 4. prey_plan(): k bodies may strike more than once a second; the steady state of a prey that grows
    s = sub1(s, '''    E = st['exp'][0]
    ap, md, pp = powers(sk, E)
    if md >= pt['A']:
        return 0.0, 0.0, 0.0
    D = defence(pt['A'], md, pp, bare=True)
    r = min(1.0, pt.get('k', 1) * pt['cor'] / 66.0)   # his blows a second: k bodies at once (cor over 3 x our cps)
''', '''    E = st['exp'][0]
    ap, md, pp = powers(sk, E)
    grow = pt.get('grow')
    if md >= pt['A'] and not grow:
        return 0.0, 0.0, 0.0
    # a prey that grows is paid again from a little above our dodge power: that is his power there
    D = defence(md if md >= pt['A'] else pt['A'], md, pp, bare=True)
    k = pt.get('k', 1)
    r = min(float(k), k * pt['cor'] / 66.0)           # his blows a second: k bodies at once (cor over 3 x our cps)
''')
    s = sub1(s, '''    if duty >= 1.0 and pt.get('stop'):            # that share of the time (the stops next door make room for it);
        duty = 1.0 - pt['stop']                   # enough over the hour: what the stops cost is `stop`
    return 3600.0 * r * D * 0.59 * duty, need, have
''', '''    if duty >= 1.0 and pt.get('stop'):            # that share of the time (the stops next door make room for it);
        duty = 1.0 - pt['stop']                   # enough over the hour: what the stops cost is `stop`
    rate = 3600.0 * r * D * 0.59 * duty
    if md >= pt['A']:
        # the steady state of a prey that grows: the paid time climbs his gain at `rate` an hour of fight,
        # the unpaid time makes it at `grow` - f x rate = (1 - f) x grow
        rate = rate * grow / (rate + grow)
    return rate, need, have
''')

    # 5. _prey_fight(): the watches
    s = sub1(s, '''    nofood = False                                 # a bite was not to be had (no bun carried): not tried again
''', '''    nofood = False                                 # a bite was not to be had (no bun carried): not tried again
    grow = pt.get('grow')                          # a prey that grows is unpaid by design: watched by GROW_WATCH
''')
    s = sub1(s, '''            if model > 0 and run >= PAY_WATCH[0] and (st['exp'][0] - exp0) * 3600.0 / run < PAY_WATCH[1] * model:
''', '''            if grow:
                # not unpaid for good: the seconds of fight since the last point of experience, counted over
                # the blocks (R['grow']); every point of experience begins the count again
                gw = R.setdefault('grow', {})
                if gw.get('exp') != st['exp'][0]:
                    gw['exp'] = st['exp'][0]
                    gw['base'] = 0.0
                gw['fought'] = gw.get('base', 0.0) + run
                if gw['fought'] >= GROW_WATCH:
                    log('prey: %s unpaid for %.0f min of the fight (experience %d, dodge power %d, his at first %d) - out' % (
                        label, gw['fought'] / 60.0, st['exp'][0], powers(sk, st['exp'][0])[1], pt['A']))
                    prey_lost(pt['room'], 6.0)
                    result = 'lost'
                    break
            if model > 0 and not grow and run >= PAY_WATCH[0] \\
                    and (st['exp'][0] - exp0) * 3600.0 / run < PAY_WATCH[1] * model:
''')
    s = sub1(s, '''    st = hp(p)
    mins = (time.time() - t_block) / 60.0
    event('prey', '%s: %d fights, %.1f min in the fight of %.1f, out %d times, kee low %d %%, %d practices, %+d exp (%.0f/h in the fight; %s)' % (
        label, fights, fought / 60.0, mins, lefts, low, practised, max(0, st['exp'][0] - exp0),
        (st['exp'][0] - exp0) * 3600.0 / max(fought, 1.0), result))
''', '''    st = hp(p)
    mins = (time.time() - t_block) / 60.0
    unpaid = ''
    if grow:                                      # the count of the unpaid fight goes on in the next block
        R['grow']['base'] = R['grow'].get('fought', 0.0)
        unpaid = '; unpaid fight %.0f min' % (R['grow']['base'] / 60.0)
    event('prey', '%s: %d fights, %.1f min in the fight of %.1f, out %d times, kee low %d %%, %d practices, %+d exp (%.0f/h in the fight; %s%s)' % (
        label, fights, fought / 60.0, mins, lefts, low, practised, max(0, st['exp'][0] - exp0),
        (st['exp'][0] - exp0) * 3600.0 / max(fought, 1.0), result, unpaid))
''')
    return s


def main(argv):
    dry = '--dry' in argv
    old = io.open(TARGET, encoding='utf-8').read()
    new = patch(old)
    diff = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'tx_run.py', 'tx_run.py (patched)', n=1))
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.write(''.join(diff))
        return 0
    assert os.path.exists(BACKUP) is False or io.open(BACKUP, encoding='utf-8').read() == old, 'the backup is not this version'
    if not os.path.exists(BACKUP):
        shutil.copy2(TARGET, BACKUP)
    io.open(TARGET, 'w', encoding='utf-8').write(new)
    print('patched %s (%d -> %d lines); backup %s' % (TARGET, old.count('\n'), new.count('\n'), BACKUP))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
