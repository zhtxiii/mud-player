# -*- coding: utf-8 -*-
"""scout_t2.py - task 2: bellicosity (杀气) measurement.

Bare-hand `kill` three wild dogs (野狗) at 黄土小径2/3, read 杀气 from `score`
after each kill.  Then evaluate the 肥岩蛭 (fat rock leech) option by route
distance and stats - and skip it if hopeless (it is: 3000 exp, apply/damage 30
bites vs our 0-skill body).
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


def my_score(s):
    t = s.score()
    m1, m2, m3 = SCORE_SHA.search(t), SCORE_MKS.search(t), SCORE_EXP.search(t)
    return {'bellicosity': int(m1.group(1)) if m1 else None,
            'MKS': int(m2.group(1)) if m2 else None,
            'exp': int(m3.group(1)) if m3 else None, 'raw': t[:600]}


def find_dog(s, rooms=('黄土小径2', '黄土小径3', '山路11')):
    for r in rooms:
        if s.room() != r and not s.go_to(r):
            continue
        for _ in range(4):
            t = s.cmd('look', 2.0)
            if re.search(r'野狗\(Dog\)|野狗\(', t):
                return r
            time.sleep(2.0)          # dogs wander; wait and look again
    return None


def kill_one(s, target='dog', max_wait=150):
    """kill one animal bare-handed; returns dict about the fight"""
    hp0 = s.hp()
    t0 = time.time()
    ans = s.cmd('kill ' + target, 3.0)
    rec = {'t0': t0, 'engage': ans.strip()[:200], 'hp0': hp0}
    log('kill %s: %r' % (target, ans.strip()[:100]))
    end_pat = re.compile(r'死了|断气|倒在地上|毙命|尸体')
    s.stamper.reset()
    while time.time() - t0 < max_wait:
        time.sleep(0.7)
        u = s.c.unread()
        if s.alert:                          # 我方出事 (died / unconscious)
            rec['alert'] = s.alert
            break
        if end_pat.search(u):
            rec['dead'] = True
            rec['t_kill'] = time.time()
            rec['death_text'] = [ln for ln in u.split('\n')
                                 if end_pat.search(ln)][-1][:100]
            break
        if int(time.time() - t0) % 8 == 0:
            st = s.hp()
            if st.get('kee'):
                k = st['kee']
                if k[0] < 35:                # hurt badly: break off
                    s.c.consume()
                    for d in ('west', 'east', 'south', 'north'):
                        t2 = s.cmd(d, 2.0)
                        if '▲' in t2:
                            break
                    rec['fled'] = True
                    log('kee low (%s), broke off to %r' % (k, s.room()))
                    return rec
            time.sleep(1.0)
    else:
        rec['timeout'] = True
    s.c.consume()
    rec['dur'] = round((rec.get('t_kill', time.time()) - t0), 1)
    rec['hp1'] = s.hp()
    return rec


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        rec['room0'] = s.room()
        rec['score0'] = my_score(s)
        log('start room %r score0=%s' % (rec['room0'], rec['score0']['bellicosity']))
        kills = []
        for i in range(3):
            room = find_dog(s)
            rec['dog_room_%d' % i] = room
            if not room:
                log('no dog found for kill %d' % (i + 1))
                break
            s.c.consume()
            k = kill_one(s)
            k['kill_no'] = i + 1
            k['room'] = s.room()
            time.sleep(1.0)
            sc = my_score(s)
            k['score_after'] = sc
            kills.append(k)
            log('kill %d done in %ss dead=%s fled=%s -> 杀气=%s MKS=%s' % (
                i + 1, k.get('dur'), k.get('dead'), k.get('fled'),
                sc['bellicosity'], sc['MKS']))
            if k.get('alert') or k.get('fled'):
                # recover before the next one
                dl = time.time() + 90
                while time.time() < dl:
                    st = s.hp()
                    if st.get('kee') and st['kee'][0] >= 90:
                        break
                    time.sleep(2.0)
            s.c.consume()
        rec['kills'] = kills
        rec['score_end'] = my_score(s)
        # evaluate the leech option: route distance from here
        cur = s.room()
        steps = s.route(cur, '岩洞2')
        rec['leech_route_len'] = len(steps) if steps else None
        rec['leech_note'] = ('肥岩蛭: combat_exp 3000, str 80, apply/attack 40, '
                             'apply/damage 30, apply/dodge 20, apply/armor 40, kee 400 '
                             '(mudlib d/goathill/npc/fat_worm.c) - vs our 0-exp body: '
                             'we cannot land hits, its bites would wound ~30+ each.')
        log('leech route from %r: %s steps' % (cur, rec['leech_route_len']))
        # walk home to a safe room before disconnecting
        rec['walk_home_ok'] = s.go_to('饮风客栈')
        rec['room_end'] = s.room()
        s.stamper.dump(RAW)
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('final 杀气=%s MKS=%s room=%r' % (
            rec['score_end']['bellicosity'], rec['score_end']['MKS'], rec['room_end']))
    finally:
        s.close()


if __name__ == '__main__':
    main()
