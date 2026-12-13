# -*- coding: utf-8 -*-
"""scout_t1.py - task 1: measure the combat heartbeat.

Walk the scout to 灵心观 石英岩石阶2, spar (fight) 玄真 (xuan jen), and
timestamp every combat line the server sends us.  The intervals between my
own attack lines reveal the server heartbeat.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 't1_heartbeat.json')
RAW = os.path.join(EV, 't1_raw_chunks.log')

# lines where *I* start an attack (message_vision shows the actor as 你);
# texts come from race human.c default actions / learned moves
MY_ATTACK = re.compile(r'^你(挥拳|往|对准|提起拳头|使一招|大喝|扑|踢|打|抓|拍|揪|拳|脚|跃|攻)')
RESULT = re.compile(r'^结果')
FIGHT_END = re.compile(r'承让|佩服|果然高明|结束了这场比试')


def main():
    s = Scout()
    try:
        st0 = s.hp()
        look0 = s.cmd('look', 2.0)
        rec = {'start_time': now(), 'cid': CID, 'hp0': st0,
               'start_room': s.room(), 'look0': look0[:400]}
        log('created/homed in %r; hp=%s' % (rec['start_room'], st0))
        ok = s.go_to('石英岩石阶2')
        rec['walk_ok'] = ok
        rec['room'] = s.room()
        log('at %r (walk_ok=%s)' % (rec['room'], ok))
        if not ok:
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        rec['look_here'] = s.cmd('look', 2.0)[:800]
        attacks = []          # (t, line) of my attack lines
        bouts = []

        def recover(max_wait=90):
            """wait until kee is back above 80 % of effective"""
            dl = time.time() + max_wait
            while time.time() < dl:
                st = s.hp()
                k = st.get('kee')
                if k and len(k) == 2 and k[0] >= 0.8 * k[1]:
                    return True
                time.sleep(2.0)
            return False

        for bout in range(1, 5):
            if len(attacks) >= 20:
                break
            if s.alert == 'UNCONSCIOUS':
                log('unconscious - waiting to wake up')
                time.sleep(35)
                s.alert = None
            recover()
            s.stamper.reset()              # fresh chunk window per bout
            s.c.consume()
            t0 = time.time()
            ans = s.cmd('fight xuan jen', 3.0)
            accepted = ('出招吧' in ans or '奉陪' in ans)
            log('bout %d: accepted=%s ans=%r' % (bout, accepted, ans.strip()[:120]))
            # listen passively (no commands -> no robot risk)
            deadline = time.time() + 40
            why = 'deadline'
            while time.time() < deadline and len(attacks) < 22:
                time.sleep(0.5)
                for t, ln in s.stamper.line_times():
                    if MY_ATTACK.search(ln):
                        attacks.append((t, ln))
                u = s.c.unread()
                if FIGHT_END.search(u):
                    why = 'fight-end: %r' % u[-160:]
                    break
                if s.c.closed:
                    why = 'closed'
                    break
            log('listen ended (%s), attacks so far=%d' % (why, len(attacks)))
            s.c.consume()
            bouts.append({'bout': bout, 'accepted': accepted, 't0': t0, 't1': time.time()})
            if s.c.closed:
                break
            tail = s.cmd('look', 2.0)
            log('after bout: %r' % tail[:150])
        rec['bouts'] = bouts
        ts = [t for t, ln in attacks]
        iv = [round(ts[i + 1] - ts[i], 3) for i in range(len(ts) - 1)]
        rec['my_attacks'] = [(round(t, 3), ln[:100]) for t, ln in attacks]
        rec['intervals'] = iv
        if iv:
            rec['mean_iv'] = round(sum(iv) / len(iv), 3)
            srt = sorted(iv)
            rec['median_iv'] = srt[len(srt) // 2]
        s.stamper.dump(RAW)
        st1 = s.hp()
        rec['hp1'] = st1
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('intervals=%s' % iv[:25])
        log('mean=%s median=%s n=%d' % (rec.get('mean_iv'), rec.get('median_iv'), len(iv)))
    finally:
        s.close()


if __name__ == '__main__':
    main()
