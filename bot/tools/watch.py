#!/usr/bin/env python3
"""watch.py - stay alive while the training is healthy; exit as soon as it is not, or after a time limit.

Usage (from anywhere, in the background): python3 -I bot/tools/watch.py <bot dir> <minutes> [share]
Reads only: logs/xingchen/long.out, run_events.log, status.txt; asks systemd for the two units.
Exits (and so wakes the one who started it) when:
  - a new CRASH line appears in long.out (after 60 s more, so that the relaunch is in the output too);
  - a 'duel' or 'death' event is logged;
  - status.txt has not been rewritten for 25 minutes (the scheduler writes it in every loop);
  - one of the units has not been active for 3 minutes in a row;
  - a block with prey that lasted five minutes or more has less than `share` (0.5) of its time in the
    fight, or paid less than 500 exp an hour over the block (2026-12-06 16:30-17:50: no bun and no coin
    to buy one - out to the inn and back every half minute, 136 exp/h, and nothing here noticed for an
    hour; 2026-12-07: the camp's kee stops are half the clock by nature - 1,000/h over the block at
    50 % in the fight - so the share is an argument and the rate is looked at too);
  - the time limit is over - with a summary of what was done in that time.
"""
import collections
import os
import re
import subprocess
import sys
import time

bot = sys.argv[1]
minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 180.0
share = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5          # of a prey block that must be in the fight
mylog = os.path.join(bot, 'logs', 'xingchen')
long_path = os.path.join(mylog, 'long.out')
events_path = os.path.join(mylog, 'run_events.log')
status_path = os.path.join(mylog, 'status.txt')
t0 = time.time()
long0 = os.path.getsize(long_path)
events0 = os.path.getsize(events_path)


def units():
    try:
        out = subprocess.run(['systemctl', '--user', 'is-active', 'mud-training', 'mud-server'],
                             capture_output=True, text=True, timeout=20).stdout.split()
    except Exception as e:                                  # noqa: BLE001 - any failure is "unknown"
        return 'error %s' % e
    return ' '.join(out)


def new_events():
    ev = []
    with open(events_path, encoding='utf-8', errors='replace') as f:
        f.seek(events0)
        for line in f:
            parts = line.rstrip('\n').split('\t')
            if len(parts) > 2:
                ev.append((parts[0][11:8], parts[1], parts[2]))
    return ev


def new_long():
    with open(long_path, encoding='utf-8', errors='replace') as f:
        f.seek(long0)
        return f.read().splitlines()


def summary(why):
    ev = new_events()
    print('watch: %s at %s (started %s)' % (why, time.strftime('%H:%M:%S'), time.strftime('%H:%M:%S', time.localtime(t0))))
    print('events by kind: %s' % dict(collections.Counter(e[1] for e in ev)))
    bouts = lost = sexp = smin = zero = 0
    partners = collections.Counter()
    for tmin, kind, text in ev:
        if kind == 'spar':
            m = re.search(r'^(.+?): (\d+) bouts, (\d+) lost, \d+ refused, \+(\d+) exp in ([\d.]+) min', text)
            if m:
                partners[m.group(1)] += 1
                bouts += int(m.group(2)); lost += int(m.group(3)); sexp += int(m.group(4)); smin += float(m.group(5))
                zero += int(m.group(2) == '0')
    if smin:
        print('spar: %d events (%s), %d bouts (%d lost), +%d exp in %.0f min -> %.0f/h; events with 0 bouts: %d'
              % (sum(partners.values()), dict(partners), bouts, lost, sexp, smin, sexp * 60 / smin, zero))
    vexp = vpot = vkill = 0
    vmins = 0.0
    fists = 0
    unfinished = 0
    for tmin, kind, text in ev:
        if kind == 'vermin':
            m = re.search(r'(\d+) killed, (\d+) blows landed, \+(\d+) exp \+(\d+) pot in ([\d.]+) min(.*);', text)
            if m:
                vkill += int(m.group(1)); vexp += int(m.group(3)); vpot += int(m.group(4)); vmins += float(m.group(5))
                fists += 'fists' in m.group(6)
                unfinished += 'none left' not in m.group(6)
    if vmins:
        print('vermin: %d rounds (%d with the fists, %d not finished), %d killed, +%d exp +%d pot in %.0f min -> %.0f pot/h of wall time'
              % (sum(1 for e in ev if e[1] == 'vermin'), fists, unfinished, vkill, vexp, vpot, vmins, vpot * 60 * 60 / (time.time() - t0)))
    bag_l = bag_pot = 0
    bag_m = 0.0
    last_bag = ''
    for tmin, kind, text in ev:
        if kind == 'bag':
            m = re.search(r'^(.+?): (\d+) bouts, (\d+) landed .*\+(\d+) exp \+(\d+) pot in ([\d.]+) min', text)
            if m:
                bag_l += int(m.group(3)); bag_pot += int(m.group(5)); bag_m += float(m.group(6)); last_bag = text
    if bag_m:
        print('bags: %d blocks, %d landed, +%d pot in %.0f min -> %.0f pot/h; last: %s' % (
            sum(1 for e in ev if e[1] == 'bag'), bag_l, bag_pot, bag_m, bag_pot * 60 / bag_m, last_bag[:150]))
    lessons = pot_after = 0
    last_lesson = ''
    for tmin, kind, text in ev:
        if kind == 'lesson':
            m = re.match(r'(\d+) lessons in [\d.]+ min \(pot (\d+) left', text)
            if m:
                lessons += int(m.group(1)); pot_after += int(m.group(2)); last_lesson = text
    if lessons or last_lesson:
        print('lessons: %d in %d visits, pot left after a visit: avg %.0f; last: %s' % (lessons, sum(1 for e in ev if e[1] == 'lesson'), pot_after / max(1, sum(1 for e in ev if e[1] == 'lesson')), last_lesson[:150]))
    pbl = pfi = pexp = 0
    pfight = pblock = 0.0
    for tmin, kind, text in ev:
        if kind == 'prey':
            m = re.search(r'(\d+) fights, ([\d.]+) min in the fight of ([\d.]+).*\+(\d+) exp', text)
            if m:
                pbl += 1; pfi += int(m.group(1)); pfight += float(m.group(2)); pblock += float(m.group(3)); pexp += int(m.group(4))
    if pblock:
        print('prey: %d blocks, %d fights, %.0f min in the fight of %.0f min of blocks (%.0f %%), +%d exp -> %.0f/h in the fight, %.0f/h per block'
              % (pbl, pfi, pfight, pblock, 100.0 * pfight / pblock, pexp, pexp * 60 / max(pfight, 0.1), pexp * 60 / pblock))
    for tmin, kind, text in ev:
        if kind in ('exercise', 'quest', 'pot', 'death', 'duel', 'stop', 'gear'):
            print('  %s %s %s' % (tmin, kind, text[:200]))
    try:
        print('status: ' + open(status_path, encoding='utf-8').read().strip().replace('\n', ' | ')[:260])
    except OSError:
        pass


