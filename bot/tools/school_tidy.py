#!/usr/bin/env python3
"""school_tidy.py - carry the food my sessions left on the floor of 城隍庙 to a room nobody stays in.

The training and demonstration sessions bought 牛皮酒袋 and 包子 and dropped what was left at 城隍庙 (the only floor
the game never clears): about 370 包子 and 130 酒袋 by 2026-12-23 18:30.  This moves them by ordinary play - `get
dumpling` / `get wineskin` one at a time (never `get all` there: other things lie on that floor), then `drop all` in a
guest room of the inn, which the game destroys together with what lies in it once nobody is inside.  A `hp` and an
`inventory` are sent every 20 picks: the game kicks the 32nd identical command line.

    cd bot && python3 -X utf8 tools/school_tidy.py            # dry run: prints what it would do
    cd bot && python3 -X utf8 tools/school_tidy.py --go [角色]  # do it with that character (default shikui)
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import school_demo as D                                  # noqa: E402
S, T = D.S, D.T                                           # noqa: E402

GUEST = '客房2'                                           # two steps from the inn, nothing and nobody in it


class Tidy(D.Demo):
    def do(self, step):
        if step[0] == 'tidy':                 # tidy <房>: pick the food up at 城隍庙, drop it in that room; again while
            return self.tidy(step[1])         # there is any
        return D.Demo.do(self, step)

    def tidy(self, room):
        total = 0
        for trip in range(1, 5):
            if self.p.room() != D.HOME and not self.go(D.HOME):
                return False
            got, full = 0, False
            for thing in ('dumpling', 'wineskin'):
                n = 0
                while n < 600:
                    t = D.AN.sub('', self.cmd('get ' + thing, 0.4, 1.5))
                    if '附近没有' in t or '没有这样东西' in t or '没有这件' in t:
                        break
                    if '丢' in t or '捡起' not in t:      # nothing picked (too heavy, …)
                        full = True
                        self.note('   （%s：%s）' % (thing, t.strip()[:60]))
                        break
                    n += 1
                    got += 1
                    if n % 20 == 0:
                        self.cmd('hp', 0.3, 1.0)
                        inv = D.AN.sub('', self.cmd('inventory', 0.3, 1.5))
                        m = re.search(r'负重\s*(\d+)%', inv)
                        if m and int(m.group(1)) >= 90:
                            full = True
                            break
                self.note('   第 %d 趟：捡了 %s %d 件' % (trip, '包子' if thing == 'dumpling' else '酒袋', n))
                if full:
                    break
            if not got:
                self.note('   地上已经没有干粮和酒袋了（一共搬走 %d 件）' % total)
                break
            total += got
            if not self.go(room):
                return False
            self.cmd('drop all', 0.5, 2.0)
            self.pump(2)
            inv = D.AN.sub('', self.cmd('inventory', 0.3, 1.5))
            self.note('   到 %s，放下 %d 件；身上还有：%s' % (room, got, ' '.join(inv.split())[:160]))
            if '包子' in inv or '酒袋' in inv:
                return False
            if not full:
                self.note('   地上已经没有干粮和酒袋了（一共搬走 %d 件）' % total)
                break
        return True


def main(argv):
    go = '--go' in argv
    cid = [a for a in argv if not a.startswith('--')]
    cid = cid[0] if cid else 'shikui'
    steps = [('tidy', GUEST), ('home',)]
    for i, st in enumerate(steps, 1):
        print('%3d %s' % (i, ' '.join(str(x) for x in st)))
    print('角色：%s' % cid)
    if not go:
        print('（这是预演；加 --go 才真的做）')
        return 0
    name = '收拾-城隍庙干粮-%s-%s.txt' % (cid, time.strftime('%Y%m%d-%H%M%S'))
    return T.run_steps(cid, steps, title='tidy-' + cid, evidence=os.path.join(D.EV, name), cls=Tidy, stock=False,
                       stop_on_fail=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
