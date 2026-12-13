# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 19:05): dodging trains the dodge skill, so our dodge power is
exp (not exp/2) once dodge reaches level 2 - the partners pay only while exp < their attack
power; and a partner we hit ourselves yields experience too (the sword on a big-kee partner)."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)


rep('''def parry_power(E, sk):
    """Our parry power with a weapon in hand (COMBAT_D->skill_power for "parry")."""
    L = lv(sk, 'parry') // 2 + max(lv(sk, 'fonxansword'), lv(sk, 'spring-blade'))
    return E + (L ** 3 // 3 // 100) * 100
''', '''def parry_power(E, sk):
    """Our parry power with a weapon in hand (COMBAT_D->skill_power for "parry")."""
    L = lv(sk, 'parry') // 2 + max(lv(sk, 'fonxansword'), lv(sk, 'spring-blade'))
    return E + (L ** 3 // 3 // 100) * 100


def dodge_power(E, sk):
    """Our dodge power.  Without the skill it is experience / 2 - but every blow we dodge
    for experience also adds a point to `dodge` (do_attack), and from level 2 on the power
    is experience + (dodge/2)^3/3: a partner then pays only while the experience is below
    his attack power (伙计 to 10,000, 小兵 / 郑屠夫 to 42,600)."""
    d = lv(sk, 'dodge')
    L = d // 2
    if L <= 0:
        return E // 2
    return E + (L ** 3 // 3 // 100) * 100
''')

rep('''    E = st['exp'][0]
    if E // 2 >= ap:
        return None
    pp = parry_power(E, sk)
    pd_ = (E // 2) / float(E // 2 + ap)
    D = pd_ + (1 - pd_) * (2 * pp) / float(2 * pp + ap)''', '''    E = st['exp'][0]
    dp = dodge_power(E, sk)
    if dp >= ap:
        return None
    pp = parry_power(E, sk)
    pd_ = dp / float(dp + ap)
    D = pd_ + (1 - pd_) * (2 * pp) / float(2 * pp + ap)''')

rep('''    sword = sword_mode(sk) and attack_power(E, sk) < dp and kee >= 900
    return dict(D=D, k=k, rate=k * q * 3600 * D * 0.61 * up, per_copy=per_copy, uptime=up, sword=sword)''',
    '''    sword = sword_mode(sk) and attack_power(E, sk) < dp and kee >= 900
    rate = k * q * 3600 * D * 0.61 * up
    if sword:                                      # our own landed blows count too (his parry is 0
        rate += 1200 * attack_power(E, sk) / float(attack_power(E, sk) + dp) * up   # against a weapon)
    return dict(D=D, k=k, rate=rate, per_copy=per_copy, uptime=up, sword=sword)''')

io.open(p, 'w', encoding='utf-8').write(s)

p = 'tx_test_sched.py'
s = io.open(p, encoding='utf-8').read()
old = "check('伙计 at exp 21000: no longer pays (our dodge power exp/2 is not below his attack power)', T.brawl_model(f46, dict(st10, exp=(21000,)), T.PARTNERS[0]), None)"
new = ("check('伙计 at exp 21000 without the dodge skill: no longer pays (our dodge power exp/2 is not below his attack power)', T.brawl_model(f46, dict(st10, exp=(21000,)), T.PARTNERS[0]), None)\n"
       "skd = dict(f46, **{'dodge': (3, 0, False)})\n"
       "check('dodge 3 (trained by dodging): dodge power is the experience itself', T.dodge_power(10000, skd), 10000)\n"
       "check('dodge 0 / 1: half the experience', (T.dodge_power(10000, f46), T.dodge_power(10000, dict(f46, **{'dodge': (1, 0, False)}))), (5000, 5000))\n"
       "check('伙计 at exp 10000 with dodge 3: no longer pays', T.brawl_model(skd, st10, T.PARTNERS[0]), None)\n"
       "m = T.brawl_model(skd, dict(st10, exp=(9000,)), T.PARTNERS[0])\n"
       "check('伙计 at exp 9000 with dodge 3: pays (D 0.93, k 4)', (round(m['D'], 2), m['k']), (0.93, 4))")
assert old in s
s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
