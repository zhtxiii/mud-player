#!/usr/bin/env python3
"""test_prey_sim.py - prey_fight() and best_prey() of tx_run.py against a scripted game.

    cd bot && python3 -X utf8 tools/test_prey_sim.py

Why (2026-12-06): the kill fight with the visitors of 曲桥3 is to run unattended, 33 rooms from the
hall, in a fight nothing ends by itself.  Since the night of 2026-12-06 all FOUR are set on at once
(`kill visitor 1` .. `4`) and the fight is by design unpaid for a time: past our line the visitors
grow, and they pay again from above it (PREY[0] of tx_run.py, E record 十八) - hence the cases with
an unpaid fight and the watch of it.  The game here: the room we are in (曲桥3 / 曲桥5 next door),
a fight that is on after `kill` and off when we leave the room, kee that drops with every reading
taken in the fight and grows back next door, and the answers of cmds/std/kill.c.  The module-level
functions prey_fight() calls (ask, go_to, hp, carried, upkeep, status, ...) and the player object
are replaced; the functions themselves are the real ones.  The clock is the real one (the readings
come every four seconds), so the cases take about a minute.
"""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X

SLEEP = time.sleep

SK = {'sword': (42, 0), 'fonxansword': (34, 0), 'parry': (26, 0), 'dodge': (26, 0), 'unarmed': (20, 0), 'liuh-ken': (9, 0),
      'force': (21, 0), 'fonxanforce': (20, 0)}
