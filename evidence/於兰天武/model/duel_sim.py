#!/usr/bin/env python3
"""duel_sim.py - command line for the model of the bout against 於兰天武.

The model itself is bot/tx_duel.py (bout_chance: read there, with the source references,
heartbeat by heartbeat).  This file only makes it runnable from the evidence:

    duel_sim.py E sword F parry [dodge bel eff_kee armor force his_force [n]]
        one line for one set of figures
    duel_sim.py --table
        the table of the record (E-迁移Linux与调度器重写-20261205.txt, section 五)

Until 2026-12-05 17:00 the copy here was the model itself; it had three faults, all of which
flattered our chances or his damage:  his force_factor was taken as 10 (champion.c says 30, so
query_str() is 60), the +75 damage of his power-up and his `exert recover` (one heartbeat busy:
a strike of ours for certain) were missing, and our attack chance was divided by our own
composure instead of his (fight(): random(victim cps * 3)), which halved the value of our
bellicosity.  The numbers in the record were computed with it; see the correction there.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))      # .../model -> .../於兰天武 -> evidence -> root
BOT = os.path.join(ROOT, 'bot')


def load():
    """bot/tx_duel.py by path (the bot directory is not on the path of this script)."""
    sys.path.insert(0, BOT)
    spec = importlib.util.spec_from_file_location('tx_duel', os.path.join(BOT, 'tx_duel.py'))
    mod = importlib.util.module_from_spec(spec)
    sys.modules['tx_duel'] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    a = sys.argv[1:]
    if a and a[0] == '--table':
        table()
        return 0
    x = [float(v) for v in a]
    while len(x) < 11:
        x.append(0)
    E, S, F, P, dg, bel, ek, ar, fo, hf, n = x
    kw = dict(dodge=int(dg or 10), bel=int(bel), eff_kee=int(ek or 280), armor=int(ar or 1),
              force=int(fo or 240), his_force=int(hf or 3000), n=int(n or 20000))
    w, l, d, s = load().bout_chance(int(E), int(S), int(F), int(P), **kw)
    print('E=%d sword=%d F=%d parry=%d dodge=%d bel=%d eff_kee=%d armor=%d force=%d his_force=%d\n'
          '  win %.3f  lost-alive %.3f  dead %.3f  surrendered %.3f  |  of the decided bouts won %.3f'
          % (E, S, F, P, kw['dodge'], kw['bel'], ek or 280, kw['armor'], kw['force'], kw['his_force'], w, l, d, s,
             w / (w + d) if w + d else 0))
    return 0


def line(m, E, S, F, P, **kw):
    w, l, d, s = m.bout_chance(E, S, F, P, **kw)
    print('%7d %4d %4d %4d  bel %3d  kee %3d  armor %3d  his force %4d | win %.3f  lost %.3f  dead %.3f  '
          'surrendered %.3f | won of the decided %.3f' % (
              E, S, F, P, kw['bel'], kw['eff_kee'], kw['armor'], kw['his_force'], w, l, d, s,
              w / (w + d) if w + d else 0))
    return w, l, d, s


def table(n=10000):
    m = load()
    base = dict(dodge=10, bel=0, eff_kee=280, armor=1, force=240, his_force=3000, n=n)
    print('experience sword    F parry                                                  per bout')
    print('--- 1. the road: what the figure of today becomes as it trains (kee 280: age 20 and the inner')
    print('        strength built up to its cap; armor 1: the cloth; his force 3000, bellicosity 0)')
    for E, S, F, P in ((3845, 30, 23, 17), (30000, 40, 40, 40), (100000, 60, 60, 70), (200000, 80, 90, 90),
                       (300000, 100, 110, 100), (300000, 129, 129, 100), (400000, 129, 129, 110), (600000, 129, 129, 120)):
        line(m, E, S, F, P, **base)
    print('--- 2. the same at 300k / 129 / 129 / 100, one thing changed at a time')
    for what in (dict(bel=900), dict(eff_kee=245), dict(eff_kee=200), dict(armor=30), dict(armor=70),
                 dict(his_force=2200), dict(his_force=4000), dict(force=61)):
        kw = dict(base)
        kw.update(what)
        print('%-22s' % ', '.join('%s %d' % kv for kv in what.items()), end='')
        line(m, 300000, 129, 129, 100, **kw)
    print('--- 3. the same with both: bellicosity 900 and armor 30 (a 紫铜战盔 costs 10,000 coins)')
    kw = dict(base)
    kw.update(bel=900, armor=30)
    line(m, 300000, 129, 129, 100, **kw)
    kw.update(armor=70)
    line(m, 300000, 129, 129, 100, **kw)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
