#!/usr/bin/env python3
r"""duel_model2.py - the bout as the lab measured it (2026-12-10 21:40), to be put into tx_duel.bout_chance.

    python3 -I bot/tools/duel_model2.py                 the figures of the plan's end, both models, the measured
    python3 -I bot/tools/duel_model2.py --table         what more of one figure buys (for the plan)

What the lab showed (70 bouts against the champion made anew before each, tools/duel_lab_ticks.py) and the model
(tx_duel.bout_chance, 2026-12-05) had wrong or against us:

  * our heartbeat comes before his in every tick (68 of 70 bouts: our line stands first, and we guard, he attacks,
    we answer): the model had his first - against us;
  * his second chat does nothing: "recover" has no file (daemon/class/fighter/celestial/ holds powerup, powerfade
    and roar; SKILL_D is /daemon/skill/, where celestial.c points at that directory - d/skill/celestial/, which
    the model was read from, is not loaded at all): no busy heartbeat, no strike of ours for certain - the model
    gave us one;
  * the power-up adds a third of his inner art's level (150) to attack and dodge: +50, not +75, and nothing to
    the damage;  it makes him 175 more bellicose (100 + 150 / 2), so his attack chance is (30 + 175 / 50) / 66;
  * 春风拂人醉 adds 200 percent (daemon/skill/spring-blade.c), not 300;
  * his dodge is 125 as the helper reads him made anew (the file says 80 / 2 + 90 = 130): 125 is used.

What was measured and is right as the model had it: his regular blow lands 19 of 45 (model 0.40), ours 12 of 44
(0.27), of our blows that did not land he dodged 69 percent and parried 31 (74 / 30), of his that did not land we
dodged 31 and parried 69 (20 / 80);  his answer to our miss came 7 times, ours to his 15 (the quick blow and the
riposte are one: do_attack makes no difference between them);  our strikes while he is busy after his power-up:
27 of 28 power-ups were won by such a strike in three (0.66 a strike by that; the arithmetic says 0.50 - a friendlier
game than the numbers, kept at the numbers).
The blows that landed: 21, of which 5 deadly (the arithmetic says 0.24 for the blows as they are made).

The tick as the game plays it (std/char.c heart_beat -> feature/attack.c -> combatd.c fight, do_attack):
    our heartbeat:  we attack with (cor + bellicosity / 50) / (3 x his cps), else we guard (a line the first time
                    only);  our blow that misses is answered at once by him if he was guarding (combatd.c: the
                    guarding victim's blow, struck inside our heartbeat);
    his heartbeat:  busy (three after his power-up): nothing - and our next heartbeat is a strike for certain with
                    his dodge and parry powers a third;  else he attacks with (his cor + his bellicosity / 50) /
                    (3 x our cps), else guards;  his blow that misses is answered by us if we were guarding;
    his chat:       eight in ten heartbeats: one of two - the power-up (once), or "recover": nothing.
A bout is given up (visit(): surrendered) when the three strikes of a power-up are over without one landing.

2026-12-10 23:00.  The sure-strike line had `D + cube(50)` for his dodge power when he is powered and busy (it
read win 0.658, window 0.030); the right one is HIS_EXP + cube(his_dodge + 50), a third: win 0.636, lost alive
0.249, dead 0.061, given up 0.054, won of the decided 0.913 - what tx_duel.bout_chance says, there it was right
from the first.  The figures quoted above ("what the lab showed") are those of the first 70 bouts, before the
armor of the lab characters was seen to (21:02 - 21:41 twenty bouts went without the helmet or the boots); the
clean comparison is in E record 十八.qq (18) e h.  The levels are combined ones throughout: `sword` 157 is 剑法
(base 56 + 封山剑法 129 mapped), `parry` 171, `dodge` 17."""
import random
import sys

HIS_EXP, HIS_CPS, HIS_COR, HIS_STR = 1_000_000, 30, 30, 30
MOVES = (200, 40, 20, 0, 40, 40, 40)                 # daemon/skill/spring-blade.c, one of seven at a time
FORCE_FACTOR = 30                                    # champion.c: str + force_factor is query_str()


