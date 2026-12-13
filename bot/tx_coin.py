"""tx_coin.py - earn the coins for a water bag the ordinary way (2026-11-27).

The bot's shopping bug bought two daggers with the ninety-nine coins the inn keeps on
its floor, so no money was left for the water bag, and nothing in the game can be sold.
The junk collector (收破烂的) of 雪亭镇 carries fifty coins (d/snow/npc/scavenger.c,
combat experience 10).  He is killed with the ordinary `kill` command - the dagger
attacks, the game makes a corpse - and the coins are taken from the corpse.  Then the
innkeeper's water bag and two buns are bought.  Nothing here is unusual for the game
(players kill NPCs for quests all the time); it is recorded in the evidence.

Usage:  python -X utf8 tx_coin.py
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tx_boot
import txlib
from txlib import ANSI, MYLOG, Player2, connect, hp, skills, snapshot, log

TARGET, TNAME = 'scavenger', '收破烂的'
TOWN = '雪亭镇'


def look_for(p, title):
    """Is the target in this room?  Returns True when seen."""
    t = ANSI.sub('', p.cmd0('look', 2.0))
    p.c.consume()
    return TNAME in t


def find_and_kill(p):
    """Walk through the town's rooms until the target is seen (he wanders), then kill him."""
    rooms = ['饮风客栈', '广场'] + sorted(t for t in p.world if TOWN in t)
    for room in rooms:
        if p.room() != room and not p.navigate(room):
            continue
        if look_for(p, room):
            log('found %s in %s' % (TNAME, room))
            return True
    log('%s not found in %d rooms' % (TNAME, len(rooms)))
    return False


def kill(p):
    """Bare-handed: a weapon whose skill is not mapped gives a void attack (no action),
    the race's default punches and kicks do hit."""
    c = p.c
    c.consume()
    p.cmd('unwield dagger', 2.0)
    c.consume()
    c.send('kill %s' % TARGET)
    text = ''
    end = time.time() + 90
    while time.time() < end:
        c._pump()
        u = c.unread()
        if u:
            c.consume()
            text += u
        if '尸体' in text or '死了' in text:
            break
        time.sleep(0.01)
    log('kill -> %s' % ANSI.sub('', text).strip().replace('\n', ' ')[-300:])
    p.cmd('wield dagger', 2.0)
    c.consume()
    return '尸体' in text or '死了' in text


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tx_boot.overrides()
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    out = []
    code = 0
    try:
        p.cmd('set wimpy 0', 2.0)
        tx_boot.recover(p)
        if not tx_boot.equip(p):
            log('no dagger')
            return leave(p, 2)
        st = hp(p)
        log('start: %s %s' % (st, skills(p)))
        if st['kee'][0] < 90 or st['water'][0] < 60:
            log('not fit (kee %d, water %d)' % (st['kee'][0], st['water'][0]))
        if find_and_kill(p):
            t = kill(p)
            time.sleep(1.5)
            for cmd in ('get coin from corpse', 'get coins from corpse', 'get coin_money from corpse'):
                r = ANSI.sub('', p.cmd(cmd, 2.5)).strip().replace('\n', ' ')
                out.append('> %s\n%s' % (cmd, r[:200]))
                p.c.consume()
            log('loot: %s' % tx_boot.coins(p))
            if not t:
                p.cmd('surrender', 2.0)
        if p.navigate('饮风客栈'):
            ok = tx_boot.opening(p)
            log('shopping -> %s' % ok)
        st = hp(p)
        log('end: %s coins %d' % (st, tx_boot.coins(p)))
        txlib.write_record('B-赚钱买水袋.txt', [
            '记录：为买水袋，于 %s 用 kill 指令杀死雪亭镇的「%s」（经验 10），从尸体上取钱，'
            '然后在饮风客栈买水袋和包子。' % (txlib.now(), TNAME), ''] + out)
    except Exception:
        import traceback
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    return leave(p, code)


def leave(p, code):
    try:
        p.cmd('surrender', 2.0)
        snapshot(p.c, 'K%d' % hp(p)['exp'][0], '买水袋之后', extra_cmds=('i',), phase='bootstrap')
        p.cmd('save', 2.5)
        p.cmd('quit', 3.0)
        time.sleep(1.5)
    except Exception as e:
        log('leave: %r' % e)
    p.c.close()
    return code


if __name__ == '__main__':
    sys.exit(main())
