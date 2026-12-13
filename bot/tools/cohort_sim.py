#!/usr/bin/env python3
"""cohort_sim.py - prey fought under `kill`, followed blow by blow as the source has it.

    python3 -I bot/tools/cohort_sim.py --check         # the cohort of visitors of 2026-12-07 01:01-01:35
    python3 -I bot/tools/cohort_sim.py --table         # fresh cohorts of visitors at 25,100 .. 40,000
    python3 -I bot/tools/cohort_sim.py --prey 瓜农 25100
    python3 -I bot/tools/cohort_sim.py --prey 渔夫 30000

Why (E record 十八.10): the growth fight of the visitors stopped for good at 01:35 on 2026-12-07, and
nothing in the game grew for 141 minutes.  Reading adm/daemons/combatd.c do_attack again explains it:
an NPC gains (experience and skill) only while HIS attack power is BELOW our dodge power (`ap < dp`),
and pays only while it is ABOVE (`dp < ap`).  A visitor that is behind gains one experience with each
blow of his that lands, up to equality - and at equality he neither grows nor pays, for ever.  After a
stretch of pay every payer sits at just that line; the only thing that moves is our experience by the
rare hard blows (19 an hour with four, measured), each of which opens a window of half a minute in which
the blow that lands brings him level again.

Here that is simulated exactly, blow by blow, with nothing but the rules of the source:
  - an NPC attacks once a second with the chance cor / (3 x cps) = cor / 66 (combatd.c fight());
  - his attack power is (unarmed / 2)^3 / 3 + combat_exp, our dodge power experience + X (X = the cube
    of the dodge level, 41 / 72 / 114 at dodge 29..31 / 30..31 / 32..33: the armor costs 9 levels);
  - dodge dp / (ap + dp); then the parry with 2 x ((parry / 2 + art)^3 / 3 + experience) against a
    bare-handed attacker; then the hit, for (str + random(str)) / 2 cut by thirds while random(our
    experience) > his;
  - dodged and ap < dp: his experience +1 with the chance (int - 16) / int, unarmed += random(int)
    (a 0 counts 1); a level costs more than (level + 1)^2 points;
  - hit and ap < dp: his experience +1 with the chance (69 + int) / (100 + int);
  - turned aside and dp < ap: our experience +1 with the chance 0.59 (the gate of gin and int);
  - a blow that lands: our experience +1 with the chance that makes 19 an hour with four.
The fight takes 69 % of the clock while the kee has to be fetched next door (measured 59.0 of 86.0
minutes unpaid, 20.6 of 30 paid); where the kee lasts, the clock is the fight.

The bodies: 游客 (d/choyin/npc/visitor.c) int, cor, str drawn 10..30 when the body is made (human.c),
unarmed 76, exp 5,000; 瓜农 (d/village/npc/meloner.c) int 22, cor 26, str 29, unarmed 80, exp 8,000,
three in 瓜棚; 渔夫 (d/village/npc/fisher.c) int, cor, str drawn 10..30, unarmed 120, exp 20,000,
three in 玉螺湖畔.  A fresh cohort of visitors comes with the room, which is made anew after twenty
minutes without a player in it (feature/clean_up.c, time to clean up 1200 s).
"""
import random
import sys

