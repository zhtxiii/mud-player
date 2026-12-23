#!/usr/bin/env python3
"""copy_rekit.py - the copy's kit bought and taken back by ordinary play (2026-12-23), after its death of 06:49:50.

The things the user's session of 05:58-06:21 left on the floor of 晚月庄大厅 (竹剑, 鬼头刀, 牛皮盾, two water
bags, buns...) were destroyed with that room: feature/clean_up.c - a room nobody is in is destructed after a
while, with all that lies in it.  Things survive on a floor only where somebody logs in every few minutes
(城隍庙).  So, in one login, while mud-copy is stopped:
  * 兵器屋 of 绮云镇 (u/cloud/npc/weaponor.c): a 牛皮盾 ("leather shield", 340 文; /obj/weapon/shield.c - armour
    5, defence 3, what the one of the secret room is too) - not the free one under 兵器储藏室: its way up exists
    only for a room that was loaded before the floor opened, and it is not loaded now (the copy would be shut in);
  * the 竹剑 of 兵器储藏室 (copy_run.fetch_gear);
  * the 鬼头刀 of a bandit of 卧龙岗 (copy_blade.bandit_blade: they attack whoever enters and never strike);
  * two water bags of 饮风客栈 (20 文 each), four buns of 卖包子的 in 南门广场 (15 文 each);
  * home to 城隍庙, saved there, quit (copy_run.end_session).
Before anything else the body is looked at: the death of 06:49:50 came of a login that did not (the poison of
蓝止萍 was still on the body): a ghost, or a wounded greatest 神 or 气, and nothing is walked.
    python3 -X utf8 tools/copy_rekit.py      # output: this script's stdout; the raw log in bot/logs/xingchener/
"""
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))        # bot/: copy_run and its modules
sys.path.insert(0, HERE)
import copy_run as R                      # binds txlib to the copy before anything else takes its paths
import copy_blade as CB
import bot
import bot2 as b
import tx_boot
import txlib
import tx_sched as T
import tx_run as X
from txlib import Player2, go_to, hp, log

SHOP, SELLER = '兵器屋', 'weaponor'
SEN_MAX, KEE_MAX = 100, 2997              # the copy's greatest 神 and 气 when it is whole (the save: eff_sen 100, max_kee 2997)


def body(p):
    """The body as the login found it.  X.Dead for a ghost, RuntimeError for a body that is not whole - the
    poison of 06:49 showed as 气 2755/2997 and 神 4/5, five ticks before the end."""
    room = p.room()
    if room == X.DEATH_ROOM:
        raise X.Dead('ghost at login')
    st = hp(p)
    k, s = st.get('kee', (0, 0, 0, 0)), st.get('sen', (0, 0, 0, 0))
    log('rekit: login in %s: exp %d pot %d  气 %d/%d (%d %%)  神 %d/%d (%d %%)  内力 %s' % (
        room, st['exp'][0], st['pot'][0], k[0], k[1], k[2], s[0], s[1], s[2], st.get('force')))
    if s[1] < SEN_MAX or k[1] < KEE_MAX - 60:
        raise RuntimeError('the body is not whole (气 %d/%d, 神 %d/%d): a condition on it - nothing is walked' % (
            k[0], k[1], s[0], s[1]))
    return st


def show(p, cmd, keep=None, width=400):
    t = X.ask(p, cmd, 0.3, 2.0)
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    if keep:
        lines = [l for l in lines if keep(l)]
    log('rekit: %s -> %s' % (cmd, ' | '.join(lines)[:width]))
    if p.room() == X.DEATH_ROOM:
        raise X.Dead('again')
    return t


def carried(p):
    return [l.strip() for l in X.carried(p).splitlines() if l.strip() and l.strip() != '>']


