#!/usr/bin/env python3
"""test_upkeep_sim.py - restock() and upkeep() of tx_run.py against a scripted inn.

    cd bot && python3 -X utf8 tools/test_upkeep_sim.py

Why (2026-12-06): buns are paid in coins only (feature/finance.c gives no change).  The last bun
was eaten with twelve coins left, the coins of the inn's floor were not picked up any more (the
vermin rounds that did it were off), restock() bought nothing - and for an hour and a half the
blocks with the prey left the room for the inn and back every half minute (33 leave-and-return
circles in 18 minutes, 136 exp/h instead of 1,400).  The inn keeps coins on its floor (its room
reset makes them anew; the user allowed taking them on 2026-12-06).  Here: the floor is picked up
first, and a restock that gets nothing is not repeated at once.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X


def cn(n):
    """What CHINESE_D->chinese_number writes for a purse: 一, 十二, 六十六, 一百零五."""
    d = '零一二三四五六七八九'
    if n < 10:
        return d[n]
    if n < 100:
        return d[n // 10] + '十' + (d[n % 10] if n % 10 else '')
    h, r = divmod(n, 100)
    return d[h] + '百' + ('零' + d[r] if 0 < r < 10 else cn(r) if r else '')


class Game:
    """`coins` in the purse, `floor` coins lying in the inn, `buns` carried, `food` of the last reading."""

    def __init__(self, coins=12, floor=60, buns=0, food=0):
        self.coins, self.floor, self.buns, self.food = coins, floor, buns, food
        self.where, self.eaten, self.asked, self.visits, self.log = '曲桥5', [], [], [], []

    def inventory(self):
        lines = ['你身上带著下列这些东西(负重 5%)：', '□布衣(Cloth)'] + ['  包子(Dumpling)'] * self.buns
        if self.coins:
            lines.append('  %s文钱(Coin)' % cn(self.coins))
        return '\n'.join(lines) + '\n'

    def read(self):
        return {'exp': (17000,), 'pot': (70,), 'kee': (150, 157), 'gin': (140, 142), 'force': (60, 61, 0),
                'sen': (100, 100), 'water': (200, 340), 'food': (self.food, 340)}

    def answer(self, cmd):
        self.asked.append(cmd)
        if cmd == 'get all':
            if not self.floor:
                return '这里没有任何东西。'
            got, self.floor = self.floor, 0
            self.coins += got
            return '你捡起%s文钱。' % cn(got)
        if cmd == 'buy dumpling from waiter':
            if self.coins < 15:
                return '你的钱不够。'
            self.coins, self.buns = self.coins - 15, self.buns + 1
            return '你向店小二买下一个包子。'
        return ''


class Conn:
    def consume(self):
        pass


class Player:
    def __init__(self, g):
        self.g, self.c, self.rushing, self.world = g, Conn(), False, {}

    def cmd0(self, line, timeout=2.0):
        return self.g.inventory() if line == 'i' else ''

    def room(self):
        return self.g.where


def run(**kw):
    g = Game(**kw)
    p = Player(g)
    c = dict(X.DEFAULT_CFG)

    def go_to(pl, target, allow=()):
        g.visits.append(target)
        g.where = target
        return True

    X.go_to = go_to
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.answer(cmd)
    X.carried = lambda pl: g.inventory()
    X.hp = lambda pl: g.read()
    X.log = g.log.append
    X.T.kee_now = lambda st: 150
    X.T.eat_food = lambda pl, st: g.eaten.append(1) and st
    X.RESTOCK_NEXT[0] = 0.0
    return g, p, c


def case(name, ok):
    print('%s %s' % ('OK  ' if ok else 'FAIL', name))
    return ok


def main():
    good = True
    # 1. restock with twelve coins and sixty on the floor: picked up, four buns bought, back where we were
    g, p, c = run()
    r = X.restock(p, c, '曲桥5')
    print('1 restock: %r; coins %d, buns %d, floor %d; get all x%d, buys %d; visits %s' % (
        r, g.coins, g.buns, g.floor, g.asked.count('get all'), g.asked.count('buy dumpling from waiter'), g.visits))
    good &= case('restock picks the floor up first', r is True and g.coins == 12 and g.buns == 4 and g.floor == 0
                 and 1 <= g.asked.count('get all') <= 3 and g.asked.count('buy dumpling from waiter') == 4
                 and g.visits == [X.INN, '曲桥5'] and g.where == '曲桥5')
    # 2. nothing on the floor, twelve coins: no bun - and no second walk for ten minutes
    g, p, c = run(floor=0)
    st = X.upkeep(p, X.hp(p), c, '曲桥5')
    n1 = len(g.visits)
    g.where = '曲桥5'
    X.upkeep(p, X.hp(p), c, '曲桥5')
    print('2 nothing to be had: buns %d; visits %s then %s; log %s; next in %.0f s' % (
        g.buns, g.visits[:2], g.visits, g.log, X.RESTOCK_NEXT[0] - time.time()))
    good &= case('no bun: once, then ten minutes of peace', g.buns == 0 and g.visits[:2] == [X.INN, '曲桥5'] and len(g.visits) == n1 == 2
                 and g.log and 'no buns to be had' in g.log[-1] and 540 < X.RESTOCK_NEXT[0] - time.time() <= 600)
    X.RESTOCK_NEXT[0] = time.time() - 1
    g.where = '曲桥5'
    X.upkeep(p, X.hp(p), c, '曲桥5')
    good &= case('... and tried again once the ten minutes are over', len(g.visits) == 4)
    # 3. buns carried, food at zero: no walk, the food is eaten
    g, p, c = run(buns=2)
    X.upkeep(p, X.hp(p), c, '曲桥5')
    print('3 buns carried: visits %s; eaten %s' % (g.visits, g.eaten))
    good &= case('buns carried: eaten, no walk', g.visits == [] and g.eaten == [1])
    # 4. water low: fetched (T.water is asked), no restock
    g, p, c = run(buns=1)
    asked = []
    X.T.water = lambda pl, back: asked.append(back) or True
    st = X.hp(p)
    st['water'] = (60, 340)
    X.upkeep(p, st, c, '曲桥5')
    print('4 water low: T.water %s; visits %s' % (asked, g.visits))
    good &= case('water low: fetched', asked == ['曲桥5'] and g.visits == [])
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
