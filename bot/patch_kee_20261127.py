# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27): kee work inside the farm block must not starve the bouts
and must not drive kee below the flee threshold.  Run once from bot/; asserts every anchor."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)


# 1. one_exercise / kee_turn take `big` (exercise 100 at full kee only outside the farm)
rep("""def one_exercise(p, out, goal, st=None):
    \"\"\"`exercise 100` at full kee, else `exercise 30`.  'done', 'refused' (gin/sen/kee too
    low, or the art not mapped) - only a done exercise answers "你坐下来运气用功…"; the
    refusal "你现在精力不够，无法控制内息的流动！" contains the same word 流动.\"\"\"
    st = st or hp(p)
    n = 100 if st['kee'][0] >= 100 else 30""", """def one_exercise(p, out, goal, st=None, big=True):
    \"\"\"`exercise 100` at full kee, else `exercise 30`.  'done', 'refused' (gin/sen/kee too
    low, or the art not mapped) - only a done exercise answers "你坐下来运气用功…"; the
    refusal "你现在精力不够，无法控制内息的流动！" contains the same word 流动.\"\"\"
    st = st or hp(p)
    n = 100 if big and st['kee'][0] >= 100 else 30""")
rep("""def kee_turn(p, sk, st, out, c):
    \"\"\"Spare kee, one action: practice while 封山剑法 is below its base skill (for kee
    instead of potential), otherwise the inner-strength capacity up to its goal.
    'done', 'refused' (wait a little), or None when nothing applies.\"\"\"""", """def kee_turn(p, sk, st, out, c, big=True):
    \"\"\"Spare kee, one action: practice while 封山剑法 is below its base skill (for kee
    instead of potential), otherwise the inner-strength capacity up to its goal.
    'done', 'refused' (wait a little), or None when nothing applies.\"\"\"""")
rep("""    if st['force'][1] < c['max_force_goal']:
        return one_exercise(p, out, c['max_force_goal'], st)
    return None""", """    if st['force'][1] < c['max_force_goal']:
        return one_exercise(p, out, c['max_force_goal'], st, big)
    return None


def kee_now(st=None):
    \"\"\"Kee as tracked since the last reading (it grows back by roughly con/3 + force/10
    per ten heartbeats, i.e. about 1.5 a second); a reading passed in resets the track.\"\"\"
    if st is not None:
        S['kee0'], S['kee_t'] = st['kee'][0], time.time()
        return st['kee'][0]
    return S.get('kee0', 0.0) + 1.5 * (time.time() - S.get('kee_t', time.time()))


def kee_spend(n):
    S['kee0'], S['kee_t'] = kee_now() - n, time.time()


def kee_burst(p, sk, st, out, c, name, limit):
    \"\"\"Up to `limit` kee turns between the bouts of the farm, without an `hp` before each:
    the kee is tracked.  Kee is never taken below the flee threshold: the character flees a
    fight automatically at 25 % of its kee (`set wimpy 25`), which would throw it out of
    the room in the middle of the farm.  Returns the number of turns done.\"\"\"
    floor = 31 if name in HARMLESS else 60        # the few that hit back: keep 40 after the turn
    kee_now(st)
    done = 0
    for _ in range(limit):
        k = kee_now()
        if k - 30 < floor:
            break
        est = dict(st)
        eff = st['kee'][1] or k
        est['kee'] = (int(k), eff, int(k) * 100 // eff, st['kee'][3])
        r = kee_turn(p, sk, est, out, c, big=False)
        if r != 'done':
            break
        kee_spend(30)
        done += 1
    return done""")

# 2. the farm block: light kee work once the capacity of 50 exists
rep("""    kmax = 1 if practice_open(sk, st) else min(c['farm_k'], copies)
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):""", """    kmax = 1 if practice_open(sk, st) else min(c['farm_k'], copies)
    desert = st['force'][1] < FORCE_GATE      # the capacity is the first goal; then the bouts are
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):""")
rep("""            if now_ - S.get('last_kee', 0) > 20:
                keep = 0 if name in HARMLESS else 40    # keep some kee against the few that do hit back
                for _ in range(5):
                    st = hp(p)
                    if st['kee'][0] - 30 < keep:
                        break
                    r = kee_turn(p, sk, st, out, c)
                    S['last_kee'] = time.time()
                    if r != 'done':
                        break
                    turns += 1
                if sword_mode(sk):
                    sword_stance(p, sk, force=True)
            now_ = time.time()""", """            if now_ - S.get('last_kee', 0) > 20:
                S['last_kee'] = time.time()
                turns += kee_burst(p, sk, st, out, c, name, 5 if desert else 2)
                if sword_mode(sk):
                    sword_stance(p, sk, force=True)
            now_ = time.time()""")
rep("""            active = []                          # one of the bouts is over: ask them all again
            if kmax == 1 and time.time() - S.get('last_kee', 0) > 22:
                st = hp(p)                      # nobody to fight for a moment: one kee turn
                S['last_kee'] = time.time()
                if kee_turn(p, sk, st, out, c) == 'done':
                    turns += 1
                    if sword_mode(sk):
                        sword_stance(p, sk, force=True)
            continue""", """            active = []                          # one of the bouts is over: ask them all again
            # nobody to fight for a moment: a practice (it needs no bout-free kee reading);
            # while the capacity is still below 50 also an exercise, every 22 s
            practice = practice_open(sk, st)
            if kmax == 1 and (practice or desert) and time.time() - S.get('last_kee', 0) > (22 if not practice else 8):
                k = kee_now()
                if practice or k >= 61:
                    eff = st['kee'][1] or k
                    est = dict(st)
                    est['kee'] = (int(k), eff, int(k) * 100 // eff, st['kee'][3])
                    S['last_kee'] = time.time()
                    if practice:
                        if one_practice(p, sk, out, est) == 'done':
                            kee_spend(30)
                            turns += 1
                    elif kee_turn(p, sk, est, out, c, big=False) == 'done':
                        kee_spend(30)
                        turns += 1
                    if sword_mode(sk):
                        sword_stance(p, sk, force=True)
            continue""")
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
