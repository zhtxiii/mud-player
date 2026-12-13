"""probe.py - one-off look at the sparring partners in the coffin shop (read-only commands).

Connects, walks to 棺材铺, runs `look <npc> <n>` for every copy of the partner and prints
what the MUD says about their condition, then disconnects without saving.  Stop the bot first.
Usage: python -I probe.py [copies]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot3
from bot import log
from bot2 import Player2

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def main():
    p = Player2()
    if not p.connect():
        return
    try:
        p.cmd('set wimpy 25', 2.0)
        p.navigate('棺材铺')
        st = p.hp()
        log('probe in %s: %s' % (p.room(), st))
        room = p.cmd0('look', 2.0)
        print('ROOM:', re.sub(r'\s+', ' ', room)[:500])
        n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
        for i in range(1, n + 1):
            t = p.cmd('look waiter %d' % i, 3.0)
            keep = [l.strip() for l in t.split('\n') if l.strip() and l.strip() != '>'
                    and '编译时段错误' not in l and not re.match(r'^\s*\d+ \|', l)]
            print('waiter %d: %s' % (i, ' | '.join(keep)[:400]))
        t = p.cmd('look boxboss', 3.0)
        print('boss:', re.sub(r'\s+', ' ', t)[:300])
    finally:
        p.c.close()


if __name__ == '__main__':
    main()
