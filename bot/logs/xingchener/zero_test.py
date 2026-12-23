#!/usr/bin/env python3
"""zero_test.py - a test of one way to raise the copy's experience (2026-12-23, the user: “探索后续可能涨经验的途径”).

combatd.c skill_power: a fighter whose attack skill is at level 0 has half his experience for attack power - so with
a weapon whose skill he has never learnt (a 匕首: dagger), the copy's power is 104,657 instead of 214,523 (空手),
and a FRESH 采药老者 (dodge power 204,958) pays at once: no warming.  Each paying blow gives the weapon's skill one
point (improve_skill), and at base level 2 the effective level is 1 and the power is the whole experience again:
so `abandon dagger` every few blows keeps the power at half.  This logs in once: buys the dagger at 兵器屋
(u/cloud/weapony.c), walks to 青石峪, fights the old man with the dagger 50 s without abandon (the pay should stop
after about seven blows), then 90 s with `abandon dagger` every twelve seconds, and goes home.  Only while mud-copy
is stopped.  Output: this script's stdout and the trainer's event log.
"""
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))        # bot/: copy_run and its modules
import copy_run as R                      # binds txlib to the copy before anything else takes its paths
import bot
import bot2 as b
import tx_boot
import txlib
import tx_sched as T
import tx_run as X
from txlib import Player2, go_to, hp, log, now
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'tools'))
from copy_rekit import body     # the login guard added after 06:49:50: this test's login without it is what let the poison kill the copy

SHOP = '兵器屋'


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
    p.session_log = os.path.join(R.MYLOG, 'zerotest-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = R.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    c = R.cfg()
    code = 0
    try:
        p.cmd('look', 2.5)
        body(p)                              # a ghost, or a wounded greatest 气 / 神: nothing is walked
        R.gear(p, c)
        st = hp(p)
        log('zero: start - exp %d pot %d (in %s)' % (st['exp'][0], st['pot'][0], p.room()))
        if not go_to(p, SHOP):
            raise ConnectionError('shop not reached')
        t = X.ask(p, 'list dagger', 0.3, 1.5)
        log('zero: list dagger -> %s' % t.strip().replace('\n', ' | ')[-160:])
        t = X.ask(p, 'buy dagger', 0.3, 1.5)
        got = ('匕首' in X.carried(p)) or ('Dagger' in X.carried(p))
        log('zero: buy dagger -> %s | carried: %s' % (t.strip().replace('\n', ' | ')[-120:], got))
        if not got:
            raise RuntimeError('no dagger')
        if not go_to(p, X.POT_PARTNER['room']):
            raise ConnectionError('old man room not reached')
        t = T.say(p, 'look', 0.3, 1.5)
        fresh = '在桐柏山中采药的' in t
        log('zero: the old man: %s' % ('a fresh one' if fresh else 'a copy that was fought: ' + ' / '.join(
            l.strip() for l in t.splitlines() if '老者' in l or '山药蛋' in l)[:120]))
        X.ask(p, 'wield dagger', 0.3, 1.5)
        st0 = hp(p)
        e0, p0 = st0['exp'][0], st0['pot'][0]
        X.ask(p, 'fight old man', 0.3, 2.0)
        t0 = time.time()
        samples = []

        def sample(tag):
            st = hp(p)
            samples.append((tag, round(time.time() - t0), st['exp'][0] - e0, st['pot'][0] - p0))
            log('zero: %-8s t %3d s  exp %+d  pot %+d  kee %d/%d' % (tag, samples[-1][1], samples[-1][2], samples[-1][3],
                                                                   st['kee'][0], st['kee'][1]))

        for _ in range(10):                 # 50 s without abandon
            time.sleep(5)
            if '加油' not in X.ask(p, 'fight old man', 0.1, 0.5):
                log('zero: not fighting any more -> fight again')
            sample('no-aband')
        sk = X.ask(p, 'skills', 0.3, 1.5)
        log('zero: skills line of dagger: %s' % ' / '.join(l.strip() for l in sk.splitlines() if 'dagger' in l.lower())[:160])
        t_ab = time.time()
        for i in range(15):                 # 90 s with abandon every 12 s
            time.sleep(6)
            if i % 2 == 0:
                X.ask(p, 'abandon dagger', 0.2, 1.0)
            if '加油' not in X.ask(p, 'fight old man', 0.1, 0.5):
                log('zero: not fighting any more -> fight again')
            sample('abandon')
        sk = X.ask(p, 'skills', 0.3, 1.5)
        log('zero: skills line of dagger at the end: %s' % (' / '.join(l.strip() for l in sk.splitlines() if 'dagger' in l.lower()) or 'none')[:160])
        p.cmd('surrender', 2.0)
        p.c.consume()
        X.ask(p, 'unwield dagger', 0.3, 1.0)
        st = hp(p)
        a = [s for s in samples if s[0] == 'no-aband']
        b_ = [s for s in samples if s[0] == 'abandon']
        log('zero: RESULT fresh=%s; without abandon: %+d exp in %d s (last 30 s: %+d); with abandon: %+d exp, %+d pot in %d s (%.0f/h); end exp %d' % (
            fresh, a[-1][2], a[-1][1], a[-1][2] - a[4][2], b_[-1][2] - a[-1][2], b_[-1][3] - a[-1][3], b_[-1][1] - a[-1][1],
            3600.0 * (b_[-1][2] - a[-1][2]) / max(1, b_[-1][1] - a[-1][1]), st['exp'][0]))
        X.event('zero', 'fresh=%s; no abandon: %+d exp in %d s; with abandon every 12 s: %+d exp %+d pot in %d s (%.0f/h); end exp %d' % (
            fresh, a[-1][2], a[-1][1], b_[-1][2] - a[-1][2], b_[-1][3] - a[-1][3], b_[-1][1] - a[-1][1],
            3600.0 * (b_[-1][2] - a[-1][2]) / max(1, b_[-1][1] - a[-1][1]), st['exp'][0]))
    except X.Dead:
        code = 2
        R.bark('副本：死了', '顾星尘二 在试“零级兵器打老者”时死了（%s）。' % p.room(), ring=True)
        try:
            X.ghost_home(p, [])
        except Exception as e:                                  # noqa: BLE001
            log('after death: %r' % (e,))
    except (ConnectionError, X.Danger) as e:
        log('zero LOST: %r' % (e,))
        code = 3
    except Exception:
        log('zero CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        if code != 3:
            R.end_session(p, [])
    return code


if __name__ == '__main__':
    sys.exit(main())
