"""tx_poll.py - wake-up timer for the agent while a long run of the bot is going.

Usage:  python -X utf8 tx_poll.py <minutes> <run output file>
Exits (which wakes the agent) when the run ends or crashes, when the character's
experience has not moved for 30 minutes, or when <minutes> have passed.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 55
outf = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'logs', 'xingchen', 'run.out')


def read(path):
    try:
        return open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def exp_now(out):
    m = re.findall(r'exp=(\d+)', out)
    return int(m[-1]) if m else None


t0 = time.time()
last, last_change = None, time.time()
while time.time() - t0 < minutes * 60:
    time.sleep(60)
    out = read(outf)
    if 'CRASH' in out or 'exit=' in out:
        print('RUN ENDED')
        print(out[-3500:])
        sys.exit(1)
    e = exp_now(out)
    if e is None:
        continue
    if last is None or e > last:
        last, last_change = e, time.time()
    elif time.time() - last_change > 1800:
        print('NO PROGRESS FOR 30 MINUTES at exp %d' % e)
        print(out[-3500:])
        sys.exit(2)
print('check-in after %d minutes' % minutes)
print(read(outf)[-2500:])
