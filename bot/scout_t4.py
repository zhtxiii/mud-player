# -*- coding: utf-8 -*-
"""scout_t4.py - task 4: one `fight` against 林三爷 (coffin-shop boss), 30 s cap.

He is deadly for a fresh body (unarmed 60, str 29, armor 20, kee 800), so the
script bails out at the first damage taken.  It also refuses to enter the room
while 顾星尘 (the training character) is there.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 't4_boxboss.json')
RAW = os.path.join(EV, 't4_raw_chunks.log')
STATUS = r'C:\Users\project\mud\bot\logs\xingchen\status.txt'
HIS_ATK = re.compile(r'^(林三爷|老人)')
END_PAT = re.compile(r'承让|佩服，佩服|果然高明')


def xingchen_room():
    try:
        d = io.open(STATUS, encoding='utf-8', errors='replace').read()
    except OSError:
        return None
    m = re.search(r'room=(\S+)', d)
    return m.group(1) if m else None


def main():
    rec = {'start_time': now(), 'cid': CID}
    s = Scout()
    try:
        rec['hp0'] = s.hp()
        for _ in range(6):
            xr = xingchen_room()
            rec['xingchen_room'] = xr
            if xr != '棺材铺':
                break
            log('顾星尘 is in 棺材铺 (%r) - waiting 60 s' % xr)
            time.sleep(60)
        else:
            rec['aborted'] = 'xingchen in target room'
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        ok = s.go_to('棺材铺')
        rec['walk_ok'] = ok
        rec['room'] = s.room()
        if not ok:
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        look = s.cmd('look', 2.5)
        rec['look'] = look[:700]
        if '顾星尘' in look:
            rec['aborted'] = 'xingchen present in the room'
            s.go_to('西市场')
            log('abort: xingchen showed up in the room')
            return
        s.cmd('set wimpy 30', 2.0)
        s.stamper.reset()
        s.c.consume()
        t0 = time.time()
        ans = s.cmd('fight boxboss', 3.0)
        rec['engage'] = ans.strip()[:250]
        log('fight boxboss -> %r' % ans.strip()[:120])
        # listen; bail out at the first wound
        while time.time() - t0 < 30:
            time.sleep(0.8)
            u = s.c.unread()
            if s.alert:
                rec['alert'] = s.alert
                break
            if END_PAT.search(u):
                rec['ended'] = True
                break
            if '结果' in u:          # a hit landed on someone: check wounds at once
                st = s.hp()
                k = st.get('kee')
                if k and (k[0] < 85 or k[1] < 92):
                    rec['broke_at'] = round(time.time() - t0, 1)
                    rec['hp_broke'] = k
                    log('took damage (%s) after %.1fs - breaking off' % (k, rec['broke_at']))
                    break
        else:
            rec['full_30s'] = True
        # leave the room no matter what
        for d in ('west', 'east', 'south', 'north'):
            t = s.cmd(d, 2.0)
            if '▲' in t:
                break
        s.cmd('unset wimpy', 2.0)
        time.sleep(1.5)
        rec['hp1'] = s.hp()
        rec['room_end'] = s.room()
        lines = s.stamper.line_times()
        s.stamper.dump(RAW)
        his = [(round(t, 2), ln[:90]) for t, ln in lines if HIS_ATK.match(ln)]
        rec['his_attacks'] = his[:40]
        if len(his) > 1:
            iv = [his[i + 1][0] - his[i][0] for i in range(len(his) - 1)]
            rec['his_attack_iv'] = [round(x, 2) for x in iv[:10]]
        rec['key_lines'] = [ln[:90] for _, ln in lines
                            if ('结果' in ln or '承让' in ln or '佩服' in ln or '林三爷' in ln)][:50]
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('his attacks observed: %d; hp0=%s hp1=%s now at %r' % (
            len(his), rec['hp0'], rec['hp1'], rec['room_end']))
    finally:
        s.close()


if __name__ == '__main__':
    main()
