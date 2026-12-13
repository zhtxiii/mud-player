# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 19:30): the fist art follows the harmless rungs.
unarmed is learnt only to 20 (柳淳风's limit for a betrayer), 柳家拳法 to the level that gets
the most out of 芳绫 while the experience is low, and to 40 once the experience is high enough
for 独眼头陀 to pay during the climb.  Without an open lesson the fists are not worth their time."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)


a = s.index("    # the fists: 柳家拳法 on 基本拳脚 lifts the bare-handed attack power")
b = s.index("    if S_ < min(cap, c['sword_target']):")
s = s[:a] + r'''    if F < min(cap, c['f_target']):
        return 'fonxansword', min(cap, c['f_target'])
    # the fists: 柳家拳法 on 基本拳脚 lifts the bare-handed attack power by (unarmed/2 + art)^3/3.
    # 基本拳脚 only to 20 (柳淳风's limit for a betrayer).  While the experience is below
    # 13,000 the art goes to the level that gets the most out of 芳绫 (dodge power 16,200:
    # a stronger art ends her sooner); from 22,000 on to 40, when 独眼头陀 (81,300) pays
    # during the whole climb and the sword / the art have the experience to grow to 66.
    fist = None
    if lv(sk, 'unarmed') < 20 and 20 <= cap:
        fist = ('unarmed', 20)
    else:
        art = lv(sk, 'liuh-ken')
        if E < 13000:
            best = None
            for x in (10, 13, 16):
                if art >= x:
                    continue
                tot = 0.0
                for e in range(int(E), 16200, 500):      # what 芳绫 yields over the rest of her range
                    b_ = best_punch(dict(sk, **{'unarmed': (20, 0, True), 'liuh-ken': (x, 0, True)}), e, c)
                    tot += b_[0] if b_ else 0.0
                if best is None or tot > best[0]:
                    best = (tot, x)
            if best:
                fist = ('liuh-ken', min(best[1], cap))
        elif E >= 22000 and art < 40:
            fist = ('liuh-ken', min(40, cap))
    if fist:
        return fist
''' + s[b:]

rep("""    if punch is None:
        return 'spar', lesson, (punch, brawl)
    p_ = punch[0]""", """    if punch is None or lesson is None:
        return 'spar', lesson, (punch, brawl)         # nothing to learn with potential: experience only
    p_ = punch[0]""")
io.open(p, 'w', encoding='utf-8').write(s)

p = 'tx_test_sched.py'
s = io.open(p, encoding='utf-8').read()
for old, new in [
    ("check('capacity 50 reached, fists unarmed 2: the fist art opens 芳绫 (a different world): 基本拳脚 first', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (13, 0, True), 'unarmed': (2, 0, True), 'sword': (1, 0, True)}, st50, C), ('unarmed', 21))",
     "check('capacity 50 reached, fists unarmed 2: 封山剑法 to the cap first (the parry)', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (13, 0, True), 'unarmed': (2, 0, True), 'sword': (1, 0, True)}, st50, C), ('fonxansword', 21))"),
    ("check('with 内力 50, fists unarmed 2: 基本拳脚 21 first', T.lesson_plan(sk, st50, C), ('unarmed', 21))",
     "check('with 内力 50, F 0: 封山剑法 first', T.lesson_plan(sk, st50, C), ('fonxansword', 21))"),
    ("check('F 21 at the cap of exp 1000, fists unarmed 2: first the fist art (unarmed 21: 芳绫 34 % instead of 玄真 9 %)', T.lesson_plan(sk21, st50, C), ('unarmed', 21))",
     "check('F 21 at the cap of exp 1000, fists unarmed 2: 基本拳脚 20 next', T.lesson_plan(sk21, st50, C), ('unarmed', 20))\n"
     "sku = dict(sk21, **{'unarmed': (20, 0, True)})\n"
     "check('... then 柳家拳法: at exp 1000 the level that gets the most out of 芳绫 (not the strongest: that ends her sooner)', T.lesson_plan(sku, st50, C), ('liuh-ken', 10))\n"
     "check('at exp 6000: 柳家拳法 16', T.lesson_plan(dict(sku, **{'fonxansword': (38, 0, True)}), dict(st50, exp=(6000,)), C), ('liuh-ken', 16))\n"
     "check('at exp 15000 (芳绫 done): no fist lessons, the sword base follows', T.lesson_plan(dict(sku, **{'liuh-ken': (10, 0, True), 'sword': (21, 0, True)}), dict(st50, exp=(15000,)), C), ('sword', 56))\n"
     "check('from 22000 on: 柳家拳法 to 40 (独眼头陀 pays during the climb)', T.lesson_plan(dict(sku, **{'liuh-ken': (10, 0, True), 'sword': (54, 0, True)}), dict(st50, exp=(23000,)), C), ('liuh-ken', 40))"),
    ("skfist = dict(sk21, **{'unarmed': (21, 0, True), 'liuh-ken': (21, 0, True)})\ncheck('fist art 21/21, F 21: the sword base follows up to the cap', T.lesson_plan(skfist, st50, C), ('sword', 21))",
     "skfist = dict(sk21, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True)})\ncheck('fist art 20/10, F 21: the sword base follows up to the cap', T.lesson_plan(skfist, st50, C), ('sword', 21))"),
    ("check('F 10, sword 12, parry 20, fists unarmed 2: 基本拳脚 first', T.lesson_plan(sk2, st50, C), ('unarmed', 21))\ncheck('F 10, sword 12, parry 20, fist art 21/21: 封山剑法 first', T.lesson_plan(dict(sk2, **{'unarmed': (21, 0, True), 'liuh-ken': (21, 0, True)}), st50, C), ('fonxansword', 21))",
     "check('F 10, sword 12, parry 20, fists unarmed 2: 封山剑法 first', T.lesson_plan(sk2, st50, C), ('fonxansword', 21))\ncheck('F 10, sword 12, parry 20, fist art 20/10: 封山剑法 first', T.lesson_plan(dict(sk2, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True)}), st50, C), ('fonxansword', 21))"),
    ("check('F 20 below the cap 21, fists unarmed 2: 基本拳脚 first', T.lesson_plan(sk3, st50, C), ('unarmed', 21))",
     "check('F 20 below the cap 21, fists unarmed 2: 封山剑法 first', T.lesson_plan(sk3, st50, C), ('fonxansword', 21))"),
    ("check('at exp 1000 F is capped at 21, fists unarmed 2: 基本拳脚 first', T.lesson_plan(sk4, st50, C), ('unarmed', 21))",
     "check('at exp 1000 F 20 below the cap 21: F', T.lesson_plan(sk4, st50, C), ('fonxansword', 21))"),
    ("check('big exp, F 20, fists unarmed 2: the fist art towards 30 first', T.lesson_plan(dict(sk4, **{'unarmed': (21, 0, True)}), big0, C), ('liuh-ken', 30))",
     "check('big exp, F 20: F first', T.lesson_plan(dict(sk4, **{'unarmed': (21, 0, True)}), big0, C), ('fonxansword', 110))"),
    ("check('big exp, F 20, fists 21/0: the art towards 30 gains only 0.02 there: 封山剑法 first', T.lesson_plan(dict(sk4, **{'unarmed': (21, 0, True)}), big0, C), ('fonxansword', 110))\n", ""),
    ("check('exp 16500 (cap 54), F and sword 53: F to the cap first', T.lesson_plan(sk165, dict(st50, exp=(16500,)), C), ('fonxansword', 54))\ncheck('exp 16500, F and sword 54, fists 21/21: 独眼头陀 8 % -> 16 % with 30/30: the fist art first', T.lesson_plan(dict(sk165, **{'fonxansword': (54, 0, True), 'sword': (54, 0, True)}), dict(st50, exp=(16500,)), C), ('unarmed', 30))",
     "check('exp 16500 (cap 54), F and sword 53: F to the cap first', T.lesson_plan(sk165, dict(st50, exp=(16500,)), C), ('fonxansword', 54))\ncheck('exp 16500, F and sword 54, fists 21/21 (芳绫 done): nothing more at that experience', T.lesson_plan(dict(sk165, **{'fonxansword': (54, 0, True), 'sword': (54, 0, True)}), dict(st50, exp=(16500,)), C), None)"),
    ("skf0 = dict(sk, **{'fonxansword': (66, 0, True), 'sword': (66, 0, True), 'unarmed': (21, 0, True), 'liuh-ken': (21, 0, True)})\ncheck('exp 30000, fists 21/21, F and sword at the cap: the fist art on to 30 (unarmed first)', T.lesson_plan(skf0, e30k, C), ('unarmed', 30))\ncheck('... then 柳家拳法 30', T.lesson_plan(dict(skf0, **{'unarmed': (30, 0, True)}), e30k, C), ('liuh-ken', 30))",
     "skf0 = dict(sk, **{'fonxansword': (66, 0, True), 'sword': (66, 0, True), 'unarmed': (21, 0, True), 'liuh-ken': (21, 0, True)})\ncheck('exp 30000, fists 21/21, F and sword at the cap: nothing left (柳家拳法 21 is below 40 but the cap allows 66: on to 40)', T.lesson_plan(skf0, e30k, C), ('liuh-ken', 40))"),
    ("check('exp 16500, potential 40: 独眼头陀 is barely worth it (0.04, share 0.3): spar first', T.choose(None, dict(d16, pot=(40,)), capd, 'farm', C)[0], 'spar')",
     "check('exp 16500, potential 40: 独眼头陀 is barely worth it and nothing is open to learn: spar', T.choose(None, dict(d16, pot=(40,)), capd, 'farm', C)[0], 'spar')"),
]
assert all(o in s for o, _ in [(old, new)]), old[:60]
s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
