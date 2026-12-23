#!/usr/bin/env python3
"""school_status.py - one line per school character: is its session running, which step, how far.

    cd bot && python3 -X utf8 tools/school_status.py
"""
import glob
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(HERE, '..', 'logs', 'duel-lab')
IDS = ['fengshan', 'huazi', 'maoshan', 'wanyue', 'shanyan', 'tianxie', 'juechen', 'buxuan', 'zhenyuan', 'shikui']


def last_plan(cid):
    fs = sorted(glob.glob(os.path.join(LAB, cid, 'plan*.out')), key=os.path.getmtime)
    return fs[-1] if fs else None


def last_dummy(cid):
    fs = sorted(glob.glob(os.path.join(LAB, cid, 'dummy-run*.out')), key=os.path.getmtime)
    return fs[-1] if fs else None


def main(argv):
    ids = argv or IDS
    ps = subprocess.run(['ps', '-eo', 'etimes,args'], capture_output=True, text=True).stdout.splitlines()
    for cid in ids:
        running = [l for l in ps if re.search(r'school_(train|lab)\.py (plan|dummy|step) %s( |$)' % cid, l)]
        et = running[0].split()[0] if running else '-'
        kind = re.search(r'school_(train|lab)\.py (\S+)', running[0]) if running else None
        f = last_plan(cid)
        lines = io.open(f, encoding='utf-8', errors='replace').read().splitlines() if f else []
        cand = [l for l in lines if l.startswith('第 ') or ' 分：' in l or '级：' in l or 'Traceback' in l or '没成' in l]
        last = cand[-1] if cand else (lines[-1] if lines else '')
        last = re.sub(r'^\d\d:\d\d:\d\d ', '', last)[:150]
        print('%-9s %-6s %5s 秒 | %s | %s' % (cid, kind.group(2) if kind else '停', et, os.path.basename(f) if f else '-', last))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
