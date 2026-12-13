#!/usr/bin/env python3
r"""patch_cycle10b.py - a second exercise round in every bag leg: between two bouts, wherever the gin allows one.

    python3 -X utf8 bot/tools/patch_cycle10b.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle10b.py           # writes bot/tx_run.py (a backup first)

Why (2026-12-10 10:30, E record 十八.qq (1)): heal_up gives kee con/3 + CURRENT POOL/10 a tick (feature/damage.c:198),
so during a bag leg - where nobody takes kee - the kee is whole again a minute after the leg began and
everything it heals after that is lost.  Up to cycle9h there was one exercise round a leg (where the leg
ended), 11-12 a 45 min round, about 250-290 points of inner strength an hour.  `exercise` asks for 70 % of
the gin (cmds/std/exercise.c); in a leg the gin is below that for its first two thirds (the lessons took it)
and comes up to it about 40 seconds before the leg ends at 80 % (shuttle_gin).  So from exercise_gin (72) on,
a round is made between two bouts as well whenever the tracked kee is spare - a second one in every leg,
about 240 points more an hour, for nothing: the leg is cut by the gin, not by the bouts.
The bag has just been left a bout: a heartbeat is waited for its enemy list to be cleaned; an answer that is
not an exercise is counted, three and the between-bout rounds of this leg are over (the one where the leg
ends is not touched).  The refusal branch's round asks for the same share (was a fixed 75).
On top of patch_cycle10 (2026-12-10); works with its keys off.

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
STAMP = 'before-cycle10b-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the key
    s = sub1(s, r'''                             # tried again after this many minutes
''', r'''                             # tried again after this many minutes
    exercise_gin=72,         # hot (patch_cycle10b, 2026-12-10): the share of the gin (percent) an exercise round between two
                             # bouts with a bag, or in a refusal gap, asks for - exercise.c asks for 70; the round where a
                             # shuttle leg ends keeps 75.  The gin is below it for the first two thirds of a leg (the lessons
                             # took it): from here on the kee that healed since goes into the inner strength as well
''')
    # 2. exercise_round: the gin's floor is the caller's
    s = sub1(s, r'''def exercise_round(p, sk, st, c):
''', r'''def exercise_round(p, sk, st, c, gin=75):
''')
    s = sub1(s, r'''    every stance (tx_sched.map_force)."""
    if not exercise_wanted(sk, st, c) or not st.get('kee') \
''', r'''    every stance (tx_sched.map_force).  `gin`: the share of the gin the caller allows (75; 72 between two bouts
    with a bag, patch_cycle10b - exercise.c asks for 70)."""
    if not exercise_wanted(sk, st, c) or not st.get('kee') \
''')
    s = sub1(s, r'''    if spare < 60 or st['sen'][2] < 75 or st['gin'][2] < 75:
        return False
    k = int(min(spare, 250))
    t = ask(p, 'exercise %d' % k, 0.4, 3.0)
    if '坐下来' not in t:                         # only a done exercise begins with 你坐下来运气用功
        log('exercise -> %r' % t.strip()[-80:])
''', r'''    if spare < 60 or st['sen'][2] < 75 or st['gin'][2] < gin:
        return False
    k = int(min(spare, 250))
    t = ask(p, 'exercise %d' % k, 0.4, 3.0)
    if '坐下来' not in t:                         # only a done exercise begins with 你坐下来运气用功
        log('exercise -> %r' % t.strip()[-80:])
''')
    # 3. bag_fight: the count of failed rounds; the refusal gap at the same share; a round between two bouts
    s = sub1(s, r'''    active, t_probe, t_maint, t_practice = False, 0.0, 0.0, 0.0

    def ended(w):
''', r'''    active, t_probe, t_maint, t_practice = False, 0.0, 0.0, 0.0
    ex_fail = [0]                                   # rounds between two bouts that were not exercises: three end them for this leg

    def ended(w):
''')
    s = sub1(s, r'''            may = exercise_wanted(sk, st, c) and len(st.get('gin') or ()) >= 3 and st['gin'][2] >= 75
''', r'''            may = exercise_wanted(sk, st, c) and len(st.get('gin') or ()) >= 3 and st['gin'][2] >= c.get('exercise_gin', 72)
''')
    s = sub1(s, r'''                if exercise_round(p, sk, d, c):
                    continue
            time.sleep(4)
            continue
''', r'''                if exercise_round(p, sk, d, c, gin=c.get('exercise_gin', 72)):
                    continue
            time.sleep(4)
            continue
''')
    s = sub1(s, r'''        r = ask(p, 'fight %s' % v['id'], 0.1, 0.5)
        if '加油' in r:                              # still going from before
''', r'''        if ex_fail[0] < 3 and exercise_wanted(sk, st, c) and len(st.get('gin') or ()) >= 3 \
                and st['gin'][2] >= c.get('exercise_gin', 72) and t - t_maint <= 12 \
                and T.kee_now() - max(45, 0.40 * (st['kee'][1] or 1)) >= 60:
            # between two bouts, wherever the gin allows an exercise (patch_cycle10b): the kee heals the whole leg and
            # one round a leg left most of it unused.  The reading is at most ten seconds old and the gin only grows
            # between two lessons; the kee is what has been tracked since.  The body has just left a bout: a heartbeat
            # is waited for the bag's enemy list to be cleaned; an answer that is not an exercise is counted
            d = dict(st)
            d['kee'] = (int(T.kee_now()),) + tuple(st['kee'][1:])
            time.sleep(1.0)
            done = R.get('shuttle_ex', 0)
            exercise_round(p, sk, d, c, gin=c.get('exercise_gin', 72))
            ex_fail[0] = 0 if R.get('shuttle_ex', 0) > done else ex_fail[0] + 1
        r = ask(p, 'fight %s' % v['id'], 0.1, 0.5)
        if '加油' in r:                              # still going from before
''')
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