def cube(level):
    return level ** 3 // 3 if level > 0 else 0       # combatd.c skill_power: level^3 / 3 (x sen / max_sen = 1)


def powers(E, sword, parry, dodge, his_attack=120, his_dodge=125, his_parry=50):
    """Our three and his three powers (combatd.c skill_power: the level cubed over three, plus the combat
    experience).  The levels are those the game reckons with (F_SKILL::query_skill: half the base skill plus
    the art mapped to it): ours 剑法 157, 招架 171, 轻功 17 as the lab characters have them; his attack 120,
    dodge 125, parry 50 as the helper reads him made anew."""
    ap, md, pp = E + cube(sword), E + cube(max(0, dodge)), E + cube(parry)
    A, D, P = HIS_EXP + cube(his_attack), HIS_EXP + cube(his_dodge), HIS_EXP + cube(his_parry)
    return ap, md, pp, A, D, P


def blow_kills(rnd, eff_kee, armor, his_force, our_force, powered=False):
    """A blow of his that lands (combatd.c do_attack, std/force.c hit_ob): True when it kills - the wound
    (the damage less our armor) is above the effective kee."""
    d = (96 + rnd.randrange(96)) // 2
    d += rnd.choice(MOVES) * d // 100
    bonus = HIS_STR + FORCE_FACTOR                     # query_str()
    his_force -= FORCE_FACTOR                          # hit_ob spends the factor before it reckons
    hit = his_force // 20 + FORCE_FACTOR - our_force // 25
    if rnd.randrange(150) < hit:                       # random(his inner art's level 150)
        bonus += hit
    d += (bonus + rnd.randrange(bonus)) // 2
    return (d - armor if rnd.randrange(d) > armor else 0) > eff_kee, d


