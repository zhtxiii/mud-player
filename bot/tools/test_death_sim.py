#!/usr/bin/env python3
"""test_death_sim.py - after_death() and salvage() against a scripted game, on the real map.

    cd bot && python3 -X utf8 -u tools/test_death_sim.py > logs/xingchen/sims_HHMM.death.out 2>&1

Why (2026-12-10, E record 十八.qq (16)): the character has not died since the migration, nothing of
after_death() has run live - and it did not take back what a death leaves in the corpse.  Here the
game is a fake connection with the face of mudclient.MudClient (text that only grows, a read
position, unread / consume / drain / _pump) over the REAL map (bot2.load_world): every direction is
answered with the room it leads to in the map, so the REAL go_to() walks; the real hp(), carried(),
ask(), Events, Player.cmd0 and read_force_map() run; snapshot, save_state, event and log are stubs
(so that nothing is written anywhere).  The rules of the fake game are the source's:

  * feature/damage.c die(): the ghost sits in 鬼门关 with 1/1 of everything; 白无常
    (d/death/npc/wgargoyle.c) brings it back to 城隍庙 25 s later - when he is there and stays
    (`back_at`: the moment after the blow he would have brought it back; None: never) -
    reincarnate(): the effective values full, kee 1 - and heal_up adds con/3 a tick of
    5 .. 14 s (here: 9 every 10 s);
  * (patch_death2) the dead's rooms as d/death has them: 鬼门关 -north- 酆都城门 -north- 鬼门大道2
    -west- 小店, from where there is no way back south for a user (gateway.c valid_leave); in the
    小店 `ask xingchen about 回家` brings the ghost back at once (inn1.c; `shop` False: it does not);
    in 酆都城门 黑无常 does it 25 s after the ghost came in, when he is there (`black`);
  * CHAR_D->make_corpse: the whole inventory goes into the corpse, in the room of the death; what
    was worn, the corpse wears;
  * obj/corpse.c: the id "corpse" for 240 s, then "skeleton"; gone at 300 s with what is left in it;
  * cmds/std/get.c, feature/move.c, feature/equip.c: `get all from corpse`, `get <id>`; what the
    corpse wears comes off only while the corpse is a character, its first 120 s.

  A  the usual case: the body is back, the corpse 40 s old - everything is back, home in 淳风武馆大厅,
     armor 46, the snapshot after the salvage; nothing was sent for a ghost (the room read, then hp)
  A0 the body still a ghost when after_death() starts (corpse 20 s old), 白无常 there: the 小店 all the
     same - back in some ten seconds, whatever he would have done
  A1 a ghost and nobody to bring it back (白无常 away - three of the lab's six ghosts waited five minutes
     and lost the armor): the 小店, back in some ten seconds, everything out of the corpse
  K  the 小店 does not send us back: 酆都城门, 黑无常 brings the ghost back 25 s on - everything back
  L  neither way, and nobody to wait for: the old wait (cut to two tries here), logged, no exception
  B  a rotten corpse (200 s old): what was not worn comes back; the helmet, the boots and the cloth
     are lost - logged, armor 0, home all the same
  C  no corpse any more (400 s), everything on the floor: by name, all back
  D  a death in the prey's room that tx_duel and prey_fight did not record (DIED_IN None): the room
     from p.cur, the whole list needed
  E  neither DIED_IN nor p.cur: "the room of the death is not known", home without a walk
  F  the listing before the fight has no dagger and no coins: they are not waited for
  G  the first `get all from corpse` refused as busy: asked again (a pause in between), all back
  H  a room that cannot be reached: logged, home all the same
  I  salvage() called where the corpse lies: no walk
  J  a stale record of an earlier fight (the hall) and the death elsewhere: the room of the last walk
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import txlib
import tx_run as X

DUEL_HALL, TEMPLE, DEATH, HOME = '水烟阁正厅', '城隍庙', '鬼门关', '淳风武馆大厅'
GATE, ROAD, SHOP = '酆都城门', '鬼门大道2', '小店'      # the dead's rooms on the way (patch_death2)
DEAD_WAY = {DEATH: {'north': GATE}, GATE: {'north': ROAD}, ROAD: {'west': SHOP, 'south': GATE}, SHOP: {'east': ROAD}}
KIT = [                        # (what the inventory lists, the name, the id, worn at the death, the unit)
    ('Armor', '紫铜战盔', 'armor', True, '顶'), ('Elephant boots', '象皮战靴', 'boots', True, '双'),
    ('Cloth', '布衣', 'cloth', True, '件'), ('Wineskin', '牛皮酒袋', 'wineskin', False, '个'),
    ('Dagger', '匕首', 'dagger', False, '把'), ('Bamboo sword', '竹剑', 'sword', False, '把'),
    ('Gold', '黄金', 'gold', False, '两'), ('Silver', '银子', 'silver', False, '两'), ('Coin', '钱', 'coin', False, '文'),
    ('Dumpling', '包子', 'dumpling', False, '个'), ('Dumpling', '包子', 'dumpling', False, '个'),
]
EVERY = sorted(it[0] for it in KIT)
LOG, EVENTS, SNAPS = [], [], []   # what the stubs took


def thing(it, env, worn):
    return dict(zip(('key', 'name', 'id', 'worn0', 'unit'), it), env=env, worn=worn or it[3] and env == 'corpse')


class Game:
    """Where the body is, what it carries, the corpse and the clock of the death."""

    def __init__(self, world, age=40.0, items=None, on_floor=False, corpse_room=DUEL_HALL, back_at=26.0,
                 shop=True, black=True):
        self.world, self.t_death, self.busy = dict(world), time.time() - age, 0   # a copy: the dead's rooms added
        self.world.update(DEAD_WAY)
        self.moves, self.just_moved = 0, False
        self.me = []                                   # what we carry
        self.room = TEMPLE if back_at is not None and age >= back_at else DEATH
        self.t_back = self.t_death + back_at if back_at is not None else None   # brought back when
        self.shop, self.black, self.t_gate = shop, black, None                   # the 小店; 黑无常; when we came to him
        self.corpse_room = corpse_room
        items = KIT if items is None else items
        if age >= 300 and on_floor:                    # no corpse any more; (a driver may put what is left on the floor)
            self.corpse, self.floor = [], {corpse_room: [thing(it, 'floor', False) for it in items]}
        else:
            self.corpse, self.floor = [thing(it, 'corpse', False) for it in items], {}

    def age(self):
        return time.time() - self.t_death

    def where(self):
        if self.room == DEATH and self.t_back is not None and self.age() >= 26:   # led back by 白无常
            self.room = TEMPLE
        if self.room == GATE and self.black and self.t_gate is not None and time.time() - self.t_gate >= 25:
            self.room, self.t_back = TEMPLE, self.t_gate + 25                     # brought back by 黑无常
        return self.room

    def holder(self):
        """('corpse' | 'skeleton', whether what it wears comes off), or None once it is gone."""
        a = self.age()
        if a < 240:
            return 'corpse', a < 120
        if a < 300:
            return 'skeleton', False
        if self.corpse:                                # decays with what is still in it (what it wears: stuck)
            self.corpse = []
        return None

    # ---- what the game prints ------------------------------------------------------------------------------
    def room_text(self):
        h = self.holder() if self.where() == self.corpse_room else None
        things = ['  ' + it['name'] + '(' + it['key'] + ')' for it in self.floor.get(self.where(), [])]
        if h:
            things.append('  ' + ('顾星尘的尸体' if self.age() < 120 else '腐烂的尸体' if h[0] == 'corpse' else '一具枯乾的骸骨')
                          + '(' + ('Corpse' if h[0] == 'corpse' else 'Skeleton') + ')')
        return '▲ %s\n  这里是 %s。\n%s' % (self.where(), self.where(), ''.join(t + '\n' for t in things))

    def hp_text(self):
        if self.where() in DEAD_WAY:                   # the ghost: 1/1 of everything
            g = k = s = eff = 1
        else:
            eff = 247
            k = 1 + 9 * int((time.time() - self.t_back) // 10)   # heal_up: con/3 a tick
            g = s = 1 + 13 * int((time.time() - self.t_back) // 10)
        return ('▼ 【 剑  士 】封山剑派第十四代弟子 顾星尘(Xingchen)\n'
                ' 精：%4d/%4d (100%%)  灵力：   0/   0 (+0)\n'
                ' 气：%4d/%4d (100%%)  内力： 117/ 117 (+0)\n'
                ' 神：%4d/%4d (100%%)  法力：   0/   0 (+0)\n'
                ' 食物：  20/  340      潜能：  87\n'
                ' 饮水：  80/  340      经验： 106563\n') % (g, eff, k, eff, s, eff)

    def inv_text(self):
        if not self.me:
            return '你身上没有任何东西。\n'
        return '你身上带著下列这些东西(负重 42%)：\n' + ''.join(
            ('□' if it['worn'] else '  ') + it['name'] + '(' + it['key'] + ')\n' for it in self.me)

    # ---- the commands -------------------------------------------------------------------------------------
    def do_get(self, it):
        if it['env'] == 'corpse' and it['worn'] and not self.holder()[1]:
            return '你没有办法取下这样东西。\n'       # feature/move.c move(): unequip() fails
        src = self.corpse if it['env'] == 'corpse' else self.floor[self.where()]
        off = it['env'] == 'corpse' and it['worn']
        src.remove(it)
        it['env'], it['worn'] = 'me', False
        self.me.append(it)
        return '你%s一%s%s。\n' % ('从顾星尘的尸体身上除下' if off else '捡起', it['unit'], it['name'])

    def command(self, line):
        room = self.where()
        self.just_moved = False
        if self.busy and line == 'get all from corpse':
            self.busy -= 1
            return '你上一个动作还没有完成！\n'
        if line in self.world.get(room, {}):
            self.room = self.world[room][line]
            self.moves, self.just_moved = self.moves + 1, True
            if self.room == GATE and self.t_back is None:
                self.t_gate = time.time()              # a ghost came to 黑无常: his five messages begin
            return self.room_text()
        if line == 'look':
            return self.room_text()
        if line.startswith('ask ') and room == SHOP:   # d/death/inn1.c: `ask <our id> about 回家`
            if self.shop and line == 'ask %s about 回家' % txlib.CID:   # the character's id: xingchen, or a lab character
                self.room, self.t_back = TEMPLE, time.time()
                return ('你走上前去, 低声的向那个长得跟你一样的人询问回家的事.\n那人一句话也不说就往你这边撞过来, '
                        '你眼前一阵黑....\n你忽然发现前面多了一个人影，不过那人影又好像已经在那里很久了。\n')
            return ''
        if line == 'hp':
            return self.hp_text()
        if line == 'i':
            return self.inv_text()
        if line.startswith('get '):
            arg = line[4:]
            if ' from ' in arg:
                what, frm = arg.split(' from ', 1)
                h = self.holder() if room == self.corpse_room else None
                ok = bool(h) and ((frm in ('corpse', '尸体') and h[0] == 'corpse') or (frm in ('skeleton', '骸骨') and h[0] == 'skeleton'))
                if not ok:
                    return '你找不到 %s 这样东西。\n' % frm
                env = self.corpse
            else:
                what, env = arg, self.floor.get(room, [])
            if what == 'all':
                if not env:
                    return '那里面没有任何东西。\n'
                text = ''.join(self.do_get(it) for it in list(env))      # the stuck ones answer with the refusal
                return text + 'Ok。\n'
            it = next((q for q in env if q['id'] == what), None)
            return self.do_get(it) if it else '你附近没有这样东西。\n'
        if line.startswith('wear '):
            it = next((q for q in self.me if q['id'] == line[5:]), None)
            if it is None:
                return '你身上没有这样东西。\n'
            if it['worn']:
                return '你已经装备著了。\n'
            it['worn'] = True
            return '你穿上一%s%s。\n' % (it['unit'], it['name'])
        if line.startswith('drop '):
            it = next((q for q in self.me if q['id'] == line[5:]), None)
            if it is None:
                return '你身上没有这样东西。\n'
            self.me.remove(it)
            it['env'] = 'floor'
            self.floor.setdefault(room, []).append(it)
            return '你丢下一%s%s。\n' % (it['unit'], it['name'])
        if line == 'enable':
            return '  基本内功 (force)          ： 二十六级 0/676   共十级\n'
        if line == 'save':
            return '档案储存完毕。\n'
        return ''


class Conn:
    """What MudClient is to the rest of the program: `text` that only grows, `pos`, unread(), consume(),
    drain(), _pump().  The driver's prompt comes as '\\n> ' after every command."""

    def __init__(self, g):
        self.g, self.text, self.pos, self.closed = g, '', 0, False
        self.sent, self.moved = [], []                  # the commands; where the moves are among them

    def send(self, line):
        self.sent.append(line)
        out = self.g.command(line)
        if self.g.just_moved:
            self.moved.append(len(self.sent) - 1)
        self.text += out + '\n> '

    def _pump(self):
        return False

    def unread(self):
        return X.ANSI.sub('', self.text[self.pos:])

    def consume(self):
        self.pos = len(self.text)

    def drain(self, quiet=1.0, max_wait=20):
        if quiet > 0:
            time.sleep(min(quiet, 0.12))               # the pacing of the socket
        return self.unread()


