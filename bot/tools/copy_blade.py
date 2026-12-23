#!/usr/bin/env python3
"""copy_blade.py - the blade part of the user's order of 2026-12-23 04:3x (verbatim): “把潜能耗掉，提升一下刀法，然后提升
一下高级刀法。然后直接挑战柳淳风。最后总结。”

    python3 -X utf8 tools/copy_blade.py [minutes]     # only while mud-copy is stopped (one character, one login)

Potential cannot be stocked (the game keeps the unspent below 100), so “把潜能耗掉” is done as it comes: the old man
(采药老者, copy_run.farm) for `minutes` at most (default 36), the potential of every stretch self-studied into 刀法 at
once (copy_run.study_block: about 97 potential, three to five levels around 44).  Then a blade: the 鬼头刀 of a bandit
of 卧龙岗 (u/cloud/npc/gangster.c: experience 10,000; they attack whoever enters and never strike - tx_run.kill_bandits
has taken their gold a hundred times), fenced for with the 竹剑 - the stance is made here line by line: tx_sched's
sword_stance maps 封山内功, and every `enable force` sets the inner strength to zero.  Then 春风快刀, the art of 刀法
the copy began with (13 levels, from 顾星尘's save), practised by the engine up to 刀法 with the blade in hand
(copy_run.engine_practice: 40 气 a practice, no 内力).  Home, save, quit.  The bouts that follow are made by
copy_duel.py.  Everything goes to the trainer's logs (long.out, the event log) and to its record; the raw session log
is logs/xingchener/blade-<time>.raw.log.  Exit status 0 all went well, 3 the connection was lost, 2 otherwise.
"""
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import copy_run as R                      # binds txlib to the copy before anything else takes its paths
import copylib as C
import bot
import bot2 as b
import tx_boot
import txlib
import tx_sched as T
import tx_run as X
from txlib import Player2, go_to, hp, log, now, skills, write_record

RIDGE, NAME, RID = '卧龙岗', '卧龙岗强盗', 'gangster'
BLADE = '鬼头刀'
RECORD = 'K-副本训练阶段.txt'               # the trainer's record
LIVING = re.compile(re.escape(NAME) + r'\(')          # the listing names a living one 名字(Id)


def has_blade(p):
    t = X.carried(p)
    return BLADE in t or 'Blade' in t


def study_blade(p, out, c):
    """All the potential in hand into 刀法 (self-study at 南门广场).  The level afterwards."""
    st = hp(p)
    sk = skills(p)
    b0 = X.lv(sk, 'blade')
    if st['pot'][0] >= 1:
        r = R.study_block(p, sk, st, c, out, 'blade', b0 + 8, 'selflearn', R.WATER_ROOM, 20)
        log('blade: self-study -> %r; 刀法 %d, potential %d' % (r, X.lv(skills(p), 'blade'), hp(p)['pot'][0]))
    return X.lv(skills(p), 'blade')


