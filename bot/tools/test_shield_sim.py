#!/usr/bin/env python3
"""test_shield_sim.py - patch_shield1 of tx_run.py (the 牛皮盾) against a scripted game: gear_up with a shield
on the floor, shield_trip (worn / carried / bought with and without the bank / poor / no way / not sold /
stopped), shield_due and shield_at_start (the main loop's call: a fault, a lost trip, the six hours), and
salvage with the shield on the corpse.

    cd bot && python3 -X utf8 tools/sim_isolated.py test_shield_sim.py

Why (2026-12-11, E record 十八.qq (18) o): the shield is one more thing that is worn, picked up at the start
of a session and brought back from a corpse - and one more walk at the start of a session.  The game here
follows the sources: feature/finance.c can_afford / pay_money (as tools/test_armor_sim.py has it: the coins
themselves for the wen of a price), std/room/bank.c convert, obj/corpse.c (what a corpse wears comes off
only while it is a corpse, not when it is a skeleton), the listings as cmds/usr/i.c and `look` print them.
The functions are the real ones; ask(), go_to(), carried() and the log are replaced."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import tx_run as X
import test_armor_sim as A

SLEEP = time.sleep
HALL = '淳风武馆大厅'
ITEM = {'shield': '牛皮盾(Leather shield)', 'sword': '竹剑(Bamboo sword)', 'boots': '象皮战靴(Elephant boots)',
        'armor': '紫铜战盔(Armor)', 'dagger': '匕首(Dagger)', 'wineskin': '牛皮酒袋(Wineskin)',
        'dumpling': '包子(Dumpling)', 'cloth': '布衣(Cloth)'}
SHIELD = ITEM['shield']
KIT = ('匕首(Dagger)', '牛皮酒袋(Wineskin)', '竹剑(Bamboo sword)', '包子(Dumpling)', '包子(Dumpling)', '包子(Dumpling)')
WORN46 = ('布衣(Cloth)', '象皮战靴(Elephant boots)', '紫铜战盔(Armor)')


def listing(worn, bag):
    """What `i` prints for a body: the worn things with the mark, the carried ones without."""
    return '你身上带著下列这些东西(负重 5%)：\n' + ''.join('□%s\n' % w for w in worn) + ''.join('  %s\n' % b for b in bag)


class Game(A.Game):
    """The hall's floor, what we carry and wear, the purse, the shop, the bank, and a corpse where we fell:
    `c_bag` what it carried, `c_worn` what it wore (gone once it is a skeleton)."""

    def __init__(self, floor=(), bag=KIT, worn=WORN46, c_bag=(), c_worn=(), skeleton=False, **kw):
        self.ways = set(kw.pop('ways', ()))       # rooms go_to cannot reach
        A.Game.__init__(self, **kw)
        self.floor, self.bag, self.worn_on = list(floor), list(bag), list(worn)
        self.c_bag, self.c_worn, self.skeleton = list(c_bag), list(c_worn), skeleton
        self.saved = []

    def answer(self, cmd):
        self.asked.append(cmd)
        if cmd == 'look':
            return '▲ %s\n%s    这里唯一的出口是 east。' % (HALL, ''.join('  %s\n' % x for x in self.floor))
        if cmd == 'get all from corpse':
            if self.skeleton or not (self.c_bag or self.c_worn):
                return '你找不到 corpse 这东西。'
            self.bag += self.c_bag + self.c_worn
            self.c_bag, self.c_worn = [], []
            return '你从尸体里搜出一些东西。'
        if cmd == 'get all from skeleton':
            if not self.skeleton:
                return '你找不到 skeleton 这东西。'
            self.bag += self.c_bag
            self.c_bag = []
            return '你从骸骨里搜出一些东西。'
        if cmd.startswith('get '):
            what = ITEM.get(cmd.split()[1])
            for place in (self.floor, self.c_bag):
                if what in place:
                    place.remove(what)
                    self.bag.append(what)
                    return '你捡起一件东西。'
            return '这里没有这样东西。'
        if cmd.startswith('wear '):
            what = ITEM.get(cmd.split()[1])
            if what in self.worn_on:
                return '你已经装备了。'
            if what in self.bag:
                self.bag.remove(what)
                self.worn_on.append(what)
                return '你装备牛皮盾。' if '盾' in what else 'Ok.'
            return '你身上没有这样东西。'
        if cmd.startswith('convert'):
            if self.where != '安记钱庄':
                return '什么？'
            if cmd == 'convert 1 gold to silver' and self.money['gold'] >= 1:
                self.money['gold'], self.money['silver'] = self.money['gold'] - 1, self.money['silver'] + 100
                return '你从身上取出一两黄金，换成一百两银子。'
            if cmd == 'convert 1 silver to coin' and self.money['silver'] >= 1:
                self.money['silver'], self.money['coin'] = self.money['silver'] - 1, self.money['coin'] + 100
                return '你从身上取出一两银子，换成一佰文钱。'
            return '你身上没有这种货币。'
        if cmd.startswith('buy leather shield from weaponor'):
            if self.where != '京师武器店':
                return '这里没有行为。'
            if not self.shop_ok or not self.pay(340):
                return '你的钱不够。'
            self.bag.append(SHIELD)
            return '你向万晓生买下一面牛皮盾。'
        return ''

    def inventory(self):
        m = self.money
        lines = ['你身上带著下列这些东西(负重 5%)：'] + ['□' + w for w in self.worn_on] + ['  ' + b for b in self.bag]
        for key, unit, word in (('gold', '两', '黄金'), ('silver', '两', '银子'), ('coin', '文', '钱')):
            if m[key]:
                lines.append('  %s%s%s(%s)' % (A.cn(m[key]), unit, word, key.capitalize()))
        return '\n'.join(lines) + '\n'


def go_to(pl, target, allow=()):
    g = pl.g
    g.visits.append((target, allow))
    if target in g.ways:
        return False
    g.where = pl.roomname = pl.cur = target
    return True


def run(**kw):
    g = Game(**kw)
    p = A.Player(g)
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.answer(cmd)
    X.go_to = go_to
    X.carried = lambda pl: g.inventory()              # the real money() reads it: the purse as the game lists it
    X.hp = lambda pl: dict(A.ST)
    X.upkeep = lambda pl, st, c, back: st
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: g.events.append((kind, text))
    X.save_state = lambda: g.saved.append(time.time())
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: False
    X.tx_boot.fetch_bamboo = lambda _p: False
    X.tx_boot.coins = lambda _p: 0
    X.T.sync = lambda pl: dict(A.ST)
    X.skills = lambda pl: dict(A.SK)
    X.time.sleep = lambda s: SLEEP(min(s, 0.01))
    c = dict(X.DEFAULT_CFG)
    c['food_keep'] = 3                                 # what the kit holds: the inn is not gone to
    X.R.update(armor=1, shield_after=0.0)
    return g, p, c


def main():
    good = True
    far = time.time() + 8 * 3600
    SK, ST = A.SK, dict(A.ST)

    # A. gear_up
    g, p, c = run(floor=(SHIELD,))
    X.gear_up(p, c)
    good &= A.case('A1 gear_up takes the shield up from the floor and puts it on; armor 51',
                   g.asked.count('get shield') == 1 and g.asked.count('wear shield') == 1 and SHIELD in g.worn_on
                   and X.R['armor'] == 51 and 'gear: armor 51' in g.log)
    g, p, c = run()
    X.gear_up(p, c)
    good &= A.case('A2 no shield anywhere: armor 46, nothing asked of it',
                   X.R['armor'] == 46 and not [a for a in g.asked if 'shield' in a] and 'gear: armor 46' in g.log)
    g, p, c = run(bag=KIT + (SHIELD,))
    X.gear_up(p, c)
    good &= A.case('A3 carried and not on: put on; armor 51; nothing walked',
                   SHIELD in g.worn_on and X.R['armor'] == 51 and not g.visits)

    # B. shield_trip
    g, p, c = run(worn=WORN46 + (SHIELD,))
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    good &= A.case('B1 worn already: worn, nothing asked, nothing walked', r == 'worn' and not g.asked and not g.visits)
    g, p, c = run(bag=KIT + (SHIELD,))
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    good &= A.case('B2 carried, not on: put on', r == 'worn' and g.asked == ['wear shield'] and not g.visits)
    out = []
    g, p, c = run(gold=1, silver=65, coin=12)          # 顾星尘's purse on 2026-12-11 08:35
    r = X.shield_trip(p, SK, ST, c, out, time.time() + 60)
    print('B3 %r; visits %s; asked %s; money %s; out %r' % (r, [v[0] for v in g.visits], g.asked, g.money, out))
    A.show(g)
    good &= A.case('B3 bought with 12 coins in the purse: the bank, the shop, home; 1 gold 61 silver 72 coins left',
                   r == 'done' and SHIELD in g.worn_on
                   and [v[0] for v in g.visits] == ['安记钱庄', '京师武器店', HALL]
                   and [v[1] for v in g.visits] == [(), X.GATES, X.GATES]
                   and g.asked == ['convert 1 silver to coin', 'buy leather shield from weaponor', 'wear shield']
                   and g.money == dict(gold=1, silver=61, coin=72)
                   and out == ['> buy leather shield from weaponor', '你向万晓生买下一面牛皮盾。']
                   and any('bought and put on the 牛皮盾' in t for k, t in g.events if k == 'gear'))
    g, p, c = run(gold=2, silver=97, coin=345)
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    good &= A.case('B4 coins enough: the shop and home, no bank',
                   r == 'done' and [v[0] for v in g.visits] == ['京师武器店', HALL]
                   and g.money == dict(gold=2, silver=94, coin=305) and SHIELD in g.worn_on)
    g, p, c = run(gold=1, silver=0, coin=0)
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    print('B5 %r; asked %s; money %s' % (r, g.asked, g.money))
    good &= A.case('B5 gold only: to silver, to coins, bought',
                   r == 'done' and g.asked[:2] == ['convert 1 gold to silver', 'convert 1 silver to coin']
                   and g.money == dict(gold=0, silver=96, coin=60) and SHIELD in g.worn_on)
    g, p, c = run(silver=3, coin=0)
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    A.show(g)
    good &= A.case('B6 poor: poor, nothing walked, an event says so',
                   r == 'poor' and not g.visits and any('not enough money' in t for k, t in g.events if k == 'gear'))
    g, p, c = run(gold=2, silver=100, ways=('京师武器店',))
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    good &= A.case('B7 no way to the shop: lost, the purse untouched', r == 'lost' and SHIELD not in g.worn_on and g.money['gold'] == 2)
    g, p, c = run(gold=1, silver=65, coin=12, ways=('安记钱庄',))
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    good &= A.case('B8 no way to the bank: lost, the purse untouched',
                   r == 'lost' and g.money == dict(gold=1, silver=65, coin=12))
    g, p, c = run(gold=2, silver=100, shop_ok=False)
    r = X.shield_trip(p, SK, ST, c, [], time.time() + 60)
    good &= A.case('B9 not sold: part, back home through the gate',
                   r == 'part' and [v[0] for v in g.visits] == ['京师武器店', HALL] and g.visits[1][1] == X.GATES
                   and g.money == dict(gold=2, silver=100, coin=109))
    g, p, c = run(gold=1, silver=65, coin=12)
    r = X.shield_trip(p, SK, ST, c, [], time.time() - 1)
    good &= A.case('B10 the time over after the bank: stop, the shop not gone to',
                   r == 'stop' and [v[0] for v in g.visits] == ['安记钱庄'] and 'buy leather shield from weaponor' not in g.asked)

    # C. shield_due
    c = dict(X.DEFAULT_CFG)
    X.R.update(armor=46, shield_after=0.0)
    c['shield'] = False
    good &= A.case('C1 switched off: not due', X.shield_due(c, far) is False)
    c['shield'] = True
    good &= A.case('C2 on, armor 46, nothing failed: due', X.shield_due(c, far) is True)
    X.R['armor'] = 51
    good &= A.case('C3 the shield is on: not due', X.shield_due(c, far) is False)
    X.R['armor'] = 30
    good &= A.case('C4 the armor is not whole: not due (the armor trip comes first)', X.shield_due(c, far) is False)
    X.R.update(armor=46, shield_after=time.time() + 3600)
    good &= A.case('C5 a trip failed less than six hours ago: not due', X.shield_due(c, far) is False)
    X.R['shield_after'] = 0.0
    good &= A.case('C6 a quarter of an hour or less left: not due', X.shield_due(c, time.time() + 1000) is False)
    good &= A.case('C6b half an hour and more left: due', X.shield_due(c, time.time() + 1801) is True)

    # D. shield_at_start
    g, p, c = run(gold=1, silver=65, coin=12)
    X.R['armor'] = 46                                  # what gear_up reads with the boots and the helmet on
    c['shield'] = True
    out = []
    st, sk = X.shield_at_start(p, SK, ST, c, out, far)
    A.show(g)
    good &= A.case('D1 at the start of a session: done, armor 51, saved once, the figures given back, the buy in the record',
                   SHIELD in g.worn_on and X.R['armor'] == 51 and X.R['shield_after'] == 0.0 and len(g.saved) == 1
                   and st == ST and sk == SK
                   and any("shield trip at the session start: 'done'; armor 51" in l for l in g.log)
                   and out[:1] == ['> buy leather shield from weaponor'])
    g, p, c = run(silver=3, coin=0)
    X.R['armor'] = 46
    c['shield'] = True
    t0 = time.time()
    st, sk = X.shield_at_start(p, SK, ST, c, [], far)
    good &= A.case('D2 poor: six hours before it is asked again, the armor read anew, the session goes on',
                   X.R['shield_after'] >= t0 + 6 * 3600 - 5 and X.R['armor'] == 46 and (st, sk) == (ST, SK)
                   and any("'poor'" in l for l in g.log))
    g, p, c = run(gold=2, silver=100)
    X.R['armor'] = 46
    X.shield_at_start(p, SK, ST, c, [], time.time() + 1000)
    good &= A.case('D3 not due (too little time left): nothing asked, nothing changed',
                   not g.asked and X.R['armor'] == 46 and not g.saved)
    c['shield'] = False
    X.shield_at_start(p, SK, ST, c, [], far)
    good &= A.case('D3b not due (switched off): nothing asked', not g.asked)

    def boom(cmd, _g=g):                               # a fault of this code inside the trip
        if cmd.startswith('buy'):
            raise RuntimeError('a fault of this code')
        return Game.answer(_g, cmd)
    g.answer = boom
    c['shield'] = True
    t0 = time.time()
    st, sk = X.shield_at_start(p, SK, ST, c, [], far)
    A.show(g)
    good &= A.case('D4 a fault in the trip: logged, lost, six hours, the figures given back',
                   any('shield trip: Traceback' in l and 'a fault of this code' in l for l in g.log)
                   and X.R['shield_after'] >= t0 + 6 * 3600 - 5 and (st, sk) == (ST, SK)
                   and any("'lost'" in l for l in g.log))

    def closed(cmd):                                   # the connection is gone inside the trip
        raise ConnectionError('closed')
    X.R['shield_after'] = 0.0                          # due again (D4 put it six hours off)
    g.answer = closed
    try:
        X.shield_at_start(p, SK, ST, c, [], far)
        raised = False
    except ConnectionError:
        raised = True
    good &= A.case('D5 the connection gone inside the trip: raised on (the session ends as it would)', raised)

    # E. salvage
    everything = WORN46 + (SHIELD,) + KIT
    g, p, c = run(worn=(), bag=(), c_bag=list(KIT), c_worn=list(WORN46 + (SHIELD,)))
    ok = X.salvage(p, HALL, listing(WORN46 + (SHIELD,), KIT), [])
    A.show(g)
    good &= A.case('E1 we fell in the hall with everything on: all of it back, the shield put on again, armor 51',
                   ok is True and SHIELD in g.worn_on and X.R['armor'] == 51 and g.asked[0] == 'get all from corpse'
                   and g.asked.count('wear shield') == 1 and sorted(g.worn_on + g.bag) == sorted(everything)
                   and any('salvage: all of it back' in l for l in g.log))
    g, p, c = run(worn=(), bag=(), c_bag=list(KIT), c_worn=list(WORN46))
    ok = X.salvage(p, HALL, listing(WORN46, KIT), [])
    good &= A.case('E2 no shield before the fight: all back, armor 46, nothing of a shield asked',
                   ok is True and X.R['armor'] == 46 and not [a for a in g.asked if 'shield' in a])
    g, p, c = run(worn=(), bag=(), c_bag=list(KIT), c_worn=list(WORN46 + (SHIELD,)), skeleton=True)
    ok = X.salvage(p, HALL, listing(WORN46 + (SHIELD,), KIT), [])
    A.show(g)
    good &= A.case('E3 a skeleton: what it wore is gone, the shield among it - said so, False, armor 0',
                   ok is False and X.R['armor'] == 0 and g.asked[1] == 'get all from skeleton'
                   and any('not to be had' in l and '牛皮盾' in l for l in g.log))
    # E4. the listing before the fight is not known (None): everything we ever carry - but no shield that was never had
    # (the whole list has the three kinds of money: the purse here holds all three)
    g, p, c = run(gold=1, worn=(), bag=(), c_bag=list(KIT), c_worn=list(WORN46))
    ok = X.salvage(p, HALL, None, [])
    good &= A.case('E4 listing before the fight not known, no shield was worn: all back, armor 46, no shield asked for',
                   ok is True and X.R['armor'] == 46 and not [a for a in g.asked if 'shield' in a])
    # E5. ... and with the shield worn (after_death says so): it has to come back
    g, p, c = run(gold=1, worn=(), bag=(), c_bag=list(KIT), c_worn=list(WORN46))
    ok = X.salvage(p, HALL, None, [], shield=True)
    good &= A.case('E5 ... with the shield worn: asked for, not there - said so, False',
                   ok is False and 'get shield' in g.asked and any('牛皮盾' in l for l in g.log))
    g, p, c = run(gold=1, worn=(), bag=(), c_bag=list(KIT), c_worn=list(WORN46 + (SHIELD,)))
    ok = X.salvage(p, HALL, None, [], shield=True)
    good &= A.case('E6 ... with the shield worn and in the corpse: back and put on, armor 51',
                   ok is True and SHIELD in g.worn_on and X.R['armor'] == 51)
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
