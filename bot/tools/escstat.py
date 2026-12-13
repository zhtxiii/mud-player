#!/usr/bin/env python3
"""escstat.py - what control sequences the game put into the raw session logs (2026-12-13, to know what a
faithful replay has to understand).
usage: python3 -X utf8 tools/escstat.py <raw log>...
"""
import collections
import re
import sys

CSI = re.compile(rb'\x1b\[([0-9;?]*)([ -/]*)([@-~])')
OTHER = re.compile(rb'\x1b([()][0-9A-Za-z]|[=>789DEHMNOPQZ\\\]_][^\x07]*?(?:\x07|\x1b\\)?|\][^\x07]*?(?:\x07|\x1b\\))')
CTRL = {b'\x08': 'BS', b'\x09': 'TAB', b'\x0d': 'CR', b'\x07': 'BEL', b'\x0b': 'VT', b'\x0c': 'FF', b'\x00': 'NUL'}

for path in sys.argv[1:]:
    raw = open(path, 'rb').read()
    c = collections.Counter()
    for m in CSI.finditer(raw):
        c['CSI ' + m.group(3).decode('latin1') + ' ' + m.group(1).decode('latin1')[:12]] += 1
    raw2 = CSI.sub(b'', raw)
    for m in OTHER.finditer(raw2):
        c['ESC ' + repr(m.group(0)[:12])] += 1
    raw3 = OTHER.sub(b'', raw2)
    for b, name in CTRL.items():
        n = raw3.count(b)
        if n:
            c[name] = n
    ff = raw3.count(b'\xff')
    if ff:
        c['IAC'] = ff
    print(path, len(raw), 'bytes')
    for k, v in sorted(c.items(), key=lambda kv: -kv[1])[:40]:
        print('   %8d  %s' % (v, k))