def fetch_sword(p):
    """The 竹剑 of 兵器储藏室 (copy_run.fetch_gear without its X.stopped(): the STOP file of the training, "won: ...",
    is still there and makes that true).  The hall, where 顾星尘's things lie, is not entered."""
    ok = False
    if go_to(p, R.STORAGE, allow=(R.SCHOOL_GATE,)):
        if '竹剑' in X.ask(p, 'look', 0.3, 2.0):
            t = X.ask(p, 'get sword', 0.3, 1.5)
            log('rekit: get sword -> %s' % t.strip()[-80:].replace('\n', ' '))
        ok = '竹剑' in (X.carried(p) or '')
        log('rekit: the 竹剑 %s (in %s)' % ('carried' if ok else 'not found', p.room()))
    else:
        log('rekit: no way to %s (in %s)' % (R.STORAGE, p.room()))
    return ok


def bandits(p, deadline):
    """The 鬼头刀 of a bandit of 卧龙岗 (copy_blade.bandit_blade without its X.stopped(), and `rushing` kept
    until the ridge is left: the bandits' "attack" lines that come late must not raise Danger).  The body may
    already be on the ridge (07:07:37: that script left it there, link-dead, the bandits on it)."""
    if CB.has_blade(p):
        return 'done'
    was = p.rushing
    p.rushing = True
    r = 'lost'
    try:
        if not go_to(p, CB.RIDGE):
            log('rekit: %s not reached (in %s)' % (CB.RIDGE, p.room()))
            return 'lost'
        def loot_corpses():
            """What lies in the bandits' corpses (07:07:36: they attacked the copy and were dead the next second -
            its 杀气 is above its 评价, so it strikes back at whoever sets upon it; no stance is needed then)."""
            t = X.ask(p, 'look', 0.2, 1.0)
            k = len(re.findall(r'尸体\(', t))
            for i in range(1, k + 1):
                X.ask(p, 'get blade from corpse %d' % i if k > 1 else 'get blade from corpse', 0.15, 0.8)
                if CB.has_blade(p):
                    break
            if not CB.has_blade(p):
                X.ask(p, 'get blade', 0.2, 1.0)            # a corpse that has blown away leaves its things on the ground
            log('rekit: corpses %d - the blade carried: %s' % (k, CB.has_blade(p)))
            return CB.has_blade(p)

        if not loot_corpses():
            while time.time() < deadline:
                X.EV.drain(0.2, 0.5)
                t = X.ask(p, 'look', 0.3, 2.0)
                if CB.LIVING.search(t):
                    break
                if re.search(r'尸体\(', t):
                    time.sleep(3)
                    if loot_corpses():
                        break
                time.sleep(20)
            else:
                log('rekit: no %s in %s before the deadline' % (CB.NAME, CB.RIDGE))
                return 'none'
        if not CB.has_blade(p):
            time.sleep(3)                                  # they attack at once, and are dead in seconds
            for _ in range(10):
                if CB.has_blade(p) or not CB.LIVING.search(X.ask(p, 'look', 0.2, 1.0)):
                    break
                time.sleep(2)
            log('rekit: bandits -> %s' % ('done' if loot_corpses() else 'none'))
        if CB.has_blade(p):
            return 'done'
        X.ask(p, 'wield sword', 0.3, 1.5)
        X.ask(p, 'enable sword fonxansword', 0.3, 1.0)
        X.ask(p, 'enable parry fonxansword', 0.3, 1.0)
        st = hp(p)
        eff = st['kee'][1]
        X.ask(p, 'kill %s' % CB.RID, 0.3, 2.0)
        t0 = t_look = time.time()
        done = False
        while time.time() < min(deadline, t0 + 240):
            w = X.watch(X.EV.drain(0.2, 0.5))
            if w in ('down', 'fled', 'dead'):
                log('rekit: %s while fighting the bandits' % w)
                break
            if time.time() - t_look >= 3:
                t_look = time.time()
                st = hp(p)
                if st['kee'][0] < 0.45 * eff:
                    log('rekit: 气 %d - leaving the bandits' % st['kee'][0])
                    break
                if not CB.LIVING.search(X.ask(p, 'look', 0.2, 1.0)):
                    done = True
                    break
                if '加油' not in X.ask(p, 'fight %s' % CB.RID, 0.1, 0.5):
                    X.ask(p, 'kill %s' % CB.RID, 0.2, 1.0)
        if not done:
            return 'lost'
        time.sleep(1.0)
        t = X.ask(p, 'look', 0.2, 1.0)
        k = len(re.findall(r'尸体\(', t))
        for i in range(1, k + 1):
            X.ask(p, 'get blade from corpse %d' % i if k > 1 else 'get blade from corpse', 0.15, 0.8)
            if CB.has_blade(p):
                break
        r = 'done' if CB.has_blade(p) else 'none'
        log('rekit: bandits -> %s (%d corpses)' % (r, k))
    finally:
        X.ask(p, 'unwield sword', 0.3, 1.0)
        T.S['stance'] = None
        if p.room() == CB.RIDGE:
            go_to(p, R.HOME)
        X.EV.drain(0.5, 2.0)
        p.rushing = was
    return r


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tx_boot.overrides()
    bot.Player.cmd0 = X.cmd0
    b.GEAR_ROOMS = (R.HOME,)
    T.load_state()
    X.load_state()
    R.load()
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(R.MYLOG, 'rekit-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = R.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    c = R.cfg()
    out, code = [], 0
    try:
        p.rushing = True                  # the body may be on 卧龙岗 still, the bandits on it
        time.sleep(2)
        p.c.consume()
        body(p)
        X.EV.drain(0.3, 1.5)
        if p.room() != CB.RIDGE:
            p.rushing = False
        have = carried(p)
        log('rekit: carrying %s' % have)
        if not any('牛皮盾' in l for l in have):
            if not go_to(p, SHOP):
                raise ConnectionError('shop not reached')
            show(p, 'list', lambda l: 'shield' in l.lower() or '盾' in l)
            t = X.ask(p, 'buy leather shield from %s' % SELLER, 0.3, 2.0)
            log('rekit: buy leather shield -> %s' % t.strip().replace('\n', ' | ')[-120:])
            t = X.ask(p, 'wear shield', 0.3, 1.5)
            log('rekit: wear shield -> %s' % t.strip().replace('\n', ' | ')[-80:])
        if not any('竹剑' in l for l in carried(p)):
            fetch_sword(p)
        if p.room() != CB.RIDGE:           # off the ridge: the bandits' late lines have had time to come
            X.EV.drain(0.5, 2.0)
            p.rushing = False
        if not CB.has_blade(p):
            st = hp(p)
            if any('竹剑' in l for l in carried(p)) and st['kee'][0] >= 0.8 * st['kee'][1] and \
                    st.get('force') and st['force'][0] >= R.FORCE_SAFE:
                log('rekit: bandits -> %s; carrying %s' % (bandits(p, time.time() + 900), carried(p)))
            else:
                log('rekit: not fit for the bandits now: 气 %s 内力 %s; carrying %s' % (st.get('kee'), st.get('force'), carried(p)))
        if not R.gear(p, c):
            log('rekit: no water bag (gear false)')
        if sum('酒袋' in l for l in carried(p)) < 2 and go_to(p, R.INN):
            X.ask(p, 'buy wineskin from waiter', 0.3, 1.5)
        if go_to(p, R.WATER_ROOM):
            n = sum('包子' in l for l in carried(p))
            while n < 4:                      # four buns, one buy at a time; the count of what is carried decides
                X.ask(p, 'buy dumpling from dumpling seller', 0.3, 1.5)
                m = sum('包子' in l for l in carried(p))
                log('rekit: buy dumpling -> %d carried' % m)
                if m <= n:
                    break
                n = m
        log('rekit: carrying at the end: %s' % carried(p))
        st = hp(p)
        log('rekit: end - exp %d pot %d  气 %d/%d  神 %d/%d  内力 %d/%d' % (
            st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1], st['sen'][0], st['sen'][1], st['force'][0], st['force'][1]))
    except X.Dead:
        code = 2
        log('rekit: DEAD (in %s)' % p.room())
        R.bark('副本：死了', '顾星尘二 补装备时死了（%s）。' % p.room(), ring=True)
        try:
            X.ghost_home(p, out)
        except Exception as e:                                  # noqa: BLE001
            log('after death: %r' % (e,))
    except (ConnectionError, X.Danger) as e:
        log('rekit LOST: %r' % (e,))
        code = 3
    except Exception:
        log('rekit CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        if code != 3:
            R.end_session(p, out)
    return code


if __name__ == '__main__':
    sys.exit(main())
