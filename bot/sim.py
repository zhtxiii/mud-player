"""sim.py - Monte-Carlo model of ES2 sparring (COMBAT_D->do_attack / fight).

Mirrors adm/daemons/combatd.c + feature/attack.c so we can choose, for each
exp level, the sparring partner, skill levels and number of simultaneous
partners that give the best exp per heartbeat without knocking us out.

Conventions (see combatd.c):
  attacker power ap = skill_power(L, exp)
  victim dodge  dp = skill_power(dodge level, exp)   (no dodge skill -> exp/2)
  victim parry  pp = skill_power(parry level, exp) when holding a weapon
                    (x2 if the attacker is unarmed), else the unarmed power
  exp for a landed hit : needs ap < dp  and rnd(gin% + int) > 30
  exp for dodge/parry  : needs dp < ap  and rnd(gin% + int) > 50   (dp = *dodge* power)
  damage to the victim is cut by 1/3 repeatedly while rnd(victim_exp) > attacker_exp
  a non-lethal fight ends on the first hit that does damage (either side);
  the NPC only accepts a new fight when its kee >= 90%.
"""
import random as R

TICKS = (5, 10)            # heal tick every 5 + rnd(10) heartbeats


def power(level, exp, max_sen=100, sen=100):
    """COMBAT_D->skill_power: ((L*L*L)/3)/max_sen*sen + exp, all integer arithmetic.

    The division by max_sen comes *first*, so the skill part is a multiple of 100
    (for max_sen = sen = 100): levels 1..6 give nothing, level 7 gives 100, etc.
    """
    return exp // 2 if level == 0 else (((level * level * level) // 3) // max_sen) * sen + exp


def cap_raw(E):
    """Largest raw level learnable: r^3/10 <= combat_exp."""
    r = 0
    while (r + 1) ** 3 // 10 <= E:
        r += 1
    return r


class NPC:
    def __init__(self, name, ap, dp, pp, exp, d, q, p_att, count, kee=100):
        self.name, self.ap, self.dp, self.pp, self.exp = name, ap, dp, pp, exp
        self.d, self.q, self.p_att, self.count, self.kee = d, q, p_att, count, kee


READY, FIGHT, REST = 0, 1, 2
LAST_POT = [0.0]            # potential gained per heartbeat in the last simulate() call


def engage_frac(k):
    """Only start new bouts while kee is above this fraction (more bouts -> higher).
    With a single partner the worst case is one hit, so the bar is kept low; the
    MUD's own wimpy flee (25 %) remains as the safety net."""
    return min(0.9, 0.22 + 0.18 * k)


def simulate(E, att, par, par_mult, ld, npc, k, hbs=3000, engage=None, seed=1, no_attack=False):
    """E: my exp; att: my effective attack level (0 -> bare exp/2);
    par: effective parry level; par_mult: 2 when I hold a weapon and the NPC
    does not; ld: effective dodge level (0 -> exp/2); k: max simultaneous fights.
    Returns (exp per heartbeat, kee lost per heartbeat, fraction of heartbeats fighting)."""
    R.seed(seed)
    if engage is None:
        engage = engage_frac(k)
    A, D = max(power(att, E), 1), max(power(ld, E), 1)
    PP = max(power(par, E), 1) * par_mult
    kee, eff = 100, 100
    npcs = [[float(npc.kee), READY] for _ in range(npc.count)]
    tm = tn = 6
    exp = kee_lost = busy = pot = 0
    LAST_POT[0] = 0.0

    def cut(dmg, victim_exp, attacker_exp):
        df = victim_exp
        while df > 0 and R.randrange(df) > attacker_exp:
            dmg -= dmg // 3
            df //= 2
        return dmg

    def my_attack(target):
        nonlocal exp, pot
        if R.randrange(A + npc.dp) < npc.dp:              # NPC dodges
            return
        if R.randrange(A + npc.pp) < npc.pp:              # NPC parries
            return
        target[0] -= cut(15 + R.randrange(16), npc.exp, E)
        if A < npc.dp and R.randrange(130) > 30:
            exp += 1
        if A < npc.dp:                                      # potential only for hits we 'out-skill'
            pot += 1
        if target[0] < 0.9 * npc.kee:
            target[1] = REST                                # fight over, needs a breather

    for t in range(hbs):
        tm -= 1
        if tm <= 0:
            tm = TICKS[0] + R.randrange(TICKS[1])
            kee = min(eff, kee + 10)
        tn -= 1
        if tn <= 0:
            tn = TICKS[0] + R.randrange(TICKS[1])
            for n in npcs:
                n[0] = min(npc.kee, n[0] + 10)
        for n in npcs:
            if n[1] == REST and n[0] >= 0.9 * npc.kee:
                n[1] = READY
        fighting = [n for n in npcs if n[1] == FIGHT]
        # (re)engage: keep at most k fights going, only while kee is comfortable
        if kee >= engage * eff and len(fighting) < k:
            for n in npcs:
                if n[1] == READY:
                    n[1] = FIGHT
                    fighting.append(n)
                    if len(fighting) >= k:
                        break
        if not fighting:
            continue
        busy += 1
        guarding = not (R.random() < npc.p_att)
        if not guarding and not no_attack:
            my_attack(R.choice(fighting))
        for n in fighting:
            if n[1] != FIGHT or R.random() >= npc.q:
                continue
            ap = max(npc.ap, 1)
            landed = True
            if R.randrange(ap + D) < D:                      # I dodge
                landed = False
                if D < ap and R.randrange(130) > 50:
                    exp += 1
            elif R.randrange(ap + PP) < PP:                  # I parry
                landed = False
                if D < ap and R.randrange(130) > 50:
                    exp += 1
            if guarding and not landed and not no_attack:
                my_attack(n)                                 # riposte
            if landed:
                dmg = cut(npc.d, E, npc.exp)
                kee -= dmg
                kee_lost += dmg
                if R.randrange(200) < dmg:                  # being hit hard also teaches a little
                    pot += 1
                n[1] = READY                                # non-lethal: fight over, NPC fine
        if kee < 0:
            LAST_POT[0] = 0.0
            return 0.0, 99.0, busy / (t + 1)
    LAST_POT[0] = pot / hbs
    return exp / hbs, kee_lost / hbs, busy / hbs


