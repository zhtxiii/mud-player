#!/usr/bin/env python3
"""test_shuttle_sim.py - shuttle() of tx_run.py (patch_cycle9) against a scripted game.

    cd bot && python3 -X utf8 -u tools/test_shuttle_sim.py > logs/xingchen/sims_HHMM.shuttle.out 2>&1
    cd bot && python3 -X utf8 -u tools/test_shuttle_sim.py 13 14 16     # those checks only (a full run must end ALL OK)

Why (2026-12-09): the shuttle is the phase before the duel - potential from the old man or a bag, spent at
the hall, exercise rounds in between - and it is to run unattended.  The game here: two rooms, the hall
and the bag's, a walk of fifteen seconds apart; a bag that takes a bout while its kee is at 90 % and
loses 3 with every blow of ours that lands (one lands about every four seconds and a half); a teacher
that teaches for 12 gin and 1 potential; `exert regenerate` (20 of inner strength for 26 gin); `exercise`
(kee x 41 / 300 into inner strength, 70 % of the gin asked; the maximum grows by one whenever the strength
is above twice itself); heal_up every 9.5 s: gin +5, kee 5 + a tenth of the CURRENT strength (damage.c, E
record 十八.qq (1)), inner strength +12 up to its maximum.  The clock runs three times as fast as the real one
(the walk 5 s; the commands and the readings as in the game).  The functions shuttle() calls are the real
ones - bag_fight, best_bag, lesson_visit, lessons_here, regenerate, exercise_round, exercise_visit,
exercise_bag, next_lesson, routine - only the game, the player and the module's helpers
that write (log, event, save_state, status) are replaced, and the old man by a stub.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X

SCALE = 3.0                                      # the game's seconds a real second
WALK = 15.0 / SCALE                              # the way between the two rooms
SK = {'sword': (54, 0), 'fonxansword': (46, 0), 'parry': (55, 0), 'force': (24, 0), 'fonxanforce': (40, 0),
      'dodge': (50, 0), 'unarmed': (10, 0), 'liuh-ken': (9, 0)}


class Game:
    """`bag`: 'ok' (there, never strikes, pays), 'absent' (not in its room), 'mute' (there, but no
    potential comes any more).  `old_legs` > 0: the old man pays for that many stretches, then is lost."""

    def __init__(self, pot=70, bag='ok', old_legs=0, deaf=False, drunk_wine=False, jade=False, school=True):
        self.t, self.acc = time.time(), 0.0
        self.buf, self.drains, self.events, self.log, self.calls = [], 0, [], [], []
        self.fighting, self.countdown, self.bag, self.bag_kee, self.fights = False, 0, bag, 180.0, 0
        self.pot, self.exp = float(pot), 109700
        self.learned = {}                           # lessons by skill
        self.deaf = deaf                            # the teacher answers nothing at all
        self.gin, self.sen, self.kee, self.eff = 150.0, 100.0, 230.0, 235
        self.pool, self.fmax, self.fcap = 40.0, 62, 340
        self.learns = self.exercises = self.regens = self.gained = self.capped = self.landed = 0
        self.old, self.old_legs, self.hall = old_legs > 0, old_legs, True
        self.arrivals = []                         # (potential, gin in percent) at every arrival at the hall
        # 读书识字, the jade and `study` (patch_cycle10): 魏无极 takes the fee once and teaches (a level every
        # second lesson here); the quest's three marks in their rooms; the drunk has wine of his own or not
        self.room, self.rooms, self.sk = X.BAGS[0]['room'], [], dict(SK)
        self.lit, self.paid, self.lit_learns, self.studies = 0, False, 0, 0
        self.jade, self.jar, self.marks = jade, False, set()
        self.drunk_wine, self.school = drunk_wine, school

    def tick(self):
        t = time.time()
        self.acc += (t - self.t) * SCALE / 9.5
        self.t = t
        n = int(self.acc)
        self.acc -= n
        if n:
            self.gin = min(220.0, self.gin + 5 * n)
            self.kee = min(self.eff, self.kee + (5 + self.pool // 10) * n)   # con/3 + a tenth of the CURRENT strength (damage.c; E record 十八.qq (1))
            self.sen = min(100.0, self.sen + 3 * n)
            if self.pool < self.fmax:
                self.pool = min(float(self.fmax), self.pool + 12 * n)
            if not self.fighting:
                self.bag_kee = min(180.0, self.bag_kee + 9 * n)

    def land(self):
        """A blow of ours lands: the bout is over, the bag loses kee; experience always, potential below the cap."""
        self.fighting = False
        self.bag_kee -= 3                         # it refuses a bout below 90 %: after about six blows that land
        self.exp += 1
        self.landed += 1
        if self.bag == 'mute':
            return
        if self.pot < 100:
            self.pot += 1
        else:
            self.capped += 1                      # what the game lets run into the cap: lost

    def drain(self, quiet=0.2, limit=2.0):
        time.sleep(0.4)                           # a heartbeat and a half of the game
        self.tick()
        self.drains += 1
        out = self.buf
        self.buf = []
        if self.fighting:
            self.countdown -= 1
            if self.countdown <= 0:
                out.append('你哈哈大笑，说道：承让了！')
                self.land()
        return out

    def command(self, cmd):
        self.tick()
        time.sleep(0.06)
        if cmd.startswith('fight'):
            self.fights += 1
            if self.bag == 'absent':
                return '你想攻击谁？'
            if self.bag_kee * 100 // 180 < 90:
                return '看起来芙云并不想跟你较量。'
            self.fighting, self.countdown = True, 3
            return '你对著芙云说道：在下顾星尘，领教姑娘的高招！\n芙云说道：既然公子赐教，小女子只好奉陪。'
        if cmd == 'surrender':                          # the end of a leg in the middle of a bout (patch_cycle10c: the game lets go at once)
            self.fighting = False
            return '你说道：「不打了，不打了，我投降....。」'
        if cmd.startswith('exercise'):
            if self.fighting:
                return '战斗中不能练内功，会走火入魔。'   # (patch_cycle10b: a round between two bouts is asked for only outside a bout)
            k = int(cmd.split()[1])
            if self.gin * 100 // 220 < 70:
                return '你现在精力不够，无法控制内息的流动！'
            if self.kee < k:
                return '你现在的气太少了，无法产生内息运行全身经脉。'
            self.kee -= k
            gain = k * 41 // 300                  # 基本内功 24 + 根骨 17
            t = '你坐下来运气用功，一股内息开始在体内流动。\n'
            if gain < 1:
                return t + '但是当你行功完毕，只觉得全身□麻。\n'
            self.pool += gain
            self.exercises += 1
            if self.pool > self.fmax * 2:
                if self.fmax >= self.fcap:
                    return t + '当你的内息遍布全身经脉时却没有功力提升的迹象。\n'
                self.fmax += 1
                self.pool = float(self.fmax)
                self.gained += 1
                t += '你的内力增强了！\n'
            return t
        if cmd == 'exert regenerate':
            if self.pool < 20:
                return '你的内力不够。'
            self.pool -= 20
            self.regens += 1
            self.gin = min(220.0, self.gin + 26)
            return '你深深地吸了口气，手脚活动了几下，整个人看起来有活力多了。'
        if cmd == 'learn literate from teacher':
            if self.room != X.SCHOOL:
                return '你要向谁求教？'
            if not self.paid:
                self.calls.append('fee')
                return '魏无极像是受宠若惊一样，说道：请教？这怎麽敢当？\n魏无极说道：咦？我不记得收过你这个学生啊....'
            if self.pot < 1:
                return '你的潜能已经发挥到极限了，没有办法再成长了。'
            if self.gin < 11:
                return '你今天太累了，结果什麽也没有学到。'
            self.pot -= 1
            self.gin -= 11
            self.lit_learns += 1
            self.learns += 1
            self.calls.append('lit')
            t = '你向魏无极请教有关「读书识字」的疑问。\n你听了魏无极的指导，似乎有些心得。'
            if self.lit_learns % 2 == 0:
                self.lit += 1
                t += '\n你的「读书识字」进步了！'
            return t
        if cmd == 'give 5 silver to teacher':
            self.paid = True
            return '魏无极点了点头，说道：很好，从今天起你随时可以来问我有关读书识字(literate)的任何问题。'
        if cmd == 'study jade':
            self.calls.append('study?')
            if self.fighting:
                return '你无法在战斗中专心下来研读新知！'
            if not self.jade:
                return '你要读什麽？'
            if self.sen < 21:
                return '你现在过於疲倦，无法专心下来研读新知。'
            self.sen -= 21
            self.studies += 1
            self.calls.append('study')
            return '你研读有关基本内功的技巧，似乎有点心得。'
        if cmd == 'get wine':
            if self.room == X.DINING:
                self.jar = True
            return ''
        if cmd == 'ask elder about 玉佩':
            if self.room == X.ELDER:
                self.marks.add('elder')
                return '村长说道：嗯...... 你是说那个从古墓盗出来的玉佩?'
            return '这里没有这个人。'
        if cmd == 'give wine to drunk':
            if self.room != X.DRUNK or not self.jar:
                return '这里没有这个人。'
            if self.drunk_wine:
                return '醉汉说道：多谢, 不过我还有酒...'
            self.jar = False
            if 'elder' not in self.marks:
                return '醉汉说道：多谢啦.....'
            self.marks.add('wine')
            return '醉汉在你的耳边小声说道：嗯.. 你是想问我玉佩的事吧? 我卖给沈老板了, 那东西不吉祥...'
        if cmd == 'ask shen about 玉佩':
            if self.room == X.SHEN and 'wine' in self.marks:
                self.jade = True
                return '沈万年给你一个玉佩。'
            return '沈万年「嗯？」的一声。'
        if cmd.startswith('learn'):
            if self.deaf:
                return ''
            name = cmd.split()[1]
            if self.pot < 1:
                return '你的潜能已经发挥到极限了，没有办法再成长了。'
            if self.gin < 12:
                return '你今天太累了，结果什麽也没有学到。'
            self.pot -= 1
            self.gin -= 12
            self.learns += 1
            self.learned[name] = self.learned.get(name, 0) + 1
            t = '你向柳淳风请教有关「%s」的疑问。\n你听了柳淳风的指导，似乎有些心得。' % name
            if self.learns % 12 == 0:
                t += '\n你的%s进步了！' % name
            return t
        return ''


class Conn:
    def consume(self):
        pass


class Player:
    def __init__(self, g, room):
        self.g, self.cur, self.c, self.roomname = g, room, Conn(), room

    def room(self):
        return self.roomname

    def alive(self):
        return True

    def cmd(self, line, timeout=2.0):
        return self.g.command(line)                # `surrender` at the end of a leg that ended in the middle of a bout


def install(g, p):
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.command(cmd)

    def go(pl, target, **kw):
        if target == X.HALL and not g.hall:
            return False
        if target == X.SCHOOL and not g.school:
            return False
        time.sleep(WALK)
        g.tick()
        pl.roomname = target
        g.room = target
        g.rooms.append(target)
        if target == X.HALL:
            g.arrivals.append((int(g.pot), int(g.gin) * 100 // 220))
        return True
    X.go_to = go
    X.carried = lambda pl: ''.join(n for n, on in (('女儿红(Wine)', g.jar), ('  玉佩(Jade)', g.jade)) if on)
    X.skills = lambda pl: dict(g.sk, literate=(g.lit, 0))

    def hpp(pl):
        time.sleep(0.15)
        g.tick()
        return {'gin': (int(g.gin), 220, int(g.gin) * 100 // 220, 100), 'kee': (int(g.kee), g.eff, int(g.kee) * 100 // g.eff, 100),
                'sen': (int(g.sen), 100, int(g.sen), 100), 'force': (int(g.pool), g.fmax, 0), 'water': (200, 340),
                'food': (200, 340), 'pot': (int(g.pot),), 'exp': (g.exp,)}
    X.hp = hpp
    X.skills = lambda pl: dict(SK)
    X.upkeep = lambda pl, st, c, back: st
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: (g.events.append((kind, text)), g.calls.append(kind))
    X.save_state = lambda: None
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: False
    X.spar = lambda *a, **k: 'spar-stub'
    X.prey_fight = lambda *a, **k: 'prey-stub'
    X.best_prey = lambda *a, **k: None
    for name in ('fist_stance', 'shield_stance', 'bare_stance'):
        setattr(X.T, name, lambda *a, **k: None)
    X.T.sword_stance = lambda *a, **k: True
    X.T.map_force = lambda *a, **k: True
    X.SESSION_END = None
    X.R['bad_rooms'], X.R['bag_lost'], X.R['mix_t'] = [], {}, {}
    X.R['lesson_pause'] = X.R['shuttle_ex'] = X.R['shuttle_gained'] = 0
    X.R['pot_spent_t'] = X.R['pot_end_t'] = 0
    for k in ('jade_fail', 'jade_after', 'literacy_after', 'studies', 'study_after'):
        X.R.pop(k, None)                            # the jade and 读书识字 (patch_cycle10): every check starts clean
    X.R['jar'] = False

    def old_man(pl, sk, st, c, out, until):
        g.calls.append('old')
        time.sleep(1.0)
        if COLD[0]:                                 # (patch_potwarm) a copy that does not grow past us: a stretch to its time, no potential
            return 'time'
        g.old_legs -= 1
        if g.old_legs < 0:                        # lost: the next stretch waits (pot_gap_min), the bag comes next
            X.R['pot_end_t'] = time.time()
            g.old = False
            return 'lost'
        g.pot = min(100.0, g.pot + 25)
        g.exp += 25
        g.gin = 190.0                             # a stretch with him is long: the gin is up
        return 'pot'
    X.pot_open = lambda sk, st, c: g.old
    X.pot_fight = old_man


def run(seconds, pot=70, bag='ok', exercise=True, hall=True, old_legs=0, via_routine=False, bag_minutes=15, gin=80,
        sk=None, deaf=False, literate_goal=0, jade=False, drunk_wine=False, school=True, study_floor=40, carried=False,
        exercise_gin=72, gin_ex=95, strength=None, exp=None):
    sk = dict(sk or SK)
    g = Game(pot, bag, old_legs, deaf, drunk_wine, carried, school)
    if exp:                                         # (patch_potwarm) the experience decides whether a cold copy counts as spent
        g.exp = exp
    if strength:                                   # the phase after the exercise: the maximum where it should be, the strength stored up to it
        g.fmax, g.pool = strength, float(strength)
    g.hall = hall
    g.sk = sk
    p = Player(g, X.BAGS[0]['room'])
    install(g, p)
    X.R['jade'] = carried
    c = dict(X.DEFAULT_CFG, practice=False, vermin=False, shuttle_exercise=exercise, shuttle=True, shuttle_gin=gin,
             shuttle_gin_ex=gin_ex, bag_minutes=bag_minutes, shuttle_minutes=2.1, literate_goal=literate_goal, jade=jade,
             study_floor=study_floor, exercise_gin=exercise_gin)
    st = X.hp(p)
    X.T.kee_now(st)
    r = X.routine(p, sk, st, c, []) if via_routine else X.shuttle(p, sk, st, c, [], time.time() + seconds)
    return g, p, r


def shuttle_events(g):
    return [t for k, t in g.events if k == 'shuttle']


def legs(g):
    return int(shuttle_events(g)[0].split(' legs')[0].split(': ')[1]) if shuttle_events(g) else 0


def faults(log):
    """The log lines that tell of a fault on the ways of patch_cycle10 (读书识字, the jade, the study) - "has taken
    the fee" is wanted."""
    return [l for l in log if 'not taught' in l or 'no way' in l or '->' in l or 'not taken' in l]


