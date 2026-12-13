#!/usr/bin/env python3
"""patch_cycle9.py - the shuttle: potential from the old man or a bag, spent at the hall, with exercise
rounds in between - the phase before the duel, instead of the prey.  2026-12-09 22:30.

    python3 -X utf8 bot/tools/patch_cycle9.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle9.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.nn, oo): the duel's two levers are the effective kee (a quarter of the inner strength's
maximum is added to the kee's maximum; exercise.c lets it grow by one whenever the strength is above twice
itself) and the level of 封山剑法 (bought with potential).  MEASURED 2026-12-09 21:24: 芙云 gives about 630 of
potential and as much experience an hour at 109.7k (26 landed in two minutes) - the limit is the lessons, not
the source: standing at the hall the body learns about ten lessons a minute, and routine()'s mix of shares
(bag 15 minutes, cut at a potential of 97; a lesson visit on 85; between two stretches with the old man 25
minutes) would harvest about a hundred an hour and let the rest run into the cap of 100 - in the window of the
old man about 300 in all, not 4,500.
  * shuttle(): the old man while he pays, else the best bag, until the potential is at its cap AND the gin
    is at shuttle_gin (80 %) -> the hall: an exercise round with the kee that came on the way (exercise asks
    for 70 % of the gin), then the lessons (lesson_visit) -> back, until the deadline.  With the source
    left at the cap alone a round trip with a fast source is two minutes and the gin never comes up to
    70 %: no exercise at all.  About 215 .. 230 of potential an hour, the exercise at its full rate (the
    kee heals anyway), and the experience of the source besides.
  * exercise_round(): one `exercise` with the kee that is spare - at the hall before the lessons, and
    between two bouts with a bag while it will not take one yet (bag_fight).
  * routine(): hot `shuttle` on -> the shuttle; 'none' (nothing pays now) and a fault fall through to the
    shares as before, 'stop' and 'time' go back to the loop like any block.
  * `--test shuttle <minutes>`: the shuttle for that many minutes, the hot keys as they are.
Hot keys (DEFAULT_CFG): shuttle False, shuttle_minutes 45, shuttle_exercise True, shuttle_gin 80.
On top of patch_cycle8 (2026-12-09).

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
STAMP = 'before-cycle9-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


NEW = r'''def exercise_round(p, sk, st, c):
    """One `exercise` with the kee that is spare - for the shuttle (patch_cycle9, 2026-12-09): at the
    hall before the lessons, where the gin is at its highest on arrival, and between two bouts with a
    bag while it will not take one yet.  `exercise` turns kee x (基本内功 + 根骨) / 300 into inner
    strength, asks for 70 % of the sen and of the gin and no fight, and whenever the strength is above
    twice its maximum the maximum grows by one and the strength falls back to it (cmds/std/exercise.c).
    False when nothing was turned: the key is off, the maximum is where it should be, or there was no
    spare kee - or the gin was too low.  The stance does not matter: the inner art stays mapped under
    every stance (tx_sched.map_force)."""
    if not c.get('shuttle_exercise') or not st.get('force') or not st.get('kee') \
            or len(st.get('gin') or ()) < 3 or len(st.get('sen') or ()) < 3:
        return False
    if st['force'][1] >= (c.get('exercise_goal') or exercise_cap(sk)):
        return False
    spare = T.kee_now(st) - max(45, 0.40 * (st['kee'][1] or 1))
    if spare < 60 or st['sen'][2] < 75 or st['gin'][2] < 75:
        return False
    k = int(min(spare, 250))
    t = ask(p, 'exercise %d' % k, 0.4, 3.0)
    if '坐下来' not in t:                         # only a done exercise begins with 你坐下来运气用功
        log('exercise -> %r' % t.strip()[-80:])
        if '必须先用' in t:                         # no inner art mapped: mapped, once
            T.map_force(p, sk, T.default_art(sk))
        return False
    T.kee_spend(k)
    R['shuttle_ex'] = R.get('shuttle_ex', 0) + 1
    if '内力增强了' in t:
        R['shuttle_gained'] = R.get('shuttle_gained', 0) + 1
    return True


def shuttle(p, sk, st, c, out, until):
    """The shuttle (patch_cycle9, 2026-12-09): the phase before the duel, instead of the prey (hot
    `shuttle`).  Potential is brought from the old man - while he pays: it is one-time, and a point of
    it buys the most at a high experience - or from the best bag, until it is at its cap and the gin is
    at shuttle_gin; then it is spent at the hall: one exercise round with the kee that came on the way,
    then lessons until the gin and the inner strength are gone; and so back.  What this pays an hour is
    set by the lessons, not by the source: the body learns about ten lessons a minute while it stands at
    the hall (the gin by heal_up and every 20 of inner strength regenerated into 26 of gin), and the
    gin has to come back up to 80 % between two visits - about 215 .. 230 of potential an hour, where the
    mix of shares gave about a hundred (E record 十八.oo).  The exercise rides along at its full rate:
    its raw material is the kee the body heals anyway, and nothing else lays claim to it here.  A bag
    refuses a bout while its kee is below 90 %: those seconds go to an exercise round as well
    (bag_fight); the old man has to be taken up again at once (he walks off between two bouts), so with
    him the rounds come at the hall alone.  The potential a source gives while the body waits for the gin
    is in surplus there and runs into the cap of 100: its experience does not (combatd.c), and that is
    why the wait is at the source and not at the hall.
    Every way out that the main loop would take at once has its pause: a source that was lost or spent
    keeps off by itself (bag_lost, bad_rooms, pot_end_t, pot_spent_t); two legs without potential end
    the phase with 'none', and routine() then goes on with the shares; no way to the hall sets
    lesson_pause and ends with 'lost'.  Returns 'time', 'stop', 'none' or 'lost'."""
    result, kind = 'time', None
    t0 = time.time()
    exp0, pot0, l0, f0 = st['exp'][0], st['pot'][0], R['lessons'], st['force'][1]
    ex0, legs, blind = R.get('shuttle_ex', 0), 0, 0
    while time.time() < until and not stopped():
        if time.time() < R.get('lesson_pause', 0):
            result = 'none'                       # the hall could not be reached last time: nothing to spend with
            break
        was = st['pot'][0]
        if pot_open(sk, st, c):
            r, kind = pot_fight(p, sk, st, c, out, min(until, time.time() + c['pot_minutes'] * 60)), 'pot'
        else:
            bag = best_bag(sk, st, c)
            if bag is None:
                result = 'none'                   # nothing pays now
                break
            r, kind = bag_fight(p, sk, st, c, out, min(until, time.time() + c['bag_minutes'] * 60), bag), 'bag'
        if r == 'stop':
            result = 'stop'
            break
        legs += 1
        st = hp(p)
        T.kee_now(st)
        status(p, 'shuttle: back from %s with pot %d' % (kind, st['pot'][0]), sk)
        if st['pot'][0] - was >= 5 or st['pot'][0] >= c['lesson_pot']:
            blind = 0
            if st['pot'][0] >= c['regen_pot']:
                # the hall: the exercise round with the kee of the way, then the lessons (the visit walks there itself)
                exercise_round(p, sk, st, c)
                if lesson_visit(p, sk, st, c, out) is None:
                    result = 'lost'               # no way to the hall: lesson_pause is set
                    break
                st = hp(p)
                T.kee_now(st)
        else:
            blind += 1
            if blind >= 2:                        # two legs without potential: over for now
                result = 'none'
                break
    st = hp(p)
    T.kee_now(st)
    R['mix_t'] = {}                               # the shuttle is not part of the accounting of the shares
    event('shuttle', '%s: %d legs, %+d exp, %+d pot, %d lessons, %d exercises (%d levels), inner strength %d -> %d in %.1f min (%s)' % (
        kind or '-', legs, st['exp'][0] - exp0, st['pot'][0] - pot0, R['lessons'] - l0, R.get('shuttle_ex', 0) - ex0,
        R.get('shuttle_gained', 0), f0, st['force'][1], (time.time() - t0) / 60.0, result))
    save_state()
    return result


'''

GIN_TEST = """(c.get('shuttle') and c.get('shuttle_gin')
                                              and len(st.get('gin') or ()) >= 3 and st['gin'][2] < c['shuttle_gin'])"""


def patch(s):
    # the hot keys
    s = sub1(s, """    mix=(0.5, 0.5),          # shares of the time (bouts, the old man) while he is on the list
