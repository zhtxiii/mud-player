#!/usr/bin/env python3
"""patch_grow_watch2.py - the watches of a prey that grows made fit for the night; the camp and the bouts
calibrated by what was measured on 2026-12-06.  2026-12-07 00:05.

    python3 -X utf8 bot/tools/patch_grow_watch2.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_grow_watch2.py           # writes bot/tx_run.py (a backup is made first)

Why: his skill grows only on the blows we DODGE (combatd.c: the NPC branch sits in the dodge arm, not
the parry arm) - 0.39 a second with the visitor, not 0.7 - so a level takes 35 min of fight at int 30
and 114 at int 10, and every further level longer; the first watch (100 min) would have cut a slow
ladder before its first pay.  And the ladder is worth its kee only above what the bouts pay.

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves
the file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.path.dirname(HERE), 'tx_run.py')
BACKUP = os.path.join(os.path.dirname(HERE), 'backups', 'tx_run.py.before-grow-watch2-20261207')


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the constants
    s = sub1(s, '''GROW_WATCH = 100 * 60        # prey that grows: this many seconds of fight with less than GROW_PAID experience mean
GROW_PAID = 100              # the growth does not work as read - out, and the room is left alone for six hours.
                             # (A blow of theirs that lands hard is +1 experience too, about 20 an hour with four:
                             # the count begins again only when the fight has really paid.)
''', '''GROW_FIRST = 150 * 60       # prey that grows: before its first pay this many seconds of fight ...
GROW_WATCH = 240 * 60       # ... and afterwards this many (a level of his takes 35 min of fight at int 30, 114 at
GROW_PAID = 100             # int 10, and longer at every level) ... with less than GROW_PAID of experience mean
                             # the growth does not work as read - out, and the room is left alone for six hours.
                             # (A blow of theirs that lands hard is +1 experience too, about 20 an hour with four:
                             # the count begins again only when the fight has really paid.)
GROW_SPAN, GROW_RATE = 4 * 3600, 900   # and the ladder must be worth its kee: from the first pay on, less than this
                             # an hour of fight over that much fight - out as well (the bouts brought 711-766 an
                             # hour on 2026-12-06 21:50-22:08, about 85 % of their time inside the bout: ≈ 880)
''')

    # 2. the watch
    s = sub1(s, '''                gw = R.setdefault('grow', {})
                cum = gw.get('off', 0.0) + run
                if 'exp' not in gw or st['exp'][0] - gw['exp'] >= GROW_PAID:      # the first reading begins a window
                    gw['exp'], gw['mark'] = st['exp'][0], cum
                gw['fought'] = cum - gw.get('mark', 0.0)
                if gw['fought'] >= GROW_WATCH:
                    log('prey: %s unpaid for %.0f min of the fight (%+d experience; experience %d, dodge power %d, his at first %d) - out' % (
                        label, gw['fought'] / 60.0, st['exp'][0] - gw.get('exp', st['exp'][0]), st['exp'][0],
                        powers(sk, st['exp'][0])[1], pt['A']))
                    prey_lost(pt['room'], 6.0)
                    result = 'lost'
                    break
''', '''                gw = R.setdefault('grow', {})
                cum = gw.get('off', 0.0) + run
                if 'exp' not in gw:                              # the first reading begins a window
                    gw.update(exp=st['exp'][0], mark=cum)
                if st['exp'][0] - gw['exp'] >= GROW_PAID:
                    gw['exp'], gw['mark'] = st['exp'][0], cum
                    if not gw.get('paid'):                      # the long window of the rate begins with the first pay
                        gw.update(paid=True, exp6=st['exp'][0], mark6=cum)
                gw['fought'] = cum - gw['mark']
                slow = False
                if gw.get('paid'):
                    gw['rate'] = (st['exp'][0] - gw['exp6']) * 3600.0 / max(cum - gw['mark6'], 1.0)
                    slow = cum - gw['mark6'] >= GROW_SPAN and gw['rate'] < GROW_RATE
                if gw['fought'] >= (GROW_WATCH if gw.get('paid') else GROW_FIRST) or slow:
                    log('prey: %s %s (%+d experience in %.0f min of the fight%s; experience %d, dodge power %d, his at first %d) - out' % (
                        label, 'too slow' if slow else 'unpaid', st['exp'][0] - gw['exp6' if slow else 'exp'],
                        (cum - gw['mark6']) / 60.0 if slow else gw['fought'] / 60.0,
                        '; %.0f an hour of the fight' % gw['rate'] if slow else '', st['exp'][0],
                        powers(sk, st['exp'][0])[1], pt['A']))
                    prey_lost(pt['room'], 6.0)
                    R['grow'] = {}                             # the next trial, in six hours, begins with a clean count
                    result = 'lost'
                    break
''')
    s = sub1(s, '''    if grow:                                      # the count of the unpaid fight goes on in the next block
        gw = R.setdefault('grow', {})
        gw['off'] = gw.get('off', 0.0) + fought
        unpaid = '; unpaid fight %.0f min' % (gw.get('fought', 0.0) / 60.0)
''', '''    if grow:                                      # the count of the unpaid fight goes on in the next block
        gw = R.setdefault('grow', {})
        gw['off'] = gw.get('off', 0.0) + fought
        unpaid = '; unpaid fight %.0f min' % (gw.get('fought', 0.0) / 60.0)
        if gw.get('paid'):                        # what the ladder has paid since its first pay, an hour of fight
            unpaid += ', %.0f/h of the fight since the first pay' % gw.get('rate', 0.0)
''')

    # 3. the model: his growth as read (dodged blows only); the camp as measured; the bouts as measured
    s = sub1(s, "             out='east', back='west', eat=True, minutes=30, grow=3500),",
             "             out='east', back='west', eat=True, minutes=30, grow=2000),")
    s = sub1(s, '''        dict(room='小兵营帐2', id='guard', name='小兵', names=('小兵', '老兵'), k=3, copies=3, A=42666, exp=40000,
             cor=20, hit=26, out='north', back='south', chain=True, eat=True, stop=0.22, minutes=30)]
''', '''        # Measured 22:12-23:06 on 2026-12-06: 1,162 an hour in the fight, 584 over the block (the kee stops take
        # half the time; the cor of these three is ≈ 41-47 of the 60 the model counts) - `calib` is 584 over
        # what the model said (1,223).  So calibrated it loses to the bouts (711-766 measured the same night),
        # and best_prey keeps away from it unless the bouts stop paying.
        dict(room='小兵营帐2', id='guard', name='小兵', names=('小兵', '老兵'), k=3, copies=3, A=42666, exp=40000,
             cor=20, hit=26, out='north', back='south', chain=True, eat=True, stop=0.22, minutes=30, calib=0.48)]
''')
    s = sub1(s, '''    rate = 3600.0 * r * D * 0.59 * duty
    if md >= pt['A']:
''', '''    rate = 3600.0 * r * D * 0.59 * duty * pt.get('calib', 1.0)   # calib: measured over model, where it was measured
    if md >= pt['A']:
''')
    s = sub1(s, '''    spar = max([spar_plan(pt, sk, st, c)[0] for pt in PARTNERS if pt['room'] not in R['bad_rooms']] or [0.0])
''', '''    # the bouts' model is low: 船夫 paid 711-766 an hour on 2026-12-06 21:50-22:08 where it said 488
    spar = SPAR_REAL * max([spar_plan(pt, sk, st, c)[0] for pt in PARTNERS if pt['room'] not in R['bad_rooms']] or [0.0])
''')
    s = sub1(s, '''def best_prey(sk, st, c):
''', '''SPAR_REAL = 1.5              # what the bouts really pay over what spar_plan says (measured once, 2026-12-06)


def best_prey(sk, st, c):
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
