#!/usr/bin/env python3
"""ladder_sim.py - the prey ladder hour by hour, with the skills that grow in the fight.

    cd bot && python3 -X utf8 tools/ladder_sim.py [--exp 29212 --dodge 34 --parry 34 --art 39 --force 61]
                                            [--art-per-h 0.45] [--target 230000] [--prey 名字,k ...]

Why (E record 十八.r, 2026-12-07): combatd.c do_attack gives a point of 轻功 for every blow we dodge and a
point of 招架 for every blow we turn aside while the prey pays (improve_skill, no cap by experience).  The
dodge power is the experience plus (轻功 / 2 - 9)^3 / 3, so every second level of 轻功 lifts our dodge power -
and lowers the line to which a prey pays (its attack power less that).  The 瓜农 stopped paying at 29,212 on
2026-12-07 07:25, not at the 29,261 of a fixed model: 轻功 had just gone from 33 to 34.

Model: tx_run.powers / defence for the shares; the real figures of 2026-12-07 (十八.q): the blows that get
through are 1.2 x the model's, the kee they take 1.15 x, the kee heal_up and recover bring over the clock is
0.81 x [(5 + 0.9 F / 10) / 10.5 + 0.85] a second (1.55 at an inner strength of 61: the 瓜农 fought 77 % of
the clock), and 10 % of the clock goes to the stops even where the kee would last.  封山剑法 grows with the
potential (lessons): --art-per-h levels an hour.  The potential itself is not modelled here.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tx_run as X

C = dict(X.DEFAULT_CFG)


def real(pt, sk, E, F):
    """(experience an hour, kee a second landed, kee a second had) with the figures of the day."""
    ap, md, pp = X.powers(sk, E)
    if md >= pt['A']:
        return 0.0, 0.0, 0.0, 0.0
    k = pt.get('k', 1)
    r = min(float(k), k * pt['cor'] / 66.0)
    D = X.defence(pt['A'], md, pp, bare=True)
    lam = min(1.0, 1.2 * (1.0 - D))
    dmg = 1.15 * max(1.0, 0.75 * pt['hit'] * X.dmg_mult(E, pt['exp']))
    need = r * lam * dmg
    have = 0.81 * ((5 + 0.9 * F / 10.0) / 10.5 + 0.85)
    duty = min(0.9, have / max(need, 1e-9))
    rate = 3600.0 * r * (1.0 - lam) * 0.59 * duty
    return rate, need, have, lam


def run(E0, dodge0, parry0, art0, F, art_per_h, target, names):
    E, dodge, parry, art = E0, dodge0, parry0, art0
    dpts, ppts, t = 0.0, 0.0, 0.0
    rows, phase, t_phase, e_phase = [], None, 0.0, E0
    while E < target and t < 2000:
        sk = {'sword': (46, 0), 'fonxansword': (int(art), 0), 'parry': (int(parry), 0), 'dodge': (int(dodge), 0),
              'unarmed': (21, 0), 'liuh-ken': (9, 0), 'force': (21, 0), 'fonxanforce': (20, 0)}
        best = None
        for pt in X.PREY:
            if pt['name'] not in names:
                continue
            rate, need, have, lam = real(pt, sk, E, F)
            if rate > 0 and (best is None or rate > best[0]):
                best = (rate, pt, need, lam)
        if best is None:
            rows.append('%6.1f h  exp %6d  NOTHING PAYS (dodge %d, parry %d, art %d)' % (t, E, dodge, parry, art))
            break
        rate, pt, need, lam = best
        if pt['name'] != phase:
            if phase is not None:
                rows[-1] += '   | %s: %.1f h, %+d, %.0f/h' % (phase, t - t_phase, E - e_phase, (E - e_phase) / max(t - t_phase, 1e-9))
            phase, t_phase, e_phase = pt['name'], t, E
            ap, md, pp = X.powers(sk, E)
            rows.append('%6.1f h  exp %6d  dodge %3d parry %3d art %3d -> %s x%d pays to %d (%.0f/h, %.0f %% get through, %.2f kee/s of %.2f)' % (
                t, E, dodge, parry, art, pt['name'], pt.get('k', 1), pt['A'] - (md - E), rate, 100 * lam, need, best[2] if False else real(pt, sk, E, F)[2]))
        # an hour
        B = min(float(pt.get('k', 1)), pt.get('k', 1) * pt['cor'] / 66.0)
        dodging = B * (md / float(md + pt['A']))
        parrying = B * (1.0 - lam) - dodging
        dpts += max(0.0, dodging) * 3600.0
        ppts += max(0.0, parrying) * 3600.0
        E += rate
        art += art_per_h
        while dpts > (dodge + 1) * (dodge + 1):
            dpts -= (dodge + 1) * (dodge + 1)
            dodge += 1
        while ppts > (parry + 1) * (parry + 1):
            ppts -= (parry + 1) * (parry + 1)
            parry += 1
        t += 1.0
    rows[-1] += '   | %s: %.1f h, %+d, %.0f/h' % (phase, t - t_phase, E - e_phase, (E - e_phase) / max(t - t_phase, 1e-9))
    return rows, t, E, dodge, parry


def main(argv):
    a = dict(exp=29212, dodge=34, parry=34, art=39, force=61, art_per_h=0.45, target=230000)
    prey = [pt['name'] for pt in X.PREY]
    i = 0
    while i < len(argv):
        if argv[i].startswith('--'):
            key = argv[i][2:].replace('-', '_')
            val = argv[i + 1]
            if key == 'prey':
                prey = val.split(',')
            else:
                a[key] = float(val) if '.' in val else int(val)
            i += 2
        else:
            i += 1
    rows, t, E, dodge, parry = run(a['exp'], a['dodge'], a['parry'], a['art'], a['force'], a['art_per_h'], a['target'], prey)
    print(' '.join('--%s %s' % (k, v) for k, v in a.items()), '--prey', ','.join(prey))
    for r in rows:
        print(r)
    print('to %d: %.1f h (dodge %d, parry %d)' % (E, t, dodge, parry))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv[1:]))
