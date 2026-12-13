# -*- coding: utf-8 -*-
"""One-off patch 6: 小花池 is a trap for male characters.

The only path to 小花池 leads through 沐浴更衣室 ("此处是禁止男性进入"): 欣郁 poisons,
cripples and throws out every male who enters (rose poison: -20 eff_sen per tick,
death once eff_sen < 0 -- std/char.c heart_beat).  We survived with eff_sen 5.
-> water only at 南门广场; both latemoon bathrooms are off limits for routing.
-> both wineskins are filled (a second one cannot be addressed by `fill wineskin 2`,
the verb lives on the object and matches the id only).
"""
p = 'bot2.py'
s = open(p, encoding='utf-8').read()

a = "WATER_ROOMS = ('南门广场', '小花池')"
b = "WATER_ROOMS = ('南门广场',)       # NOT 小花池: its only approach is male-only 沐浴更衣室 (poison)"
assert a in s, 'water rooms'
s = s.replace(a, b)

a = "HAZARD = set(open(os.path.join(LOG_DIR, 'hazard_rooms.txt'), encoding='utf-8').read().split()) - {'淳风武馆大门'}"
b = a + "\nHAZARD |= {'沐浴更衣室', '小花池'}     # 欣郁 poisons and throws out male visitors (rose poison)"
assert a in s, 'hazard'
s = s.replace(a, b)

a = """    for cmd in ('fill wineskin', 'fill wineskin 2', 'fill wineskin 3'):
        t = p.cmd(cmd, 2.0)
        log('water: %s -> %r' % (cmd, t.strip()[-60:]))
"""
b = """    # `fill` is defined by the container itself and always takes the first wineskin in
    # the inventory, so the second one is filled after putting the first on the floor.
    for cmd in ('fill wineskin', 'drop wineskin', 'fill wineskin', 'get wineskin'):
        t = p.cmd(cmd, 2.0)
        log('water: %s -> %r' % (cmd, t.strip()[-60:]))
"""
assert a in s, 'fill loop'
s = s.replace(a, b)

# only one skin is ever drunk from; a second drink attempt is pointless
a = """                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                    t = p.cmd('drink wineskin 2', 2.0)
                    if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                        p.active = []
                        refill_water(p)
"""
b = """                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                    p.active = []
                    refill_water(p)
"""
assert a in s, 'second drink'
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched')
