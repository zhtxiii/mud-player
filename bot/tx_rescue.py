"""tx_rescue.py - get the character into a safe, SAVED state and log out properly.

The body of 顾星尘 was left in the world link-dead on 2026-11-27 11:24 (the bot closed
its socket without `quit`), and the mudlib's automatic logout of link-dead players fails
on this driver (adm/simul_efun/message.c tell_room passes 0 as `exclude`), so nothing had
been written to the save file since 09:37.  This script re-attaches to that body (the
game's own reconnect path), shows the state, walks to 镖局, saves and quits.

Usage:  python -X utf8 tx_rescue.py
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tx_boot
import txlib
from txlib import ANSI, MYLOG, Player2, connect, hp, skills, snapshot


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tx_boot.overrides()
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    try:
        t = ANSI.sub('', p.cmd0('who', 2.5))
        p.c.consume()
        print('--- who\n' + t.strip()[:600])
        st = hp(p)
        print('--- hp', st)
        print('--- skills', skills(p))
        t = ANSI.sub('', p.cmd0('i', 2.5))
        p.c.consume()
        print('--- inventory\n' + t.strip()[:400])
        room = p.room()
        print('--- room', room)
        if room != '镖局':
            ok = p.navigate('镖局')
            print('--- walk to 镖局:', ok, p.room())
        st = hp(p)
        if st['water'][0] < 60:
            print('--- drink:', txlib.drink(p))
        print('--- saved:', txlib.save_game(p), hp(p))
        snapshot(p.c, 'R%d' % hp(p)['exp'][0], '断线体重新接管并存盘（经验 %d）' % hp(p)['exp'][0],
                 extra_cmds=('i', 'enable', 'skills'), phase='bootstrap')
        p.cmd('quit', 3.0)
        time.sleep(1.5)
    finally:
        p.c.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
