# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 19:50): the fist-art rule made explicit (柳家拳法 10 while the
experience is below 13,000: 芳绫 keeps paying up to 13,500; 40 from 22,000 on, when 独眼头陀
pays during the climb and is clearly better than the rung we have).  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()
a = s.index("    fist = None\n    if lv(sk, 'unarmed') < 20 and 20 <= cap:")
b = s.index("    if F < min(cap, c['f_target']):\n        return 'fonxansword', min(cap, c['f_target'])\n    if fist:")
new = r'''    fist = None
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
'''
s = s[:a] + new + s[b:]
s = s.replace("""    # 基本拳脚 only to 20 (柳淳风's limit for a betrayer).  While the experience is below
    # 13,000 the art goes to the level that gets the most out of 芳绫 (dodge power 16,200:
    # a stronger art ends her sooner); from 22,000 on to 40, when 独眼头陀 (81,300) pays
    # during the whole climb and the sword / the art have the experience to grow to 66.""",
"""    # 基本拳脚 only to 20 (柳淳风's limit for a betrayer).  Below 13,000 experience the art
    # goes to 10: 芳绫 (dodge power 16,200, parry 1,000) then pays from 11 % to 43 % up to
    # 13,500 experience - a stronger art would end her sooner (柳家拳法 21 at 5,300); from
    # 22,000 on to 40, when 独眼头陀 (81,300) pays 20..27 % during the whole climb.""")
io.open(p, 'w', encoding='utf-8').write(s)

# tests
p = 'tx_test_sched.py'
s = io.open(p, encoding='utf-8').read()
for old, new in [
    ("check('at exp 6000, F 39 at the cap: 柳家拳法 16', T.lesson_plan(sk39, e6k, C), ('liuh-ken', 16))",
     "check('at exp 6000, F 39 at the cap: 柳家拳法 10 (芳绫 up to 13,500)', T.lesson_plan(sk39, e6k, C), ('liuh-ken', 10))\n"
     "sk3 = dict(sk2, **{'fonxansword': (20, 0, True)})"),
    ("sk16 = dict(sk39, **{'liuh-ken': (16, 0, True)})\ncheck('at exp 6000, fist art 20/16: the sword base follows up to the cap', T.lesson_plan(sk16, e6k, C), ('sword', 39))",
     "sk16 = dict(sk39, **{'liuh-ken': (10, 0, True)})\ncheck('at exp 6000, fist art 20/10: the sword base follows up to the cap', T.lesson_plan(sk16, e6k, C), ('sword', 39))"),
    ("sk4 = dict(sk, **{'fonxansword': (20, 0, True), 'sword': (25, 0, True), 'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True)})",
     "sk4 = dict(sk, **{'fonxansword': (20, 0, True), 'sword': (25, 0, True), 'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True), 'dodge': (3, 0, False)})"),
]:
    assert old in s, old[:60]
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
