"""mon.py - quick status of the training run (all output UTF-8)."""
import datetime
import glob
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
lines = open(os.path.join(LOG, 'bot.log'), encoding='utf-8', errors='replace').read().rstrip('\n').split('\n')
print('--- bot.log (last %d) ---' % n)
for l in lines[-n:]:
    print(l[:300])
rows = [r for r in (l.strip().split(',') for l in open(os.path.join(LOG, 'stats.csv'), encoding='utf-8')) if len(r) == 7 and r[1].isdigit()]


def t(s):
    return datetime.datetime.strptime(s, '%H:%M:%S')


print('--- stats.csv ---')
exp_by = {}
for r in rows:
    exp_by[t(r[0])] = int(r[1])
if rows:
    last = rows[-1]
    print('latest %s exp=%s pot=%s kee=%s/%s gin=%s water=%s' % tuple(last))
    now = t(last[0])
    for mins in (5, 15, 60):
        then = now - datetime.timedelta(minutes=mins)
        pts = [(k, v) for k, v in exp_by.items() if k <= then]
        if pts:
            k, v = max(pts)
            dt = (now - k).total_seconds()
            if dt > 0:
                print('  last %2d min: +%d exp = %.3f/hb (eta to 10000: %.1f h at this rate)' % (
                    mins, int(last[1]) - v, (int(last[1]) - v) / dt, (10000 - int(last[1])) / ((int(last[1]) - v) / dt) / 3600))
print('--- milestones.log ---')
ml = open(r'C:\Users\project\mud\evidence\milestones.log', encoding='utf-8').read().rstrip('\n').split('\n')
for l in ml[-8:]:
    print(l)
sessions = sorted(glob.glob(os.path.join(LOG, 'session-*.raw.log')), key=os.path.getmtime)
if sessions:
    print('newest raw session: %s (age %.0f s)' % (os.path.basename(sessions[-1]), __import__('time').time() - os.path.getmtime(sessions[-1])))
