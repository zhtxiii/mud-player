# -*- coding: utf-8 -*-
"""scout_t6.py - task 6: how much money a fresh scout can gather in 15 minutes.

Sits in 饮风客栈, watches the floor (inn.c respawns 99 coins on room reset),
picks them up with `get all`, records every pickup with a timestamp.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 't6_money.json')


def coin_count(t):
    """'99文钱(Coin)' stacked or many '一文钱(Coin)' lines."""
    m = re.search(r'(\d+)\s*文钱\(Coin\)', t)
    if m:
        return int(m.group(1))
    return len(re.findall(r'文钱\(Coin\)', t))


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        if s.room() != '饮风客栈':
            s.go_to('饮风客栈')
        t = s.cmd('inventory', 3.0)
        start_coins = coin_count(t)
        rec['start_coins'] = start_coins
        pickups = []
        t0 = time.time()
        window = 15 * 60
        look_t = 0.0
        while time.time() - t0 < window:
            time.sleep(3.0)
            t = s.cmd('look', 2.2)
            look_t += 3.2
            if '文钱' in t:
                t2 = s.cmd('get all', 2.5)
                time.sleep(0.5)
                inv = s.cmd('inventory', 3.0)
                n = coin_count(inv)
                pickups.append({'t': round(time.time() - t0, 1),
                                'wall': time.strftime('%H:%M:%S'),
                                'total_after': n})
                log('pickup at t+%.0fs -> total %d coins' % (pickups[-1]['t'], n))
        rec['pickups'] = pickups
        rec['end_coins'] = pickups[-1]['total_after'] if pickups else start_coins
        rec['gained'] = rec['end_coins'] - start_coins
        rec['window_s'] = round(time.time() - t0, 1)
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('money test done: start=%d end=%d gained=%d in %.0f min' % (
            start_coins, rec['end_coins'], rec['gained'], rec['window_s'] / 60))
    finally:
        s.close()


if __name__ == '__main__':
    main()
