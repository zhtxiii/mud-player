#!/usr/bin/env python3
r"""gate_probe.py - the duel gate's own model (tx_duel.verdict, the figures duel_figure() of tx_run.py reads)
computed offline from status.txt / run_state.json - without a connection to the game.

    cd bot && python3 -X utf8 tools/gate_probe.py           the model as the figures stand now
    cd bot && python3 -X utf8 tools/gate_probe.py plan      where the gate opens: the model at experience 145k .. 190k
                                                           with 封山剑法 at the cap of each experience (剑法 / 招架 as now)
    cd bot && python3 -X utf8 tools/gate_probe.py watch     'open' when the gate would open now, else 'shut'
    cd bot && python3 -X utf8 tools/gate_probe.py value     only the model's share of ours among the decided bouts (for wait_gate.sh)
Prints for one line: experience, the four skills, the model's win / dead / won-of-the-decided, and the three
conditions of the gate (duel_exp_min, duel_first_min, duel_dead_max).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tx_duel

LOGS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs', 'xingchen')


def figures():
    """The figures of duel_figure() as they stand: from status.txt (written every few seconds), the state
    (bellicosity, armor) and the configuration."""
    st = open(os.path.join(LOGS, 'status.txt'), encoding='utf-8', errors='replace').read()
    f = {k: int(v) for k, v in re.findall(r'\b(exp|pot|sword|F|parry|cap)=(\d+)', st)}
    f['kee'] = int(re.search(r'kee=\d+/(\d+)', st).group(1))
    f['force'] = int(re.search(r'force=\d+/(\d+)', st).group(1))
    r = json.load(open(os.path.join(LOGS, 'run_state.json'), encoding='utf-8'))
    import tx_run                                   # only for DEFAULT_CFG: the keys the file does not hold
    c = dict(tx_run.DEFAULT_CFG, **json.load(open(os.path.join(LOGS, 'run_cfg.json'), encoding='utf-8')))
    f['bel'] = min(r['bel'], c['bel_cap'])
    f['armor'] = min(c['duel_armor'], r.get('armor', c['duel_armor']))
    return f, c


def verdict(E, sword, F, parry, f, c):
    return tx_duel.verdict(E, sword, F, parry, dodge=18, bel=f['bel'], eff_kee=f['kee'], armor=f['armor'],
                           force=f['force'], his_force=c['duel_his_force'])


def cap(E):
    """The highest level whose cube / 10 is not above the experience."""
    n = int(round((10.0 * E) ** (1.0 / 3.0)))
    while n ** 3 > 10 * E:
        n -= 1
    while (n + 1) ** 3 <= 10 * E:
        n += 1
    return n


def show(tag, E, sword, F, parry, v, c):
    print('%-34s exp %6d 剑法 %3d 封山剑法 %3d 招架 %3d | 胜 %.3f 死 %.3f 分出胜负的我方 %.3f | %s' % (
        tag, E, sword, F, parry, v['win'], v['dead'], v['first'],
        'OPEN' if E >= c['duel_exp_min'] and v['first'] >= c['duel_first_min'] and v['dead'] <= c['duel_dead_max'] else 'shut'))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    what = sys.argv[1] if len(sys.argv) > 1 else ''
    f, c = figures()
    v = verdict(f['exp'], f['sword'], f['F'], f['parry'], f, c)
    if what == 'watch':
        print('open' if f['exp'] >= c['duel_exp_min'] and v['first'] >= c['duel_first_min']
              and v['dead'] <= c['duel_dead_max'] else 'shut')
        return 0
    if what == 'value':                           # the model's share of ours among the decided bouts, for tools/wait_gate.sh
        print('%.4f' % v['first'])
        return 0
    show('now', f['exp'], f['sword'], f['F'], f['parry'], v, c)
    print('   gate: exp >= %d, won of the decided >= %.2f, dead <= %.2f | kee %d, force %d, bel %d, armor %d' % (
        c['duel_exp_min'], c['duel_first_min'], c['duel_dead_max'], f['kee'], f['force'], f['bel'], f['armor']))
    if what == 'plan':
        for E in range(145000, 195001, 5000):
            for d in (-1, 0):                      # 封山剑法 a level below the cap, and at it
                show('exp %d, F cap %d' % (E, cap(E) + d), E, f['sword'], cap(E) + d, f['parry'],
                     verdict(E, f['sword'], cap(E) + d, f['parry'], f, c), c)
    return 0


if __name__ == '__main__':
    sys.exit(main())