def bandit_blade(p, out, deadline):
    """The 鬼头刀 out of a bandit of 卧龙岗 (tx_run.kill_bandits' way).  'done', 'none' (no bandit came before the
    deadline, or the corpses held no blade), 'lost'."""
    if has_blade(p):
        return 'done'
    was = p.rushing
    p.rushing = True                      # they "attack" on sight and never strike: no Danger
    r, k = 'lost', 0
    try:
        if not go_to(p, RIDGE):
            log('blade: %s not reached (in %s)' % (RIDGE, p.room()))
            return 'lost'
        while time.time() < deadline and not X.stopped() and p.alive():
            X.EV.drain(0.2, 0.5)          # what came in while we walked: an old listing must not count
            if LIVING.search(X.ask(p, 'look', 0.3, 2.0)):
                break
            time.sleep(20)                # none here just now: the room makes two anew at its reset (400 .. 800 s)
        else:
            log('blade: no %s in %s before the deadline' % (NAME, RIDGE))
            return 'none'
        # the 竹剑 with 封山剑法 on 剑法 and 招架, 伏蛟功 left mapped (not tx_sched.sword_stance: it maps 封山内功,
        # and the strength would start over from zero - the engine needs it for 精 afterwards)
        sk = skills(p)
        t = X.ask(p, 'wield sword', 0.3, 1.5)
        T.S['stance'] = 'sword' if ('竹剑' in t or 'Ok' in t or '拿' in t or '握' in t) else None
        X.ask(p, 'enable sword fonxansword', 0.3, 1.0)
        X.ask(p, 'enable parry fonxansword', 0.3, 1.0)
        T.S['sword_mapped'] = T.S['parry_mapped'] = 'fonxansword'
        log('blade: stance - %s | %s' % (X.lv(sk, 'sword'), ' / '.join(
            l.strip() for l in X.ask(p, 'enable', 0.3, 1.5).splitlines() if any(w in l for w in ('剑法', '招架')))))
        st = hp(p)
        T.kee_now(st)
        eff = st['kee'][1]
        X.ask(p, 'kill %s' % RID, 0.3, 2.0)
        t0 = t_look = time.time()
        done = False
        while time.time() < min(deadline, t0 + 240) and not X.stopped() and p.alive():
            w = X.watch(X.EV.drain(0.2, 0.5))     # '你死了' raises in watch; a bandit's end is not ours
            if w in ('down', 'fled', 'dead'):
                log('blade: %s while fighting the bandits' % w)
                break
            if time.time() - t_look >= 3:
                t_look = time.time()
                st = hp(p)
                T.kee_now(st)
                if st['kee'][0] < 0.45 * eff:
                    log('blade: 气 %d - leaving the bandits' % st['kee'][0])
                    break
                if not LIVING.search(X.ask(p, 'look', 0.2, 1.0)):    # none left on its feet
                    done = True
                    break
                if '加油' not in X.ask(p, 'fight %s' % RID, 0.1, 0.5):   # it is not fighting us
                    X.ask(p, 'kill %s' % RID, 0.2, 1.0)
        if not done:
            return 'lost'
        time.sleep(1.0)
        t = X.ask(p, 'look', 0.2, 1.0)
        k = len(re.findall(r'尸体\(', t))
        out.extend(['', '> look (after the fight)', t.strip()[-600:]])
        for i in range(1, k + 1):
            t = X.ask(p, 'get blade from corpse %d' % i if k > 1 else 'get blade from corpse', 0.15, 0.8)
            out.extend(['', '> get blade from corpse', t.strip()])
            if has_blade(p):
                break
        r = 'done' if has_blade(p) else 'none'
        log('blade: %s (%d corpses, the blade carried: %s)' % (r, k, has_blade(p)))
    finally:
        p.rushing = was
        X.ask(p, 'unwield sword', 0.3, 1.0)
        T.S['stance'] = None
    return r


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    minutes = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 36
    tx_boot.overrides()
    bot.Player.cmd0 = X.cmd0
    b.GEAR_ROOMS = (R.HOME,)
    T.load_state()
    X.load_state()
    R.load()
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(R.MYLOG, 'blade-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = R.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out = ['记录 K（续）：顾星尘二（副本）的刀法 - 用户的吩咐 2026-12-23：“把潜能耗掉，提升一下刀法，然后提升一下高级刀法。'
           '然后直接挑战柳淳风。最后总结。”', '记录时间（本机时钟）：' + now()]
    c = R.cfg()
    code = 0
    try:
        p.cmd('look', 2.5)
        R.gear(p, c)
        R.read_force_map(p)
        sk = skills(p)
        T.map_force(p, sk)
        st = T.sync(p)
        if st['force'][0] < R.FORCE_SAFE:
            R.top_up(p, sk, st)              # mapped anew at the login: the strength starts over from zero
            st = T.sync(p)
        b0, a0 = X.lv(sk, 'blade'), X.lv(sk, R.BLADE_ART)
        log('blade: start - 刀法 %d, 春风快刀 %d, potential %d, exp %d, 内力 %d/%d (in %s)' % (
            b0, a0, st['pot'][0], st['exp'][0], st['force'][0], st['force'][1], p.room()))
        t_farm = time.time()
        R.SESSION_END = t_farm + minutes * 60        # the stretches are cut to be over by then (copy_run.farm)
        while time.time() - t_farm < minutes * 60 - 4 * 60 and not X.stopped():
            R.SESSION_END = t_farm + minutes * 60
            st = X.upkeep(p, hp(p), c, p.room())
            sk = skills(p)
            r = R.farm(p, sk, st, c, out)
            st = T.sync(p)
            log('blade: stretch -> %r after %.1f min; potential %d, exp %d' % (
                r, (time.time() - t_farm) / 60, st['pot'][0], st['exp'][0]))
            R.SESSION_END = None
            study_blade(p, out, c)
            if r in ('retired', 'worn', 'not fit', 'not fresh'):
                break
        R.SESSION_END = None
        st = hp(p)
        sk = skills(p)
        b1 = X.lv(sk, 'blade')
        X.event('blade', '刀法 %d -> %d by self-study; exp %d, potential left %d' % (b0, b1, st['exp'][0], st['pot'][0]))
        if not R.go_back(p):
            raise ConnectionError('not home')
        r = bandit_blade(p, out, time.time() + 15 * 60)
        X.event('blade', 'the bandits: %s (blade carried: %s)' % (r, has_blade(p)))
        a1 = a0
        if r == 'done':
            if not R.go_back(p):
                raise ConnectionError('not home')
            st = X.upkeep(p, hp(p), c, R.HOME)
            r3 = R.engine_practice(p, skills(p), st, c, out, R.BLADE_ART)
            sk = skills(p)
            a1 = X.lv(sk, R.BLADE_ART)
            log('blade: practice -> %r; 春风快刀 %d, 刀法 %d' % (r3, a1, X.lv(sk, 'blade')))
            R.top_up(p, sk, hp(p))
        X.ask(p, 'unwield blade', 0.3, 1.0)
        X.ask(p, 'unwield sword', 0.3, 1.0)
        sk = skills(p)
        X.event('blade', 'the end: 刀法 %d -> %d, 春风快刀 %d -> %d, blade carried %s, exp %d' % (
            b0, X.lv(sk, 'blade'), a0, a1, has_blade(p), hp(p)['exp'][0]))
        log('blade: end - 刀法 %d (was %d), 春风快刀 %d (was %d), blade carried %s, exp %d, in %s' % (
            X.lv(sk, 'blade'), b0, a1, a0, has_blade(p), hp(p)['exp'][0], p.room()))
    except X.Dead:
        code = 2
        X.event('death', 'the copy died in the blade session (in %s)' % p.room())
        R.bark('副本：死了', '顾星尘二 在练刀法的那一趟死了（%s）。' % p.room(), ring=True)
        try:
            X.ghost_home(p, out)
        except Exception as e:                                  # noqa: BLE001
            log('after death: %r' % (e,))
    except (ConnectionError, X.Danger) as e:
        log('blade LOST: %r' % (e,))
        code = 3
    except Exception:
        log('blade CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        write_record(RECORD, out)
        if code != 3:
            R.end_session(p, out)
    return code


if __name__ == '__main__':
    sys.exit(main())
