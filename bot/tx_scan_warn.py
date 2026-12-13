# -*- coding: utf-8 -*-
"""tx_scan_warn.py - scan the mudlib for (a) unknown C escapes in string literals
(the "Unknown escape sequence" warnings) and (b) files that call replace_program()
while containing function references (the "cannot replace a program" notes)."""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
os.chdir(ROOT)
esc_re = re.compile(r'\\([^ntr0"\'\\xX\n])')
bad, rp = [], []
for root, ds, fs in os.walk('.'):
    if 'data' in root or '.git' in root:
        continue
    for f in fs:
        if not f.endswith('.c'):
            continue
        p = os.path.join(root, f)
        t = open(p, encoding='utf-8', errors='replace').read()
        for m in esc_re.finditer(t):
            ch = m.group(1)
            if ord(ch) > 127 or (ch.isalpha() and ch not in 'nr') or ch in '/#':
                line = t[:m.start()].count('\n') + 1
                bad.append('%s:%d: \\%s' % (p, line, ch))
        if 'replace_program' in t and '(:' in t:
            rp.append(p)
print('%d suspicious escapes:' % len(bad))
print('\n'.join(bad))
print('%d replace_program files with function refs:' % len(rp))
print('\n'.join(rp))