_NUMBER = [0]               # checks are numbered as they come; the numbers on the command line pick some of them
ONLY = set(int(a) for a in sys.argv[1:] if a.isdigit())
COLD = [False]              # (patch_potwarm) the stub of the old man brings no potential: a copy that does not grow past us


def pick():
    """Whether this check runs: no numbers on the command line runs all (a full run must end ALL OK)."""
    _NUMBER[0] += 1
    if ONLY and _NUMBER[0] not in ONLY:
        return False
    return True


def case(name, want, **kw):
    if not pick():
        return True
    t = time.time()
    g, p, r = run(**kw)
    mins = (time.time() - t) * SCALE / 60.0
    print('%d. %s: result %r in %.1f game-min; fights %d, landed %d, learns %d, exercises %d (levels %d), regens %d, capped %d; '
          'pot %.0f gin %.0f kee %.0f pool %.0f/%d; room %s' % (
              _NUMBER[0], name, r, mins, g.fights, g.landed, g.learns, g.exercises, g.gained, g.regens, g.capped, g.pot, g.gin, g.kee,
              g.pool, g.fmax, 'hall' if p.room() == X.HALL else 'bag'))
    if g.learns and mins:
        print('    an hour of the game: %.0f landed, %.0f lessons (potential spent), %.0f exercises; at the hall (pot, gin %%): %s' % (
            g.landed * 60 / mins, g.learns * 60 / mins, g.exercises * 60 / mins, g.arrivals))
    for kind, text in g.events:
        if kind == 'shuttle':
            print('    event: %s %s' % (kind, text))
    for line in g.log[:6]:
        print('    log: %s' % line)
    kinds = [k for k in g.calls if k != 'bag']
    if kinds:
        print("    after what (the bag's own lines left out): %s" % ' '.join(kinds))
    ok = want(g, p, r)
    print('    %s' % ('OK' if ok else 'FAIL'))
    return ok


