"""st.py - one-screen status of the training run."""
import datetime
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
lines = open(os.path.join(LOG, 'bot.log'), encoding='utf-8', errors='replace').read().rstrip('\n').split('\n')
rows = [r for r in (l.strip().split(',') for l in open(os.path.join(LOG, 'stats.csv'), encoding='utf-8'))
        if len(r) == 7 and r[1].isdigit()]


def t(s):
    return datetime.datetime.strptime(s, '%H:%M:%S')


now_s = time.strftime('%H:%M:%S')
if rows:
    last = rows[-1]
    now = t(last[0])
    print('now %s | last sample %s exp=%s pot=%s kee=%s/%s gin=%s water=%s' % ((now_s,) + tuple(last)))
    for mins in (10, 30, 60):
        then = now - datetime.timedelta(minutes=mins)
        pts = [(t(r[0]), int(r[1])) for r in rows if t(r[0]) <= then]
        if pts:
            k, v = max(pts)
            dt = (now - k).total_seconds()
            if dt > 0:
                rate = (int(last[1]) - v) / dt
                print('   last %2d min: +%d exp  %.3f/hb   -> eta %4.1f h for the remaining %d' % (
                    mins, int(last[1]) - v, rate, (10000 - int(last[1])) / rate / 3600 if rate > 0 else 999,
                    10000 - int(last[1])))
print('--- recent events (non-plan lines) ---')
shown = 0
for l in reversed(lines):
    if 'plan exp=' in l:
        continue
    print(l[:230])
    shown += 1
    if shown >= N:
        break
print('--- latest plan ---')
for l in reversed(lines):
    if 'plan exp=' in l:
        print(l[:260])
        break