HEAL = (X.lv(SK, 'force') // 2 + X.lv(SK, 'fonxanforce')) // 3 + 10   # the kee of one cast, as tx_run.py counts it
NEIGHBOUR = '曲桥5'


class Game:
    """`where`: the room; `fighting`: the kill fight is on; every reading in the fight costs 12 kee
    and brings 20 experience, every reading next door 15 kee."""

    def __init__(self, exp=13764, kee=155, prey=True, flee_at=None, down_at=None, stranger=None, hurt=False, hungry=False,
                 bodies=(1, 2, 3, 4), pay=True, bun=True, gin=120, water=200, food=None, garble_eat=0):
        self.exp, self.kee, self.force, self.pot, self.gin = exp, kee, 61, 80, gin
        self.water = water                              # the water of every reading (patch_cycle3: a sip at a stop)
        self.food = (0 if hungry else 200) if food is None else food   # the food of every reading (patch_cycle3b)
        self.garble_eat = garble_eat                    # so many `eat dumpling` are answered "什么？" (2026-12-09 08:42)
        self.kills_at = []                           # (kee, gin) at every kill that was asked (2026-12-07)
        self.flee_at, self.down_at, self.stranger, self.hurt = flee_at, down_at, stranger, hurt
        self.bodies = tuple(bodies) if prey else ()     # the visitors of the room, by number
        self.pay = pay                                  # pay: the fight brings experience (a growing prey's does not always)
        self.on, self.starts, self.bun, self.max_on = [], 0, bun, 0   # on: the bodies set on us; starts: kills that began a fight
        self.hungry, self.upkeeps = hungry, []            # hungry: no food, no bun carried, and upkeep gets none
        self.where = '淳风武馆大厅'
        self.reads = self.fights = 0
        self.sips = []                                   # 'drink wineskin' as sent by txlib.drink (patch_cycle3)
        self.asked, self.events, self.log, self.visits = [], [], [], []
        self.raw, self.lines = [], []          # arrived / read into the event log, as in tx_run.Events

    @property
    def fighting(self):
        return bool(self.on)

    def read(self):
        self.reads += 1
        if self.on and self.where == X.PREY[0]['room']:
            gain = 20 if self.pay is True else (0 if not isinstance(self.pay, (int, float)) else self.pay)
            self.exp += gain                                 # pay may be a number: 1 = the trickle of hard blows
            self.kee = max(60, self.kee - 12)
            if self.flee_at is not None and self.kee <= self.flee_at:      # the body's own wimpy
                self.where, self.on = '乔阴县福林大街4', []
                self.raw.append('你见势不好，脚底抹油，溜了。')
            if self.down_at is not None and self.kee <= self.down_at:
                self.raw.append('你眼前一黑，什么也不知道了。')
        elif self.where == NEIGHBOUR:
            self.kee = min(155, self.kee + 15)
            self.gin = min(140, self.gin + 10)
        return {'exp': (self.exp,), 'pot': (self.pot,), 'kee': (self.kee, 155), 'gin': (self.gin, 140),
                'force': (self.force, 61, 0), 'sen': (100, 100), 'water': (self.water, 340), 'food': (self.food, 340)}

    def check(self):
        """As Events.check: what has arrived is cut into the lines of the log; take() hands them out."""
        self.lines.extend(self.raw)
        self.raw = []

    def take(self):
        out, self.lines = self.lines, []
        return out

    def drain(self, quiet=0.2, limit=2.0):
        time.sleep(0.02)
        self.check()                                # the log as it was: what comes now is for the next drain
        out = self.take()
        new = []
        if self.fighting and self.where == X.PREY[0]['room'] and self.reads % 3 == 0:
            new += ['游客往你的左肩狠狠地踢了一脚。', '你侧身一闪，避了开去。',
                    '你见游客攻击失误，趁机发动攻击！', '游客往你的右手一抓！', '游客提起拳头往你的小腹捶去！',
                    '  游客(Visitor)', '你缓缓地移动脚步，想要找出游客的破绽。']
        if self.fighting and self.where == X.PREY[0]['room'] and self.stranger and self.reads >= 6:
            new += ['看起来%s想杀死你！' % self.stranger,          # one with an art and a sword comes by
                    '%s步履一沉，左拳拉开，右拳使出「荒山虎吟」击向你胸口！' % self.stranger,
                    '%s一挥手中钢刀往你的前胸砍去！' % self.stranger]
            self.stranger = None
        if self.fighting and self.where == X.PREY[0]['room'] and self.hurt and self.reads >= 6:
            new += ['( 游客受了几处伤，不过似乎并不碍事。)']   # what the attacker sees of a landed blow
            self.hurt = False
        self.raw.extend(new)
        return out

    def answer(self, cmd):
        self.asked.append(cmd)
        room = X.PREY[0]
        if cmd == 'kill visitor 1' or (cmd.startswith('kill visitor ') and cmd.split()[-1].isdigit()):
            n = int(cmd.split()[-1])
            if n not in self.bodies or self.where != room['room']:
                return '这里没有这个人。'
            self.kills_at.append((self.kee, self.gin))
            if n not in self.on:
                self.on.append(n)
                self.max_on = max(self.max_on, len(self.on))
                self.fights += 1
                self.starts += 1
            self.raw.append('看起来游客想杀死你！')                    # the event log as well as the answer
            return '你对著游客喝道：「臭贼！今日不是你死就是我活！」\n\n看起来游客想杀死你！'
        if cmd == room['out']:
            if self.where != room['room']:
                return '这个方向没有出路。'
            self.where, self.on = NEIGHBOUR, []
            return '▲ %s\n    这里唯一的出口是 west 和 north。' % NEIGHBOUR
        if cmd == 'eat dumpling':
            if self.garble_eat:
                self.garble_eat -= 1                # the game did not understand the line (once, on 2026-12-09 08:42)
                return '什么？'
            if not self.bun:
                return '你身上没有这样的东西。'
            self.food_eaten = getattr(self, 'food_eaten', 0) + 60
            return '你拿起包子咬了几口。'
        if cmd == room['back']:
            if self.where != NEIGHBOUR:
                return '这个方向没有出路。'
            self.where = room['room']
            return '▲ %s\n    这里明显的出口是 north 和 east。\n  游客(Visitor)\n' % room['room']
        if cmd == 'exert recover':
            if self.force < 20:
                return '你的内力不够。'
            self.force -= 20
            self.kee = min(155, self.kee + HEAL)             # the game heals 10 + (base force / 2 + art) / 3 (patch_cycle4)
            return '你全身骨节一阵酸痛，哼哼唧唧几声，脸色看起来好多了。'
        if cmd == 'exert regenerate':
            if self.force < 20:
                return '你的内力不够。'
            self.force -= 20
            self.gin = min(140, self.gin + HEAL)             # the game gives 10 + (base force / 2 + art) / 3 gin (patch_cycle5)
            self.regens = getattr(self, 'regens', 0) + 1
            return '你深深地吸了几口气，手脚活动了几下，整个人看起来有活力多了。'
        return ''


class Conn:
    def consume(self):
        pass


class Player:
    def __init__(self, g):
        self.g, self.c, self.rushing, self.world = g, Conn(), False, {}
        self.cur = g.where

    def room(self):
        self.g.asked.append('look')
        return self.g.where

    def alive(self):
        return True

    def cmd(self, line, timeout=2.0):
        if line == 'drink wineskin':
            self.g.sips.append(line)
            self.g.water = 110                          # a sip: about thirty or forty
        return ''


def run(seconds, lesson=False, practice=False, **kw):
    g = Game(**kw)
    p = Player(g)
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.answer(cmd)
    X.go_to = go_to
    X.hp = lambda pl: g.read()
    X.carried = lambda pl: '你身上带著下列这些东西(负重 43%)：\n' + ('' if g.hungry or not g.bun else '  包子(Dumpling)\n')

    def upkeep(pl, st, c, back):                       # the real one walks to the inn and back and gets nothing here
        g.upkeeps.append(back)
        g.where = back
        return st
    X.upkeep = upkeep
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: g.events.append((kind, text))
    X.save_state = lambda: None
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: False
    X.lesson_due = lambda st, c, sk=None: lesson
    g.stances = []
    X.R['armor'] = 46                                  # gear_up read the boots and the helmet as worn
    X.R['prey_lost'] = {}                              # no room of prey left alone yet
    X.R['grow'] = {}                                   # the count of the unpaid fight (GROW_WATCH)
    for name in ('shield_stance', 'kee_spend'):
        setattr(X.T, name, lambda *a, name=name, **k: g.stances.append(name) or True)
    X.T.kee_now = lambda *a, **k: 120
    X.T.practice_open = lambda sk, st: practice
    X.practice_burst = lambda *a, **k: g.stances.append('practice') or 1
    X.time.sleep = lambda s: SLEEP(min(s, 0.02))
    return g, p, dict(X.DEFAULT_CFG, prey_keep=50, prey_back=85, practice=practice, practice_gap=0 if practice else 6)


def go_to(pl, target, allow=()):
    pl.g.visits.append(target)
    pl.g.where = target
    return True


def case(name, ok):
    print('%s %s' % ('OK  ' if ok else 'FAIL', name))
    return ok


def main():
    good = True
    X.R['bad_rooms'] = []
    X.R['mix_t'] = {}
    f0, l0 = X.R['prey_fights'], X.R['prey_left']
    # 1. four visitors set on at once, the kee going down, out to recover, back, four again; home = out of the room
    g, p, c = run(52)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 52, X.PREY[0])
    print('1 fight: %r; fights %d; rooms %s; exp %d; kee %d; reads %d' % (r, g.fights, g.visits, g.exp, g.kee, g.reads))
    for kind, text in g.events:
        print('    event: %s %s' % (kind, text))
    for line in g.log:
        print('    log: %s' % line)
    good &= case('four at once, recover, four again', r == 'time' and g.fights >= 8 and g.fights == g.starts
                 and g.fights % 4 == 0 and g.max_on == 4
                 and g.visits == ['曲桥5'] + ['曲桥3'] * (g.starts // 4) and g.where == NEIGHBOUR   # the way in begins next door (2026-12-07)
                 and g.exp > 13764 and any(l.endswith('out to recover') for l in g.log) and X.R['bad_rooms'] == []
                 and X.R['prey_fights'] - f0 == g.fights and X.R['prey_left'] - l0 >= 2 and X.R['mix_t'].get('prey', 0) > 50)
    # 1b. the threats of 卧龙岗 are still in the event log when we arrive (11:41 on 2026-12-06: taken for
    #     a stranger, out again at once): they are dropped before the fight is begun
    g, p, c = run(40)
    g.raw = ['看起来卧龙岗强盗想杀死你！', '卧龙岗强盗喝道：「你，我们的帐还没算完，看招！」']   # unread as yet
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
    print('1b stale threats: %r; fights %d; rooms %s; log %s' % (r, g.fights, g.visits, g.log[-2:]))
    good &= case('stale threats dropped', r == 'time' and g.fights >= 1 and X.R['bad_rooms'] == [])
    # 2. a prey whose pay is over and that does not grow: no command at all (a copy of the entry without `grow`)
    g, p, c = run(5, exp=23900)                      # the dodge power 23,900 + 300 with these skills: above his 23,290
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 5, dict(X.PREY[0], grow=None))
    print('2 would not pay: %r; asked %s' % (r, g.asked))
    good &= case('would not pay', r == 'none' and g.asked == [])
    # 2a. past his line the growing prey fights on, unpaid, and the watch for the end of a pay keeps still
    g, p, c = run(60, exp=23900, pay=False)
    watch = X.PAY_WATCH
    X.PAY_WATCH = (16, 0.35)
    try:
        r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 60, X.PREY[0])
    finally:
        X.PAY_WATCH = watch
    print('2a unpaid fight: %r; starts %d; exp %d; asked %s; unpaid %.0f s; log %s' % (
        r, g.starts, g.exp, g.asked[:4], X.R['grow'].get('fought', 0), g.log[-1:]))
    good &= case('unpaid by design: the watch for the end of a pay keeps still', r == 'time' and g.starts >= 1
                 and g.exp == 23900
                 and [a for a in g.asked if a.startswith('kill ')][:4] == ['kill visitor 1', 'kill visitor 2', 'kill visitor 3', 'kill visitor 4']
                 and not any('pays no more' in l for l in g.log) and X.R['grow'].get('fought', 0) > 30
                 and '; unpaid fight' in g.events[0][1])
    g, p, c = run(5)
    X.R['armor'] = 1
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 5, X.PREY[0])
    print('2b cloth only: %r; asked %s; chosen %s; log %s' % (r, g.asked, X.best_prey(SK, X.hp(p), c), g.log[-1:]))
    good &= case('cloth only', r == 'none' and g.asked == [] and X.best_prey(SK, X.hp(p), c) is None)
    X.R['armor'] = 46
    # 3. no prey in the room: lost, the room left alone
    g, p, c = run(6, prey=False)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 6, X.PREY[0])
    print('3 no prey: %r; kills asked %d; bad_rooms %s' % (r, len([a for a in g.asked if a.startswith('kill ')]), X.R['bad_rooms']))
    good &= case('no prey', r == 'lost' and len([a for a in g.asked if a.startswith('kill ')]) == 12 and '曲桥3' in X.R['prey_lost']
                 and X.R['bad_rooms'] == [])            # for some hours, not on the list for good
    X.R['bad_rooms'] = []
    # 4. the body fled by itself: found elsewhere, brought back, the fight begun again
    g, p, c = run(34, flee_at=120)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 34, X.PREY[0])
    print('4 fled: %r; fights %d; back in %s; log %s' % (r, g.fights, g.where, g.log))
    good &= case('fled by the body', r == 'time' and g.fights >= 2 and any('not in' in l for l in g.log) and g.where == NEIGHBOUR)
    X.R['bad_rooms'] = []
    # 4b. someone else sets on us (a sword: wounds): out, and the room left alone for this session
    g, p, c = run(30, stranger='樵夫')
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 30, X.PREY[0])
    print('4b a stranger: %r; in %s; fighting %s; bad_rooms %s; log %s' % (r, g.where, g.fighting, X.R['bad_rooms'], g.log[-1:]))
    good &= case('a stranger', r == 'lost' and g.where == NEIGHBOUR and not g.fighting and '曲桥3' in X.R['prey_lost']
                 and any('someone else' in l for l in g.log))
    X.R['bad_rooms'] = []
    # 4c. a blow of ours lands after all (his status line): out, the room left alone
    g, p, c = run(30, hurt=True)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 30, X.PREY[0])
    print('4c the prey hurt: %r; in %s; fighting %s; bad_rooms %s; log %s' % (r, g.where, g.fighting, X.R['bad_rooms'], g.log[-1:]))
    good &= case('the prey hurt', r == 'lost' and g.where == NEIGHBOUR and not g.fighting and '曲桥3' in X.R['prey_lost']
                 and any('hurt by a blow of ours' in l for l in g.log))
    X.R['bad_rooms'] = []
    # 5. knocked out: lost
    g, p, c = run(30, down_at=100)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 30, X.PREY[0])
    print('5 knocked out: %r; kills asked %d' % (r, len([a for a in g.asked if a.startswith('kill ')])))
    good &= case('knocked out', r == 'lost' and len([a for a in g.asked if a.startswith('kill ')]) == 4 and g.where == NEIGHBOUR)
    # 5b. not into the room unrested (2026-12-07 05:18: back from a lesson with a third of the kee and a quarter of
    #     the gin, the body was made to flee by its own wimpy at the door of 瓜棚 - twice).  The game here flees
    #     from the room as soon as a reading in the fight finds the kee at 70 or less.
    g, p, c = run(40, kee=60, gin=30, flee_at=70)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
    print('5b unrested at the door: %r; starts %d; kills at %s; visits %s; log %s' % (
        r, g.starts, g.kills_at[:3], g.visits[:4], [l for l in g.log if 'fled' in l or 'rested' in l]))
    good &= case('the room of prey is entered rested: the kee at prey_back and the gin at PREY_GIN',
                 r == 'time' and g.starts >= 2 and g.kills_at
                 and all(k >= 0.85 * 155 - 1 and gi >= X.PREY_GIN * 140 for k, gi in g.kills_at)
                 and not any('fled' in l for l in g.log) and g.visits[:1] == [NEIGHBOUR]
                 and any('rested next door' in l for l in g.log))
    # 6. the teacher is due: out of the fight and 'gin'
    g, p, c = run(20, lesson=True)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 20, X.PREY[0])
    print('6 lesson due: %r; in %s; fighting %s' % (r, g.where, g.fighting))
    good &= case('lesson due', r == 'gin' and g.where == NEIGHBOUR and not g.fighting)
    # 6b. the practice break: out next door, a turn of the art, the dagger again, back into the fight
    g, p, c = run(30, practice=True)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 30, X.PREY[0])
    turns = g.stances.count('practice')
    daggered = sum(1 for i, x in enumerate(g.stances[:-1]) if x == 'practice' and g.stances[i + 1] == 'shield_stance')
    print('6b practice: %r; turns %d, the dagger after each %d; fights %d; log %s' % (r, turns, daggered, g.fights, g.log))
    good &= case('practice break', r == 'time' and turns >= 1 and daggered == turns and g.fights >= turns + 1
                 and any('practice next door' in l for l in g.log) and '%d practices' % turns in g.events[0][1])
    # 6c. no food and no bun, and nothing to be had: out ONCE for it (2026-12-06 16:30-17:50: every half minute), then the fight goes on;
    #     the bite of the kee stop is tried once and not again
    g, p, c = run(40, hungry=True, bun=False)
    l1 = X.R['prey_left']
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
    left = X.R['prey_left'] - l1                        # of this case only: the counter runs over the whole run
    print('6c hungry: %r; upkeep calls %s; fights %d; left %d; log %s' % (
        r, g.upkeeps, g.fights, left, [l for l in g.log if 'out - water' in l]))
    good &= case('no bun to be had: one way out only, one bite tried', r == 'time' and len(g.upkeeps) == 1 and g.fights >= 2
                 and left <= 4 and any('out - water' in l for l in g.log)
                 and len([a for a in g.asked if a == 'eat dumpling']) == 1 and any('eat ->' in l for l in g.log))
    # 7. the numbers: what the fight promises, and when it is chosen over the bouts
    st = {'exp': (13764,), 'pot': (80,), 'force': (61, 61, 0)}
    c = dict(X.DEFAULT_CFG)
    rows = []
    for e in (13764, 18000, 22000, 22500, 23900, 60000):
        s2 = dict(st, exp=(e,))
        r, need, have = X.prey_plan(X.PREY[0], SK, s2, c)
        spar = max(X.spar_plan(pt, SK, s2, c)[0] for pt in X.PARTNERS)
        chosen = X.best_prey(SK, s2, c)
        rows.append((e, r, need, have, spar, chosen['name'] if chosen else None))
        print('exp %5d: prey %.0f/h (kee need %.0f, have %.0f) | bouts %.0f/h | chosen %s' % rows[-1])
    # 2026-12-07: past his line the growth fight is worth its hard blows only (the payers sit at the line: PREY[0]
    # of tx_run.py, E record 十八.10), so it is not chosen; from 23,900 the melon growers of the village are, and
    # at 60,000 the fishers of 玉螺湖畔 (listed on 2026-12-07 behind prey_only: not chosen unless run_cfg.json names them)
    good &= case('the numbers', rows[0][1] > 1000 and rows[0][1] > rows[0][4] and rows[0][5] == '游客'
                 and rows[3][5] == '游客' and 0 < rows[4][1] < 50 and rows[5][1] < 50
                 and rows[4][5] == '瓜农' and rows[5][5] == '渔夫'
                 and rows[4][2] > rows[4][3] and rows[4][1] < rows[3][1])   # past his line: four fights need more kee
                 # than an hour brings, and the steady state with his growth is below the four full fights
    good &= case('... and not until prey_only names it: with the three measured prey alone it is the bouts at 60,000',
                 X.best_prey(SK, dict(st, exp=(60000,)), dict(c, prey_only=['游客', '小兵', '瓜农'])) is None
                 and (X.best_prey(SK, dict(st, exp=(60000,)), dict(c, prey_only=['渔夫', '衙役'])) or {}).get('name') == '渔夫')
    # 8. the growth does not work as read: GROW_WATCH seconds of fight without one point of experience, counted
    #    over the blocks - out, the room left alone for six hours; a point of experience begins the count again
    gw = (X.GROW_WATCH, X.GROW_FIRST, X.GROW_SPAN, X.GROW_RATE)
    X.GROW_WATCH = X.GROW_FIRST = 40
    try:
        g, p, c = run(25, exp=23900, pay=False)
        r1 = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 25, X.PREY[0])
        r2 = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
        print('8 grow watch: %r then %r; in %s; unpaid counted %.0f s; log %s' % (
            r1, r2, g.where, X.R['grow'].get('fought', 0), [l for l in g.log if 'unpaid (' in l]))
        good &= case('unpaid for good: out after the watch, over the blocks', r1 == 'time' and r2 == 'lost'
                     and g.where == NEIGHBOUR and '曲桥3' in X.R['prey_lost'] and any('unpaid (' in l for l in g.log))
        X.R['prey_lost'] = {}
        g, p, c = run(60, exp=23900, pay=True)
        r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 60, X.PREY[0])
        print('8b a paying fight: %r; unpaid counted %.0f s; in %s' % (r, X.R['grow'].get('fought', 0), g.where))
        good &= case('... and not while it pays', r == 'time' and X.R['grow'].get('fought', 0) < 40 and g.where == NEIGHBOUR)
        X.R['prey_lost'] = {}
        g, p, c = run(60, exp=23900, pay=1)
        r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 60, X.PREY[0])
        print('8c the trickle of hard blows only: %r; exp %d; unpaid counted %.0f s; log %s' % (
            r, g.exp, X.R['grow'].get('fought', 0), [l for l in g.log if 'unpaid (' in l]))
        good &= case('... but the trickle of hard blows does not keep it quiet', r == 'lost' and g.exp > 23900
                     and '曲桥3' in X.R['prey_lost'] and any('unpaid (' in l for l in g.log) and 'exp' not in X.R['grow'])   # a clean count
        # 8d. the ladder pays once and then too little: from the first pay on, a long window of the rate
        X.R['prey_lost'] = {}
        X.GROW_WATCH = X.GROW_FIRST = 3600
        X.GROW_SPAN, X.GROW_RATE = 45, 50000        # a burst, then a long dull stretch: little over the span
        try:
            g, p, c = run(80, exp=23900, pay=30)      # +30 a reading for 22 s: ≈ 150, a first pay; then nothing
            threading.Timer(22.0, lambda: setattr(g, 'pay', 0)).start()
            r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 80, X.PREY[0])
            print('8d too slow afterwards: %r; exp %d; log %s; grow %s' % (r, g.exp, [l for l in g.log if 'too slow' in l or 'unpaid' in l], X.R['grow']))
            good &= case('a ladder that pays too little is left alone', r == 'lost' and g.exp > 24000
                         and '曲桥3' in X.R['prey_lost'] and any('too slow' in l for l in g.log) and 'exp' not in X.R['grow'])
        finally:
            pass                                           # the constants are put back by the outer finally
        X.R['prey_lost'] = {}
    finally:
        X.GROW_WATCH, X.GROW_FIRST, X.GROW_SPAN, X.GROW_RATE = gw
    X.R['bad_rooms'] = ['曲桥3', '小兵营帐2', '瓜棚']
    good &= case('a room without a route is not chosen', X.best_prey(SK, st, c) is None)
    X.R['bad_rooms'] = []
    X.R['prey_lost'] = {r: time.time() + 3600 for r in ('曲桥3', '小兵营帐2', '瓜棚')}
    good &= case('a room left alone for some hours is not chosen', X.best_prey(SK, st, c) is None)
    X.R['prey_lost'] = {r: time.time() + 3600 for r in ('小兵营帐2', '瓜棚')}
    X.R['prey_lost']['曲桥3'] = time.time() - 1
    good &= case('... and chosen again once the hours are over', (X.best_prey(SK, st, c) or {}).get('name') == '游客')
    X.R['prey_lost'] = {}
    # 9. the stop ends at prey_back_min once no cast is to be had without waiting (patch_backmin, 2026-12-09):
    #    the stub's inner strength is 61 and never grows - three casts spend it at the first stop; the kee next
    #    door grows 15 a reading, so the ways in after that are made from 124 (= 80 % of 155) where 85 % waits for 131.75
    g, p, c = run(60)
    c = dict(c, prey_back_min=76)                 # 117.8: the stub's kee next door grows 15 a reading (74, 89, 104, 119 ...)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 60, X.PREY[0])
    kees = [k for k, gi in g.kills_at]
    early = [k for k in kees[8:] if 0.76 * 155 <= k < 0.85 * 155]          # 119: in by the new rule; the old waited for 134
    print('9 prey_back_min 76: %r; kills at kee %s; early %s; force left %d' % (r, kees, early, g.force))
    good &= case('the room is entered from prey_back_min once the inner strength is spent', r == 'time' and len(early) >= 1
                 and g.force < 20 and kees[:4] == [155] * 4                       # the first way in: rested to prey_back as before
                 and kees[4:8] == [146] * 4                                      # the first stop: three casts at once, in at 146
                 and all(0.76 * 155 <= k < 0.85 * 155 + 15 and gi >= X.PREY_GIN * 140 for k, gi in g.kills_at[4:]))
    # 10. a sip of water at the stop for the kee when the water is below prey_drink (patch_cycle3, 2026-12-09): taken
    #     next door where the body rests, not by a way out of the room (the loop's own line is 70: 72 is above it)
    g, p, c = run(40, water=72)
    c = dict(c, prey_drink=80)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
    print('10 a sip at the stop: %r; sips %d; water %d; in %s; fights %d; out for water %s' % (
        r, len(g.sips), g.water, g.where, g.fights, any('out - water' in l for l in g.log)))
    good &= case('a sip of water at the stop, not a way out of the room', r == 'time' and len(g.sips) == 1
                 and not any('out - water' in l for l in g.log) and g.fights >= 2 and g.where in (NEIGHBOUR, X.PREY[0]['room']))
    # 11. a bite the game did not understand is tried again at the next stop (patch_cycle3b; 2026-12-09 08:42: "什么？"
    #     once, then no bite for the rest of the block and the food down to 0): with a bun carried the bites go on
    g, p, c = run(75, food=30, garble_eat=1)      # a bite at every stop for the kee: one a stop since patch_cycle4
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 75, X.PREY[0])
    bites = [a for a in g.asked if a == 'eat dumpling']
    print('11 a bite not understood: %r; bites asked %d; the first answer %r; log %s' % (
        r, len(bites), g.log[:1], [l for l in g.log if 'eat ->' in l][:1]))
    good &= case('a bite not understood is tried again, not given up for the block', r == 'time' and len(bites) >= 2
                 and any('eat ->' in l for l in g.log) and g.fights >= 4)
    # 11b. no bun carried: the game's words - given up at once as before, one way out for it only
    g, p, c = run(40, hungry=True, bun=False)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
    print('11b no bun: %r; bites asked %d; upkeep calls %d' % (r, len([a for a in g.asked if a == 'eat dumpling']), len(g.upkeeps)))
    good &= case('no bun carried: given up at once', r == 'time' and len([a for a in g.asked if a == 'eat dumpling']) == 1
                 and len(g.upkeeps) == 1)
    # 12. after a visit to the teacher the gin is low (2026-12-09 09:52: 92 of 200, the pool full; 10:31: the body stood
    #     next door 75 s, kee 215, waiting for the gin): refilled next door with `exert regenerate` for the inner
    #     strength carried - the way in at once, the gin high (patch_cycle5).  The stub's gin next door grows 10 a
    #     reading: 30 at the hall, 40 at the door, 50, 60 by rested() - under PREY_GIN (77), so rest() begins at 70;
    #     61 of inner strength is three casts = 66 gin, and the stub's bar ends at 140
    g, p, c = run(40, gin=30, kee=150)
    c = dict(c, prey_gin_fill=0.95)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 40, X.PREY[0])
    regens = [a for a in g.asked if a == 'exert regenerate']
    print('12 the gin refilled: %r; regenerate asked %d; at the kills (kee, gin) %s; log %s' % (
        r, len(regens), g.kills_at[:5], [l for l in g.log if 'gin refilled' in l]))
    good &= case('the gin low after the teacher: refilled next door, in at once', r == 'time' and len(regens) == 3
                 and g.kills_at[0][1] >= 0.95 * 140 and all(gi >= X.PREY_GIN * 140 for k, gi in g.kills_at)
                 and any('gin refilled' in l for l in g.log) and g.fights >= 2)
    # 12b. the key off (the default): nothing is cast, the body goes in from PREY_GIN as before (the stub: at 80)
    g, p, c = run(12, gin=30, kee=150)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + 12, X.PREY[0])
    regens = [a for a in g.asked if a == 'exert regenerate']
    print('12b the key off: %r; regenerate asked %d; at the first kill (kee, gin) %s' % (r, len(regens), g.kills_at[:1]))
    good &= case('the key off: no regenerate, in from PREY_GIN as before', r == 'time' and not regens
                 and X.PREY_GIN * 140 <= g.kills_at[0][1] < 0.95 * 140)
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