""", """    mix=(0.5, 0.5),          # shares of the time (bouts, the old man) while he is on the list
    shuttle=False,           # hot (patch_cycle9, 2026-12-09): the shuttle - potential from the old man or a bag,
                            # spent at the hall, exercise rounds in between - instead of the prey and the shares
    shuttle_minutes=45,     # ... how long one call of it may last (routine calls it again while the key is on)
    shuttle_exercise=True,  # ... its exercise rounds: the maximum of the inner strength, and with it the kee's
    shuttle_gin=80,         # ... the source is left when the potential is at its cap AND the gin is here (percent):
                            # exercise asks for 70 % of the gin, and with a fast source (芙云, the old man) a
                            # round trip is two minutes - the gin would never come up to it.  What the source
                            # gives in the wait runs into the cap of 100 (it is in surplus there); its
                            # experience does not, so the wait is taken at the source and not at the hall
""")
    # pot_fight: the cap of the potential ends a stretch only with the gin up (the shuttle alone)
    s = sub1(s, """            if st['pot'][0] >= 97:
                result = 'pot'
                break
            if st.get('water') and st['water'][0] < 70:
                T.water(p, p.cur or v['room'])     # from the bag; refilled at a water room when it is empty
""", """            if st['pot'][0] >= 97 and not """ + GIN_TEST + """:     # the gin: the shuttle (patch_cycle9)
                result = 'pot'
                break
            if st.get('water') and st['water'][0] < 70:
                T.water(p, p.cur or v['room'])     # from the bag; refilled at a water room when it is empty
