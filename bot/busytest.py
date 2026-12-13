"""busytest.py - one-off experiment: what does the partner do while we are busy?

Connects, spars the partner in the room we stand in, gets busy the ordinary way
(`drop k coin` + `get k-1 coin`) and logs everything received with timestamps for a
few seconds.  Read-only with respect to the game (ordinary commands only).
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot3
from bot import log
from bot2 import Player2

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')


def main():
    npc = sys.argv[1] if len(sys.argv) > 1 else 'girl'
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
    p = Player2()
    if not p.connect():
        return
    p.cmd('set wimpy 25', 2.0)
    p.hp()
    log('busytest start in %s hp=%s' % (p.room(), p.st))
    p.cmd('wield sword', 2.0)
    p.cmd('enable parry spring-blade', 2.0)
    coins = bot3.coins_carried(p)
    stack, loose = bot3.scan_coins(p)
    print('coins carried %d, pile %d, loose %d' % (coins, stack, loose))

    def record(tag, secs):
        c = p.c
        c.consume()
        t0 = time.time()
        end = t0 + secs
        out = []
        while time.time() < end:
            c._pump()
            u = c.unread()
            if u:
                c.consume()
                for l in ANSI.sub('', u).replace('\r', '').split('\n'):
                    if l.strip() and l.strip() != '>':
                        out.append((time.time() - t0, l.strip()))
            time.sleep(0.005)
        attacks = [t for t, l in out if re.match(r'^\S{1,6}(往|对准|挥拳|提起|抬起|飞起|一抓|一脚|出拳|向)你', l)]
        print('--- %s: %d attacks in %.1fs; attacks at %s' % (tag, len(attacks), secs, ['%.2f' % t for t in attacks]))
        for t, l in out:
            if re.search(r'钱|往|对准|挥拳|提起|一抓|一脚|但是|结果|承让|奉陪|领教|破绽', l):
                print('   %5.2f  %s' % (t, l[:80]))

    # make sure a bout is running
    for _ in range(3):
        t = p.cmd('fight %s 1' % npc, 2.0)
        print('fight ->', t.strip()[-60:])
        if '奉陪' in t or '加油' in t:
            break
    record('baseline (not busy)', 12.0)
    if stack < 2:
        n = min(coins - 1, 9)
        print('drop ->', p.cmd('drop %d coin' % n, 2.0).strip()[-40:])
        stack = n
    if stack >= 2:
        c = p.c
        c.consume()
        c.send('get %d coin' % (stack - 1))
        record('after `get %d coin` (busy)' % (stack - 1), secs)
    p.cmd('get coin', 2.0)
    print('coins now carried: %d, pile %s loose %s' % (bot3.coins_carried(p), *bot3.scan_coins(p)))
    log('busytest end hp=%s' % p.hp())
    p.c.close()


if __name__ == '__main__':
    main()
