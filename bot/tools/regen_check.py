#!/usr/bin/env python3
"""regen_check.py - does `exert regenerate` work for this body, and what does it give?

    (stop the training unit first: one character, one connection)
    cd bot && python3 -X utf8 tools/regen_check.py
Prints gin and inner strength before and after each use, then quits (the game saves on quit).
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_boot
import bot                             # noqa: E402
import bot2                            # noqa: E402
import tx_boot
from txlib import MYLOG, Player2, connect, hp   # noqa: E402

tx_boot.overrides()
p = Player2()
p.pt, p.plan = None, None
p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
p.c = connect(logfile=p.session_log)
ansi = re.compile(r'\x1b\[[0-9;]*m')
for i in range(4):
    st = hp(p)
    print('%d: gin %s force %s pot %s kee %s' % (i, st['gin'], st['force'], st['pot'], st['kee']))
    if st['force'][0] < 20 or st['gin'][0] >= st['gin'][1]:
        break
    t = p.cmd('exert regenerate', 2.0)
    p.c.consume()
    t += p.c.drain(quiet=0.3, max_wait=1.5)
    print('   -> %r' % ansi.sub('', t).strip()[-120:])
p.cmd('quit', 2.0)
print('quit')
