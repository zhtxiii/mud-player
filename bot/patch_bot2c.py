# -*- coding: utf-8 -*-
"""One-off patch 2: water refills, target exp, inventory logging for bot2.py."""
p = 'bot2.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)

# 1. constants
a = "BLADE_AT = 750                # exp at which we can beat 汤掌柜 and buy a real blade" + NL
b = ("BLADE_AT = 750                # exp at which we can beat 汤掌柜 and buy a real blade" + NL +
     "TARGET = 10000                # stop once combat experience reaches this" + NL +
     "# rooms with free water (feature/liquid.c: `fill <container>` needs resource/water)" + NL +
     "WATER_ROOMS = ('南门广场', '小花池')" + NL)
assert a in s, 'const'
s = s.replace(a, b)

# 2. refill function, inserted before get_blade
a = "def get_blade(p):"
b = '''def refill_water(p):
    """Walk to the nearest free water room and fill the wineskin(s)."""
    back = p.band.room
    p.active = []
    best = None
    for room in WATER_ROOMS:
        r = p.route(back, room)
        if r and (best is None or len(r) < len(best[1])):
            best = (room, r)
    if not best:
        log('water: no route to a water room from %s' % back)
        return False
    if not p.navigate(best[0]):
        return False
    for cmd in ('fill wineskin', 'fill wineskin 2', 'fill wineskin 3'):
        t = p.cmd(cmd, 2.0)
        log('water: %s -> %r' % (cmd, t.strip()[-60:]))
    p.cmd('drink wineskin', 2.0)
    ok = p.navigate(back)
    log('water: refilled at %s, back in %s: %s' % (best[0], p.room(), p.hp()))
    return ok


def get_blade(p):'''
assert a in s, 'get_blade'
s = s.replace(a, b, 1)

# 3. water block in the main loop
a = ("            if st['water'] < 60:" + NL +
     "                p.cmd('drink wineskin', 2.0)" + NL +
     "                st = p.hp()" + NL)
b = ("            if st['water'] < 60:" + NL +
     "                t = p.cmd('drink wineskin', 2.0)" + NL +
     "                st = p.hp()" + NL +
     "                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):" + NL +
     "                    p.cmd('drink wineskin 2', 2.0)" + NL +
     "                    refill_water(p)" + NL +
     "                    st = p.hp()" + NL)
assert a in s, 'water block'
s = s.replace(a, b)

# 4. loop condition + final message
a = "    while not os.path.exists(STOP_FILE) and not (t_limit and time.time() - t0 > t_limit):"
b = ("    while (not os.path.exists(STOP_FILE) and not (t_limit and time.time() - t0 > t_limit)" + NL +
     "           and p.st['exp'] < TARGET):")
assert a in s, 'while'
s = s.replace(a, b)

# 5. inventory logging at startup
a = "    has_blade(p)" + NL + "    apply_build(p)" + NL
b = ("    has_blade(p)" + NL + "    log('inventory: %s (blade=%s)' % (p.inventory, p.has_blade))" + NL +
     "    apply_build(p)" + NL)
assert a in s, 'startup'
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
