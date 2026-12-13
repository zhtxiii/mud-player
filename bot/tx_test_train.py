# -*- coding: utf-8 -*-
"""Offline checks of the pure functions of tx_train.py and tx_duel.py."""
import ast
import sys

sys.path.insert(0, r'C:\Users\project\mud\bot')
for f in ('tx_boot.py', 'txlib.py', 'tx_join.py', 'tx_duel.py', 'tx_train.py'):
    ast.parse(open(r'C:\Users\project\mud\bot' + '\\' + f, encoding='utf-8').read())
print('syntax ok')
import tx_train as T

print('cap_raw:', [(E, T.cap_raw(E)) for E in (100, 1000, 2600, 6400, 10000, 19500, 34000)])
for u, c in ((0, 0), (10, 0), (21, 0), (21, 21), (40, 40), (58, 58)):
    sk = {'unarmed': (u, 0), 'celestrike': (c, 0)}
    a = T.attack_power(19500, sk)
    b = T.best_target(a)
    print('unarmed %2d celestrike %2d -> attack power %7d -> best target %s chance %.3f' % (
        u, c, a, b[1][2] if b else None, b[0] if b else 0))
print('need (nothing, bel 0):', T.learn_need({}, 19500))
T.S['bel'] = 3000
print('need (nothing, bel 3000):', T.learn_need({}, 19500))
print('need (celestial 20):', T.learn_need({'celestial': (20, 0)}, 19500))
print('need (cel 20, cs 1, unarmed 58):', T.learn_need({'celestial': (20, 0), 'celestrike': (1, 0), 'unarmed': (58, 0)}, 19500))
print('need (all done):', T.learn_need({'celestial': (58, 0), 'celestrike': (58, 0), 'unarmed': (58, 0), 'force': (58, 0),
                                        'literate': (20, 0)}, 19500))
t = '郑屠夫向后退了几步，说道：这场比试算我输了，佩服，佩服！\n'
print('won (target concedes):', T.won(t, '郑屠夫'), '| wrong target name:', T.won(t, '芙云'))
print('won (I concede):', T.won('顾星尘脸色微变，说道：佩服，佩服！\n', '郑屠夫'))