samples = []                 # (time, exp) for the stall check
def window_start(samples, window):
    return next(t for t, x in samples if x in window)


bad_since = None
seen = 0                    # events of run_events.log already looked at
while True:
    time.sleep(30)
    ev = new_events()
    for tmin, kind, text in ev[seen:]:
        m = re.search(r'(\d+) fights, ([\d.]+) min in the fight of ([\d.]+)', text) if kind == 'prey' else None
        if m and float(m.group(3)) >= 5:
            mins, fought = float(m.group(3)), float(m.group(2))
            x = re.search(r'\+(\d+) exp', text)
            per_h = int(x.group(1)) * 60.0 / mins if x else 0.0
            if fought < share * mins or per_h < 500:
                print('  %s %s %s' % (tmin, kind, text[:300]))
                summary('prey block mostly out of the fight or paying little (%.0f %% in the fight, %.0f/h over the block)'
                        % (100.0 * fought / mins, per_h))
                sys.exit(6)
    seen = len(ev)
    crash = [l for l in new_long() if 'CRASH' in l]
    if crash:
        time.sleep(60)
        print('\n'.join(l[:300] for l in new_long()[-25:]))
        summary('new CRASH line')
        sys.exit(1)
    special = [e for e in new_events() if e[1] in ('duel', 'death')]
    if special:
        for e in special:
            print('  %s %s %s' % (e[0], e[1], e[2][:300]))
        summary('duel/death event')
        sys.exit(2)
    try:
        with open(status_path, encoding='utf-8') as f:
            text = f.read()
        age = time.time() - os.path.getmtime(status_path)
        m = re.search(r'exp=(\d+)', text)
        if m:
            samples.append((time.time(), int(m.group(1))))
    except OSError:
        age = 1e9
    if age > 25 * 60:
        summary('status.txt is %.0f min old' % (age / 60))
        sys.exit(3)
    u = units()
    if u != 'active active':
        bad_since = bad_since or time.time()
        if time.time() - bad_since > 180:
            summary('units: %s' % u)
            sys.exit(4)
    else:
        bad_since = None
    # stalled: no 60 exp in 85 minutes (not while exercising, which gives none)
    exercising = any(e[1] == 'exercise' for e in new_events()[-5:])
    window = [x for t, x in samples if t > time.time() - 85 * 60]
    if not exercising and samples and time.time() - window_start(samples, window) >= 85 * 60 and samples[-1][1] - min(window) < 60:
        summary('stalled: exp %d -> %d in 85 min' % (min(window), samples[-1][1]))
        sys.exit(5)
    if time.time() - t0 > minutes * 60:
        summary('time limit')
        sys.exit(0)
