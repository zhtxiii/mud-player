"""watch.py - one-line health check of the unattended run (for long-interval polling).

Prints a status line and lists anything noteworthy (band changes, learning,
water refills, warnings, crashes, stalls) since the last N minutes.
Exit code 1 if the run looks stalled or the watchdog is not running.
"""
import datetime
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, 'logs')
mins = float(sys.argv[1]) if len(sys.argv) > 1 else 30
show_all = len(sys.argv) > 2


def t(s):
    """HH:MM:SS -> seconds of day (stats.csv has no date column)."""
    h, m, sec = map(int, s.split(':'))
    return h * 3600 + m * 60 + sec



now = datetime.datetime.now()
now_sec = t(now.strftime('%H:%M:%S'))
cut = (now - datetime.timedelta(minutes=mins)).strftime('%H:%M:%S')
rows = [r for r in (l.strip().split(',') for l in open(os.path.join(LOG, 'stats.csv'), encoding='utf-8'))
        if len(r) == 7 and r[1].isdigit()]
last = rows[-1]
age = now_sec - t(last[0])
if age < 0:
    age += 86400
E = int(last[1])
out = 'exp=%s pot=%s kee=%s/%s gin=%s water=%s (sample %ds ago)' % (E, last[2], last[3], last[4], last[5], last[6], age)
for mins_ in (10, 30, 60):
    pts = [(t(r[0]), int(r[1])) for r in rows if 0 <= now_sec - t(r[0]) <= mins_ * 60]
    if pts:
        k, v = min(pts)
        dt = t(last[0]) - k
        if dt > 0 and int(last[1]) - v > 0:
            out += ' | %dm: +%d exp, %.3f/hb' % (mins_, int(last[1]) - v, (int(last[1]) - v) / dt)
print(out)
lines = open(os.path.join(LOG, 'bot.log'), encoding='utf-8', errors='replace').read().rstrip('\n').split('\n')
events = [l for l in lines if l[:8] >= cut and 'plan exp=' not in l and 'MILESTONE' not in l]
if show_all:
    events += [l for l in lines if l[:8] >= cut and 'MILESTONE' in l]
for l in events[-12:]:
    print('  ' + l[:220])
plan = [l for l in lines if 'plan exp=' in l]
if plan:
    print('  plan: ' + plan[-1][:200])
problems = []
if age > 180:
    problems.append('no new samples for %ds' % age)
if int(last[1]) == E:
    for mins_ in (20,):
        pts = [(t(r[0]), int(r[1])) for r in rows if 0 <= now_sec - t(r[0]) <= mins_ * 60]
        if pts:
            k, v = min(pts)
            if int(last[1]) - v < 3:
                problems.append('exp rose only %d in %d min' % (int(last[1]) - v, mins_))
recent_bad = [l for l in lines if l[:8] >= cut and any(w in l for w in ('CRASH', 'DANGER', 'ALERT', 'ROBOT-CHECK', 'refused', 'no route', 'cannot reach', 'stuck', 'failed'))]
for l in recent_bad[-5:]:
    problems.append(l[:160])
# watchdog alive?
try:
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace')
    n = r.stdout.count('python.exe')
    if n < 2:
        problems.append('watchdog/bot process missing (python processes: %d)' % n)
except OSError as e:
    problems.append('tasklist failed: %s' % e)
print('PROBLEMS: ' + ('; '.join(problems) if problems else 'none'))
sys.exit(1 if problems else 0)
