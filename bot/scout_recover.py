# -*- coding: utf-8 -*-
"""scout_recover.py - get the scout back on its feet after the first dog fight.

Picks up the inn floor coins, buys a waterskin + food from the waiter, fills
and drinks until water is full, eats, then waits until 精/气/神 are full
(wounds heal 1 eff-point per heartbeat once there is water in the body).
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 'recover.json')


def coins_in_inventory(t):
    return len(re.findall(r'一文钱\(Coin\)', t))


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'room0': s.room()}
        if rec['room0'] != '饮风客栈':
            ok = s.go_to('饮风客栈')
            rec['walk_ok'] = ok
        s.c.consume()
        t = s.cmd('get all', 2.5)
        rec['get_all'] = t.strip()[:300]
        t = s.cmd('inventory', 3.0)
        n = coins_in_inventory(t)
        rec['coins'] = n
        log('picked up, coins on hand: %d' % n)
        # prices for the record
        t = s.cmd('list', 2.5)
        rec['list'] = t.strip()[:400]
        log('list: %r' % rec['list'][:200])
        buys = []
        for what, how in (('wineskin', 'buy wineskin from waiter'),
                          ('dumpling', 'buy dumpling from waiter'),
                          ('chicken leg', 'buy chicken leg from waiter')):
            t = s.cmd(how, 2.5)
            buys.append((how, t.strip()[:120]))
        rec['buys'] = buys
        # fill and drink
        s.go_to('南门广场')
        t = s.cmd('fill wineskin', 2.5)
        rec['fill'] = t.strip()[:120]
        s.go_to('饮风客栈')
        drinks = 0
        while drinks < 40:
            st = s.hp()
            w = st.get('water', (0, 400))
            if w[0] >= w[1] - 5:
                break
            t = s.cmd('drink wineskin', 2.0)
            if '一滴也不剩' in t or '空的' in t:
                s.go_to('南门广场')
                s.cmd('fill wineskin', 2.5)
                s.go_to('饮风客栈')
            drinks += 1
        rec['drinks'] = drinks
        eats = 0
        while eats < 10:
            st = s.hp()
            f = st.get('food', (0, 400))
            if f[0] >= f[1] - 5:
                break
            t = s.cmd('eat dumpling', 2.0)
            if '没有这样东西' in t or '什么' in t:
                s.cmd('buy dumpling from waiter', 2.5)
                continue
            eats += 1
        rec['eats'] = eats
        log('water drinks=%d food eats=%d' % (drinks, eats))
        # wait for full recovery
        t0 = time.time()
        while time.time() - t0 < 300:
            st = s.hp()
            k, g, se = st.get('kee'), st.get('gin'), st.get('sen')
            if k and g and se and k[0] >= 0.98 * k[1] and k[1] >= 99 and g[0] >= g[1] and se[0] >= se[1]:
                break
            time.sleep(4.0)
        rec['recover_wait'] = round(time.time() - t0, 1)
        rec['hp_end'] = s.hp()
        rec['room_end'] = s.room()
        rec['end_time'] = now()
        log('recovered in %ss: hp=%s at %r' % (rec['recover_wait'], rec['hp_end'], rec['room_end']))
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    finally:
        s.close()


if __name__ == '__main__':
    main()
