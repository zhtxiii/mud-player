# -*- coding: utf-8 -*-
"""scout_t3.py - task 3: 3-minute spar statistics against the 晚月庄 婢女.

fight girl at 晚月庄大厅; collect her attack rate, damage, my defenses, exp gain.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 't3_girl.json')
RAW = os.path.join(EV, 't3_raw_chunks.log')
HER_ATK = re.compile(r'^(婢女|少女)(对准|挥拳|往|提起|使一招|大喝|扑|踢|打|抓|揪|拳|脚)')
END_PAT = re.compile(r'承让|佩服，佩服|果然高明')
MY_ATK = re.compile(r'^你(对准|挥拳|往|提起|使一招|大喝|扑|踢|打|抓|揪|拳|脚)')


def parse_hp(t):
    out = {}
    for k, pat in (('gin', '精'), ('kee', '气'), ('sen', '神'), ('exp', '经验'), ('pot', '潜能')):
        m = re.findall(pat + r'：\s*(\d+)/\s*(\d+)', t) if k != 'exp' and k != 'pot' else re.findall(pat + r'：\s*(\d+)', t)
        if m:
            out[k] = m[-1]
    return out


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        rec['hp0'] = s.hp()
        ok = s.go_to('晚月庄大厅')
        rec['walk_ok'] = ok
        rec['room'] = s.room()
        log('at %r (ok=%s)' % (rec['room'], ok))
        if not ok:
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        look = s.cmd('look', 2.5)
        rec['look'] = look[:600]
        has_girl = '婢女' in look
        log('girl present: %s' % has_girl)
        if not has_girl:
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        # wait for full kee before the measurement window (bouts end instantly
        # when a hit lands on a low-kee body)
        wait0 = time.time()
        while time.time() - wait0 < 300:
            st = s.hp()
            k = st.get('kee')
            if k and len(k) == 2 and k[1] >= 99 and k[0] >= k[1]:
                break
            time.sleep(4.0)
        rec['rest_wait'] = round(time.time() - wait0, 1)
        rec['hp_ready'] = s.hp()
        log('ready after %ss: %s' % (rec['rest_wait'], rec['hp_ready']))
        t_start = time.time()
        window = 180.0
        s.stamper.reset()
        s.c.consume()
        bouts = []
        while time.time() - t_start < window:
            # engage if not already fighting
            ans = s.cmd('fight girl', 3.0)
            bouts.append({'t': round(time.time() - t_start, 1),
                          'ans': ans.strip()[:200]})
            log('fight girl -> %r' % ans.strip()[:110])
            # listen for the bout end (first landed hit ends it: <= ~6 s)
            t_eng = time.time()
            while time.time() - t_eng < 12 and time.time() - t_start < window:
                time.sleep(0.8)
                u = s.c.unread()
                if END_PAT.search(u):
                    s.c.consume()
                    break
                if s.alert:
                    break
            if s.alert:
                break
        # stop: leave the room to break any remaining fight
        rec['listen_dur'] = round(time.time() - t_start, 1)
        s.go_to('晚月庄前庭')
        s.go_to('碎石小径')
        time.sleep(2.0)
        rec['hp1'] = s.hp()
        lines = s.stamper.line_times()
        s.stamper.dump(RAW)
        her = [(t, ln) for t, ln in lines if HER_ATK.match(ln)]
        mine = [(t, ln) for t, ln in lines if MY_ATK.match(ln)]
        results = [(t, ln) for t, ln in lines if ln.startswith('结果')]
        endlines = [(t, ln) for t, ln in lines if END_PAT.search(ln)]
        rec['her_attack_n'] = len(her)
        if len(her) > 1:
            iv = [her[i + 1][0] - her[i][0] for i in range(len(her) - 1)]
            rec['her_attack_iv_mean'] = round(sum(iv) / len(iv), 3)
        rec['her_attacks'] = [(round(t, 2), ln[:80]) for t, ln in her[:60]]
        rec['my_attack_n'] = len(mine)
        rec['result_n'] = len(results)
        rec['result_lines'] = [ln[:80] for _, ln in results[:40]]
        rec['end_lines'] = [ln[:80] for _, ln in endlines]
        # defense lines: everything addressed to me that is not her attack start
        defs = [(round(t, 2), ln[:80]) for t, ln in lines
                if ('你' in ln) and not HER_ATK.match(ln) and not MY_ATK.match(ln)
                and ('闪' in ln or '挡' in ln or '格' in ln or '避开' in ln or '偏' in ln or '避开' in ln)]
        rec['my_defense_lines'] = defs[:60]
        rec['my_defense_n'] = len(defs)
        rec['bouts'] = bouts
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('her attacks=%d (%s/s), results=%d, defenses=%d, my attacks=%d' % (
            len(her), round(len(her) / max(1, rec['listen_dur']), 2), len(results),
            len(defs), len(mine)))
        log('hp0=%s hp1=%s' % (rec['hp0'], rec['hp1']))
    finally:
        s.close()


if __name__ == '__main__':
    main()
