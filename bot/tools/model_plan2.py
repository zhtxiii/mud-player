#!/usr/bin/env python3
r"""model_plan2.py - the corrected bout model (duel_model2.bout_chance, lab2) over the figures the training
can still choose between (2026-12-12): how much 封山剑法, 招架, the experience, the effective kee and the
armor each buy at the plan's end - with the 牛皮盾 worn (armor 51, 轻功 18 in a fight, 招架 +3 of defense).

    python3 -I bot/tools/model_plan2.py f        封山剑法 105 .. 129 at exp 200k / 215k, 招架 60 / 84
    python3 -I bot/tools/model_plan2.py kee      effective kee 307 .. 342 and armor 51 .. 91 at F 123 / 129
    python3 -I bot/tools/model_plan2.py now      the figures of today for the record
Prints: win, lost alive, dead, given up, won of the decided (dead + lost alive = 1 - win) per line.
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duel_model2 as M

N = 60000
BASE = dict(bel=749, cor=18, cps=22, his_force=4000, his_attack=120, his_dodge=125, his_parry=50)


def line(tag, E, F, parry_base, eff_kee=307, armor=51, force=350, sword_base=56, dodge=18):
    r = M.bout_chance(E, sword_base // 2 + F, parry_base // 2 + F + 3, dodge, eff_kee=eff_kee, armor=armor,
                      force=force, n=N, **BASE)
    dec = r['win'] + r['dead']
    print('%-46s win %.3f  lost %.3f  dead %.3f  given up %.3f | won of the decided %.3f' % (
        tag, r['win'], r['lost'], r['dead'], r['window'], r['win'] / dec if dec else 0))
    sys.stdout.flush()


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else 'f'
    if what == 'f':
        for E in (200000, 215000):
            for pb in (60, 84):
                for F in (105, 110, 115, 120, 123, 126, 129):
                    line('exp %d  F %d  招架 %d' % (E, F, pb), E, F, pb)
    elif what == 'kee':
        for F, pb in ((123, 70), (129, 84)):
            for kee in (307, 315, 325, 335, 342):
                line('exp 215000  F %d  招架 %d  eff kee %d' % (F, pb, kee), 215000, F, pb, eff_kee=kee)
            for armor in (71, 91, 101):
                line('exp 215000  F %d  招架 %d  armor %d' % (F, pb, armor), 215000, F, pb, armor=armor)
            line('exp 215000  F %d  招架 %d  kee 325 armor 91' % (F, pb), 215000, F, pb, eff_kee=325, armor=91)
    elif what == 'now':
        line('today: exp 132034 F 78 招架 56', 132034, 78, 56, sword_base=61)
        line('plan end: exp 215000 F 129 招架 84', 215000, 129, 84)


if __name__ == '__main__':
    main()