""")
    # bag_fight: the same, and the refusals go to an exercise round
    s = sub1(s, """            if st['pot'][0] >= 97:
                result = 'pot'
                break
            if st.get('water') and st['water'][0] < 70:
                T.water(p, p.cur or v['room'])       # from the bag; refilled at a water room when it is empty
""", """            if st['pot'][0] >= 97 and not """ + GIN_TEST + """:     # the gin: the shuttle (patch_cycle9)
                result = 'pot'
                break
            if st.get('water') and st['water'][0] < 70:
                T.water(p, p.cur or v['room'])       # from the bag; refilled at a water room when it is empty
""")
    s = sub1(s, """        if '并不想' in r or '无法战斗' in r:          # below 90 % of its kee: back by heal_up within seconds
            refused += 1
            time.sleep(4)
            continue
        bouts += 1                                   # accepted: std/char/npc.c says 奉陪
""", """        if '并不想' in r or '无法战斗' in r:          # below 90 % of its kee: back by heal_up within seconds
            refused += 1
            may = (c.get('shuttle_exercise') and len(st.get('gin') or ()) >= 3 and st['gin'][2] >= 75
                   and st.get('force') and st['force'][1] < (c.get('exercise_goal') or exercise_cap(sk)))
            if may:
                # the seconds it needs are the body's: one exercise round with the kee that is spare
                # (patch_cycle9, 2026-12-09).  The reading is ten seconds old at most and says whether the gin
                # allows one (it only grows between two readings); the kee is what has been tracked since
                d = dict(st)
                d['kee'] = (int(T.kee_now()),) + tuple(st['kee'][1:])
                if exercise_round(p, sk, d, c):
                    continue
            time.sleep(4)
            continue
        bouts += 1                                   # accepted: std/char/npc.c says 奉陪
""")
    # the two functions, before routine()
    s = sub1(s, """


def routine(p, sk, st, c, out):
""", """

""" + NEW + """def routine(p, sk, st, c, out):
""")
    # routine(): the key on -> the shuttle
    s = sub1(s, """    share = {'spar': c['mix'][0], 'pot': c['mix'][1]}
    if not pot_open(sk, st, c):
        share.pop('pot')
""", """    if c.get('shuttle'):
        # the shuttle (patch_cycle9, 2026-12-09): potential from the old man or a bag, spent at the hall,
        # exercise rounds in between - instead of everything below.  'none' (nothing pays now) and a fault
        # fall through to the shares, 'lost' too (lesson_pause keeps the shuttle off for ten minutes);
        # 'stop' and 'time' go back to the loop like any block
        until = time.time() + c.get('shuttle_minutes', 45) * 60
        if SESSION_END:
            until = min(until, SESSION_END - 150)
        if until - time.time() >= 120:
            try:
                r = shuttle(p, sk, st, c, out, until)
            except (ConnectionError, Dead):
                raise
            except Exception as e:                  # a fault of this code: the shares go on
                log('shuttle: %r' % (e,))
                traceback.print_exc()
                r = 'lost'
            if r not in ('none', 'lost'):
                return r
    share = {'spar': c['mix'][0], 'pot': c['mix'][1]}
    if not pot_open(sk, st, c):
        share.pop('pot')
""")
    # the test: the key on for that run alone
    s = sub1(s, """        if test == 'bag':                             # `--test bag 5 [fuyun]`: bare-handed with a bag
            v = next((b for b in BAGS if b['id'] == (args[1] if len(args) > 1 else None)), BAGS[0])
            bag_fight(p, sk, st, cfg(), out, time.time() + minutes * 60, v)
            return 0
""", """        if test == 'bag':                             # `--test bag 5 [fuyun]`: bare-handed with a bag
            v = next((b for b in BAGS if b['id'] == (args[1] if len(args) > 1 else None)), BAGS[0])
            bag_fight(p, sk, st, cfg(), out, time.time() + minutes * 60, v)
            return 0
        if test == 'shuttle':                        # `--test shuttle 30`: the shuttle for that many minutes (patch_cycle9)
            shuttle(p, sk, st, dict(cfg(), shuttle=True), out, time.time() + minutes * 60)
            return 0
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
