#!/usr/bin/env python3
"""route_compact.py - routes from the inn, compressed: a direction repeated n times is written once with ×n.
Usage: route_compact.py LABEL=FILE ...   (a label starting with @ means: print only the part after that room is reached)"""
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import routes_g as R

prev = R.bfs(R.INN)


def comp(st):
    out = []
    for d_, v in st:
        w = d_.split(':', 1)[1] if ':' in d_ else d_
        if w.startswith('hold vine') or w.startswith('随机'):
            w = '【' + w.split('（')[0].split('→')[0] + '】'
        if out and out[-1][0] == w:
            out[-1][1] += 1
        else:
            out.append([w, 1])
    return ' '.join(w if n == 1 else '%s×%d' % (w, n) for w, n in out)


for a in sys.argv[1:]:
    label, f = a.split('=', 1)
    st = R.route(prev, f)
    cut = 0
    if label.startswith('@'):
        after = label[1:].split(',')[0]
        cut = [i for i, (d_, v) in enumerate(st) if R.rooms[v]['short'] == after][0] + 1
        label = label[1:].split(',')[1]
    print('%s|%s|%d|%s' % (label, R.rooms[f]['short'], len(st), comp(st[cut:])))