def setup(age=40.0, items=None, on_floor=False, corpse_room=DUEL_HALL, died_in='unset', cur=None, busy=0,
          back_at=26.0, shop=True, black=True):
    """A player over a fresh game, the stubs in place: (p, game, conn).  died_in: a tuple, or None.
    back_at: when 白无常 would have brought the ghost back after the blow (26 s; None: never)."""
    p = X.Player2()
    g = Game(p.world, age, items, on_floor, corpse_room, back_at, shop, black)
    g.busy = busy
    p.c = Conn(g)
    X.EV = X.Events(p.c)
    p.cur = cur
    X.DIED_IN[0] = (DUEL_HALL, listing(*EVERY)) if died_in == 'unset' else died_in
    X.R['deaths'], X.R['armor'] = 0, 46
    del LOG[:], EVENTS[:], SNAPS[:]
    return p, g, p.c


def carried(g):
    return sorted(it['key'] for it in g.me)


def worn(g):
    return sorted(it['id'] for it in g.me if it['worn'])


def listing(*keys):
    """An inventory listing as carried() gives it, holding these keys."""
    return '\n'.join('  ' + next(it[1] for it in KIT if it[0] == k) + '(' + k + ')' for k in keys)


def said(c, line):
    return c.sent.count(line)


def logs():
    return [l for l in LOG if l.startswith('salvage') or l.startswith('go_to')]


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    X.snapshot = lambda c, label, title, **k: SNAPS.append((len(c.sent), label)) or 0
    X.save_state = lambda: None
    X.event = lambda kind, text: EVENTS.append((kind, text))
    X.log = LOG.append
    txlib.log = LOG.append
    good = True
    before = listing(*EVERY)

    def check(name, ok, text=''):
        nonlocal good
        print('%s %s' % ('OK  ' if ok else 'FAIL', name))
        if text:
            print('     %s' % text)
        good &= ok

    # A. the usual case
    p, g, c = setup(40.0, died_in=(DUEL_HALL, before))
    t = time.time()
    X.after_death(p, [])
    cmds = list(c.sent)
    first_move = c.moved[0] if c.moved else len(cmds)
    check('A  the usual case: everything out of the corpse, home, armor 46', (
        p.room() == HOME and carried(g) == EVERY and worn(g) == ['armor', 'boots', 'cloth']
        and X.R['armor'] == 46 and X.R['deaths'] == 1 and X.DIED_IN[0] is None and not g.corpse),
        'in %s; carried %s; worn %s; armor %r; deaths %r; %.0f s' % (
            p.room(), carried(g), worn(g), X.R['armor'], X.R['deaths'], time.time() - t))
    check('   the room read first (城隍庙: nothing sent for a ghost), then hp before the body was read alive (then the look of the walk); `get all from corpse` once; cloth, boots, helmet worn again; the snapshot after the salvage',
          cmds[0] == 'look' and cmds[1] == 'hp' and all(x in ('hp', 'look') for x in cmds[:first_move])
          and said(c, 'get all from corpse') == 1 and said(c, 'get all from skeleton') == 0
          and not any(x.startswith('get ') and x != 'get all from corpse' for x in cmds)
          and [x for x in cmds if x.startswith('wear ')] == ['wear cloth', 'wear boots', 'wear armor']
          and len(SNAPS) == 1 and SNAPS[0][1] == 'R-death1' and cmds.index('get all from corpse') < SNAPS[0][0]
          and 'save' not in cmds[:SNAPS[0][0]],
          'the first move is command %d of %d; before it %s; snapshot %r' % (first_move, len(cmds), sorted(set(cmds[:first_move])), SNAPS))
    check('   the walk on the real map: 城隍庙 → 水烟阁正厅 (18 steps) → 淳风武馆大厅 (21); logged and in the events',
          g.moves == 39 and any(l == 'salvage: all of it back in %s; armor 46' % DUEL_HALL for l in LOG)
          and EVENTS == [('death', '顾星尘 died in %s' % DUEL_HALL), ('salvage', '%s: all of it back; armor 46' % DUEL_HALL)],
          'moves %d; events %r; log %r' % (g.moves, EVENTS, logs()))

    # A0. still a ghost when after_death() starts, 白无常 there: the 小店 all the same
    p, g, c = setup(20.0, died_in=(DUEL_HALL, before))
    t = time.time()
    X.after_death(p, [])
    cmds = list(c.sent)
    first_move = c.moved[0] if c.moved else len(cmds)
    way = [x for x in cmds[:12] if x != 'look']      # the room is read after every step
    check('A0 still a ghost (the corpse 20 s old), 白无常 there: the 小店 all the same - back in seconds, then the same', (
        p.room() == HOME and carried(g) == EVERY and worn(g) == ['armor', 'boots', 'cloth'] and X.R['armor'] == 46
        and time.time() - t <= 40 and way[:4] == ['north', 'north', 'west', 'ask %s about 回家' % txlib.CID]
        and first_move == 1 and 'death: back to life by the 小店' in LOG and g.age() <= 60),
        '%.0f s; commands %r; the corpse %.0f s old at the end' % (time.time() - t, cmds[:9], g.age()))

    # A1. a ghost and nobody to bring it back
    p, g, c = setup(20.0, died_in=(DUEL_HALL, before), back_at=None)
    t = time.time()
    X.after_death(p, [])
    cmds = list(c.sent)
    check('A1 a ghost and 白无常 away: the 小店 - back in seconds, everything out of the corpse, home, armor 46', (
        p.room() == HOME and carried(g) == EVERY and worn(g) == ['armor', 'boots', 'cloth'] and X.R['armor'] == 46
        and time.time() - t <= 40 and [x for x in cmds[:12] if x != 'look'][:4] == [
            'north', 'north', 'west', 'ask %s about 回家' % txlib.CID]
        and g.moves == 3 + 18 + 21 and 'salvage: all of it back in %s; armor 46' % DUEL_HALL in LOG),
        '%.0f s; moves %d (3 of the dead, %d of the way home); log %r' % (time.time() - t, g.moves, g.moves - 3, logs()))

    # K. the 小店 does not send us back: 黑无常
    p, g, c = setup(20.0, died_in=(DUEL_HALL, before), back_at=None, shop=False)
    t = time.time()
    X.after_death(p, [])
    cmds = list(c.sent)
    steps = [x for x in cmds if x not in ('look', 'hp', 'i')]
    k = steps.index('ask %s about 回家' % txlib.CID)
    check('K  the 小店 does not send us back: east, south to 酆都城门, 黑无常 brings us back 25 s on - everything back', (
        p.room() == HOME and carried(g) == EVERY and X.R['armor'] == 46 and steps[k + 1:k + 3] == ['east', 'south']
        and 25 <= time.time() - t <= 60 and 'death: back to life by 黑无常' in LOG
        and 'salvage: all of it back in %s; armor 46' % DUEL_HALL in LOG and g.age() <= 120),
        '%.0f s; commands %r; log %r' % (time.time() - t, steps[k:k + 6], [l for l in LOG if l.startswith('death')]))

    # L. neither way, nobody to wait for
    p, g, c = setup(20.0, died_in=(DUEL_HALL, before), back_at=None, shop=False, black=False)
    X.REVIVE_TRIES = 2
    t = time.time()
    X.after_death(p, [])
    X.REVIVE_TRIES = 100
    check('L  neither way and nobody to wait for: the old wait (two tries here), salvage cannot reach the room - logged, no exception', (
        p.room() == GATE and not g.me and X.R['armor'] == 1 and X.R['deaths'] == 1 and 60 <= time.time() - t <= 80
        and 'death: 黑无常 is not in 酆都城门, or does not stay' in LOG
        and 'salvage: cannot reach %s (in %s)' % (DUEL_HALL, GATE) in LOG and len(SNAPS) == 1),
        '%.0f s; in %s; log %r' % (time.time() - t, p.room(), logs()))

    # B. a rotten corpse
    p, g, c = setup(200.0, died_in=(DUEL_HALL, before))
    X.after_death(p, [])
    check('B  a rotten corpse (200 s): what was not worn comes back; the helmet, the boots and the cloth are lost and logged; armor 0; home', (
        p.room() == HOME and carried(g) == [k for k in EVERY if k not in ('Armor', 'Cloth', 'Elephant boots')]
        and worn(g) == [] and X.R['armor'] == 0 and said(c, 'get all from skeleton') == 0
        and said(c, 'get armor') == 1 and said(c, 'get boots') == 1 and said(c, 'get cloth') == 1 and said(c, 'get sword') == 0
        and 'salvage: not to be had in %s: %s' % (DUEL_HALL, ['布衣', '战靴', '战盔']) in LOG
        and 'salvage: missing %s in %s; armor 0' % (['布衣', '战靴', '战盔'], DUEL_HALL) in LOG),
        'carried %s; armor %r; log %r' % (carried(g), X.R['armor'], logs()))

    # C. no corpse, everything on the floor
    p, g, c = setup(400.0, on_floor=True, died_in=(DUEL_HALL, before))
    X.after_death(p, [])
    by_name = sorted(x for x in c.sent if x.startswith('get ') and ' from ' not in x)
    check('C  no corpse any more: `get all from corpse` and `from skeleton` find nothing, the floor by name - all back', (
        p.room() == HOME and set(carried(g)) == set(EVERY) and X.R['armor'] == 46 and said(c, 'get all from corpse') == 1
        and said(c, 'get all from skeleton') == 1 and sorted(set(by_name)) == sorted(set('get ' + it[2] for it in KIT))
        and len(g.floor.get(DUEL_HALL, [])) <= 1 and any(l.startswith('salvage: all of it back') for l in LOG)),
        'by name %r' % (by_name,))

    # D. a death nowhere recorded: the room from p.cur, the whole list needed
    prey_room = X.PREY[0]['room']
    p0 = X.Player2()
    if p0.route(TEMPLE, prey_room, avoid=False) is None:
        check('D  a death in the prey\'s room', True, 'skipped: %s is not on the map' % prey_room)
    else:
        p, g, c = setup(40.0, corpse_room=prey_room, died_in=None, cur=prey_room)
        X.after_death(p, [])
        check('D  DIED_IN None: the room from p.cur (%s), the whole list needed - all back, home' % prey_room, (
            p.room() == HOME and carried(g) == EVERY and X.R['armor'] == 46
            and EVENTS[0] == ('death', '顾星尘 died in %s' % prey_room)
            and 'salvage: all of it back in %s; armor 46' % prey_room in LOG),
            'moves %d; log %r' % (g.moves, logs()))

    # J. a stale record of an earlier fight: the room of the last walk wins
    p, g, c = setup(40.0, corpse_room=prey_room, died_in=(DUEL_HALL, before), cur=prey_room)
    X.after_death(p, [])
    check('J  a stale DIED_IN (the hall) and a death elsewhere (p.cur): the room of the last walk, the whole list needed', (
        p.room() == HOME and carried(g) == EVERY and X.R['armor'] == 46
        and EVENTS[0] == ('death', '顾星尘 died in %s' % prey_room) and 'salvage: all of it back in %s; armor 46' % prey_room in LOG),
        'log %r' % logs())

    # E. nothing known
    p, g, c = setup(40.0, died_in=None, cur=None)
    X.after_death(p, [])
    check('E  neither DIED_IN nor p.cur: logged, home without a walk', (
        p.room() == HOME and not g.me and X.R['armor'] == 1 and g.moves == 5 and len(g.corpse) == len(KIT)
        and logs() == ['salvage: the room of the death is not known - what we carried stays with the corpse']
        and not any(x.startswith('get') for x in c.sent)),
        'log %r; armor %r; commands %d' % (logs(), X.R['armor'], len(c.sent)))

    # F. what was not carried is not waited for
    p, g, c = setup(40.0, items=[it for it in KIT if it[0] not in ('Dagger', 'Coin')],
                    died_in=(DUEL_HALL, listing(*[k for k in EVERY if k not in ('Dagger', 'Coin')])))
    X.after_death(p, [])
    check('F  no dagger and no coins before the fight: not needed, all back, home', (
        p.room() == HOME and 'Dagger' not in carried(g) and 'Coin' not in carried(g) and X.R['armor'] == 46
        and logs() == ['salvage: all of it back in %s; armor 46' % DUEL_HALL]),
        'log %r' % logs())

    # G. a busy moment
    p, g, c = setup(40.0, busy=1, died_in=(DUEL_HALL, before))
    t = time.time()
    X.after_death(p, [])
    ts = [i for i, x in enumerate(c.sent) if x == 'get all from corpse']
    check('G  the first `get all from corpse` refused as busy: asked again (a pause in between), all back', (
        p.room() == HOME and carried(g) == EVERY and X.R['armor'] == 46 and len(ts) == 2
        and c.sent[ts[0] + 1:ts[1]] == ['i'] and time.time() - t >= 3),
        'between the two asks %r; %.0f s' % (c.sent[ts[0] + 1:ts[1]], time.time() - t))

    # H. no way there
    p, g, c = setup(40.0, died_in=('没有这个房间', before))
    X.after_death(p, [])
    check('H  a room that cannot be reached: logged, home all the same', (
        p.room() == HOME and 'salvage: cannot reach 没有这个房间 (in %s)' % TEMPLE in LOG
        and any(l.startswith('go_to: no route from %s to 没有这个房间' % TEMPLE) for l in LOG)
        and not g.me and X.R['armor'] == 1),
        'log %r' % logs())

    # I. already where the corpse lies
    p, g, c = setup(40.0, died_in=(DUEL_HALL, before))
    g.room = DUEL_HALL
    ok = X.salvage(p, DUEL_HALL, before, [])
    check('I  salvage() where the corpse lies: no walk, `get all from corpse` right after the look; True', (
        ok and c.sent[:2] == ['look', 'get all from corpse'] and not c.moved and p.room() == DUEL_HALL
        and carried(g) == EVERY and X.R['armor'] == 46),
        'sent %r' % (c.sent,))

    print('%s' % ('ALL OK' if good else 'SOMETHING FAILED'))
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())