def grid(hi):
    vals = set(range(0, min(hi, 14) + 1))
    step = max(1, hi // 12)
    vals.update(range(step, hi + 1, step))
    vals.add(hi)
    return sorted(vals)


def search(E, npc, build, lo=(0, 0, 0), atts=(0,), hbs=2000, lam=0.0, lds=None, no_attack=False):
    """Best (value, att, par, ld, k) over learnable skill levels >= the current ones.

    build 'unarmed': attack and parry share one level (att == par, x1).
    build 'blade'  : parry level free (x2 against unarmed partners), attack level
                     chosen among `atts` (0 = never learnt the weapon skill).
    value = exp/hb + lam * potential/hb.
    lo = (att, par, ld) current levels.
    """
    cap = cap_raw(E)
    top = max(cap, 1)
    res = []
    ks = sorted({1, 2, 3, 4, 6, 8}) if npc.count >= 8 else list(range(1, npc.count + 1))
    for lp in grid(top // 2 + top):
        if lp < lo[1]:
            continue
        for ld in (lds if lds is not None else grid(cap // 2)):
            if ld < lo[2]:
                continue
            for att in atts:
                if build == 'unarmed' and att != lp:
                    continue
                if att < lo[0]:
                    continue
                for k in ks:
                    if k > npc.count:
                        continue
                    e, kl, busy = simulate(E, att, lp, 2 if build == 'blade' else 1, ld, npc, k, hbs=hbs,
                                          no_attack=no_attack)
                    res.append((e + lam * LAST_POT[0], e, LAST_POT[0], att, lp, ld, k))
    res.sort(key=lambda x: -x[0])
    return res


LADDER = [
    NPC('trainee x6', 50, 50, 50, 100, 16, 0.22, 0.6, 6),
    NPC('jiading x3', 500, 500, 500, 500, 15, 0.19, 0.45, 3),
    NPC('xuanhe', 1300, 1100, 1300, 1000, 20, 0.22, 0.6, 1, kee=350),
    NPC('huoji x8', 10000, 15200, 10000, 1000, 22, 0.39, 0.6, 8, kee=1000),
]

if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    Es = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else \
        [20, 50, 99, 150, 300, 500, 800, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 8000, 10000]
    builds = sys.argv[2].split(',') if len(sys.argv) > 2 else ['unarmed', 'blade']
    for E in Es:
        parts = []
        for npc in LADDER:
            if E >= 2 * npc.ap:
                continue
            for b in builds:
                r = search(E, npc, b, hbs=1200)
                if r and r[0][0] > 0.02:
                    e, att, par, ld, k = r[0]
                    parts.append((e, '%s/%s %.3f/hb par=%d ld=%d k=%d' % (npc.name, b, e, par, ld, k)))
        parts.sort(key=lambda x: -x[0])
        print('E=%-6d cap=%-2d | %s' % (E, cap_raw(E), '  ||  '.join(p[1] for p in parts[:5])))
