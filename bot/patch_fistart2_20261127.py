# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 19:40), second try: the fist art follows the harmless rungs.
Run once from bot/ (after _test_lesson_block.txt was written)."""
import io

# ---- scheduler ------------------------------------------------------------------------------------
p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()
a = s.index("    # the fists: 柳家拳法 on 基本拳脚 lifts the bare-handed attack power")
b = s.index("    if S_ < min(cap, c['sword_target']):")
new_block = r'''    # the fists: 柳家拳法 on 基本拳脚 lifts the bare-handed attack power by (unarmed/2 + art)^3/3.
    # 基本拳脚 only to 20 (柳淳风's limit for a betrayer).  While the experience is below
    # 13,000 the art goes to the level that gets the most out of 芳绫 (dodge power 16,200:
    # a stronger art ends her sooner); from 22,000 on to 40, when 独眼头陀 (81,300) pays
    # during the whole climb and the sword / the art have the experience to grow to 66.
    fist = None
    if lv(sk, 'unarmed') < 20 and 20 <= cap:
        fist = ('unarmed', 20)
    elif E < 13000:
        best = None
        for x in (10, 13, 16):
            if lv(sk, 'liuh-ken') >= x:
                continue
            tot = 0.0
            for e in range(int(E), 16200, 500):      # what 芳绫 yields over the rest of her range
                b_ = best_punch(dict(sk, **{'unarmed': (20, 0, True), 'liuh-ken': (x, 0, True)}), e, c)
                tot += b_[0] if b_ else 0.0
            if best is None or tot > best[0]:
                best = (tot, x)
        if best:
            fist = ('liuh-ken', min(best[1], cap))
    elif E >= 22000 and lv(sk, 'liuh-ken') < 40:
        fist = ('liuh-ken', min(40, cap))
    if F < min(cap, c['f_target']):
        return 'fonxansword', min(cap, c['f_target'])
    if fist:
        return fist
'''
s = s[:a] + new_block + s[b:]
old = "    if punch is None:\n        return 'spar', lesson, (punch, brawl)\n    if pot < 12 and lesson:"
assert old in s, 'choose anchor'
s = s.replace(old, "    if punch is None or lesson is None:\n        return 'spar', lesson, (punch, brawl)         # nothing to learn with potential: experience only\n    if pot < 12 and lesson:")
io.open(p, 'w', encoding='utf-8').write(s)

# ---- tests ----------------------------------------------------------------------------------------
p = 'tx_test_sched.py'
L = io.open(p, encoding='utf-8').read().split('\n')
i0 = next(i for i, l in enumerate(L) if l.startswith("check('capacity 50 reached"))
i1 = next(i for i, l in enumerate(L) if l.startswith('sk4e = '))
blk = io.open('_test_lesson_block.txt', encoding='utf-8').read().rstrip('\n').split('\n')
L = L[:i0] + blk + L[i1:]
io.open(p, 'w', encoding='utf-8').write('\n'.join(L))
print('patched')
