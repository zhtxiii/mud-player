#!/usr/bin/env python3
r"""patch_cycle10d.py - the all-the-time exercise beside a bag: bouts between the rounds, experience for the wait.

    python3 -X utf8 bot/tools/patch_cycle10d.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle10d.py           # writes bot/tx_run.py (a backup first)

Why (2026-12-10 11:30, E record 十八.qq (9)).  From exercise_exp_min on the main loop gives all its time to
exercise_visit: `exercise` in 淳风武馆大厅, block after block, until the maximum of the inner strength is
what exercise.c allows - seventeen hours or more in which nothing else grows.  A bag (芙云 of 晚月庄) never
strikes, so beside it the kee heals for the exercise exactly as in the hall (nothing takes kee but the rounds),
and every blow of ours that lands is +1 experience +1 potential: the bouts fill the waits between two rounds.
With the hall's lessons left out the gin stays whole, so a round is made whenever the kee is spare - between
two bouts (patch_cycle10b) or where the bag will not take a bout yet - and the strength grows at the rate of
the kee alone, as in the hall: about 48 x (5 + strength / 10) an hour.
So: exercise_visit asks best_bag first; while one pays, the block runs there (exercise_bag): bag_fight with
stay - the leg is not ended by potential or by the gin, the block is over at its time, when the maximum is
where it should be, or when the bag is lost (then the hall's round comes by itself).  The rounds are counted
as the shuttle's (R['shuttle_ex'], R['shuttle_gained']).
On top of patch_cycle10b and 10c (2026-12-10).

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
STAMP = 'before-cycle10d-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the key
    s = sub1(s, r'''    exercise_minutes=10,     # how long one block of exercise may last
''', r'''    exercise_minutes=10,     # how long one block of exercise may last
    exercise_bag=True,       # ... taken beside the best bag while one pays (patch_cycle10d, 2026-12-10): the bag never
                             # strikes, so the kee heals for the exercise as in the hall, and its bouts pay experience
                             # (about 550 an hour) for the waits between two rounds; with the hall's lessons left out
                             # the gin stays whole and a round is made whenever the kee is spare.  No bag, or the
                             # key off: the round in 淳风武馆大厅 as before
''')
    # 2. bag_fight: `stay`
    s = sub1(s, r'''def bag_fight(p, sk, st, c, out, deadline, bag=None):
''', r'''def bag_fight(p, sk, st, c, out, deadline, bag=None, stay=False):
''')
    head, sep, tail = s.partition('def bag_fight(p, sk, st, c, out, deadline, bag=None, stay=False):')
    assert sep
    tail = sub1(tail, r'''    """Bare-handed bouts with a bag until `deadline`.  A bout lasts until a blow of ours lands
    (+1 experience, +1 potential, +1 point of 基本拳脚) and is taken up again at once, or as soon
    as the bag has 90 % of its kee back (accept_fight).  The bag never strikes, so our kee stays
    whole: the spare kee goes into practice here.  Returns 'time', 'pot' (the unspent potential
    at its cap), 'lost' (the bag is not in its room, or it struck after all), 'none', 'stop'."""
''', r'''    """Bare-handed bouts with a bag until `deadline`.  A bout lasts until a blow of ours lands
    (+1 experience, +1 potential, +1 point of 基本拳脚) and is taken up again at once, or as soon
    as the bag has 90 % of its kee back (accept_fight).  The bag never strikes, so our kee stays
    whole: the spare kee goes into practice here.  Returns 'time', 'pot' (the unspent potential
    at its cap), 'lost' (the bag is not in its room, or it struck after all), 'none', 'stop'.
    `stay` (patch_cycle10d): the leg is ended by neither potential nor gin - only by the time, a
    lost bag, or the exercise that has reached its goal ('cap')."""
''')
    tail = sub1(tail, r'''if st['pot'][0] >= 97 and not (c.get('shuttle') and c.get('shuttle_gin')''',
                r'''if stay and not exercise_wanted(sk, st, c):      # the maximum is where it should be (patch_cycle10d)
                result = 'cap'
                break
            if not stay and st['pot'][0] >= 97 and not (c.get('shuttle') and c.get('shuttle_gin')''')
    s = head + sep + tail
    # 3. exercise_visit: the bag first; the block beside it
    s = sub1(s, r'''    """`exercise` in 淳风武馆大厅 until the inner strength's maximum is what exercise.c
    allows or the block is over.''', r'''    """`exercise` in 淳风武馆大厅 - or, while `exercise_bag` is on and a bag pays, beside that bag
    (exercise_bag, patch_cycle10d) - until the inner strength's maximum is what exercise.c
    allows or the block is over.''')
    s = sub1(s, r'''    mapped inner art and no fight.  Returns the points the maximum gained."""
    if p.room() != HALL and not go_to(p, HALL):
''', r'''    mapped inner art and no fight.  Returns the points the maximum gained."""
    if c.get('exercise_bag') and exercise_wanted(sk, st, c):
        v = best_bag(sk, st, c)
        if v is not None:
            return exercise_bag(p, sk, st, c, out, v)
    if p.room() != HALL and not go_to(p, HALL):
''')
    s = sub1(s, r'''

def duel(p, sk, st, c, out):
    """One visit to the hall.''', r'''

def exercise_bag(p, sk, st, c, out, v):
    """One block of the all-the-time exercise beside the bag `v` (patch_cycle10d, 2026-12-10): bag_fight
    with stay - the bouts and their experience between the exercise rounds (patch_cycle10b: wherever the kee is
    spare from exercise_gin of the gin up; the gin is whole here, no lessons take it), the block over at its
    time, when the maximum is where it should be, or when the bag is lost - then the next turn takes the hall's
    round, best_bag leaves a lost bag alone.  Returns the points the maximum gained."""
    t_end = time.time() + c['exercise_minutes'] * 60
    if SESSION_END:
        t_end = min(t_end, SESSION_END - 120)
    t0, f0 = time.time(), st['force'][1]
    ex0, g0 = R.get('shuttle_ex', 0), R.get('shuttle_gained', 0)
    r = bag_fight(p, sk, st, c, out, t_end, v, stay=True)
    st = hp(p)
    T.kee_now(st)
    R['exercise_end'] = time.time()
    save_state()
    event('exercise', '%d exercises in %.1f min beside %s (%s): inner strength %d -> %d (cap %d), kee %d/%d, exp %d' % (
        R.get('shuttle_ex', 0) - ex0, (time.time() - t0) / 60.0, v['name'], r, f0, st['force'][1], exercise_cap(sk),
        st['kee'][0], st['kee'][1], st['exp'][0]))
    return R.get('shuttle_gained', 0) - g0


def duel(p, sk, st, c, out):
    """One visit to the hall.''')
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
