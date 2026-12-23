#!/usr/bin/env python3
"""A bout (`fight`: the first blow that lands ends it) as the game's code plays it, for any two fighters
(2026-12-22, for the copy 顾星尘二's goal: its master's master 柳淳风, or whichever NPC is chosen).

Read from adm/daemons/combatd.c (skill_power, do_attack, fight), std/char.c heart_beat, feature/attack.c,
feature/action.c (busy), std/char/npc.c (chat, accept_fight), cmds/std/fight.c and the NPCs' files:

  * a power is  level^3 / 3 + experience, the level being half the base skill plus the art mapped on it
    (feature/skill.c query_skill; the copy's dodge has no art, so it is half of 轻功);
  * do_attack: the victim dodges with dp / (ap + dp); else it parries with pp / (ap + pp) - pp is the parry
    power only for a victim holding a weapon when the attacker does; one attacked with a weapon while
    bare-handed has pp = 1; a busy victim's dp and pp are a third; a blow that lands ends a non-lethal
    fight at once (remove_enemy both ways);
  * fight, once a heartbeat for each fighter, ours first when we began the bout (cmds/std/fight.c: our
    fight_ob comes first, so our heart beats first): a busy fighter neither attacks nor chats; the victim
    being busy, the attack comes for certain; else with (cor + bellicosity / 50) / (3 x the victim's cps)
    the fighter attacks, and a blow that misses is answered at once by a victim that is guarding;
    otherwise the fighter is "guarding" from that heartbeat on, until it attacks itself;
  * after his attack an NPC "chats" with chat_chance_combat in a hundred: his special move.  These differ
    and decide everything (the NPCs below):  柳淳风's 「封」字诀 makes US busy for 9 heartbeats whenever
    random(his experience) is above half ours (90 % at 198k) - busy, we neither attack nor chat-worthy
    dodge: he then strikes for certain every heartbeat against a third of our powers;  骆云舟's
    「玄羽乱舞」is seven more fight steps at once and then three busy heartbeats of his (a window for us);
    the 天邪神功 power-up (於兰天武, 南危水) is three busy heartbeats of his, then 50 levels more attack
    and dodge for a while.

    python3 -X utf8 tools/bout_sim.py                # the tables: the NPCs against the copy as it is and as planned
    python3 -X utf8 tools/bout_sim.py calibrate      # the duel lab's 123 bouts against 於兰天武 (bouts.tsv)

Nothing here is sent anywhere.  bout() answers 'win', 'lost' or 'undecided' (no blow in `limit` heartbeats).
"""
import random
import sys

HEARTBEAT = 2.0                                    # seconds (the game's heart_beat interval)


def cube(level):
    return level ** 3 // 3 if level > 0 else 0


class Fighter:
    """`atk`, `dodge`, `parry`: the levels the game reckons with (half the base skill plus the art)."""

    def __init__(self, name, exp, cor, cps, bel=0, atk=0, dodge=0, parry=0, armed=True, unarmed=0,
                 chat=None, int=20, gin=100):
        self.name, self.exp, self.cor, self.cps, self.bel, self.bel0 = name, exp, cor, cps, bel, bel
        self.atk, self.dodge, self.parry, self.armed, self.unarmed = atk, dodge, parry, armed, unarmed
        self.chat = chat or []                     # [(chance in a hundred, function(sim) -> winner or None)]
        self.int, self.gin = int, gin
        self.busy = 0
        self.guard = False
        self.aatk = self.adodge = 0                # apply/attack, apply/dodge (a power-up)

    def power(self, level):
        return cube(level) + self.exp if level else self.exp // 2        # combatd.c skill_power: level 0 gives half the experience

    def reset(self):
        self.busy, self.guard, self.aatk, self.adodge = 0, False, 0, 0
        self.bel = self.bel0                         # what a power-up added to it is undone (the first version
                                                     # forgot: it piled up from bout to bout)


