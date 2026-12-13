# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 14:50, third try): the fist climb with two thresholds - a +3
chunk while the current rung still pays 10 %+ and better by 5 %; the straight run to 40
when the rungs are dry.  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


rep("""    elif art < min(40, cap):
        # climb +3 levels whenever the next chunk opens a rung 5 % better than the current
        # one (or the current rung has dried): 芳绫 0.19 -> 0.39, then 独眼头陀
        # (81,300) once the punch power passes hers; 采花妞 and 兵器贩子 refuse bouts
        # (attitude friendly), so the monk is the only big fist rung below the canyon.
        nxt = min(art + 3, 40, cap)
        art_sk = dict(sk, **{'unarmed': (max(lv(sk, 'unarmed'), 20), 0, True), 'liuh-ken': (nxt, 0, True)})
        then = best_punch(art_sk, E, c)
        now_ = best_punch(sk, E, c)
        if then and (now_ is None or then[0] >= now_[0] + 0.05):
            fist = ('liuh-ken', nxt)""",
    """    elif art < min(40, cap):
        # the fist climb: +3 levels while the current rung still pays (10 %+ and the chunk
        # opens 5 %+ more - 芳绫 0.19 -> 0.41); straight to 40 when the rungs are dry
        # (芳绫 drops at punch 16,200, and the monk 81,300 needs the whole art; 采花妞 and
        # 兵器贩子 refuse bouts: attitude friendly).
        now_ = best_punch(sk, E, c)
        dry = now_ is None or now_[0] < 0.10
        nxt = min(40, cap) if dry else min(art + 3, 40, cap)
        if nxt > art:
            art_sk = dict(sk, **{'unarmed': (max(lv(sk, 'unarmed'), 20), 0, True), 'liuh-ken': (nxt, 0, True)})
            then = best_punch(art_sk, E, c)
            if then and (dry or then[0] >= now_[0] + 0.05):
                fist = ('liuh-ken', nxt)""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
