#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""copy_probe.py - how fast does the game work off a batch of lines?  (2026-12-21, the copy, in 城隍庙)

    cd bot
    python3 -X utf8 tools/copy_probe.py [N]

Logs the copy in, sends N (default 8) harmless lines in ONE write, and prints when each piece of the answer
came (milliseconds after the write).  If every answer is in the first piece the game works a batch off at once,
and a burst of commands is done before the next heart-beat of an NPC (陆得财 walks off with 30 % a second when
somebody is in his room).  Then `save` and `quit`.  Appends to evidence/於兰天武/H-副本入花紫会-20261221.txt.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
sys.path.insert(0, BOT)
sys.path.insert(0, HERE)

import copylib as C                      # noqa: E402

RECORD = os.path.join(C.EV, 'H-副本入花紫会-20261221.txt')
LINES = ['hp', 'score', 'skills', 'i', 'hp', 'score', 'skills', 'i']


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    lines = (LINES * ((n + len(LINES) - 1) // len(LINES)))[:n]
    p = C.player()
    out = ['', '', '=' * 90,
           '【实测】一口气发 %d 行，游戏的回答分几批到、各隔多久   %s' % (n, time.strftime('%Y-%m-%d %H:%M:%S'))]
    try:
        p.cmd('look', 2.5)
        p.c.consume()
        time.sleep(1.0)
        p.c.consume()
        p.c.sock.sendall(('\n'.join(lines) + '\n').encode('utf-8'))
        t0 = time.time()
        pieces, end = [], t0 + 6
        while time.time() < end:
            if p.c._pump():
                new = p.c.unread()
                p.c.consume()
                pieces.append((time.time() - t0, new))
            else:
                time.sleep(0.002)
        for ms, new in pieces:
            out.append('  %7.1f ms  %5d 字  %s' % (ms * 1000, len(new), ' / '.join(x.strip() for x in new.split('\n') if x.strip())[:150]))
        out.append('  共 %d 批，%.0f 毫秒' % (len(pieces), (pieces[-1][0] - pieces[0][0]) * 1000 if pieces else 0))
        p.cmd('save', 2.0)
        p.cmd('quit', 2.0)
    finally:
        p.c.close()
        with open(RECORD, 'a', encoding='utf-8') as fh:
            fh.write('\n'.join(out) + '\n')
        print('\n'.join(out))


if __name__ == '__main__':
    main()
