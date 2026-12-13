# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 19:55): the duel threshold 350,000 and a campaign: after a death the
visits go on while the attack power is still above duel_ap_floor (300,000); below it: training.
Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)


rep("tianxie=0, bel_goal=0, duel_ap_min=400000, duel_windows=8, duel_minutes=40)",
    "tianxie=0, bel_goal=0, duel_ap_min=350000, duel_ap_floor=300000, duel_windows=8, duel_minutes=40)")

rep('''    return (c['duel_ap_min'] > 0 and sword_mode(sk) and attack_power(st['exp'][0], sk) >= c['duel_ap_min']
            and st['kee'][2] >= 95 and time.time() >= S.get('duel_after', 0.0))''',
    '''    ap = attack_power(st['exp'][0], sk)
    if S.get('campaign') and ap < c['duel_ap_floor']:
        S['campaign'] = False                       # a death too many: back to the training
    enough = ap >= c['duel_ap_min'] or (S.get('campaign') and ap >= c['duel_ap_floor'])
    return (c['duel_ap_min'] > 0 and sword_mode(sk) and enough
            and st['kee'][2] >= 95 and time.time() >= S.get('duel_after', 0.0))''')

rep('''    elif r == 'died':
        try:
            read_force_map(p)
        except Exception as e:
            log('after the death: enable listing unreadable (%r)' % (e,))
        S['duel_after'] = time.time() + 120''', '''    elif r == 'died':
        try:
            read_force_map(p)
        except Exception as e:
            log('after the death: enable listing unreadable (%r)' % (e,))
        S['duel_after'] = time.time() + 120
        S['campaign'] = True                         # on with the visits while the power lasts''')
io.open(p, 'w', encoding='utf-8').write(s)

p = 'tx_test_sched.py'
s = io.open(p, encoding='utf-8').read()
old = "T.S['duel_after'] = 0.0\n"
assert old in s
s = s.replace(old, old + "T.S['campaign'] = True\n"
              "check('in a campaign (a death taken): on from duel_ap_floor on (exp 24000, F = sword = 66: 312,600)', T.ready_for_duel(dict(st1, exp=(24000,)), sk66, C), True)\n"
              "check('... but not below the floor (exp 20000: 293,600)', T.ready_for_duel(dict(st1, exp=(20000,)), sk66, C), False)\n"
              "check('... and the campaign is over then', T.S.get('campaign'), False)\n")
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