BLOW = lambda cor: cor / 66.0     # an NPC's blows a second (his cor over 3 x our cps of 22)
GATE = 0.59                       # a blow turned aside is paid with this chance (gin 100 %, the gate of int)
GATE_NPC = lambda i: (69.0 + i) / (100.0 + i)   # his landed blow is paid to him (his gin 100 %)
HARD = 19.0 / 3600.0              # our experience by the blows of theirs that land hard, four visitors
DUTY = 0.69                       # the fight's share of the clock while the kee is fetched next door
PARRY_ART = 54                    # parry / 2 + 封山剑法: 16 + 38 on 2026-12-07
AWAY = 25.0 / 60.0                # between two cohorts: 21 minutes elsewhere for the room to be made anew
X_OF_DODGE = lambda d: (d // 2 - 9) ** 3 // 3 if d // 2 > 9 else 0

BODIES = {
    '游客': dict(count=4, skill=76, exp=5000, int=(10, 30), cor=(50, 50), str=(20, 20)),
    '瓜农': dict(count=3, skill=80, exp=8000, int=(22, 22), cor=(26, 26), str=(29, 29)),
    '渔夫': dict(count=3, skill=120, exp=20000, int=(10, 30), cor=(10, 30), str=(10, 30)),
}


def make(name, rng):
    b = BODIES[name]
    return [dict(int=rng.randint(*b['int']), cor=rng.randint(*b['cor']), str=rng.randint(*b['str']),
                 skill=b['skill'], exp=b['exp']) for _ in range(b['count'])]


def fight(E, dodge, bodies, rng, stop=30 * 60, first=5 * 3600, max_s=12 * 3600, dodge_at=None, trace=None):
    """The prey from the state of their files until the pay is over.  Returns a dict: the experience
    gained, seconds of the fight, seconds of it at the first pay, at the last pay, how many paid, the
    kee the blows that landed cost, and the experience an hour of the fight from the first pay to the
    last.  The fight ends when `stop` seconds of it have passed without one point of pay (they all sit
    at their lines), or `first` seconds without a first pay."""
    n = len(bodies)
    L = [b['skill'] for b in bodies]
    pts, x = [0] * n, [b['exp'] for b in bodies]
    t, last_paid, first_pay, payers, kee = 0, 0, None, set(), 0
    E0, hard_per_hit = E, HARD / n / (0.758 * 0.5 * 0.133)
    while t < max_s and ((first_pay is None and t < first) or (first_pay is not None and t - last_paid < stop)):
        d = dodge_at(E) if dodge_at else dodge
        dp = E + X_OF_DODGE(d)
        pp = 2 * (PARRY_ART ** 3 // 3 + E)
        for i in range(n):
            b = bodies[i]
            if rng.random() >= BLOW(b['cor']):
                continue
            it = b['int']
            ap = (L[i] // 2) ** 3 // 3 + x[i]
            u = rng.random() * (ap + dp)
            if u < dp:                                       # dodged
                if ap < dp:
                    if it >= 17 and rng.random() < (it - 16.0) / it:
                        x[i] += 1
                    pts[i] += max(1, rng.randrange(it))
                    while pts[i] > (L[i] + 1) * (L[i] + 1):
                        L[i] += 1
                        pts[i] = 0
                elif ap > dp and rng.random() < GATE:       # at equality neither (combatd.c: dp < ap)
                    E += 1
                    last_paid, payers = t, payers | {i}
                    if first_pay is None:
                        first_pay = t
                        if trace is not None:
                            trace.append((t, E, list(L), [v - bdy['exp'] for v, bdy in zip(x, bodies)]))
            elif rng.random() * (ap + pp) < pp:              # turned aside
                if dp < ap and rng.random() < GATE:
                    E += 1
                    last_paid, payers = t, payers | {i}
                    if first_pay is None:
                        first_pay = t
                        if trace is not None:
                            trace.append((t, E, list(L), [v - bdy['exp'] for v, bdy in zip(x, bodies)]))
            else:                                            # landed
                dmg = (b['str'] + rng.randrange(b['str'])) // 2
                while rng.randrange(E) > x[i]:
                    dmg -= dmg // 3
                kee += max(0, dmg)
                if ap < dp and rng.random() < GATE_NPC(it):
                    x[i] += 1
                if rng.random() < hard_per_hit:              # the hard blow: 19 an hour with four
                    E += 1
        t += 1
    span = (last_paid - first_pay) if first_pay is not None else 0
    return dict(gain=E - E0, fought=t, first=first_pay, last=last_paid if first_pay is not None else None,
                payers=len(payers), kee=kee, paid_rate=(E - E0) * 3600.0 / span if span > 0 else 0.0)


def q(v, f):
    return sorted(v)[int(f * (len(v) - 1))] if v else float('nan')


def check():
    """The cohort of 2026-12-07 23:22-01:35: three visitors of int about 17 and a slow fourth, at
    23,715 experience (dodge 29, 41; 30 and 72 from 24,678).  Measured: the first pay after 59 minutes
    of the fight, 1,230 paid by 24,945, nothing but the hard blows in the 100 minutes of fight after it."""
    rows, tr = [], []
    for seed in range(40):
        bodies = [dict(int=i, cor=50, str=20, skill=76, exp=5000) for i in (17, 17, 17, 12)]
        rows.append(fight(23715, 29, bodies, random.Random(seed), stop=120 * 60,
                          dodge_at=lambda e: 29 if e < 24678 else 30))
    ok = [r for r in rows if r['first'] is not None]
    print('the cohort of 01:01: first pay after %.0f min of the fight (10 %% / 90 %%: %.0f / %.0f), the last pay %.0f min '
          'after the first (measured 34), paid %.0f on the average (least %d, most %d; measured 1,230) by %.0f payers of 4' % (
              q([r['first'] for r in ok], 0.5) / 60.0, q([r['first'] for r in ok], 0.1) / 60.0, q([r['first'] for r in ok], 0.9) / 60.0,
              q([(r['last'] - r['first']) / 60.0 for r in ok], 0.5), sum(r['gain'] for r in rows) / len(rows),
              min(r['gain'] for r in rows), max(r['gain'] for r in rows), sum(r['payers'] for r in rows) / len(rows)))
    print('   and in the two hours of fight after the last pay: %.0f an hour (the hard blows)' % (
        3600.0 * (sum(r['gain'] for r in rows) / len(rows) - 1230) / max(1.0, q([r['fought'] - r['last'] for r in ok], 0.5))))


def table(runs, seed):
    rng = random.Random(seed)
    print('fresh cohorts of visitors, int drawn 10..30, dodge 30: the pay per cohort against the clock')
    print('  experience   first pay (min of the clock, 10 % / 50 % / 90 %)   never   paid an hour of the clock (10 % / 50 % / 90 %)')
    for E in (25100, 30000, 35000, 40000):
        rows = []
        for _ in range(runs):
            bodies = make('游客', rng)
            r = fight(E, 30, bodies, random.Random(rng.random()), stop=20 * 60)
            r['hours'] = r['fought'] / DUTY / 3600.0 + AWAY
            rows.append(r)
        fp = [r['first'] / DUTY / 60.0 for r in rows if r['first'] is not None]
        rates = sorted(r['gain'] / r['hours'] for r in rows)
        print('  %8d   %5.0f / %5.0f / %5.0f   %3.0f %%   %5.0f / %5.0f / %5.0f' % (
            E, q(fp, 0.1), q(fp, 0.5), q(fp, 0.9), 100.0 * sum(1 for r in rows if r['first'] is None) / len(rows),
            q(rates, 0.1), q(rates, 0.5), q(rates, 0.9)))
    print()


def prey(name, E, runs, seed):
    """What the fight with a plain prey pays while it pays (no kee stops counted), and what its blows
    that land cost; the kee the clock brings is about 7,200 an hour (prey_plan: heal_up and recover)."""
    rng = random.Random(seed)
    rows = []
    for _ in range(runs):
        rows.append(fight(E, 30, make(name, rng), random.Random(rng.random()), stop=10 * 60))
    ok = [r for r in rows if r['first'] is not None]
    hours = [(r['last'] - r['first']) / 3600.0 for r in ok]
    rate = [r['gain'] / h for r, h in zip(ok, hours)]
    kee = [r['kee'] / h / 60.0 for r, h in zip(ok, hours)]
    corp = [sum(1 for b in make(name, rng) if b['cor'] >= 20) for _ in range(0)]   # (only to keep rng use plain)
    duty = [min(1.0, 7200.0 / k) for k in kee]
    print('%s x%d at experience %d, dodge 30: %d of %d cohorts pay from the first blow; in the fight %.0f an hour '
          '(10 %% / 90 %%: %.0f / %.0f); kee %.0f a minute (10 %% / 90 %%: %.0f / %.0f), so the fight can last %.2f of the clock; '
          '%.0f an hour of the clock' % (
              name, BODIES[name]['count'], E, len(ok), runs, sum(rate) / len(ok), q(rate, 0.1), q(rate, 0.9),
              sum(kee) / len(kee), q(kee, 0.1), q(kee, 0.9), sum(duty) / len(duty), sum(r * d for r, d in zip(rate, duty)) / len(ok)))
    bodies = make(name, rng)
    print('   one set of bodies:', ', '.join('int %d cor %d str %d' % (b['int'], b['cor'], b['str']) for b in bodies))


def main(argv):
    if '--check' in argv:
        check()
        return 0
    if '--prey' in argv:
        name = argv[argv.index('--prey') + 1]
        for E in (int(v) for v in argv[argv.index('--prey') + 2].split(',')):
            prey(name, E, 60, 20261207)
        return 0
    runs = int(argv[argv.index('--runs') + 1]) if '--runs' in argv else 150
    seed = int(argv[argv.index('--seed') + 1]) if '--seed' in argv else 20261207
    check()
    table(runs, seed)
    for name, exps in (('瓜农', (25100, 28000)), ('渔夫', (29500, 40000, 60000, 80000, 90000))):
        for E in exps:
            prey(name, E, 60, seed)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
