"""poll.py - periodic check of the unattended run; exits early when something is wrong.

Usage: python -I poll.py <minutes>   (run in the background: its exit re-invokes the agent)
Exit code 1 = needs attention (reason printed), 0 = all fine, time is up.

Only what is appended to the logs after this checker starts is looked at, so midnight
cannot make yesterday's lines look new (that happened once, at 00:11 on 26 Nov).
"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
BOTLOG = os.path.join(LOG, 'bot.log')
STATS = os.path.join(LOG, 'stats.csv')
mins = float(sys.argv[1]) if len(sys.argv) > 1 else 15
BAD = ('CRASH', 'DANGER', 'ALERT DIED', 'ALERT GHOST', 'ALERT ROBOT', 'ROBOT-CHECK', 'no route',
       'cannot reach', 'stuck', 'gear missing', 'DIED')


def ts(s):
    h, m, sec = map(int, s.split(':'))
    return h * 3600 + m * 60 + sec


def ago(sample, now_s):
    """seconds between a HH:MM:SS sample and now, across midnight"""
    return (now_s - ts(sample)) % 86400


def samples():
    try:
        rows = [r for r in (l.strip().split(',') for l in open(STATS, encoding='utf-8'))
                if len(r) == 7 and r[1].isdigit()]
    except OSError:
        return []
    return rows


def check(t0, pos):
    probs = []
    rows = samples()
    if not rows:
        return ['no stats'], pos
    last = rows[-1]
    now_s = ts(time.strftime('%H:%M:%S'))
    age = ago(last[0], now_s)
    if age > 180:
        probs.append('no new samples for %ds' % age)
    for span, floor in ((10, 0.015), (30, 0.035)):
        if (time.time() - t0) > span * 60:
            # walk back to the newest sample at least `span` minutes old
            total, base = 0, int(last[1])
            for r in reversed(rows):
                total += 1                      # samples come every ~12 s; use their count
                if ago(r[0], now_s) >= span * 60:
                    base = int(r[1])
                    break
            rate = (int(last[1]) - base) / float(span * 60)
            if rate < floor:
                probs.append('slow: +%d exp in %d min (%.3f/hb)' % (int(last[1]) - base, span, rate))
    try:
        with open(BOTLOG, 'rb') as fh:
            fh.seek(pos)
            data = fh.read()
            pos = fh.tell()
        lines = data.decode('utf-8', errors='replace').split('\n')
    except OSError:
        lines = []
    bad = [l for l in lines if any(w in l for w in BAD)]
    for l in bad[-4:]:
        probs.append(l[:150])
    if int(last[6]) < 12 and 'water' not in ' '.join(probs):
        probs.append('water low: %s' % last[6])
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq python.exe', '/FO', 'CSV', '/NH'],
                       capture_output=True, text=True, errors='replace')
    if r.stdout.count('python.exe') < 2:
        probs.append('watchdog/bot process missing')
    return probs, pos


t0 = time.time()
try:
    pos = os.path.getsize(BOTLOG)
except OSError:
    pos = 0
while True:
    probs, pos = check(t0, pos)
    el = time.time() - t0
    if probs or el >= mins * 60:
        rows = samples()
        print('%s after %.0f min: %s' % (time.strftime('%H:%M:%S'), el / 60, rows[-1] if rows else '?'))
        print('PROBLEMS: ' + ('; '.join(probs) if probs else 'none'))
        sys.exit(1 if probs else 0)
    time.sleep(30)
