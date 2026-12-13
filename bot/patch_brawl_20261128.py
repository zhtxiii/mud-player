# -*- coding: utf-8 -*-
"""One-off patch (2026-11-28 18:30): in sparring (brawl) blocks our weapon NEVER attacks.
A sword hit wounds the partner (kee 1000 -> about five minutes of refusals), which measured
in live play: 11 bouts, 9 experience in 25 minutes instead of the modelled 200.  With the
dagger (unmapped -> void attacks) or bare hands the bouts flow without pauses.  Run once."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old))
    s = s.replace(old, new, 1)


# (1) model: no sword contribution, no sword mode
rep("""    sword = sword_mode(sk) and attack_power(E, sk) < dp and kee >= 900
    rate = k * q * 3600 * D * 0.61 * up
    if sword:                                      # our own landed blows count too (his parry is 0
        rate += 1200 * attack_power(E, sk) / float(attack_power(E, sk) + dp) * up   # against a weapon)
    return dict(D=D, k=k, rate=rate, per_copy=per_copy, uptime=up, sword=sword)""",
    """    # 2026-11-28: our weapon never attacks in a spar.  A sword hit wounds the partner
    # (eff_kee grows back one point per 10.5 s tick) and an NPC refuses bouts below 90 %
    # kee: measured live, a sword hit on the 伙计 costs about five minutes of refusals -
    # 11 bouts and 9 experience in 25 minutes.  With the dagger (no mapped art -> the
    # weapon daemon finds no action -> the attack is void) or bare hands the bouts flow.
    rate = k * q * 3600 * D * 0.61 * up
    return dict(D=D, k=k, rate=rate, per_copy=per_copy, uptime=up, sword=False)""")

# (2) the block: dagger if we have or can buy one, else bare hands
rep("""    if m['sword']:
        sword_stance(p, sk)
    else:
        shield_stance(p, sk)
    k, D = m['k'], m['D']""",
    """    if not dagger_carried(p) and not ensure_dagger(p):
        fist_stance(p, sk)                         # broke and no dagger: bare hands, same idea
    else:
        shield_stance(p, sk)
    k, D = m['k'], m['D']""")

# (3) helpers next to sword_carried
rep("""def ensure_sword(p):""",
    """def dagger_carried(p):
    t = ANSI.sub('', p.cmd0('i', 2.0))
    p.c.consume()
    return '匕首' in t or 'Dagger' in t


def ensure_dagger(p):
    \"\"\"The dagger is the spar shield: unmapped, so its attacks are void.  Buy one at the
    inn (50 coins) when none is carried; False when that is impossible (then the bouts are
    bare-handed, which wounds nobody either).\"\"\"
    if dagger_carried(p):
        return True
    room0 = p.room()
    log('no dagger: buying one at the inn')
    if not go_to(p, '饮风客栈'):
        return False
    t = say(p, 'buy dagger from waiter', 0.5, 3.0)
    ok = dagger_carried(p)
    log('buy dagger: %s' % ('ok' if ok else 'failed (%r)' % t.strip()[:60]))
    if room0 and p.room() != room0:
        go_to(p, room0)
    return ok


def ensure_sword(p):""")

io.open(p, 'w', encoding='utf-8').write(s)

# (4) tests: the sword expectations become dagger
p = 'tx_test_sched.py'
s = io.open(p, encoding='utf-8').read()
for old, new in [
    ("""m = T.brawl_model(f21, st1, T.PARTNERS[0])
check('伙计 at exp 1000, F 21: D 0.64, one copy at a time, about 280/h (192 deflected + 88 hit), sword',
      (round(m['D'], 2), m['k'], round(m['rate']), m['sword']), (0.64, 1, 280, True))""",
     """m = T.brawl_model(f21, st1, T.PARTNERS[0])
check('伙计 at exp 1000, F 21: D 0.64, one copy at a time, about 192/h, dagger (the weapon never attacks)',
      (round(m['D'], 2), m['k'], round(m['rate']), m['sword']), (0.64, 1, 192, False))"""),
    ("""bb = T.best_brawl(f21, st1, C)
check('best partner at exp 1000, F 21: 伙计 with the sword (deflected + hit: 280/h)', (bb[1][2], round(bb[0]['rate'])), ('伙计', 280))""",
     """bb = T.best_brawl(f21, st1, C)
check('best partner at exp 1000, F 21: 伙计 (deflections only: 192/h)', (bb[1][2], round(bb[0]['rate'])), ('伙计', 192))"""),
]:
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
