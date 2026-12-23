#!/usr/bin/env python3
"""copy_revive.py - the copy back after its death of 2026-12-23 06:49:50, by ordinary game commands only.

What happened: the user's own session (05:58-06:21, play-xingchener.sh) fought 蓝止萍 in 晚月庄大厅; her
use_poison() (daemon/class/dancer/master.c) put 火玫瑰毒 20 on the copy - twenty wounds of 神 a tick against
a greatest 神 of 100, so five ticks end it.  That session ended there with the poison still on (conditions are
saved with the body) and the things on the floor.  zero_test.py logged in at 06:49:34 without a look at the
body, and the poison killed the copy at 06:49:50 in 南门广场.  No killer: die() clears the conditions and
combatd.c (673) punishes only the victim of a killer, so nothing was lost but what it carried.

This logs in once, while mud-copy is stopped: reads the room and the body; a ghost is brought back by the
小店 of the dead (tx_run.ghost_home: 鬼门关 -north- 酆都城门 -north- 鬼门大道2 -west- 小店, `ask xingchener
about 回家`); hp / score / skills / enable are written to the log; what was dropped is taken back where it
lies (南门广场; the gear on the floor of 晚月庄大厅 - no fight there, 蓝止萍's poison again); home to 城隍庙,
saved there, quit.  Output: this script's stdout, the raw session log in bot/logs/xingchener/.
"""
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))        # bot/: copy_run and its modules
import copy_run as R                      # binds txlib to the copy before anything else takes its paths
import bot
import bot2 as b
import tx_boot
import txlib
import tx_sched as T
import tx_run as X
from txlib import Player2, go_to, hp, log, skills

DROPPED = '南门广场'                   # where the body fell
GEAR = '晚月庄大厅'                    # where the user's session ended: everything on the floor
TAKE = {DROPPED: ['get coin', 'get silver', 'get gold', 'get cloth', 'get cloth', 'get piece'],
        GEAR: ['get sword', 'get blade', 'get shield', 'get wineskin', 'get wineskin', 'get dumpling', 'get dumpling',
               'get yam', 'get dart', 'get dust', 'get cloth', 'get cloth']}
SAVE = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'MUD-ES2', 'mudlib', 'data', 'user', 'x', 'xingchener.o')


def state(p, tag):
    """One `hp` as a line; X.Dead when the body is a ghost again."""
    if p.room() == X.DEATH_ROOM:
        raise X.Dead('again')
    st = hp(p)
    k, s = st['kee'], st['sen']
    log('revive: %s - in %s: exp %d pot %d  气 %d/%d (%d %%)  神 %d/%d (%d %%)  内力 %d/%d' % (
        tag, p.room(), st['exp'][0], st['pot'][0], k[0], k[1], k[2], s[0], s[1], s[2], st['force'][0], st['force'][1]))
    return st


def show(p, cmd, keep=None, width=700):
    t = X.ask(p, cmd, 0.3, 2.0)
    lines = [l.strip() for l in t.splitlines() if l.strip()]
    if keep:
        lines = [l for l in lines if keep(l)]
    log('revive: %s -> %s' % (cmd, ' | '.join(lines)[:width]))
    if p.room() == X.DEATH_ROOM:
        raise X.Dead('again')
    return t


def wait_kee(p, frac, secs):
    end = time.time() + secs
    st = state(p, 'waiting')
    while time.time() < end and st['kee'][0] < frac * st['kee'][1]:
        time.sleep(6)
        st = state(p, 'waiting')
    return st


def startroom():
    """Only the start room field of the save - line 2 holds the password hash and is never printed."""
    try:
        with open(SAVE, encoding='utf-8', errors='replace') as fh:
            text = fh.read()
    except OSError as e:
        return 'unreadable: %r' % (e,)
    m = re.search(r'"startroom"\s*:\s*"([^"]*)"', text)
    return m.group(1) if m else '(no startroom field)'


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
    p.session_log = os.path.join(R.MYLOG, 'revive-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = R.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out, code = [], 0
    try:
        time.sleep(2)
        p.c.consume()
        show(p, 'look', width=400)
        if p.room() == X.DEATH_ROOM:
            how = X.ghost_home(p, out)
            log('revive: back to life by %r (in %s)' % (how, p.room()))
            if p.room() != X.REVIVE_ROOM:
                raise RuntimeError('not back to life: in %s' % p.room())
        state(p, 'alive')
        show(p, 'score', lambda l: any(k in l for k in ('死亡', '杀气', '经验', '师父', '门派', '胆识', '评价', '正邪')))
        show(p, 'skills', lambda l: any(k in l for k in ('剑法', '刀法', '招架', '轻功', '内功', '拳脚', '七星步', '快刀')))
        show(p, 'enable')
        st = wait_kee(p, 0.85, 240)
        if st['force'][0] < R.FORCE_SAFE <= st['force'][1]:
            log('revive: the inner strength is %d - top_up' % st['force'][0])
            R.top_up(p, skills(p), st)
            st = state(p, 'topped up')
        for room, cmds in TAKE.items():
            if not go_to(p, room):
                log('revive: could not reach %s (in %s)' % (room, p.room()))
                continue
            state(p, 'arrived')
            show(p, 'look', lambda l: '(' in l and ')' in l and '顾星尘二' not in l, width=500)
            for c in cmds:
                t = X.ask(p, c, 0.2, 1.0)
                log('revive:   %s -> %s' % (c, t.strip().replace('\n', ' | ')[:70]))
            state(p, 'taken back')
        show(p, 'inventory', width=600)
        show(p, 'hp', width=300)
    except X.Dead:
        code = 2
        log('revive: DEAD again (in %s)' % p.room())
        R.bark('副本：又死了', '顾星尘二 救回的过程中又死了（%s）。' % p.room(), ring=True)
    except (ConnectionError, X.Danger) as e:
        log('revive LOST: %r' % (e,))
        code = 3
    except Exception:
        log('revive CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        if code != 3:
            R.end_session(p, out)
        log('revive: start room of the save: %s' % startroom())
    return code


if __name__ == '__main__':
    sys.exit(main())
