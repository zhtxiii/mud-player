# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 14:40, second try): the fist-art climb becomes adaptive and
芙云 leaves the FARM table (she is bare-handed and attacks - any weapon-hit target locks
out on wounds).  Run once from bot/."""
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
    if fist:
        return fist""",
    """    fist = None
    art = lv(sk, 'liuh-ken')
    if lv(sk, 'unarmed') < 20 and 20 <= cap:
        fist = ('unarmed', 20)
    elif art < min(40, cap):
        # climb +3 levels whenever the next chunk opens a rung 5 % better than the current
        # one (or the current rung has dried): 芳绫 0.19 -> 0.39 on the way, then 独眼头陀
        # (81,300) once the punch power passes hers; 采花妞 and 兵器贩子 refuse bouts
        # (attitude friendly), so the monk is the only big fist rung below the canyon.
        nxt = min(art + 3, 40, cap)
        art_sk = dict(sk, **{'unarmed': (max(lv(sk, 'unarmed'), 20), 0, True), 'liuh-ken': (nxt, 0, True)})
        then = best_punch(art_sk, E, c)
        now_ = best_punch(sk, E, c)
        if then and (now_ is None or then[0] >= now_[0] + 0.05):
            fist = ('liuh-ken', nxt)
    if fist:
        return fist""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
