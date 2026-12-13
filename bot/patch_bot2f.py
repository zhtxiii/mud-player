# -*- coding: utf-8 -*-
"""One-off patch 5: gear recovery.

The MUD quits a player on the anti-robot kick / link-dead / idle timeout, and the
quit command drops everything carried on the floor.  The wineskins, bamboo sword and
dumplings were lying in 福林酒楼2 since 09:40; the bot had no way to pick them up and
ran dry (water 0 -> no regeneration at all).
"""
p = 'bot2.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)

# (1) gear helpers, placed right after has_blade()
a = '''    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return p.has_blade
'''
b = '''    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return p.has_blade


# Everything we own beyond the clothes: (id for `get`, text in room / inventory listings)
GEAR = (('wineskin', 'Wineskin'), ('sword', 'Bamboo sword'), ('dumpling', 'Dumpling'))
GEAR_ROOMS = ('福林酒楼2',)       # rooms where our gear was last seen on the floor
FILL_FLAG = os.path.join(LOG_DIR, 'skins_filled.txt')   # skins once filled with plain water


def gear_counts(p):
    """(wineskins, swords, dumplings) currently carried; refreshes p.inventory."""
    t = p.cmd0('i', 2.0)
    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return tuple(sum(key in l for l in p.inventory) for _, key in GEAR)


def recover_gear(p, rooms=()):
    """Pick our gear back up from the floor.

    Called after every reconnect on which something is missing: search the room we
    stand in, then GEAR_ROOMS (and any extra rooms given).  Returns True once at
    least one wineskin and a sword are carried again.
    """
    for room in (p.room(),) + tuple(GEAR_ROOMS) + tuple(rooms):
        if room != p.room() and not p.navigate(room):
            continue
        t = p.cmd0('look', 2.0)
        carried = {key: sum(key in l for l in p.inventory) for _, key in GEAR}
        for cmd, key in GEAR:
            for j in range(max(0, t.count(key) - carried[key])):
                p.cmd('get %s' % cmd, 2.0)
        skins, swords, dumps = gear_counts(p)
        log('gear: %d wineskin, %d sword, %d dumpling after searching %s' % (skins, swords, dumps, room))
        if skins and swords:
            return True
    return False
'''
assert a in s, 'has_blade'
s = s.replace(a, b)

# (2) main(): check the gear before anything else
a = '''    log('inventory: %s (blade=%s)' % (p.inventory, p.has_blade))
'''
b = '''    log('inventory: %s (blade=%s)' % (p.inventory, p.has_blade))
    if not all(x >= 1 for x in gear_counts(p)[:2]):
        log('gear missing -> recovering')
        recover_gear(p)
    if not os.path.exists(FILL_FLAG) and gear_counts(p)[0]:   # new skins hold wine: fill with water
        refill_water(p)
        open(FILL_FLAG, 'w').write(time.strftime('%Y-%m-%d %H:%M:%S'))
'''
assert a in s, 'main inventory'
s = s.replace(a, b)

# (3) drinking: `drink` is only a command while a liquid container is carried
a = '''            if st['water'] < 60:
                t = p.cmd('drink wineskin', 2.0)
                st = p.hp()
                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                    p.cmd('drink wineskin 2', 2.0)
                    refill_water(p)
                    st = p.hp()
'''
b = '''            if st['water'] < 60:
                t = p.cmd('drink wineskin', 2.0)
                if '什么' in t:                    # no container carried -> verb unknown
                    log('drink -> %r: no liquid container, recovering gear' % t.strip()[:30])
                    recover_gear(p)
                    if not p.navigate(band.room):
                        raise RuntimeError('cannot reach %s' % band.room)
                    t = p.cmd('drink wineskin', 2.0)
                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                    t = p.cmd('drink wineskin 2', 2.0)
                    if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                        p.active = []
                        refill_water(p)
                st = p.hp()
'''
assert a in s, 'drink'
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