def lands(att, vic, rnd):
    """combatd.c do_attack: True when the blow lands (the bout is over)."""
    ap = att.power(att.atk + att.aatk)
    dp = max(1, vic.power(vic.dodge + vic.adodge))
    if vic.busy:
        dp //= 3
    if rnd.randrange(ap + dp) < dp:
        return False
    if vic.armed:
        pp = vic.power(vic.parry)
        if not att.armed:
            pp *= 2
    elif att.armed:
        pp = 0
    else:
        pp = vic.power(vic.unarmed)
    if vic.busy:
        pp //= 3
    if rnd.randrange(ap + max(1, pp)) < max(1, pp):
        return False
    return True


def fight_step(me, vic, rnd):
    """combatd.c fight(): who won by it (a Fighter) or None."""
    if vic.busy:
        me.guard = False
        return me if lands(me, vic, rnd) else None
    if rnd.randrange(vic.cps * 3) < me.cor + me.bel // 50:
        me.guard = False
        if lands(me, vic, rnd):
            return me
        if vic.guard:                              # the riposte, at once
            vic.guard = False
            if lands(vic, me, rnd):
                return vic
    elif not me.guard:
        me.guard = True
    return None


class Sim:
    def __init__(self, rnd, us, him, policy=None, limit=400):
        self.rnd, self.us, self.him, self.policy, self.limit = rnd, us, him, policy, limit
        self.hb = 0
        self.stunned = self.windows = 0

    def counter(self, art_level):
        """「封」字诀 (daemon/class/swordsman/fonxansword/counterattack.c)."""
        me, target = self.him, self.us
        if target.busy:
            return None
        me.busy = 1
        if self.rnd.randrange(me.exp) > target.exp // 2:
            target.busy = art_level // 20 + 2
            self.stunned += 1
        return None

    def powerup(self, skill):
        """天邪神功 (daemon/class/fighter/celestial/powerup.c): three busy heartbeats, then skill / 3 more
        attack and dodge for `skill` seconds."""
        me = self.him
        if me.powered:
            return None
        me.bel += 100 + skill // 2
        me.aatk = me.adodge = skill // 3
        me.powered = self.skill = skill
        me.busy = 3
        self.windows += 1
        return None

    def hasten(self, steps):
        """「玄羽乱舞」(daemon/class/scholar/mysterrier/hasten.c): `steps` fight steps at once, then busy 3."""
        me = self.him
        for _ in range(steps):
            w = fight_step(me, self.us, self.rnd)
            if w:
                return w
        me.busy = 3
        self.windows += 1
        return None

    def chat(self):
        me, target = self.him, self.us
        for chance, fn in me.chat:
            if self.rnd.randrange(100) < chance:
                return fn(self)
        return None

    def bout(self):
        us, him, rnd = self.us, self.him, self.rnd
        us.reset()
        him.reset()
        him.powered = 0
        for self.hb in range(1, self.limit + 1):
            if him.powered:                        # the power-up's life is counted in seconds
                him.powered -= HEARTBEAT
                if him.powered <= 0:
                    him.powered = 0
                    him.bel -= 100 + self.skill // 2
                    him.aatk = him.adodge = 0
            if us.busy:
                us.busy -= 1
            else:
                w = fight_step(us, him, rnd)
                if w:
                    return 'win' if w is us else 'lost'
            if him.busy:
                him.busy -= 1
                continue
            w = fight_step(him, us, rnd)
            if w:
                return 'win' if w is us else 'lost'
            w = self.chat()
            if w:
                return 'win' if w is us else 'lost'
            if self.policy and self.policy(self):
                return 'surrendered'
        return 'undecided'


# ---- the copy and the NPCs -------------------------------------------------------------------------------------------

