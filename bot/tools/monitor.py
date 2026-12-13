#!/usr/bin/env python3
"""monitor.py - what the long training has done since a given time, from its logs.

Usage: python3 -I monitor.py <bot dir> [HH:MM | minutes-back]
Reads only: logs/xingchen/run_events.log, status.txt, long.out.
"""
import collections
import os
import re
import sys
import time

bot = sys.argv[1]
mylog = os.path.join(bot, 'logs', 'xingchen')
since = None
arg = sys.argv[2] if len(sys.argv) > 2 else None
if arg:
    if ':' in arg:
        since = time.mktime(time.strptime(time.strftime('%Y-%m-%d ') + arg, '%Y-%m-%d %H:%M'))
    else:
        since = time.time() - float(arg) * 60


def ts(line):
    try:
        return time.mktime(time.strptime(line[:19], '%Y-%m-%d %H:%M:%S'))
    except ValueError:
        return None


ev = []
for line in open(os.path.join(mylog, 'run_events.log'), encoding='utf-8', errors='replace'):
    t = ts(line)
    if t and (since is None or t >= since):
        ev.append((t, line.rstrip('\n').split('\t')))
print('now %s, %d events since %s' % (time.strftime('%H:%M:%S'), len(ev), arg or 'start'))
print('events by kind:', dict(collections.Counter(e[1][1] for e in ev)))
sb = sl = se = smin = 0.0
for t, parts in ev:
    if len(parts) > 2 and parts[1] == 'spar':
        m = re.search(r': (\d+) bouts, (\d+) lost, \d+ refused, \+(\d+) exp in ([\d.]+) min', parts[2])
        if m:
            sb += int(m.group(1)); sl += int(m.group(2)); se += int(m.group(3)); smin += float(m.group(4))
if smin:
    print('spar: %d bouts (%d lost), +%d exp in %.0f min -> %.0f/h' % (sb, sl, se, smin, se * 60 / smin))
for t, parts in ev:
    if len(parts) > 2 and parts[1] in ('quest', 'lesson', 'death', 'duel'):
        print('  %s %s %s' % (time.strftime('%H:%M', time.localtime(t)), parts[1], parts[2][:150]))
crash = [l for l in open(os.path.join(mylog, 'long.out'), encoding='utf-8', errors='replace')
         if 'CRASH' in l or 'supervisor: exit=' in l]
print('last crashes/exits:')
for l in crash[-4:]:
    print('  ' + l.strip()[:200])
try:
    print('status: ' + open(os.path.join(mylog, 'status.txt'), encoding='utf-8').read().strip().replace('\n', ' | ')[:260])
except OSError:
    pass
