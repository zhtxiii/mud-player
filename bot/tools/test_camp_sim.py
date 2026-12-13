#!/usr/bin/env python3
"""test_camp_sim.py - the kill fight with the three soldiers of the canyon camp (PREY[1] of tx_run.py)
against a scripted game.

    cd bot && python3 -X utf8 tools/test_camp_sim.py

Why (2026-12-06 evening, E record 十八): 小兵营帐2 holds three bare-handed soldiers whose blows
add up; measured 22:12-22:42 on 2026-12-06: 1,170 an hour in the fight, 594 over the block (the kee
stops take half the time).  The visitors of 曲桥3 were given the growth fight the same night (PREY[0],
`grow`), so the rows of case 8 read differently: the larger of the two is chosen.  prey_fight() was written for ONE body with ONE name; here:
`kill guard 1`, `kill guard 2`, `kill guard 3` at every start, the blows of 小兵 and 老兵 are both
the prey's, a bite of a bun is taken in the kee stop outside the room (never in the fight: eating
makes busy), the way runs over the chain (beyond), and the bag is filled at the well of 营火区.
The game here: the rooms 大厅 / 小兵营帐2 / 军营入口, a fight that is on after the kills and off when
we leave, kee that drops with every reading taken in the fight and grows back next door.  The clock
is the real one (readings every four seconds).
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X

SLEEP = time.sleep

SK = {'sword': (42, 0), 'fonxansword': (34, 0), 'parry': (26, 0), 'dodge': (26, 0), 'unarmed': (20, 0), 'liuh-ken': (9, 0),
      'force': (21, 0), 'fonxanforce': (20, 0)}
HEAL = (X.lv(SK, 'force') // 2 + X.lv(SK, 'fonxanforce')) // 3 + 10   # the kee of one cast, as tx_run.py counts it
CAMP = X.PREY[1]
ASIDE = '军营入口'
HALL = '淳风武馆大厅'
BODY = {1: '小兵', 2: '小兵', 3: '老兵'}


class Game:
    """`where`: the room; `on`: the bodies set on us (their numbers); every reading in the fight costs
    12 kee and brings 20 experience, every reading next door 15 kee."""

    def __init__(self, exp=23000, kee=155, food=30, buns=1, bodies=(1, 2, 3), lesson=False, stranger=None, hurt=None,
                 flee_at=None, down_at=None, start=None, pay=True, flee_on=None):
        self.exp, self.kee, self.force, self.pot, self.food, self.buns = exp, kee, 61, 80, food, buns
        self.pay = pay                              # pay: the fight brings experience (the pay of a prey can end)
        self.bodies, self.lesson, self.stranger, self.hurt = list(bodies), lesson, stranger, hurt
        self.flee_at, self.down_at, self.start = flee_at, down_at, start or HALL
        self.flee_on, self.fled_once = flee_on, False   # flee_on: the body flees the moment kill <n> is answered, once
        self.where, self.on = self.start, []
        self.reads = self.starts = 0
        self.asked, self.eat_where, self.events, self.log, self.visits, self.restocks, self.stances = [], [], [], [], [], [], []
        self.max_on = 0
        self.raw, self.lines = [], []

    def read(self):
        self.reads += 1
        if self.on and self.where == CAMP['room']:
            self.exp += (20 * len(self.on) // 3) if self.pay else 0
            self.kee = max(60, self.kee - 12)
            if self.flee_at is not None and self.kee <= self.flee_at:      # the body's own wimpy
                self.where, self.on = '隘口中道', []
                self.raw.append('你见势不好，脚底抹油，溜了。')
            if self.down_at is not None and self.kee <= self.down_at:
                self.raw.append('你眼前一黑，什么也不知道了。')
        elif self.where == ASIDE:
            self.kee = min(155, self.kee + 15)
        return {'exp': (self.exp,), 'pot': (self.pot,), 'kee': (self.kee, 155), 'gin': (120, 140),
                'force': (self.force, 61, 0), 'sen': (100, 100), 'water': (200, 340), 'food': (self.food, 340)}

    def check(self):
        self.lines.extend(self.raw)
        self.raw = []

    def take(self):
        out, self.lines = self.lines, []
        return out

    def drain(self, quiet=0.2, limit=2.0):
        time.sleep(0.02)
        self.check()
        out = self.take()
        new = []
        if self.on and self.where == CAMP['room'] and self.reads % 3 == 0:
            new += ['小兵往你的左肩狠狠地踢了一脚。', '你侧身一闪，避了开去。', '老兵提起拳头往你的小腹捶去！',
                    '老兵往你的右手一抓！', '你见小兵攻击失误，趁机发动攻击！', '  小兵(Guard)', '  老兵(Guard)']
        if self.on and self.where == CAMP['room'] and self.stranger and self.reads >= 6:
            new += ['看起来%s想杀死你！' % self.stranger, '%s一挥手中钢刀往你的前胸砍去！' % self.stranger]
            self.stranger = None
        if self.on and self.where == CAMP['room'] and self.hurt and self.reads >= 6:
            new += ['( %s受了几处伤，不过似乎并不碍事。)' % self.hurt]   # what the attacker sees of a landed blow
            self.hurt = None
        self.raw.extend(new)
        return out

    def answer(self, cmd):
        self.asked.append(cmd)
        if cmd.startswith('kill '):
            _, _, n = cmd.split(' ')
            n = int(n)
            if self.where != CAMP['room'] or n not in self.bodies:
                return '这里没有这个人。'
            if n not in self.on:
                self.on.append(n)
            self.max_on = max(self.max_on, len(self.on))
            self.starts += 1
            if self.flee_on == n and not self.fled_once:
                # the body's own wimpy at the first beat of the fight: out of the tent before the next kill
                self.fled_once = True
                self.where, self.on = ASIDE, []
                self.raw += ['看来该找机会逃跑了...', '你慌里慌张往北(north)逃去...', '▲ %s' % ASIDE]
            self.raw.append('看起来%s想杀死你！' % BODY[n])                  # the event log as well as the answer
            return '你对著%s喝道：「臭贼！今日不是你死就是我活！」\n\n看起来%s想杀死你！' % (BODY[n], BODY[n])
        if cmd == CAMP['out']:
            if self.where != CAMP['room']:
                return '这个方向没有出路。'
            self.where, self.on = ASIDE, []
            return '▲ %s\n    这里明显的出口是 north south east west。' % ASIDE
        if cmd == CAMP['back']:
            if self.where != ASIDE:
                return '这个方向没有出路。'
            self.where = CAMP['room']
            return '▲ %s\n    这里唯一的出口是 north。\n  小兵(Guard)\n  小兵(Guard)\n  老兵(Guard)\n' % CAMP['room']
        if cmd == 'exert recover':
            if self.force < 20:
                return '你的内力不够。'
            self.force -= 20
            self.kee = min(155, self.kee + HEAL)             # the game heals 10 + (base force / 2 + art) / 3 (patch_cycle4)
            return '你全身骨节一阵酸痛，哼哼唧唧几声，脸色看起来好多了。'
        if cmd == 'eat dumpling':
            self.eat_where.append(self.where)
            if self.buns < 1:
                return '你身上没有这样的东西。'
            self.food += 60
            return '你拿起包子咬了几口。'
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
        return ''


def run(seconds=None, **kw):
    g = Game(**kw)
    p = Player(g)
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.answer(cmd)
    X.go_to = go_to
    X.hp = lambda pl: g.read()
    X.carried = lambda pl: '你身上带著下列这些东西(负重 43%)：\n' + '  包子(Dumpling)\n' * g.buns

    def upkeep(pl, st, c, back):                       # the real one fills the bag; it brings us back into the room
        g.where = back
        return st
    X.upkeep = upkeep
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: g.events.append((kind, text))
    X.save_state = lambda: None
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: False
    X.lesson_due = lambda st, c, sk=None: g.lesson
    X.restock = lambda pl, c, back: g.restocks.append(back) or setattr(g, 'buns', 6) or True
    g.stances = []
    X.R['armor'] = 46
    X.R['prey_lost'] = {}
    X.R['bad_rooms'] = []
    for name in ('shield_stance', 'kee_spend'):
        setattr(X.T, name, lambda *a, name=name, **k: g.stances.append(name) or True)
    X.T.kee_now = lambda *a, **k: 120
    X.T.practice_open = lambda sk, st: False
    X.time.sleep = lambda s: SLEEP(min(s, 0.02))
    return g, p, dict(X.DEFAULT_CFG, prey_keep=50, prey_back=85, practice=False)


def go_to(pl, target, allow=()):
    pl.g.visits.append(target)
    pl.g.where = target
    return True


def case(name, ok):
    print('%s %s' % ('OK  ' if ok else 'FAIL', name))
    return ok


def fight(seconds, **kw):
    g, p, c = run(**kw)
    r = X.prey_fight(p, SK, X.hp(p), c, [], time.time() + seconds, CAMP)
    return g, p, c, r


def main():
    good = True
    X.R['mix_t'] = {}
    kills = lambda g: [a for a in g.asked if a.startswith('kill ')]
    # the body's flee line: the prey's (50) from the door of the room to the door, the road's (wimpy, 25)
    # everywhere else, and the road's once more when the block is over (2026-12-07 09:40, patch_ladder5)
    lines = lambda g: [a for a in g.asked if a.startswith('set wimpy')]
    up_down = ['set wimpy 50', 'set wimpy 25']
    # 1. from the hall: the buns bought in town, the chain opened, three kills, the kee stop with a bite
    #    next door, back, three kills again
    g, p, c, r = fight(78)
    print('1 fight: %r; starts %d; kills %s; restocks %s; visits %s; exp %d; kee %d; in %s' % (
        r, g.starts, kills(g), g.restocks, g.visits, g.exp, g.kee, g.where))
    for kind, text in g.events:
        print('    event: %s %s' % (kind, text))
    for line in g.log:
        print('    log: %s' % line)
    starts = g.starts
    good &= case('three at once, stop, bite outside the room, again', r == 'time' and starts >= 6 and starts % 3 == 0
                 and kills(g) == ['kill guard 1', 'kill guard 2', 'kill guard 3'] * (starts // 3) and g.restocks == [None]
                 and g.visits == [ASIDE] + ['小兵营帐2'] * (starts // 3) and g.where == ASIDE and g.exp > 23000 and g.max_on == 3   # the way in
                 # begins next door (2026-12-07)
                 and any('out to recover' in l for l in g.log) and g.eat_where and set(g.eat_where) == {ASIDE}
                 and g.food > 30 and g.events and g.events[0][1].startswith('小兵 x3: %d fights' % starts)
                 and p.world.get('碎石小路', {}).get('climb chain') == '黄石隘口尾'
                 and p.world.get('黄石隘口尾', {}).get('climb chain') == '碎石小路'
                 and lines(g) == up_down * (starts // 3) + ['set wimpy 25']
                 and X.R['bad_rooms'] == [] and p.rushing is False)
    # 1b. already beyond the chain (a block after a lesson visit ended next door): no restock over the chain
    g, p, c, r = fight(20, start=ASIDE)
    print('1b from beside it: %r; restocks %s; visits %s; kills %s' % (r, g.restocks, g.visits, kills(g)))
    good &= case('no walk to the inn from beyond the chain', r == 'time' and g.restocks == [] and g.visits == ['小兵营帐2']
                 and kills(g)[:3] == ['kill guard 1', 'kill guard 2', 'kill guard 3'])
    # 2. one body is not there: the other two
    g, p, c, r = fight(30, bodies=(1, 2))
    print('2 one missing: %r; kills %s; on %s; log %s' % (r, kills(g), g.on, [l for l in g.log if 'not in' in l or 'set on us' in l]))
    good &= case('a body missing: the others', r == 'time' and kills(g)[:3] == ['kill guard 1', 'kill guard 2', 'kill guard 3']
                 and g.max_on == 2 and any('guard 3 not in' in l for l in g.log) and any('2 of 3' in l for l in g.log))
    # 3. nobody there at all: lost after three tries, the room left alone for some hours
    g, p, c, r = fight(20, bodies=())
    print('3 nobody: %r; kills asked %d; in %s; log %s' % (r, len(kills(g)), g.where, g.log[-2:]))
    good &= case('nobody there', r == 'lost' and len(kills(g)) == 9 and g.where == ASIDE and '小兵营帐2' in X.R['prey_lost'])
    X.R['prey_lost'] = {}
    # 4. someone with a sword: out, the room left alone
    g, p, c, r = fight(40, stranger='樵夫')
    print('4 a stranger: %r; in %s; on %s; log %s' % (r, g.where, g.on, g.log[-1:]))
    good &= case('a stranger', r == 'lost' and g.where == ASIDE and not g.on and '小兵营帐2' in X.R['prey_lost']
                 and any('someone else' in l for l in g.log))
    X.R['prey_lost'] = {}
    # 5. a blow of ours lands on the 老兵: out
    g, p, c, r = fight(40, hurt='老兵')
    print('5 the 老兵 hurt: %r; in %s; on %s; log %s' % (r, g.where, g.on, g.log[-1:]))
    good &= case('the prey hurt (老兵)', r == 'lost' and g.where == ASIDE and not g.on
                 and any('hurt by a blow of ours' in l for l in g.log))
    X.R['prey_lost'] = {}
    # 6. the teacher is due; knocked out; fled by the body
    g, p, c, r = fight(20, lesson=True)
    print('6 lesson due: %r; in %s; on %s' % (r, g.where, g.on))
    good &= case('lesson due', r == 'gin' and g.where == ASIDE and not g.on)
    g, p, c, r = fight(30, down_at=100)
    print('6b knocked out: %r; kills %d' % (r, len(kills(g))))
    good &= case('knocked out', r == 'lost' and len(kills(g)) == 3 and g.where == ASIDE)
    g, p, c, r = fight(60, flee_at=120)
    print('6c fled: %r; kills %s; log %s' % (r, kills(g), [l for l in g.log if 'not in' in l]))
    good &= case('fled by the body', r == 'time' and len(kills(g)) >= 6 and len(kills(g)) % 3 == 0
                 and any('not in' in l for l in g.log) and g.where == ASIDE and g.max_on == 3
                 and lines(g) == up_down * (len(kills(g)) // 3) + ['set wimpy 25'])
    X.R['prey_lost'] = {}
    # 6e. the body flees between two kills (2026-12-07 08:43: its gin stood below the line at the first beat): the
    #     kills still queued are not sent - they would fall on whoever is where the body landed, and the soldiers
    #     at the camp's gate remember a killer by name for good.  The room is looked at before every kill.
    g, p, c, r = fight(60, flee_on=1)
    print('6e fled between the kills: %r; starts %d; kills %s; log %s' % (
        r, g.starts, kills(g)[:7], [l for l in g.log if 'between' in l]))
    good &= case('fled between the kills: the rest of the kills is not sent', r == 'time' and g.starts >= 4
                 and kills(g)[:4] == ['kill guard 1', 'kill guard 1', 'kill guard 2', 'kill guard 3']
                 and any('between the kills (1 of 3' in l for l in g.log) and g.max_on == 3 and g.starts % 3 == 1
                 and lines(g)[:3] == ['set wimpy 50', 'set wimpy 25', 'set wimpy 50'])
    X.R['prey_lost'] = {}
    # 6d. the pay is over (the line of combatd.c is not where the model put it): after PAY_WATCH[0] seconds of fight
    #     without a third of the promised rate: out, the room left alone for two hours
    watch = X.PAY_WATCH
    X.PAY_WATCH = (16, 0.35)
    try:
        g, p, c, r = fight(40, pay=False)
    finally:
        X.PAY_WATCH = watch
    print('6d no pay: %r; in %s; on %s; log %s' % (r, g.where, g.on, [l for l in g.log if 'pays no more' in l][:1]))
    good &= case('the pay is over: out after the watch', r == 'lost' and g.where == ASIDE and not g.on
                 and '小兵营帐2' in X.R['prey_lost'] and any('pays no more' in l for l in g.log))
    X.R['prey_lost'] = {}
    # 7. no bun carried: the bite is tried once, then not again
    g, p, c, r = fight(30, buns=0, food=10, start=ASIDE)      # beyond the chain: no restock before the walk
    print('7 no bun: %r; tried in %s; log %s' % (r, g.eat_where, [l for l in g.log if 'eat' in l]))
    good &= case('no bun: tried once', r == 'time' and len(g.eat_where) == 1 and any('eat ->' in l for l in g.log))
    # 8. the numbers
    st = {'exp': (23000,), 'pot': (80,), 'force': (61, 61, 0)}
    c = dict(X.DEFAULT_CFG)
    rows, lim = [], []
    # 42,800, not 42,500: our dodge power is the experience itself (the armor costs 9 levels, 2026-12-07), so
    # the camp pays up to its own attack power 42,666 - at 42,500 it still pays, which is checked right below
    for e in (22000, 23000, 24000, 30000, 40000, 42800, 44000):
        s2 = dict(st, exp=(e,))
        camp, need, have = X.prey_plan(CAMP, SK, s2, c)[:3]
        lim.append((need, have))
        visitor = X.prey_plan(X.PREY[0], SK, s2, c)[0]
        spar = max(X.spar_plan(pt, SK, s2, c)[0] for pt in X.PARTNERS)
        chosen = X.best_prey(SK, s2, c)
        rows.append((e, visitor, camp, spar, chosen['name'] if chosen else None))
        print('exp %5d: visitor %4.0f/h | camp %4.0f/h (kee need %.0f, have %.0f) | bouts %3.0f/h | chosen %s' % (
            rows[-1][0], rows[-1][1], rows[-1][2], need, have, rows[-1][3], rows[-1][4]))
    # 2026-12-07: past his line the growth fight is worth its hard blows only (PREY[0] of tx_run.py), and the
    # village beyond the canyon has one more prey, the melon growers to 29,261; from 40,000 the fishers of
    # 玉螺湖畔 promise more than the calibrated camp (listed 2026-12-07 behind prey_only, E record 十八.p: not
    # chosen until run_cfg.json names them - checked right below)
    good &= case('the numbers', rows[0][4] == '游客' and rows[1][4] == '游客' and rows[1][1] > rows[1][2]
                 and 0 < rows[2][1] < 50 and [r[4] for r in rows] == ['游客', '游客', '瓜农', None, '渔夫', '渔夫', '渔夫']
                 and rows[5][2] == 0 and rows[6][2] == 0 and rows[6][3] > 0
                 and rows[4][2] > rows[2][2])
    good &= case('the dodge power is the experience itself: the camp pays at 42,500 and not at 42,666',
                 X.powers(SK, 23000)[1] == 23000
                 and X.prey_plan(CAMP, SK, dict(st, exp=(42500,)), c)[0] > 0
                 and X.prey_plan(CAMP, SK, dict(st, exp=(42666,)), c)[0] == 0)
    # 8b. prey_only, prey_calib and prey_k (run_cfg.json, 2026-12-07): a prey not measured yet is not chosen; what a
    #     fight really pays and how many bodies are set on at once are set without a restart
    c2 = dict(c, prey_only=['游客', '小兵', '瓜农'])
    got = [((X.best_prey(SK, dict(st, exp=(e,)), c2) or {}).get('name')) for e in (40000, 44000)]
    was = (X.best_prey(SK, dict(st, exp=(40000,)), c) or {}).get('name')
    print('8b prey_only: at 40,000 %s (all of PREY: %s), at 44,000 %s; the camp raw %.0f/h at 30,000' % (
        got[0], was, got[1], X.prey_plan(CAMP, SK, dict(st, exp=(30000,)), dict(c, prey_calib={'小兵': 1.0}))[0]))
    good &= case('prey_only: a prey not named there is not chosen (with all of PREY it is)',
                 was == '渔夫' and got[0] in (None, '小兵') and got[1] is None
                 and (X.best_prey(SK, dict(st, exp=(40000,)), dict(c, prey_only=['渔夫', '衙役'])) or {}).get('name') == '渔夫')
    good &= case('prey_calib: a measurement in place of the entry\'s calib, hot',
                 X.prey_plan(CAMP, SK, dict(st, exp=(30000,)), c)[0] < 700
                 and X.prey_plan(CAMP, SK, dict(st, exp=(30000,)), dict(c, prey_calib={'小兵': 1.0}))[0] > 1200
                 and X.best_prey(SK, dict(st, exp=(30000,)), dict(c, prey_calib={'小兵': 1.0}))['name'] == '小兵')
    fisher = next(pt for pt in X.PREY if pt['name'] == '渔夫')
    good &= case('prey_k: fewer bodies at once pay less, hot',
                 X.prey_plan(fisher, SK, dict(st, exp=(50000,)), dict(c, prey_k={'渔夫': 1}))[0]
                 < 0.5 * X.prey_plan(fisher, SK, dict(st, exp=(50000,)), c)[0])
    c['prey_only'], c['prey_calib'], c['prey_k'] = [], {}, {}          # the defaults again for the cases below
    X.R['bad_rooms'] = ['曲桥3', '小兵营帐2', '瓜棚', '玉螺湖畔', '县府衙门']
    good &= case('rooms without a route are not chosen', X.best_prey(SK, dict(st, exp=(24000,)), c) is None)
    X.R['bad_rooms'] = []
    X.R['prey_lost'] = {'曲桥3': time.time() - 1, '小兵营帐2': time.time() + 3600, '瓜棚': time.time() + 3600,
                        '玉螺湖畔': time.time() + 3600, '县府衙门': time.time() + 3600}
    good &= case('a camp left alone for some hours is not chosen', X.best_prey(SK, dict(st, exp=(24000,)), c) is None)
    X.R['prey_lost'] = {'曲桥3': time.time() + 3600, '小兵营帐2': time.time() - 1}
    good &= case('... the melon growers of the village are taken instead', (X.best_prey(SK, dict(st, exp=(24000,)), c) or {}).get('name') == '瓜农')
    X.R['prey_lost'].update({'瓜棚': time.time() + 3600, '玉螺湖畔': time.time() + 3600, '县府衙门': time.time() + 3600})
    good &= case('... and with every other room left alone too: the calibrated camp does not oust the bouts',
                 X.best_prey(SK, dict(st, exp=(24000,)), c) is None)
    X.R['prey_lost'] = {}
    # 9. the bag: the well of 营火区 beyond the chain, the configured rooms in town
    seen = []
    orig = X._T_REFILL
    X._T_REFILL = lambda pl, back: seen.append(X.b.WATER_ROOMS) or True
    town = X.b.WATER_ROOMS
    try:
        g, p, c = run()
        p.g.where = ASIDE
        X.refill(p, ASIDE)
        p.g.where = HALL
        X.refill(p, HALL)
    finally:
        X._T_REFILL = orig
    print('9 refill: %s; after: %s' % (seen, X.b.WATER_ROOMS))
    good &= case('water rooms by the side of the chain', seen == [('营火区',), town] and X.b.WATER_ROOMS == town
                 and X.T.refill is X.refill)
    # 10. stranger(): both names are the prey's, anyone else is not
    ok = (X.stranger(['看起来樵夫想杀死你！', '老兵往你的右手一抓！'], ('小兵', '老兵')) == '看起来樵夫'
          and X.stranger(['看起来老兵想杀死你！', '小兵提起拳头往你的小腹捶去！'], ('小兵', '老兵')) is None
          and X.stranger(['你对著小兵喝道：「狗贼！今日不是你死就是我活！」'], ('小兵', '老兵')) is None
          and X.stranger(['樵夫喝道：「你，我们的帐还没算完，看招！」'], ('小兵', '老兵')) == '樵夫喝道：「你，我们')
    good &= case('stranger: 小兵 and 老兵 are the prey', ok)
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