def copy(E, sword, F, parry, dodge, art=0, bel=749, cor=18, cps=22, int=24):
    """顾星尘二: sword / parry the base skills, F 封山剑法 mapped on both; dodge the base 轻功, art a dodge art
    (none in 花紫会); with the 竹剑 in hand."""
    return Fighter('copy', E, cor, cps, bel, atk=sword // 2 + F, parry=parry // 2 + F, dodge=dodge // 2 + art, int=int)


def npc(kind):
    if kind == 'liu':                              # 柳淳风 (daemon/class/swordsman/master.c): 玄苏剑 58
        return Fighter('柳淳风', 1_000_000, 30, 27, atk=225, dodge=140, parry=210,
                       chat=[(60, lambda s: s.counter(150))])
    if kind == 'luo':                              # 骆云舟 (daemon/class/scholar/master.c): 风泉之剑 75
        return Fighter('骆云舟', 1_000_000, 30, 30, atk=150, dodge=170, parry=145, chat=[
            (30, lambda s: s.pick((lambda: None, lambda: s.hasten(7))))])
    if kind == 'waiter':                           # 带刀侍卫 (d/choyin/npc/magistra.c): 乌檀木刀 37
        return Fighter('带刀侍卫', 1_000_000, 28, 18, atk=210, dodge=180, parry=40)
    if kind == 'nan':                              # 南危水 (d/waterfog/npc/elder5.c)
        return Fighter('南危水', 800_000, 30, 30, atk=150, dodge=47, parry=140, chat=[
            (90, lambda s: s.pick((lambda: s.counter(100), lambda: s.powerup(150), lambda: None)))])
    if kind == 'yen':                              # 颜违 (d/waterfog/npc/elder7.c): bare hands
        return Fighter('颜违', 270_000, 23, 23, atk=120, dodge=37, parry=40, armed=False, chat=[
            (60, lambda s: s.pick((lambda: s.powerup(135), lambda: None)))])
    if kind == 'yu':                               # 於兰天武 (daemon/class/fighter/champion.c)
        return Fighter('於兰天武', 1_000_000, 30, 30, atk=120, dodge=125, parry=50, chat=[
            (80, lambda s: s.pick((lambda: s.powerup(150), lambda: None)))])
    raise SystemExit('unknown npc ' + kind)


def pick(self, fns):
    return self.rnd.choice(fns)()


Sim.pick = pick


def table(us, him, n=20000, seed=20261222, policy=None, limit=400):
    rnd = random.Random(seed)
    out = dict(win=0, lost=0, undecided=0, surrendered=0, hb=0, stunned=0, windows=0)
    for _ in range(n):
        s = Sim(rnd, us, him, policy, limit)
        r = s.bout()
        out[r] += 1
        out['hb'] += s.hb
        out['stunned'] += s.stunned
        out['windows'] += s.windows
    decided = out['win'] + out['lost']
    return out, (out['win'] / float(decided) if decided else 0.0)


def line(tag, us, him, **kw):
    out, share = table(us, him, **kw)
    n = float(sum(out[k] for k in ('win', 'lost', 'undecided', 'surrendered')))
    print('%-44s win %5.1f %%  lost %5.1f %%  undecided %4.1f %%  won of decided %5.1f %%  mean %5.1f heartbeats' % (
        tag, 100 * out['win'] / n, 100 * out['lost'] / n, 100 * (out['undecided'] + out['surrendered']) / n,
        100 * share, out['hb'] / n))
    return out


def plans():
    """(label, exp, sword, F, parry, 轻功, dodge art).  B is the plan since 2026-12-22 08:xx (the copy 柳淳风's, his
    倒乱七星步 practised up to 轻功), A the one before it (no dodge art in 花紫会), C the same at a higher cap."""
    return [('now: 198k, sword 91 / F 123, parry 65, dodge 72', 198_466, 91, 123, 65, 72, 0),
            ('plan A: 200k, 126 / 126, 126, 126, no dodge art', 200_038, 126, 126, 126, 126, 0),
            ('plan B: 222k, 128 / 128, 128, 128, 倒乱七星步 128', 222_000, 128, 128, 128, 128, 128),
            ('plan C: 252k, 137 / 137, 137, 137, 倒乱七星步 137', 251_546, 137, 137, 137, 137, 137)]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'calibrate':
        import csv
        import os
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs', 'duel-lab', 'bouts.tsv')
        rows = [r for r in csv.reader(open(path, encoding='utf-8'), delimiter='\t') if r and r[0] != 'id']
        return path, rows
    print('one `fight` bout, the copy attacks first (20000 bouts each)')
    for kind in ('liu', 'luo', 'waiter', 'nan', 'yen', 'yu'):
        print(npc(kind).name)
        for label, E, sword, F, parry, dodge, art in plans():
            line('  ' + label, copy(E, sword, F, parry, dodge, art), npc(kind))
    return None


if __name__ == '__main__':
    main()
