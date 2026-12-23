#!/usr/bin/env python3
"""route_lines.py - numbered routes from the inn: one line per step with the room reached (for the guide's tables)."""
import os
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import routes_g as R

prev = R.bfs(R.INN)
for dest in sys.argv[1:]:
    st = R.route(prev, dest)
    print('%s  %s  (%d 步)' % (dest, R.rooms[dest]['short'], len(st) if st else -1))
    if not st:
        continue
    print('   ' + ' '.join((d_.split(':', 1)[1] if ':' in d_ else d_) for d_, v in st))
    print('   ' + ' · '.join('%d.%s' % (i + 1, R.rooms[v]['short']) for i, (d_, v) in enumerate(st)))