def bout_chance(E, sword, parry, dodge=17, bel=749, cor=18, cps=22, eff_kee=307, armor=46, force=350,
                his_force=4000, his_attack=120, his_dodge=125, his_parry=50, n=200000, seed=20261210, **_):
    """One bout as Monte-Carlo, the game as the lab saw it: (won, lost and alive, dead, given up) and what
    the lab counts (ticks, his heartbeats, power-ups, strikes of ours while he is busy, those that landed,
    bouts with his power-up)."""
    rnd = random.Random(seed)
    ap, md, pp, A, D, P = powers(E, sword, parry, dodge, his_attack, his_dodge, his_parry)
    a_us = min(1.0, (cor + bel / 50.0) / (3.0 * HIS_CPS))
    q = lambda a, on=0: (1 - md / float(md + a)) * (1 - pp / float(pp + a))       # his blow lands on us
    p = lambda d, pr: ap / float(ap + d) * ap / float(ap + pr)                   # ours lands on him
    won = lost = dead = window = 0
    ticks = beats = powers_up = strikes = landed = bouts_power = 0
    for _ in range(n):
        g_us = g_his = False
        busy, powered, his = 0, False, his_force
        saw = False
        while True:
            ticks += 1
            if busy:                                  # his heartbeat: nothing; ours: a strike for certain
                g_us = False
                strikes += 1
                if rnd.random() < p((HIS_EXP + cube(his_dodge + 50)) // 3, P // 3):   # busy: dodge and parry a third
                    landed += 1
                    won += 1
                    break
                busy -= 1
                if not busy:                         # three strikes over without one landing: surrendered
                    window += 1
                    break
                continue
            beats += 1
            if rnd.random() < a_us:                   # our heartbeat: we attack
                g_us = False
                if rnd.random() < p(D, P):
                    won += 1
                    break
                if g_his:                             # he was guarding: his answer, struck at once
                    g_his = False
                    if rnd.random() < q(A):
                        kill, _ = blow_kills(rnd, eff_kee, armor, his, force)
                        dead, lost = dead + kill, lost + (not kill)
                        break
            else:
                g_us = True
            a_his = (HIS_COR + (175 if powered else 0) / 50.0) / (3.0 * cps)
            if rnd.random() < a_his:                  # his heartbeat: he attacks
                g_his = False
                if rnd.random() < q(A + (cube(50) if powered else 0)):
                    kill, _ = blow_kills(rnd, eff_kee, armor, his, force, powered)
                    dead, lost = dead + kill, lost + (not kill)
                    break
                if g_us:                              # we were guarding: our answer
                    g_us = False
                    if rnd.random() < p(D + (cube(50) if powered else 0), P):
                        won += 1
                        break
            else:
                g_his = True
            if rnd.random() < 0.8 and not powered and rnd.random() < 0.5 and his >= 100:   # his chat: the power-up
                powered, busy, his = True, 3, his - 100
                powers_up += 1
                if not saw:
                    saw = True
                    bouts_power += 1
    f = lambda x: x / float(n)
    return dict(win=f(won), lost=f(lost), dead=f(dead), window=f(window), ours=f(won) / (f(won) + f(dead)),
                ticks=ticks / float(n), beats=beats / float(n), power=powers_up / float(beats) if beats else 0,
                strike=landed / float(strikes) if strikes else 0, bouts_power=bouts_power / float(n))


def main():
    n = 200000 if '--fast' not in sys.argv else 50000
    base = dict(E=215000, sword=157, parry=171, dodge=17, bel=749, cor=18, cps=22, eff_kee=307, armor=46,
                force=350, his_force=4000)
    r = bout_chance(n=n, **base)
    print('the figures of the plan\'s end (exp 215000, 剑法 157, 封山剑法 129, 招架 171, 轻功 17, 杀气 749, 有效气 307, '
          '护甲 46), his inner strength 4000:')
    print('  won %.3f  lost alive %.3f  dead %.3f  given up %.3f   ->  won before dead %.3f   (the model of 12-05: '
          'won 0.635, dead 0.066, won of the decided 0.905)' % (r['win'], r['lost'], r['dead'], r['window'], r['ours']))
    print('  measured by the lab, 70 bouts: won 0.686  lost alive 0.229  dead 0.071  given up 0.014  ->  won before '
          'dead 0.906')
    print('  his heartbeats a bout %.2f, his power-up in %.3f of them, our strikes while he is busy land %.3f' % (
        r['beats'], r['power'] / r['beats'] if r['beats'] else 0, r['strike']))
    if '--table' in sys.argv:
        print()
        print('what one figure more buys (the others as above):')
        rows = [('as above', {}), ('杀气 900', dict(bel=900)), ('杀气 1000', dict(bel=1000)), ('杀气 1500', dict(bel=1500)),
                ('经验 250000', dict(E=250000)), ('经验 300000', dict(E=300000)), ('经验 400000', dict(E=400000)),
                ('剑法 169 (基础剑法 80)', dict(sword=169)), ('剑法 179', dict(sword=179)),
                ('招架 179', dict(parry=179)), ('轻功 100', dict(dodge=100)),
                ('有效气 325', dict(eff_kee=325)), ('有效气 342', dict(eff_kee=342)), ('有效气 400', dict(eff_kee=400)),
                ('有效气 342 + 剑法 169 + 招架 179', dict(eff_kee=342, sword=169, parry=179)),
                ('牛皮盾 (护甲 51 轻功 18 招架 174)', dict(armor=51, dodge=18, parry=174)),   # measured in the lab 12-11: armor +5,
                # apply/dodge -2 (query_skill 17 -> 15) and apply/defense +3, which combatd adds to the dodge and the parry level
                ('护甲 100', dict(armor=100)), ('胆识 28', dict(cor=28)),
                ('定力 30 (his chance lower)', dict(cps=30))]
        for name, kw in rows:
            b = dict(base)
            b.update(kw)
            r = bout_chance(n=50000, **b)
            print('  %-38s won %.3f  lost alive %.3f  dead %.3f  given up %.3f  ->  won before dead %.3f' % (
                name, r['win'], r['lost'], r['dead'], r['window'], r['ours']))


if __name__ == '__main__':
    main()
