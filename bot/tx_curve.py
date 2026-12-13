"""tx_curve.py - exp / skill curve of the earlier run (云无心, 2026-11-25) from bot.log."""
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else r'C:\Users\project\mud\bot\logs\bot.log'
rows = []
last = None
for line in open(path, encoding='utf-8', errors='replace'):
    m = re.match(r'\[?(\d{4}-\d\d-\d\d )?(\d\d):(\d\d):(\d\d)\]? ?(.*)', line)
    if not m:
        continue
    t = int(m.group(2)) * 3600 + int(m.group(3)) * 60 + int(m.group(4))
    rest = m.group(5)
    if 'progress exp=' in rest or 'learned x' in rest:
        e = re.search(r'exp=(\d+)', rest)
        s = re.search(r"skills=(\{[^}]*\})", rest)
        if e and s:
            sk = dict((k, int(v)) for k, v in re.findall(r"'([a-z-]+)': \((\d+)", s.group(1)))
            rows.append((t, int(e.group(1)), sk))
        elif s:
            sk = dict((k, int(v)) for k, v in re.findall(r"'([a-z-]+)': \((\d+)", s.group(1)))
            if rows:
                rows.append((t, rows[-1][1], sk))
print('rows', len(rows))
prev_t = None
for i, (t, e, sk) in enumerate(rows):
    if i % 25 == 0 or i == len(rows) - 1:
        print('%02d:%02d:%02d exp=%5d  parry=%s sb=%s  %s' % (t // 3600, t % 3600 // 60, t % 60, e, sk.get('parry'),
                                                              sk.get('spring-blade'), 'day-break' if prev_t is not None and t < prev_t else ''))
    prev_t = t
