"""tx_test_walk.py - offline checks of txlib.go_to (no connection).

A fake player answers every command from scripts; the route is looked up in a tiny map.
"""
import sys
import time

import txlib
from bot import log

MAP = {'A': {'east': 'B'}, 'B': {'west': 'A', 'east': 'C', 'south': 'D'}, 'C': {'west': 'B'}, 'D': {'north': 'B'}}


class Conn:
    closed = False

    def consume(self):
        pass

    def drain(self, quiet=0.0, max_wait=0.0):
        return ''

    def _pump(self):
        pass


class Fake:
    def __init__(self, script):
        self.c = Conn()
        self.script = dict(script)            # command -> list of replies (last one repeats)
        self.sent = []
        self.bad_edges = set()
        self.cur = None
        self.rushing = False
        self.where = 'A'

    def route(self, src, dst, avoid=True):
        import bot2
        bot2.HAZARD = set()
        prev = {src: None}
        dq = [src]
        while dq:
            cur = dq.pop(0)
            for d, nxt in MAP.get(cur, {}).items():
                if nxt in prev or (cur, d) in self.bad_edges:
                    continue
                prev[nxt] = (cur, d)
                dq.append(nxt)
        if dst not in prev:
            return None
        steps, cur = [], dst
        while prev[cur]:
            steps.append((prev[cur][1], cur))
            cur = prev[cur][0]
        return steps[::-1]

    def room(self):
        self.sent.append('look')
        if 'look' not in self.script:
            return self.where
        r = self.script['look']
        return r.pop(0) if len(r) > 1 else r[0]

    def cmd(self, line, timeout=2.0, guard=True):
        self.sent.append(line)
        r = self.script.get(line)
        if not r:
            return ''
        t = r[0] if len(r) == 1 else r.pop(0)
        if '|' in t:                          # a successful move: "reply|room the fake lands in"
            t, self.where = t.split('|')
        return t

    def cmd0(self, line, timeout=2.0):
        return self.cmd(line, timeout, False)


def move(dest):
    return '你往%s离开。\n▲ %s\n> |%s' % (dest, dest, dest)


def run(name, script, target, expect_ok, expect_where):
    f = Fake(script)
    time.sleep = lambda s: None               # no waiting in tests
    ok = txlib.go_to(f, target)
    good = ok == expect_ok and f.where == expect_where
    print('%-44s go_to=%s where=%s %s' % (name, ok, f.where, 'OK' if good else 'FAIL'))
    return good


alright = True
alright &= run('plain walk', {'east': [move('B'), move('C')], 'look': ['A', 'B', 'C']}, 'C', True, 'C')
# first step refused twice because the body is busy (drink -> start_busy(2)), then it works
alright &= run('busy twice, then the move succeeds',
               {'east': ['你的动作还没有完成，不能移动。\n> ', '你的动作还没有完成，不能移动。\n> ', move('B'), move('C')],
                'look': ['A', 'B', 'C']}, 'C', True, 'C')
# the map is wrong: east of A is declared as B but the game says C -> the edge is dropped, no other way -> False
alright &= run('wrong map entry, no other way', {'east': [move('C')], 'look': ['A', 'C']}, 'B', False, 'C')
# same, but B can also be reached round about -> the route is replanned without the bad edge
alright &= run('wrong map entry, replanned round about', {'east': [move('C')], 'west': [move('B')],
                                                           'look': ['A', 'C', 'B']}, 'B', True, 'B')
# a stale bad edge from an earlier misread must not cut the room off for good
f = Fake({'east': [move('B')], 'look': ['A', 'A', 'B']})
f.bad_edges.add(('A', 'east'))
time.sleep = lambda s: None
ok = txlib.go_to(f, 'B')
print('%-44s go_to=%s where=%s bad_edges=%s %s' % ('stale bad edge is forgotten', ok, f.where, f.bad_edges,
                                                  'OK' if ok and f.where == 'B' and not f.bad_edges else 'FAIL'))
alright &= ok and f.where == 'B' and not f.bad_edges
print('ALL OK' if alright else 'SOME FAILED')
sys.exit(0 if alright else 1)
