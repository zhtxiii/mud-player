# -*- coding: utf-8 -*-
"""One-off check (2026-11-28): does `score` work after the chinese_date fix?
Creates a throwaway character, runs score, prints the output, quits."""
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, r'C:\Users\project\mud\bot')
from login import enter

c = enter('sctest01', 'test-1234', newname='试测')
c.drain(quiet=1.5, max_wait=4)
c.consume()
c.send('score')
c.drain(quiet=2.5, max_wait=8)
out = c.unread()
print(out)
c.send('quit')
c.drain(quiet=1.5, max_wait=4)
c.close()
print('SCORE-OK' if ('岁' in out and '实战经验' in out) else 'SCORE-BAD')
