# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 14:35): the fist-art climb becomes adaptive.

The old rule learnt 柳家拳法 10 below 13,000 experience and 40 from 22,000 - leaving the
13,600-22,000 stretch with NO farm target (芳绫 dries when the punch power reaches her dodge
16,200; 采花妞 and 兵器贩子 refuse bouts: attitude friendly).  The new rule climbs the art
+3 levels at a time whenever the next chunk opens a rung at least 5 % better than the
current one (or the current rung has dried): 芳绫 0.19 -> 0.39 on the way, 独眼头陀 from
about 14,000 on.  Also removes 芙云 from the FARM table: she is BARE-HANDED and attacks
(ap about 52,600, force_factor 20) - a weapon hit on any target wounds it (32 points,
healed 1 per 10.5 s) and it refuses bouts below 90 % kee, so no armed farm target works
anyway; only bare fists farm, only the dagger spars.  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


rep("""    ('客房6', 'fuyun', '芙云', 141500, 25000, 1),               # sword
""", "")

rep("""    fist = None
    art = lv(sk, 'liuh-ken')
    if lv(sk, 'unarmed') < 20 and 20 <= cap:
        fist = ('unarmed', 20)
    elif E < 13000 and art < 10:
        fist = ('liuh-ken', min(10, cap))
    elif E >= 22000 and art < 40:
        then = best_punch(dict(sk, **{'unarmed': (max(lv(sk, 'unarmed'), 20), 0, True), 'liuh-ken': (40, 0, True)}), E, c)
        now_ = best_punch(sk, E, c)
        if then and (now_ is None or then[0] >= now_[0] + 0.05):
            fist = ('liuh-ken', min(40, cap))
    if F < min(cap, c['f_target']):
        return 'fonxansword', min(cap, c['f_target'])
    if fist:
        return fist""",
    """    fist = None
    art = lv(sk, 'liuh-ken')
    if lv(sk, 'unarmed') < 20 and 20 <= cap:
        fist = ('unarmed', 20)
    elif art < min(40, cap):
        # climb +3 levels whenever the next chunk opens a rung 5 % better than the current
        # one (or the current rung has dried): 芳绫 0.19 -> 0.39, then 独眼头陀 from ~14,000
        nxt = min(art + 3, 40, cap)
        art_sk = dict(sk, **{'unarmed': (max(lv(sk, 'unarmed'), 20), 0, True), 'liuh-ken': (nxt, 0, True)})
        then = best_punch(art_sk, E, c)
        now_ = best_punch(sk, E, c)
        if then and (now_ is None or then[0] >= now_[0] + 0.05):
            fist = ('liuh-ken', nxt)
    if F < min(cap, c['f_target']) and F >= S_ + 4:
        return 'fonxansword', min(cap, c['f_target'])
    if fist:
        return fist""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
