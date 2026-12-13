#!/usr/bin/env python3
"""test_armor_sim.py - the armor trip of tx_run.py (kill_bandits, armor_trip) against a scripted game,
and the route through the canyon as the bot's own route() plans it.

    cd bot && python3 -X utf8 tools/test_armor_sim.py

Why (2026-12-06): the trip is to be made once, unattended, through half the world: two bandits
that "attack" but never strike, a corpse search, a wait for the room's reset (400 .. 800 s) that
makes them anew - standing idle, for they did not see us come in (std/room.c reset -> make_inventory
-> move: no this_player, so no greeting) - a second fight, a bank, the chain of the canyon, two
shops 33 rooms away.  The game here follows the sources read: the money as pay_money takes it
(feature/finance.c), the corpses as obj/corpse.c numbers them (the oldest is "corpse"; they are
"corpse" for 240 s, then a skeleton), the gold as cmds/std/get.c answers.
The module-level functions armor_trip() calls (ask, go_to, hp, carried, upkeep, status, ...) and
the player object are replaced; the functions themselves are the real ones.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X

SLEEP = time.sleep

ST = {'exp': (11810,), 'pot': (60,), 'water': (200, 340), 'food': (200, 340), 'kee': (155, 155), 'gin': (140, 140),
      'force': (61, 61, 0), 'sen': (100, 100)}
SK = {'sword': (37, 0), 'fonxansword': (30, 0), 'parry': (25, 0), 'dodge': (21, 0), 'unarmed': (20, 0), 'liuh-ken': (9, 0),
      'force': (20, 0), 'fonxanforce': (20, 0)}


def cn(n):
    """What CHINESE_D->chinese_number writes for a purse: 一, 十, 十五, 二十, 一百, 一百零五, 一百四十."""
    d = '零一二三四五六七八九'
    if n < 10:
        return d[n]
    if n < 100:
        return d[n // 10] + '十' + (d[n % 10] if n % 10 else '')
    h, r = divmod(n, 100)
    return d[h] + '百' + ('零' + d[r] if 0 < r < 10 else cn(r) if r else '')


class Game:
    """`men`: the bandits on their feet (fighting us or standing there).  Every one fighting us
    dies after `dies_after` drains of ours (they never strike).  While none is left every `look`
    counts, and after `respawn` of them the room makes two anew - idle.  `old_corpses`: corpses of
    an earlier kill, empty, still "corpse" (they shift the numbering of the new ones)."""

    def __init__(self, gold=0, silver=5, coin=109, bandits=2, shop_ok=True, dies_after=3, respawn=0,
                 old_corpses=0, floor_gold=0, wearing=()):
        self.respawn, self.dies_after, self.shop_ok = respawn, dies_after, shop_ok
        self.wearing = list(wearing)                # armor already on the body: "□象皮战靴(Elephant boots)" in `i`
        self.money = dict(gold=gold, silver=silver, coin=coin)
        self.men = None if bandits < 0 else [dict(fight=False, n=0) for _ in range(bandits)]
        self.corpses = [False] * old_corpses
        self.floor_gold, self.greeted, self.looks_when_dead = floor_gold, False, 0
        self.fighting, self.drains, self.buf = False, 0, []
        self.events, self.log, self.asked, self.visits = [], [], [], []
        self.worn, self.where = [], '淳风武馆大厅'

    def drain(self, quiet=0.2, limit=2.0):
        time.sleep(0.01)
        self.drains += 1
        out, self.buf = self.buf, []
        dead = 0
        for m in self.men or []:
            if m['fight']:
                m['n'] += 1
                out.append('你手中竹剑一转，刺向卧龙岗强盗的左肩。')
                if m['n'] >= self.dies_after:
                    m['dead'], dead = True, dead + 1
                    out.append('卧龙岗强盗「啪」的一声倒在地上，挣扎着抽动了几下就死了。')
        self.men = [m for m in (self.men or []) if not m.get('dead')]
        self.corpses += [True] * dead
        return out

    def answer(self, cmd):
        self.asked.append(cmd)
        if cmd == 'look':
            if self.where != '卧龙岗':
                return '▲ %s\n    这里唯一的出口是 east。' % self.where
            if self.men is not None and not self.men and self.respawn:
                self.looks_when_dead += 1
                if self.looks_when_dead >= self.respawn:
                    self.men, self.looks_when_dead = [dict(fight=False, n=0) for _ in range(2)], 0
            t = '▲ 卧龙岗\n'
            for i in range(len(self.men or [])):
                t += '  卧龙岗强盗(Gangster%s)\n' % ('' if i == 0 else ' %d' % (i + 1))
            for i in range(len(self.corpses)):
                t += '  卧龙岗强盗的尸体(Corpse%s)\n' % ('' if i == 0 else ' %d' % (i + 1))
            return t
        if cmd.startswith('kill'):
            m = next((m for m in self.men or [] if not m['fight']), None) or (self.men or [None])[0]
            if m:
                m['fight'] = True
            return '你对著卧龙岗强盗喝道：「小王八蛋！今日不是你死就是我活！」'
        if cmd.startswith('fight'):
            if not self.men:
                return '你想攻击谁？'
            if self.men[0]['fight']:
                return '加油！加油！加油！'
            self.men[0]['fight'] = True                # accept_fight -> kill_passenger
            return '卧龙岗强盗说道：竟敢太岁爷头上动土？纳命来！'
        if cmd.startswith('get gold from corpse'):
            m = re.search(r'corpse(?: (\d+))?$', cmd)
            i = int(m.group(1) or 1) - 1
            if i < len(self.corpses) and self.corpses[i]:
                self.corpses[i], self.money['gold'] = False, self.money['gold'] + 1
                return '你捡起一两黄金。'
            return '这样东西身上没有。'
        if cmd == 'get gold':
            if self.floor_gold:
                self.floor_gold, self.money['gold'] = self.floor_gold - 1, self.money['gold'] + 1
                return '你捡起一两黄金。'
            return '这里没有这样东西。'
        if cmd == 'convert 1 gold to silver':
            if self.money['gold'] < 1:
                return '你身上没有这种货币。'
            self.money['gold'], self.money['silver'] = self.money['gold'] - 1, self.money['silver'] + 100
            return '你从身上取出一两黄金，换成一百两银子。'
        if cmd.startswith('buy elephant boots from seller'):
            return '你向李掌柜买下一件象皮战靴。' if self.shop_ok and self.pay(12000) else '你的钱不够。'
        if cmd.startswith('buy 紫铜战盔 from weaponor'):
            return '你向万晓生买下一件紫铜战盔。' if self.shop_ok and self.pay(10000) else '你的钱不够。'
        if cmd.startswith('wear'):
            self.worn.append(cmd)
            return 'Ok.'
        return ''

    def pay(self, amount):
        """can_afford + pay_money of feature/finance.c."""
        m = self.money
        if m['gold'] * 10000 + m['silver'] * 100 + m['coin'] < amount:
            return False
        if m['silver'] * 100 + m['coin'] < amount % 10000 or m['coin'] < amount % 100:
            return False
        if m['gold'] and amount >= 10000:
            if m['gold'] * 10000 >= amount:
                m['gold'], amount = m['gold'] - amount // 10000, amount % 10000
            else:
                amount, m['gold'] = amount - m['gold'] * 10000, 0
        if m['silver'] and amount >= 100:
            if m['silver'] * 100 >= amount:
                m['silver'], amount = m['silver'] - amount // 100, amount % 100
            else:
                amount, m['silver'] = amount - m['silver'] * 100, 0
        if amount > 0:
            assert m['coin'] >= amount, 'pay_money: not enough money'
            m['coin'] -= amount
        return True

    def inventory(self):
        m, lines = self.money, ['你身上带著下列这些东西(负重 5%)：', '□布衣(Cloth)']
        lines += ['□' + w for w in self.wearing]
        for key, unit, word in (('gold', '两', '黄金'), ('silver', '两', '银子'), ('coin', '文', '钱')):
            if m[key]:                   # chinese_number + base_unit + name, as cmds/usr/i.c lists a purse
                lines.append('  %s%s%s(%s)' % (cn(m[key]), unit, word, key.capitalize()))
        return '\n'.join(lines) + '\n'


class Conn:
    def consume(self):
        pass


class Player:
    def __init__(self, g):
        self.g, self.c, self.cur, self.roomname = g, Conn(), '淳风武馆大厅', '淳风武馆大厅'
        self.rushing, self.world = False, {}

    def room(self):
        return self.roomname

    def alive(self):
        return True

    def cmd(self, line, timeout=2.0):
        return ''


def run(**kw):
    g = Game(**kw)
    p = Player(g)
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.answer(cmd)
    X.go_to = go_to
    X.carried = lambda pl: g.inventory()
    X.hp = lambda pl: dict(ST)
    X.upkeep = lambda pl, st, c, back: st
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: g.events.append((kind, text))
    X.save_state = lambda: None
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: False
    for name in ('sword_stance', 'shield_stance', 'kee_now', 'kee_spend'):
        setattr(X.T, name, lambda *a, **k: True)
    X.BANDIT_LOOK = 0.3                  # the real one is a minute: here the wait is a third of a second
    X.time.sleep = lambda s: SLEEP(min(s, 0.01))
    return g, p, dict(X.DEFAULT_CFG)


def go_to(pl, target, allow=()):
    g = pl.g
    g.visits.append((target, allow))
    if target == '卧龙岗':
        if g.men is None:
            return False
        if not g.greeted:                # a second after we step in: greeting -> kill_ob (both)
            g.greeted = True
            for m in g.men:
                m['fight'] = True
    g.where = pl.roomname = pl.cur = target
    return True


def show(g):
    for kind, text in g.events:
        print('    event: %s %s' % (kind, text))
    for line in g.log:
        print('    log: %s' % line)


def case(name, ok):
    print('%s %s' % ('OK  ' if ok else 'FAIL', name))
    return ok


def main():
    good = True
    # 1. the whole trip from the hall with no gold: two fights (the second begun again with the
    #    idle ones), old corpses shifting the numbers, the bank, the two shops, back home
    g, p, c = run(respawn=2, old_corpses=2)
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 60)
    print('1 whole trip: %r; worn %s; money %s' % (r, g.worn, g.money))
    print('   visits %s; kills %d; corpse-gets %s' % ([v[0] for v in g.visits], g.asked.count('kill gangster'),
                                                    [c for c in g.asked if c.startswith('get gold')]))
    show(g)
    good &= case('whole trip', r == 'done' and g.worn == ['wear boots', 'wear armor']
                 and g.money == dict(gold=1, silver=85, coin=109)
                 and [v[0] for v in g.visits] == ['卧龙岗', '安记钱庄', '李记鞋店', '京师武器店', '淳风武馆大厅']
                 and g.visits[2][1] == X.GATES and g.visits[4][1] == X.GATES
                 and g.asked.count('kill gangster') == 3 and 'get gold from corpse 3' in g.asked
                 and 'get gold from corpse 6' in g.asked and g.asked.count('convert 1 gold to silver') == 1
                 and any('bought 战靴 and 战盔' in t for k, t in g.events if k == 'gear'))
    # 1b. nobody makes them anew: two coins, poor, back in the hall
    g, p, c = run()
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 8)
    print('1b two coins only: %r; money %s; visits %s' % (r, g.money, [v[0] for v in g.visits]))
    show(g)
    good &= case('two coins only', r == 'poor' and g.money['gold'] == 2
                 and [v[0] for v in g.visits] == ['卧龙岗', '淳风武馆大厅'] and not g.worn
                 and any('not enough money' in t for k, t in g.events if k == 'gear'))
    # 2. already enough: neither the bandits nor the bank
    g, p, c = run(gold=2, silver=100)
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 30)
    print('2 rich already: %r; visits %s; money %s' % (r, [v[0] for v in g.visits], g.money))
    good &= case('rich already', r == 'done' and [v[0] for v in g.visits] == ['李记鞋店', '京师武器店', '淳风武馆大厅']
                 and g.money == dict(gold=0, silver=80, coin=109))
    # 3. the bandits are not there: poor, back to the hall, no bank
    g, p, c = run(bandits=0)
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 8)
    print('3 no bandits: %r; visits %s' % (r, [v[0] for v in g.visits]))
    good &= case('no bandits', r == 'poor' and [v[0] for v in g.visits] == ['卧龙岗', '淳风武馆大厅']
                 and g.asked.count('kill gangster') == 0)
    # 4. the shops will not sell: nothing bought, back home
    g, p, c = run(gold=2, silver=100, shop_ok=False)
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 30)
    print('4 shops fail: %r; worn %s; visits %s' % (r, g.worn, [v[0] for v in g.visits]))
    good &= case('shops fail', r == 'lost' and not g.worn and [v[0] for v in g.visits][-1] == '淳风武馆大厅'
                 and g.money == dict(gold=2, silver=100, coin=109))
    # 5. kill_bandits alone: two fights, four coins; the wait ends by the deadline without a reset
    g, p, c = run(respawn=2)
    n = X.kill_bandits(p, SK, dict(ST), c, [], time.time() + 30)
    print('5 kill_bandits: %d gold; kills asked %d' % (n, g.asked.count('kill gangster')))
    good &= case('kill_bandits with a reset', n == 4 and g.money['gold'] == 4 and g.asked.count('kill gangster') == 3)
    g, p, c = run()
    n = X.kill_bandits(p, SK, dict(ST), c, [], time.time() + 8)
    print('5b kill_bandits without a reset: %d gold; looks %d' % (n, g.asked.count('look')))
    good &= case('kill_bandits without a reset', n == 2 and g.money['gold'] == 2 and g.asked.count('look') >= 3)
    # 6. a third coin lies on the ground (out of a corpse that decayed): the whole trip on it
    g, p, c = run(floor_gold=1)
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 8)
    print('6 coin on the ground: %r; money %s' % (r, g.money))
    good &= case('coin on the ground', r == 'done' and g.money == dict(gold=0, silver=85, coin=109))
    # 8. one gold in the purse already (2026-12-06 15:03, after the hang): two bandits, no wait for a reset
    g, p, c = run(gold=1, silver=85, respawn=2)
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 60)
    print('8 one gold in hand: %r; worn %s; money %s; kills asked %d; looks %d' % (
        r, g.worn, g.money, g.asked.count('kill gangster'), g.asked.count('look')))
    good &= case('one gold in hand', r == 'done' and g.worn == ['wear boots', 'wear armor']
                 and g.money == dict(gold=1, silver=65, coin=109) and g.asked.count('kill gangster') <= 3)
    # 9. the boots survived: only the helmet is bought
    g, p, c = run(gold=2, silver=100, wearing=('象皮战靴(Elephant boots)',))
    r = X.armor_trip(p, SK, dict(ST), c, [], time.time() + 30)
    print('9 boots worn already: %r; worn %s; money %s' % (r, g.worn, g.money))
    good &= case('boots worn already', r == 'done' and g.worn == ['wear armor'] and g.money == dict(gold=1, silver=100, coin=109))
    # 7. the route as the bot plans it: the chain edge, the gate allowed, 33 rooms to the shoes
    import bot2
    import txlib
    p2 = bot2.Player2()
    for a, d, b in X.CHAIN:
        p2.world.setdefault(a, {})[d] = b
        p2.world.setdefault(b, {})[d] = a
    txlib.bot2.HAZARD = txlib.HAZ_ALL - {'卧龙岗'} - set(X.GATES)
    steps = p2.route('淳风武馆大厅', '李记鞋店')
    back = p2.route('京师武器店', '淳风武馆大厅')
    txlib.bot2.HAZARD = txlib.HAZ_ALL
    titles = [t for d, t in steps]
    print('7 route: %d steps; chain %s; hazards on it %s; back %d steps; chain back %s' % (
        len(steps), ('climb chain', '黄石隘口尾') in steps, [t for t in titles if t in txlib.HAZ_ALL],
        len(back), ('climb chain', '碎石小路') in back))
    good &= case('route', steps is not None and ('climb chain', '黄石隘口尾') in steps
                 and [t for t in titles if t in txlib.HAZ_ALL] == ['京师北门']
                 and back is not None and ('climb chain', '碎石小路') in back)
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