def main():
    good = True
    # 1. the round trips: the bag is left at the cap only with the gin up (80 % at every arrival at the hall
    #    but the last - a leg the deadline cuts short is followed by the hall all the same), so there is an
    #    exercise round every leg and lessons every leg - about eight, for the gin heal_up brings (12 a
    #    lesson), no cast while the exercise goes on: the strength above its maximum is the exercise's own
    #    pile, and four rounds of it are above twice the maximum (62 x 2) - a level inside the 200 seconds;
    #    the shuttle ends by its time
    good &= case('shuttle, 200 s', seconds=200,
                 want=lambda g, p, r: r == 'time' and len(shuttle_events(g)) == 1 and legs(g) >= 3 and g.learns >= 18
                 and g.regens == 0 and g.exercises >= legs(g) - 1 and g.gained >= 1
                 and 'inner strength 62 ->' in shuttle_events(g)[0] and 'inner strength 62 -> 62 ' not in shuttle_events(g)[0]
                 and sum(1 for k, t in g.events if k == 'lesson') == legs(g) and not g.log
                 and all(pct >= 80 for _, pct in g.arrivals[:-1]))
    # 2. the gin rule off: the bag is left at the cap at once, whatever the gin - the body comes to the hall
    #    with less than 80 % of it, and learns fewer (about four a leg)
    good &= case('the gin rule off', seconds=150, gin=0,
                 want=lambda g, p, r: r == 'time' and g.learns >= 10 and legs(g) >= 2 and any(pct < 80 for _, pct in g.arrivals))
    # 3. the exercise switched off: no exercise, and with it gone the casts come back (the gin of the lessons)
    good &= case('no exercise', seconds=70, exercise=False,
                 want=lambda g, p, r: r == 'time' and g.learns >= 10 and g.exercises == 0 and g.regens >= 1)
    # 4. the bag is not there: 'none' at once, the room on the list of lost bags
    good &= case('bags absent', seconds=60, bag='absent',          # the stub has both away: each is asked once
                 want=lambda g, p, r: r == 'none' and g.fights == len(X.BAGS) and legs(g) == len(X.BAGS)
                 and all(X.R['bag_lost'].get(b['room'], 0) > time.time() for b in X.BAGS))
    # 5. no way to the hall: 'lost', the lessons pause, no second try
    good &= case('no way to the hall', seconds=150, hall=False,
                 want=lambda g, p, r: r == 'lost' and X.R['lesson_pause'] > time.time() and g.learns == 0)
    # 6. through routine(): the key on runs the shuttle and returns its word; with nothing paying, or no way
    #    to the hall, the shares go on
    good &= case('routine, key on', seconds=0, via_routine=True,
                 want=lambda g, p, r: r == 'time' and len(shuttle_events(g)) == 1)
    good &= case('routine, key on, nothing pays', seconds=0, via_routine=True, bag='absent',
                 want=lambda g, p, r: r == 'spar-stub' and g.events[-1][0] == 'shuttle')
    good &= case('routine, key on, no way to the hall', seconds=0, via_routine=True, hall=False,
                 want=lambda g, p, r: r == 'spar-stub' and X.R['lesson_pause'] > time.time())
    # 7. the old man first while he pays, the bag after he is lost
    good &= case('the old man first', seconds=90, old_legs=2,
                 want=lambda g, p, r: r == 'time' and g.calls.count('old') == 3 and g.calls.index('old') < g.calls.index('bag')
                 and g.calls.index('old') < g.calls.index('lesson'))
    # 7b. (patch_potwarm) a copy that does not grow past us: two stretches without a point of potential end the round
    #     with 'none'; above the dodge power of a fresh copy (204,958: 212,744 = 210,000 + the cube of 14 here) he
    #     counts as spent - off for pot_spent_min - and below it (152,744) he does not
    if pick():
        for exp, off in ((210000, True), (150000, False)):
            COLD[0] = True
            t0 = time.time()
            g, p, r = run(seconds=40, old_legs=9, exp=exp)
            COLD[0] = False
            spent = X.R['pot_spent_t'] >= t0
            ok = r == 'none' and g.calls.count('old') == 2 and spent == off and g.pot == 70
            print('%d. a cold old man at %d exp: result %r, stretches %d, off for pot_spent_min: %s' % (
                _NUMBER[0], exp, r, g.calls.count('old'), spent))
            for kind, text in g.events:
                if kind == 'shuttle':
                    print('    event: %s %s' % (kind, text))
            print('    %s' % ('OK' if ok else 'FAIL'))
            good &= ok
    # 8. a lesson was refused: the shuttle keeps off while the lessons pause
    if pick():
        g = Game()
        p = Player(g, X.BAGS[0]['room'])
        install(g, p)
        X.R['lesson_pause'] = time.time() + 600
        st = X.hp(p)
        r = X.shuttle(p, SK, st, dict(X.DEFAULT_CFG, practice=False, shuttle=True), [], time.time() + 60)
        ok = r == 'none' and g.fights == 0 and shuttle_events(g) and shuttle_events(g)[0].endswith('(none)')
        print('%d. lesson paused: result %r, fights %d, event %s' % (_NUMBER[0], r, g.fights, shuttle_events(g)))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    # 9. two legs without potential end the phase
    good &= case('a bag that brings nothing', seconds=120, bag='mute', bag_minutes=0.2, pot=40,
                 want=lambda g, p, r: r == 'none' and g.learns == 0 and legs(g) == 2)
    # 10. level with the base sword (54): every lesson goes into 封山剑法 - "the cheapest level" would
    #     alternate between the two from here (patch_cycle9c); and the plan itself, asked straight
    good &= case('level with the base sword', seconds=120, sk=dict(SK, fonxansword=(54, 0)),
                 want=lambda g, p, r: r == 'time' and g.learns >= 8 and g.learned.get('fonxansword') == g.learns)
    # the plan itself, asked straight (the cap of learn.c is 103 at 109,700 here: level^3 / 10 <= exp)
    if pick():
        g = Game()
        p = Player(g, X.BAGS[0]['room'])
        install(g, p)
        st = X.hp(p)
        sk2 = dict(SK, sword=(53, 0), fonxansword=(54, 0))
        off = dict(X.DEFAULT_CFG, lesson_sword=False)
        plan = (X.next_lesson(sk2, st, dict(X.DEFAULT_CFG)), X.next_lesson(sk2, st, off),
                X.next_lesson(dict(SK, fonxansword=(54, 0)), st, off),               # level with the base sword
                X.next_lesson(dict(SK, fonxansword=(40, 0)), st, off),               # level with the inner art
                X.next_lesson(dict(SK, fonxansword=(102, 0)), st, off),              # one below the cap
                X.next_lesson(dict(SK, fonxansword=(103, 0)), st, off))              # the cap
        ok = plan == (('sword', 54), ('fonxansword', 55), ('fonxansword', 55), ('fonxansword', 103),
                      ('fonxansword', 103), None) and X.T.cap_raw(109700) == 103
        print('%d. the plan, sword 53 / 封山剑法 54 with lesson_sword True then False; 54 with the base sword; 40 with the art; '
              '102 and 103 (the cap by cap_raw: %d): %r' % (_NUMBER[0], X.T.cap_raw(109700), plan))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    # 11. 封山剑法 at what the experience allows (103 at 109,700): the shuttle is not run, the shares go on;
    #     a level below it, it runs - and ends with 'none' as soon as the level is bought (twelve lessons here)
    good &= case('routine, key on, at the cap', seconds=0, via_routine=True, sk=dict(SK, fonxansword=(103, 0)),
                 want=lambda g, p, r: r == 'spar-stub' and not shuttle_events(g) and g.fights == 0)
    good &= case('routine, key on, a level below the cap', seconds=0, via_routine=True, sk=dict(SK, fonxansword=(102, 0)),
                 want=lambda g, p, r: r == 'spar-stub' and len(shuttle_events(g)) == 1 and g.learns == 12
                 and shuttle_events(g)[0].endswith('(none)'))
    # 12. the cap reached in the middle of a round (封山剑法 102, the cap 103: a level every twelve lessons here):
    #     once it is reached nothing is left to learn - the round ends at once, not carried to and fro for the
    #     rest of its time (patch_cycle9d)
    good &= case('the cap reached in the round', seconds=200, sk=dict(SK, fonxansword=(102, 0)),
                 want=lambda g, p, r: r == 'none' and g.learns == 12 and legs(g) <= 2
                 and shuttle_events(g)[0].endswith('(none)'))
    # 13. a teacher that answers nothing: two hall legs without a lesson end the round
    good &= case('a teacher that answers nothing', seconds=200, deaf=True,
                 want=lambda g, p, r: r == 'none' and g.learns == 0 and legs(g) == 2)
    # 18. 读书识字 in the shuttle (patch_cycle10): the hall leg goes to 魏无极 first - the fee at the first refusal,
    #     lessons down to literate_gin of the bar, the rest of the bar into 封山剑法 as before - and once the goal
    #     is reached the legs are as they were
    good &= case('读书识字 in the shuttle', seconds=240, literate_goal=3,
                 want=lambda g, p, r: r == 'time' and g.paid and g.calls.count('fee') == 1 and g.lit >= 3
                 and g.lit_learns == 6 and g.learned.get('fonxansword', 0) >= 8
                 and g.rooms[:3] == [X.SCHOOL, X.HALL, X.BAGS[0]['room']]
                 and any(k == 'lesson' and '读书识字' in t for k, t in g.events) and not faults(g.log))
    # (the fee is logged as well: "has taken the fee" is wanted; a fault says "not taught", "no way" or "not taken")
    # 19-21. the jade in the shuttle (patch_cycle10): the quest before the first leg, in the order of its marks; then
    #     studies in the waits - none once 基本内功 is at force_goal, none below the sen's floor
    good &= case('the jade quest, then studies', seconds=200, jade=True, sk=dict(SK, literate=(10, 0)),
                 want=lambda g, p, r: r == 'time' and g.jade and g.studies >= 2 and not g.jar
                 and [x for x in g.rooms if x in (X.DINING, X.ELDER, X.DRUNK, X.SHEN)] == [X.DINING, X.ELDER, X.DRUNK, X.SHEN]
                 and any(k == 'jade' for k, t in g.events) and not g.log)
    good &= case('the jade: nothing to study for at the goal', seconds=100, jade=True, carried=True,
                 sk=dict(SK, literate=(10, 0), force=(40, 0)),
                 want=lambda g, p, r: r == 'time' and g.studies == 0 and 'study' not in g.calls)
    good &= case('the jade: the sen floor', seconds=100, jade=True, carried=True, sk=dict(SK, literate=(10, 0)), study_floor=95,
                 want=lambda g, p, r: r == 'time' and g.studies == 0 and 'study' not in g.calls)
    # 22. the drunk still has wine of his own: the jar is kept, the quest waits, the legs go on
    good &= case('the drunk has wine of his own', seconds=120, jade=True, drunk_wine=True, sk=dict(SK, literate=(10, 0)),
                 want=lambda g, p, r: r == 'time' and not g.jade and g.jar and X.R['jade_fail'] == 1
                 and X.R['jade_after'] > time.time() and any('still has wine' in l for l in g.log)
                 and g.calls.count('lesson') >= 2 and g.studies == 0)
    # 23. no way to 书院: 'lost', the literacy pauses
    good &= case('no way to 书院', seconds=150, school=False, literate_goal=3,
                 want=lambda g, p, r: r == 'lost' and X.R['literacy_after'] > time.time() and g.lit_learns == 0)
    # 24. the rules, asked straight
    if pick():
        lit = dict(SK, literate=(10, 0))
        on, off = dict(X.DEFAULT_CFG, jade=True), dict(X.DEFAULT_CFG)
        X.R.update(jade=False, jade_fail=0, jade_after=0, literacy_after=0, lesson_pause=0)
        rule = (X.literacy_due(dict(SK), {'pot': (90,)}, dict(X.DEFAULT_CFG, literate_goal=3)),        # not known, potential: yes
                X.literacy_due(dict(SK, literate=(3, 0)), {'pot': (90,)}, dict(X.DEFAULT_CFG, literate_goal=3)),   # the goal: no
                X.literacy_due(dict(SK), {'pot': (40,)}, dict(X.DEFAULT_CFG, literate_goal=3)),        # no potential: no
                X.literacy_due(dict(SK), {'pot': (90,)}, off),                                          # key off: no
                X.jade_due(lit, on), X.jade_due(dict(SK), on), X.jade_due(dict(lit, force=(40, 0)), on), X.jade_due(lit, off),
                X.study_wanted(lit, on))
        X.R['jade'] = True
        rule = rule + (X.jade_due(lit, on), X.study_wanted(lit, on), X.study_wanted(dict(lit, force=(40, 0)), on))
        X.R['jade'], X.R['jade_fail'] = False, 6
        rule = rule + (X.jade_due(lit, on),)
        X.R['jade_fail'] = 0
        ok = rule == (True, False, False, False, True, False, False, False, False, False, True, False, False)
        print('%d. the rules of 读书识字, the jade and the study: %r' % (_NUMBER[0], rule))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    # 25-26. a second exercise in every leg (patch_cycle10b): from exercise_gin of the gin on, between two bouts, the kee
    #     that is spare goes into the inner strength as well - and no round is asked for above the share a leg ends at
    good &= case('a second exercise in every leg', seconds=200,
                 want=lambda g, p, r: r == 'time' and g.exercises >= 2 * legs(g) - 1 and g.gained >= 1
                 and not [l for l in g.log if 'exercise ->' in l])
    good &= case('no round between two bouts above the share', seconds=200, exercise_gin=100,
                 want=lambda g, p, r: r == 'time' and g.exercises <= legs(g) + 1)
    # 27-29. the all-the-time exercise beside a bag (patch_cycle10d): exercise_visit takes the bag's room while one
    #     pays - bouts between the rounds, the leg not ended by potential or gin, the block over at its time; the
    #     goal reached in the block: 'cap', over at once; the bag lost: 'lost', and the hall's round the next turn
    def beside(**kw):
        g = Game(**kw)
        p = Player(g, X.BAGS[0]['room'])
        install(g, p)
        st = X.hp(p)
        X.T.kee_now(st)
        return g, p, st

    def visits(g):
        return [x for k, x in g.events if k == 'exercise']

    alltime = dict(X.DEFAULT_CFG, practice=False, shuttle_exercise=True, exercise_minutes=0.6, exercise_bag=True)
    if pick():
        g, p, st = beside(pot=95)                 # the potential reaches its cap in the block: the block goes on
        t = time.time()
        got = X.exercise_visit(p, SK, st, alltime, [])
        ev = visits(g)
        m = re.search(r'(\d+) exercises in ([\d.]+) min beside (\S+) \((\w+)\)', ev[0] if ev else '')
        ok = bool(m) and m.group(3) == X.BAGS[0]['name'] and m.group(4) == 'time' and time.time() - t >= 30 \
            and float(m.group(2)) >= 0.5 and int(m.group(1)) == g.exercises and g.exercises >= 2 and g.fights >= 5 \
            and g.pot >= 97 and g.learns == 0 and p.room() == X.BAGS[0]['room'] \
            and not [l for l in g.log if 'exercise ->' in l]
        print('%d. the exercise beside the bag: %s; fights %d, landed %d, pot %.0f, in %s' % (
            _NUMBER[0], ev[0] if ev else None, g.fights, g.landed, g.pot, p.room()))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    if pick():
        g, p, st = beside(pot=95)
        g.pool = 121.0                              # one round from a level (62 -> 63): the goal of this check
        t = time.time()
        got = X.exercise_visit(p, SK, st, dict(alltime, exercise_goal=63), [])
        ev = visits(g)
        m = re.search(r'\((\w+)\): inner strength (\d+) -> (\d+)', ev[0] if ev else '')
        ok = bool(m) and m.groups() == ('cap', '62', '63') and got == 1 and g.gained == 1 and time.time() - t < 30
        print('%d. the goal reached in the block: %s; %.0f s, gained %r' % (_NUMBER[0], ev[0] if ev else None, time.time() - t, got))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    if pick():
        g, p, st = beside(bag='absent')             # not in its room: lost for bag_lost_min minutes, the hall next
        got = X.exercise_visit(p, SK, st, alltime, [])
        ev = visits(g)
        ok = bool(ev) and '(lost)' in ev[0] and g.exercises == 0 and got == 0 \
            and X.R['bag_lost'].get(X.BAGS[0]['room'], 0) > time.time()
        # the other bag is tried next (absent here as well: lost for its own while - a round may be done before its
        # absence shows), the hall the turn after
        X.exercise_visit(p, SK, X.hp(p), alltime, [])
        ok = ok and len(visits(g)) == 2 and 'beside %s (lost)' % X.BAGS[1]['name'] in visits(g)[1]
        got = X.exercise_visit(p, SK, X.hp(p), alltime, [])
        ev = visits(g)
        ok = ok and len(ev) == 3 and 'beside' not in ev[2] and 'min: inner strength' in ev[2] and g.exercises >= 2 \
            and p.room() == X.HALL and got == 0
        print('%d. both bags lost, then the hall: %s | %s | %s; exercises %d, in %s' % (
            _NUMBER[0], ev[0] if ev else None, ev[1] if len(ev) > 1 else None, ev[2] if len(ev) > 2 else None, g.exercises, p.room()))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    # 30. no cast while the all-the-time exercise goes on, in the main loop's own lesson visit as well (patch_cycle10e):
    #     with regen_pot 50 and the strength exactly AT its maximum - where the guard of patch_cycle9h, "above the
    #     maximum", does not hold - the visit teaches what the gin brings and casts nothing (the same above the
    #     maximum); the exercise over (`exercise_goal` reached): the casts come back by themselves
    def visit(strength, fmax, **kw):
        g = Game(100, 'ok')
        g.pool, g.fmax, g.gin = float(strength), fmax, 200.0
        p = Player(g, X.HALL)
        install(g, p)
        X.lesson_visit(p, SK, X.hp(p), dict(X.DEFAULT_CFG, practice=False, regen_pot=50, lesson_minutes=0.5, **kw), [])
        return g.learns, g.regens

    if pick():
        at = visit(62, 62, shuttle_exercise=True)            # (lessons, casts)
        above = visit(300, 62, shuttle_exercise=True)
        done = visit(62, 62, shuttle_exercise=True, exercise_goal=62)
        ok = at[0] >= 1 and at[1] == 0 and above[1] == 0 and done[1] >= 1 and done[0] > at[0]
        print('%d. no cast while the exercise goes on (the main loop\'s lesson visit): at the maximum (lessons, casts) %r, '
              'above the maximum %r, exercise over %r' % (_NUMBER[0], at, above, done))
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    # 31. the phase after the exercise (E record 十八.qq (10) d): the maximum where it should be and the strength stored
    #     up to it (330) - the hall visits teach through casts, each what the stored strength allows (the code does not
    #     wait for the pool), far more lessons an hour than the gin alone brings (≈ 140), and no fault is logged
    if pick():
        t = time.time()
        g, p, r = run(seconds=240, exercise=False, strength=330)
        mins = (time.time() - t) * SCALE / 60.0
        ev = [x for k, x in g.events if k == 'lesson']
        ok = r == 'time' and g.exercises == 0 and g.regens >= 10 and g.learns * 60.0 / mins >= 250 and not faults(g.log) \
            and len(ev) >= 2 and all(int(re.search(r'(\d+) lessons', x).group(1)) >= 20 for x in ev[:-1])    # the last: cut by the deadline
        print('%d. lessons through casts at the cap: result %r in %.1f game-min; landed %d, learns %d (≈ %.0f an hour), regens %d; '
              'pool %.0f/%d; the hall\'s visits: %s' % (
                  _NUMBER[0], r, mins, g.landed, g.learns, g.learns * 60.0 / max(mins, 0.1), g.regens, g.pool, g.fmax,
                  [re.search(r'(\d+) lessons in ([\d.]+) min \(pot (\d+) left', x).groups() for x in ev]))
        for line in g.log[:4]:
            print('    log: %s' % line)
        print('    %s' % ('OK' if ok else 'FAIL'))
        good &= ok
    print('%s (%d checks run)' % ('ALL OK' if good else 'SOMETHING FAILED', _NUMBER[0] if not ONLY else len(ONLY)))
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
