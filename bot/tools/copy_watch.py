#!/usr/bin/env python3
"""copy_watch.py - wake the agent at the next moment of the copy's training that needs its eyes (2026-12-22).

    python3 -X utf8 tools/copy_watch.py [--hours H] [--stall-min M]

Blocks until one of these, then prints what happened and exits 0:
  * the change of masters (a "join:" line of long.out), a lesson refused, a crash or a lost connection;
  * DUEL_READY, DUEL_DONE, a STOP file, the service mud-copy inactive, the watcher unit ended;
  * nothing gained for --stall-min minutes (the trainer's own progress clock, copy_state.json progress_t:
    on 2026-12-22 09:19 .. 11:45 the engine sent no line for two hours and a half and only the trainer's
    three-hour watchdog would have rung) - or --hours hours have passed.
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MY = os.path.join(ROOT, 'logs', 'xingchener')
LONG = os.path.join(MY, 'long.out')
STATE = os.path.join(MY, 'copy_state.json')
MARKS = ('join:', 'refused', 'CRASH', 'LOST:', 'left alone', 'stuck', 'death')


def active(unit):
    return subprocess.run(['systemctl', '--user', 'is-active', '--quiet', unit]).returncode == 0


def main():
    args = sys.argv[1:]
    hours = float(args[args.index('--hours') + 1]) if '--hours' in args else 6.0
    stall = float(args[args.index('--stall-min') + 1]) if '--stall-min' in args else 40.0
    n0 = sum(1 for _ in open(LONG, encoding='utf-8', errors='replace'))
    t0 = time.time()
    why = 'time'
    while time.time() - t0 < hours * 3600:
        time.sleep(60)
        if not active('mud-copy'):
            why = 'mud-copy inactive'
            break
        if os.path.exists(os.path.join(MY, 'STOP')):
            why = 'STOP file'
            break
        if os.path.exists(os.path.join(MY, 'DUEL_READY')):
            why = 'DUEL_READY'
            break
        if os.path.exists(os.path.join(MY, 'DUEL_DONE')):
            why = 'DUEL_DONE'
            break
        new = []
        with open(LONG, encoding='utf-8', errors='replace') as fh:
            for i, line in enumerate(fh, 1):
                if i > n0:
                    new.append(line.rstrip('\n'))
        hit = [l for l in new if any(m in l for m in MARKS)]
        if hit:
            why = 'a marked line'
            break
        try:
            with open(STATE, encoding='utf-8') as fh:
                age = time.time() - json.load(fh).get('progress_t', t0)
        except (OSError, ValueError):
            age = 0.0
        if age > stall * 60:
            why = 'nothing gained for %d minutes' % (age // 60)
            break
    print(time.strftime('%F %T'), '-', why, '| mud-copy', 'active' if active('mud-copy') else 'INACTIVE',
          '| duel watch', 'active' if active('mud-copy-duel-watch') else 'inactive')
    print('\n'.join(l[:260] for l in new[-25:]))
    try:
        print('--- status:', open(os.path.join(MY, 'status.txt'), encoding='utf-8').read().strip().split('\n')[-1][:300])
    except OSError:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
