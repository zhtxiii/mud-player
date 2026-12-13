# -*- coding: utf-8 -*-
"""scout_t2b.py - bellicosity measurement, attempt 2.

1. Retrieve the scout's corpse at 黄土小径3 (it holds the waterskin/food bought
   before the link-dead death).
2. Bare-hand kill three 野狗 at 黄土小径2, one at a time, with early flee and
   full recovery between bouts; `score` after every kill.
3. Record the 肥岩蛭 evaluation.
"""
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 't2_kill.json')
RAW = os.path.join(EV, 't2_raw_chunks.log')
SCORE_SHA = re.compile(r'杀\s*气：\s*(\d+)')
SCORE_MKS = re.compile(r'总共杀过\s*(\d+)')
SCORE_EXP = re.compile(r'实战经验：\s*(\d+)')
DEATH_PAT = re.compile(r'死了|断气|毙命|尸体|倒在地上')


def my_score(s):
    t = ANSI_free(s.score())
    m1, m2, m3 = SCORE_SHA.search(t), SCORE_MKS.search(t), SCORE_EXP.search(t)
    return {'bellicosity': int(m1.group(1)) if m1 else None,
            'MKS': int(m2.group(1)) if m2 else None,
            'exp': int(m3.group(1)) if m3 else None, 'raw': t[:500]}


def ANSI_free(t):
    import re as _re
    return _re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]').sub('', t)


def full_hp(s, min_eff=92):
    st = s.hp()
    k = st.get('kee')
    g, se = st.get('gin'), st.get('sen')
    return bool(k and g and se and k[1] >= min_eff and k[0] >= k[1] - 4
                and g[0] >= g[1] and se[0] >= se[1])


def rest_full(s, max_wait=600, min_eff=92):
    t0 = time.time()
    while time.time() - t0 < max_wait:
        if full_hp(s, min_eff):
            return True
        time.sleep(3.0)
    return full_hp(s, min_eff)


def flee_room(s, away_from='黄土小径2'):
    for d in ('west', 'east', 'south', 'north'):
        t = s.cmd(d, 2.0)
        if '▲' in t and s.room() != away_from:
            return True
    return False


def kill_dog(s, max_wait=150):
    hp0 = s.hp()
    t0 = time.time()
    ans = s.cmd('kill dog', 3.0)
    rec = {'t0': t0, 'engage': ans.strip()[:150], 'hp0': hp0}
    log('engage: %r' % ans.strip()[:90])
    s.stamper.reset()
    s.c.consume()
    last_hp = time.time()
    down_seen = 0
    while time.time() - t0 < max_wait:
        time.sleep(0.6)
        u = s.c.unread()
        if s.alert:
            rec['alert'] = s.alert
            break
        if '死了' in u or '断气' in u or '毙命' in u or '尸体' in u:
            rec['dead'] = True
            rec['death_line'] = [ln for ln in u.split('\n') if DEATH_PAT.search(ln)][-1][:100]
            rec['t_kill'] = time.time()
            break
        if '倒在地上' in u:
            down_seen += 1          # unconscious dog: keep hitting until dead
            rec['down_seen'] = down_seen
        if time.time() - last_hp >= 5:
            last_hp = time.time()
            st = s.hp()
            k = st.get('kee')
            if k and (k[0] < 50 or k[1] < 65):
                flee_room(s)
                rec['fled'] = True
                rec['hp_flee'] = k
                log('broke off, kee=%s' % (k,))
                return rec
    else:
        rec['timeout'] = True
    s.c.consume()
    rec['dur'] = round(rec.get('t_kill', time.time()) - t0, 1)
    return rec


def find_room_with_dog(s):
    for _ in range(5):
        if s.room() != '黄土小径2' and not s.go_to('黄土小径2'):
            time.sleep(2.0)
            continue
        t = s.cmd('look', 2.0)
        n = len(re.findall(r'野狗\(', t))
        if n >= 1:
            return True
        time.sleep(6.0)          # no dog: wait for wanderers
    return False


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        rec['room0'] = s.room()
        rec['hp0'] = s.hp()
        log('start at %r hp=%s' % (rec['room0'], rec['hp0']))
        # ---- 1. corpse retrieval ----
        if s.go_to('黄土小径3'):
            t = s.cmd('look', 2.5)
            if '尸体' in t:
                t2 = s.cmd('get all from corpse', 3.0)
                rec['corpse_loot'] = t2.strip()[:300]
                log('corpse loot: %r' % rec['corpse_loot'][:150])
            else:
                rec['corpse_loot'] = 'no corpse visible'
                log('no corpse at 黄土小径3')
        # retreat and top up water if the skin came back
        s.go_to('饮风客栈')
        t = s.cmd('inventory', 3.0)
        rec['inv_after_loot'] = ANSI_free(t)[:400]
        log('inv: %r' % rec['inv_after_loot'][:200])
        if 'Wineskin' in t or '酒袋' in t:
            s.go_to('南门广场')
            s.cmd('fill wineskin', 2.5)
            s.go_to('饮风客栈')
            s.cmd('drink wineskin', 2.0)
        rec['rest1'] = rest_full(s)
        rec['hp_ready'] = s.hp()
        log('ready: hp=%s' % (rec['hp_ready'],))
        s.cmd('set wimpy 40', 2.0)       # auto-flee at 40 % for the kill bouts
        # ---- 2. the three kills ----
        kills = []
        for i in range(3):
            if not rest_full(s):
                log('could not recover fully before kill %d' % (i + 1))
            if not find_room_with_dog(s):
                log('no single dog found for kill %d' % (i + 1))
                break
            s.c.consume()
            k = kill_dog(s)
            k['kill_no'] = i + 1
            k['room'] = s.room()
            kills.append(k)
            if k.get('dead'):
                time.sleep(1.2)
                sc = my_score(s)
                k['score_after'] = sc
                log('kill %d: dur=%.1fs 杀气=%s MKS=%s exp=%s' % (
                    i + 1, k['dur'], sc['bellicosity'], sc['MKS'], sc['exp']))
            if k.get('alert'):
                log('alert %s - stopping kill series' % k['alert'])
                break
            # make sure we are out of the dog room while resting
            if s.room() == '黄土小径2':
                flee_room(s)
        rec['kills'] = kills
        s.cmd('unset wimpy', 2.0)
        rec['score_end'] = my_score(s)
        # ---- 3. leech evaluation ----
        cur = s.room()
        steps = s.route(cur, '岩洞2')
        rec['leech_route_len'] = len(steps) if steps else None
        rec['leech_note'] = ('肥岩蛭(fat_worm.c): combat_exp 3000, str 80, apply/attack 40, '
                             'apply/damage 30, apply/dodge 20, apply/armor 40, max_kee 400; '
                             'we (exp~2, 攻击力 1) cannot land hits and its bites would be lethal.')
        rec['walk_home'] = s.go_to('饮风客栈')
        rec['room_end'] = s.room()
        rec['hp_end'] = s.hp()
        s.stamper.dump(RAW)
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('done: 杀气=%s MKS=%s at %r' % (rec['score_end']['bellicosity'],
                                            rec['score_end']['MKS'], rec['room_end']))
    finally:
        s.close()


if __name__ == '__main__':
    main()
