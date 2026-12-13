"""tx_watch.py - wake-up timer for the agent while the long training runs.

Usage:  python -X utf8 tx_watch.py <minutes> <run log> [status file]
Exits (which wakes the agent) when the run log shows a crash, a safe idle or a
relaunch, when nothing has moved for 45 minutes (experience, 封山剑法, inner-strength
capacity, potential, sparring-block count) or when <minutes> have passed.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 50
outf = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'logs', 'xingchen', 'long.out')
statf = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'logs', 'xingchen', 'status.txt')


def read(path):
    try:
        return open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def progress():
    """The figures that must move when all is well."""
    t = read(statf)
    f = {}
    for k in ('exp', 'pot', 'force', 'F', 'base_force', 'farm'):
        m = re.search(r'(?:^|\s)%s=([\d/]+)' % k, t)
        if m:
            f[k] = m.group(1)
    return tuple(sorted(f.items()))


t0 = time.time()
size0 = len(read(outf))
last, last_change = progress(), time.time()
reason = 'check-in after %d minutes' % minutes
while time.time() - t0 < minutes * 60:
    time.sleep(60)
    out = read(outf)
    new = out[size0:]
    size0 = len(out)
    for word in ('CRASH', 'SAFE IDLE', 'exit=', 'Traceback'):
        if word in new:
            reason = 'RUN LOG SHOWS %r' % word
            print(reason)
            print(new[-3500:])
            sys.exit(1)
    pr = progress()
    if pr and pr != last:
        last, last_change = pr, time.time()
    elif pr and time.time() - last_change > 45 * 60:
        print('NOTHING MOVED FOR 45 MINUTES: %r' % (pr,))
        print(out[-3000:])
        sys.exit(2)
print(reason)
print('progress: %r' % (progress(),))
print(read(outf)[-2500:])
