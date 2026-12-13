# -*- coding: utf-8 -*-
"""scout_t2c.py - decisive experiment: can a fresh body hit a dog at all?

One long bout (up to 30 s) from full health; classify every exchange; then a
second bout.  Reports the observed dodge/parry/hit rates.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 't2c_probe.json')
RAW = os.path.join(EV, 't2c_raw_chunks.log')


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        t = s.cmd('score', 2.5)
        m = re.search(r'攻击力：\s*\d+\s*\(\+(\d+)\)', t)
        m2 = re.search(r'膂力.*?(\d+)', t)
        rec['score_head'] = t[:500]
        rec['hp0'] = s.hp()
        log('hp0=%s' % rec['hp0'])
        s.go_to('黄土小径3')
        s.go_to('黄土小径2')
        s.c.consume()
        s.stamper.reset()
        t0 = time.time()
        ans = s.cmd('kill dog', 3.0)
        rec['engage'] = ans.strip()[:150]
        log('engage: %r' % ans.strip()[:90])
        # 30 s of pure combat observation
        while time.time() - t0 < 30:
            time.sleep(1.0)
            if s.alert:
                break
        s.c.consume()
        # break off and read the room
        for d in ('west', 'east'):
            t = s.cmd(d, 2.0)
            if '▲' in t:
                break
        time.sleep(2.0)
        rec['hp1'] = s.hp()
        lines = s.stamper.line_times()
        s.stamper.dump(RAW)
        my_atk = [(round(t, 2), ln) for t, ln in lines if re.match(r'^你(对准|往|提起|挥拳|使一招)', ln)]
        # outcome = the line right after my attack line
        outcomes = []
        for i, (t, ln) in enumerate(my_atk):
            nxt = lines[i + 1][1] if i + 1 < len(lines) else ''
            outcomes.append(nxt[:70])
        dodged = sum(1 for o in outcomes if '躲' in o or '避开' in o or '偏' in o)
        parried = sum(1 for o in outcomes if '挡' in o or '格' in o or '架' in o)
        hits = [o for o in outcomes if o.startswith('结果') and '躲' not in o]
        rec['my_attacks'] = [(tt, ln[:70]) for tt, ln in my_atk]
        rec['outcomes'] = outcomes
        rec['summary'] = {'attacks': len(my_atk), 'dodged': dodged,
                          'parried': parried, 'hit_lines': hits[:10]}
        # dog's damage to me
        dog_atk = [(round(t, 2), ln[:70]) for t, ln in lines if ln.startswith('野狗') and ('咬' in ln or '抓' in ln or '扑' in ln or '蹬' in ln)]
        rec['dog_attacks'] = dog_atk[:30]
        rec['dog_attack_n'] = len(dog_atk)
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('attacks=%d dodged=%d parried=%d hits=%d' % (
            len(my_atk), dodged, parried, len(hits)))
        log('dog attacks on me: %d; hp1=%s' % (len(dog_atk), rec['hp1']))
    finally:
        s.close()


if __name__ == '__main__':
    main()
