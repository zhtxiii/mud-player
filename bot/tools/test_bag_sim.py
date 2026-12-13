#!/usr/bin/env python3
"""test_bag_sim.py - bag_fight() and the bag share of routine() of tx_run.py against a scripted game.

    cd bot && python3 -X utf8 tools/test_bag_sim.py

Why (2026-12-06): the bags are to run unattended days later, when a blow of ours lands against
them (from about 70k experience on for 芙云).  The game here is one room with a bag whose kee
drops with every blow of ours that lands and grows back by heal_up, a bout that ends with a
landed blow, and the answers of std/char/npc.c accept_fight.  The module-level functions
bag_fight() calls (ask, go_to, hp, upkeep, status, ...) and the player object are replaced; the
functions themselves are the real ones.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X

ST = {'exp': (72000,), 'pot': (60,), 'water': (200, 340), 'food': (200, 340), 'kee': (150, 155), 'gin': (140, 140),
      'force': (61, 61, 0), 'sen': (100, 100)}
SK = {'sword': (60, 0), 'unarmed': (20, 0), 'liuh-ken': (9, 0), 'fonxansword': (58, 0), 'parry': (40, 0), 'dodge': (21, 0),
      'force': (20, 0), 'fonxanforce': (20, 0)}


class Game:
    """`mode`: 'bag' (it is there and never strikes), 'absent', 'strikes'.  While a bout is on the
    game ends it with our second blow; the bag loses 8 kee with every blow of ours that lands and
    gets 6 back with every `fight` it is asked for (heal_up).  Below 90 % it refuses."""

    def __init__(self, mode='bag', pot=60, blow_every=2):
        self.mode, self.fighting, self.blows = mode, False, 0
        self.kee, self.blow_every = (148 if mode == 'tired' else 180), blow_every
        self.buf, self.drains, self.events, self.log = [], 0, [], []
        self.pot, self.exp = pot, 72000
        self.practices, self.fights = 0, 0

    def drain(self, quiet=0.2, limit=2.0):
        time.sleep(0.02)
        self.drains += 1
        out = self.buf + (['你哈哈大笑，说道：承让了！'] if self.fighting and self.drains % self.blow_every == 0 else [])
        self.buf = []
        if out and '承让' in out[-1]:
            self.fighting = False
            self.kee -= 3
            self.pot += 1
            self.exp += 1
        return out

    def fight(self):
        self.fights += 1
        if self.mode == 'absent':
            return '你想攻击谁？'
        self.kee += 6
        if self.kee * 100 // 180 < 90:
            return '看起来芙云并不想跟你较量。'
        self.fighting = True
        if self.mode == 'strikes' and self.drains % 4 == 1:
            self.buf.append('芙云脸色一沉，说道：承让！')      # the loser's word... here: WE lost
            self.buf.append('你向后退了几步，说道：这场比试算我输了，佩服，佩服！')
        return '你对著芙云说道：在下顾星尘，领教姑娘的高招！\n芙云说道：既然公子赐教，小女子只好奉陪。'


class Conn:
    def consume(self):
        pass


class Player:
    def __init__(self, g, room='客房6'):
        self.g, self.cur, self.c, self.roomname = g, room, Conn(), room

    def room(self):
        return self.roomname

    def alive(self):
        return True

    def cmd(self, line, timeout=2.0):
        return ''


def run(mode='bag', seconds=4.0, pot=60, practice=False, blow_every=2):
    g = Game(mode, pot, blow_every)
    p = Player(g)
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.fight() if cmd.startswith('fight') else ''
    X.go_to = lambda pl, target: True
    X.hp = lambda pl: dict(ST, pot=(g.pot,), exp=(g.exp,), kee=(150 if not practice else 60, 155))
    X.upkeep = lambda pl, st, c, back: st
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: g.events.append((kind, text))
    X.save_state = lambda: None
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: False
    for name in ('fist_stance', 'shield_stance', 'kee_now', 'kee_spend', 'water', 'eat_food'):
        setattr(X.T, name, lambda *a, **k: None)
    X.T.practice_open = lambda sk, st: practice

    def burst(*a, **k):
        g.practices += 1
        return 1
    X.practice_burst = burst
    c = dict(X.DEFAULT_CFG, practice_gap=0)
    r = X.bag_fight(p, SK, dict(ST), c, [], time.time() + seconds, X.BAGS[0])
    return g, p, r


def case(name, want, **kw):
    g, p, r = run(**kw)
    print('%s: result %r, fights asked %d, drains %d, practices %d' % (name, r, g.fights, g.drains, g.practices))
    for kind, text in g.events:
        print('    event: %s %s' % (kind, text))
    for line in g.log:
        print('    log: %s' % line)
    ok = want(g, p, r)
    print('    %s' % ('OK' if ok else 'FAIL'))
    return ok


def main():
    good = True
    X.R['bad_rooms'], X.R['bag_lost'] = [], {}
    # 1. it is there: bout after bout, each counted as landed; refusals once its kee is below 90 %
    good &= case('bag', want=lambda g, p, r: r == 'time' and g.events and g.events[0][0] == 'bag'
                 and 'landed' in g.events[0][1] and int(g.events[0][1].split('bouts, ')[1].split(' ')[0]) >= 2
                 and not g.log and not X.R['bad_rooms'] and X.R['mix_t'].get('bag', 0) > 0)
    # 2. not in its room: lost at once, and not asked again for bag_lost_min minutes
    good &= case('absent', mode='absent', want=lambda g, p, r: r == 'lost' and g.fights == 1 and X.R['bag_lost'].get('客房6', 0) > time.time()
                 and X.best_bag(SK, dict(ST), X.DEFAULT_CFG) is None)
    # 3. it struck after all: left alone for good
    good &= case('strikes', mode='strikes', blow_every=4, want=lambda g, p, r: r == 'lost' and '客房6' in X.R['bad_rooms'] and bool(g.log))
    X.R['bad_rooms'].append('客房6')               # stays: a bag that struck is never tried again
    good &= case('tired (below 90 % first)', mode='tired', seconds=12.0, blow_every=50,
                 want=lambda g, p, r: r == 'time' and int(g.events[0][1].split(', ')[2].split(' ')[0]) >= 2)
    # 4. the potential at its cap: the block ends with 'pot'
    good &= case('pot at the cap', want=lambda g, p, r: r == 'pot', pot=98, seconds=3.0)
    # 5. practice with the whole kee between two bouts
    good &= case('practice', want=lambda g, p, r: g.practices >= 3 and r in ('time', 'pot'), practice=True, seconds=0.3, blow_every=100)
    # 6. the numbers: what a bag promises at several experiences
    c = X.DEFAULT_CFG
    X.R['bad_rooms'], X.R['bag_lost'] = [], {}
    for e in (11600, 44000, 72000, 100000, 130000, 160000, 200000, 250000):
        st = dict(ST, exp=(e,))
        rates = ['%s %.0f' % (b['name'], X.bag_rate(b, SK, st)) for b in X.BAGS]
        b = X.best_bag(SK, st, c)
        print('exp %6d: %s -> %s' % (e, ', '.join(rates), b['name'] if b else None))
    st = dict(ST, exp=(72000,))
    print('at 72k the best bag is %s' % (X.best_bag(SK, st, c) or {}).get('name'))
    good &= (X.best_bag(SK, st, c) or {}).get('name') == '芙云'
    good &= X.best_bag(SK, dict(ST, exp=(11600,)), c) is None
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
