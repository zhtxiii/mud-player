# -*- coding: utf-8 -*-
"""One-off patch (2026-11-30 05:50, the comprehensive review): four improvements.

1. the sword base is bought to the experience cap whenever the pot flows (the old
   `S_ <= F + 4` lead cap pooled the pot at 100 and threw the overflow away; `practice`
   lifts 封山剑法 to the base with no cap, so a base far ahead costs nothing);
2. the quest waits (the expiry sleeps) fill with practice/exercise turns - the dead
   210-650 s become F points and inner-strength capacity;
3. `exert recover` before the kill fights (20 force -> kee + force/3 + 10: the instant
   refill instead of the 2-minute natural heal);
4. the accumulator cap in the share logic: an act served beyond its rate-justified share
   stops winning the share until the others catch up.
Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


# (1) the base buys to the cap, no lead cap
rep("""    if S_ < min(cap, c['sword_target']) and S_ <= F + 4:
        return 'sword', min(cap, c['sword_target'])""",
    """    if S_ < min(cap, c['sword_target']):
        return 'sword', min(cap, c['sword_target'])""")

# (2) the idle-turns helper + the exert recover, next to the quest block
rep("""def quest_block(p, minutes, out, c):""",
    """def idle_turns(p, seconds, sk, st):
    \"\"\"Fill dead time (the quest expiry waits) with practice/exercise turns: the F
    points and the inner-strength capacity grow instead of the clock just running.\"\"\"
    end = time.time() + seconds
    while time.time() < end and not os.path.exists(STOP_FILE):
        st = hp(p)
        if st['kee'][0] < 40:
            time.sleep(10)
            continue
        r = kee_turn(p, sk, st, None, cfg())
        if r != 'done':
            time.sleep(6)


def exert_recover(p, st):
    \"\"\"`exert recover`: 20 inner strength -> kee + force/3 + 10 (d/force/recover.c).
    The instant refill for the kill fights; False when the pool is too small.\"\"\"
    if st['force'][0] < 20:
        return False
    t = say(p, 'exert recover', 0.5, 3.0)
    return '流动' in t or '真气' in t


def quest_block(p, minutes, out, c):""")

# (3) the recovery gate uses the exert and the idle turns (the single-line while)
old_gate = ("    while (st['kee'][3] < 90 or st['water'][0] < 40 or st['kee'][0] < 90)"
            "             and time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):\n"
            "        if st['water'][0] < 40:\n"
            "            water(p, p.room())\n"
            "        time.sleep(20)\n"
            "        st = hp(p)")
new_gate = ("    while (st['kee'][3] < 90 or st['water'][0] < 40 or st['kee'][0] < 90)"
            "             and time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):\n"
            "        if st['water'][0] < 40:\n"
            "            water(p, p.room())\n"
            "        if st['kee'][0] < 90 and not exert_recover(p, st):\n"
            "            idle_turns(p, 30, sk, st)           # the pool is empty: practice instead\n"
            "        st = hp(p)")
rep(old_gate, new_gate)

# (4) the kill-fight pre-gate: the exert instead of the blind sleep
rep("""        if st['kee'][0] < 90 or st['kee'][3] < 90:   # a full bar AND no wounds: the kill fights hurt
            time.sleep(20)                           # heal first: the wounds close at 1 per 10.5 s
            st = hp(p)
            if st['kee'][0] < 90 or st['kee'][3] < 90:
                time.sleep(30)
                st = hp(p)""",
    """        if st['kee'][0] < 90:                        # the pool refill: 20 force -> +30 kee
            exert_recover(p, st)
            st = hp(p)
        if st['kee'][0] < 90 or st['kee'][3] < 90:   # a full bar AND no wounds: the kill fights hurt
            idle_turns(p, 40, sk, st)                # the wounds close at 1 per 10.5 s: practice meanwhile
            st = hp(p)""")

# (5) the expiry waits fill with the turns
rep("""            log('quest: %s not in the table - waiting %d s for the expiry' % (name, wait))
            time.sleep(min(wait + 10, 700))
            continue""",
    """            log('quest: %s not in the table - waiting %d s for the expiry' % (name, wait))
            idle_turns(p, min(wait + 10, 700), sk, st)
            st = hp(p)
            continue""")

# (6) the accumulator cap in the share: an over-served act stops winning
rep("""    if total_t < 1e-6:
        act = acts[0]
    else:
        behind = max(acts, key=lambda k: rates[k] - total_t * (tf if k == 'farm' else ts if k == 'spar' else tq) / total_t)
        act = {'farm': 'farm', 'spar': 'spar', 'quest': 'quest'}[behind]""",
    """    if total_t < 1e-6:
        act = acts[0]
    else:
        # an act served beyond its rate-justified share is capped: it stops winning the
        # share until the others catch up (the historical drift guard)
        def behind_score(k):
            justified = rates[k] / max(1e-9, sum(rates.values())) * total_t
            served = tf if k == 'farm' else ts if k == 'spar' else tq
            return rates[k] - max(0.0, served - justified)
        behind = max(acts, key=behind_score)
        act = {'farm': 'farm', 'spar': 'spar', 'quest': 'quest'}[behind]""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
