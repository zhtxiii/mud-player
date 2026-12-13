# -*- coding: utf-8 -*-
"""One-off patch: give up the bouts before a burst of blows can knock us out.

In the coffin shop the wimpy flight fails whenever the wooden door is shut (21:18: three
blows, "往西逃去" twice without moving, blackout).  `surrender` ends every bout at once and
only costs score, which this character does not have (0)."""
p = 'bot3.py'
s = open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in s
t = s.replace('\r\n', '\n')


def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:70])
    t = t.replace(a, b)


rep("""    want = blade_window(p)                           # the blade window opens / closes
""", """    frac0 = st['kee'] / max(st['eff_kee'], 1)
    if p.active and frac0 < GIVE_UP:                 # see GIVE_UP: end the bouts before the
        p.cmd('surrender', 2.0)                     # next burst of blows can knock us out
        p.active = []
        p.fight_ends = 0
    want = blade_window(p)                           # the blade window opens / closes
""")

rep("BOUT_KEE = (0.0, 0.80, 0.90)\n", """BOUT_KEE = (0.0, 0.80, 0.90)
# With bouts running, give them up (`surrender`) below this fraction of eff_kee.  The MUD's
# own wimpy flight is checked only at 25 % and fails when the shop door is shut, while
# three waiters can take 40 kee in a couple of heartbeats.
GIVE_UP = 0.50
""")

rep("""            if p.alert in ('DIED', 'GHOST', 'UNCONSCIOUS'):
                log('ALERT %s - pausing' % p.alert)
                time.sleep(30)
                a = p.alert
                p.alert = None
                p.hp()
                if a == 'GHOST' or p.alert == 'GHOST':
                    continue
""", """            if p.alert in ('DIED', 'GHOST', 'UNCONSCIOUS'):
                log('ALERT %s - pausing' % p.alert)
                a = p.alert
                p.alert = None
                for _ in range(30):                  # a blackout lasts 30-100 s, messages are
                    time.sleep(5)                   # blocked meanwhile (room reads as None)
                    if a != 'UNCONSCIOUS' or p.room() is not None:
                        break
                p.hp()
                p.active = []
                if a == 'GHOST' or p.alert == 'GHOST':
                    continue
""")

if crlf:
    t = t.replace('\n', '\r\n')
open(p, 'w', encoding='utf-8', newline='').write(t)
import ast
ast.parse(t)
print('patched')

# the checker: a single blackout is not a problem any more, a death / a kick / a crash is
q = 'poll.py'
u = open(q, encoding='utf-8', newline='').read()
a = "        'CRASH', 'DANGER', 'ALERT', 'ROBOT-CHECK', 'refused', 'no route', 'cannot reach', 'stuck', 'failed', 'missing', 'DIED'))"
b = "        'CRASH', 'DANGER', 'ALERT DIED', 'ALERT GHOST', 'ALERT ROBOT', 'ROBOT-CHECK', 'refused', 'no route',\n        'cannot reach', 'stuck', 'failed', 'gear missing', 'DIED'))"
assert u.count(a) == 1
u = u.replace(a, b.replace('\n', '\r\n' if '\r\n' in u else '\n'))
open(q, 'w', encoding='utf-8', newline='').write(u)
ast.parse(u)
print('poll patched')
