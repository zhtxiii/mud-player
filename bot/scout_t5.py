# -*- coding: utf-8 -*-
"""scout_t5.py - task 5: hurt_drug (金疮药) measurement.

Reads the price from the vendor, buys one if affordable while wounded, applies
it and measures 精/气/神 before/after.  hurt_drug.c: apply -> eff_kee += min(20,
max_kee - eff_kee), no effect while fighting or unwounded.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now, coin_total

OUT = os.path.join(EV, 't5_drug.json')


def coins(s):
    t = s.cmd('inventory', 3.0)
    return coin_total(t)


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        rec['coins'] = coins(s)
        rec['hp0'] = s.hp()
        log('coins=%d hp=%s' % (rec['coins'], rec['hp0']))
        ok = s.go_to('桑邻药铺')
        rec['walk_ok'] = ok
        if not ok:
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        t = s.cmd('list', 2.5)
        rec['list'] = t.strip()[:400]
        log('list: %r' % rec['list'][:200])
        st = s.hp()
        k = st.get('kee', (0, 1))
        wounded = len(k) == 2 and k[1] < 99
        rec['wounded'] = wounded
        if rec['coins'] < 2100:
            rec['result'] = ('not affordable: medicine costs 2000 文 (value in hurt_drug.c), '
                             'scout holds %d coins; effect per code: eff_kee += min(20, '
                             'max_kee-eff_kee), out of combat only' % rec['coins'])
            log(rec['result'])
        elif not wounded:
            rec['result'] = 'not wounded (eff_kee full) - apply would refuse; buying skipped'
            log(rec['result'])
        else:
            t = s.cmd('buy medicine', 3.0)
            rec['buy'] = t.strip()[:200]
            log('buy: %r' % rec['buy'][:120])
            before = s.hp()
            time.sleep(1.0)
            t = s.cmd('apply medicine', 3.0)
            rec['apply'] = t.strip()[:250]
            time.sleep(1.5)
            after = s.hp()
            rec['hp_before'] = before
            rec['hp_after'] = after
            log('before=%s after=%s' % (before, after))
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    finally:
        s.close()


if __name__ == '__main__':
    main()
