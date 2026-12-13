# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 evening): the scheduler starts duel visits itself once the attack
power reaches duel_ap_min, and trains on after a death.  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)


rep("""                   tianxie=0, bel_goal=0)""", """                   tianxie=0, bel_goal=0, duel_ap_min=400000, duel_windows=8, duel_minutes=40)""")

rep("""BAD_ROOMS = set()
""", """BAD_ROOMS = set()
WIN_FILE = os.path.join(MYLOG, 'WIN')


def ready_for_duel(st, sk, c):
    \"\"\"A visit to the hall pays from duel_ap_min on: below it his blows (death: -10 % experience)
    cost more than the windows bring (see the docstring of tx_duel.py).\"\"\"
    return (c['duel_ap_min'] > 0 and sword_mode(sk) and attack_power(st['exp'][0], sk) >= c['duel_ap_min']
            and st['kee'][2] >= 95 and time.time() >= S.get('duel_after', 0.0))


def duel_visit(p, st, sk, c, out):
    \"\"\"One visit (tx_duel.visit) on this connection.  'win' / 'died' / other.\"\"\"
    import tx_duel
    log('>> duel  (exp %d, attack power %d, F %d, sword %d, parry %d)' % (
        st['exp'][0], attack_power(st['exp'][0], sk), lv(sk, 'fonxansword'), lv(sk, 'sword'), lv(sk, 'parry')))
    t0 = time.time()
    r = tx_duel.visit(p, c['duel_windows'], c['duel_minutes'])
    out.extend(['', '---- 挑战来访：%s -> %s（%.0f 分钟）----' % (now(), r, (time.time() - t0) / 60)])
    # death clears the mappings; the visit wielded the sword: nothing of the stance memory holds
    S['stance'] = S['sword_mapped'] = S['parry_mapped'] = S['fist_mapped'] = S['force_map'] = None
    S['duels'] = S.get('duels', 0) + 1
    if r == 'win':
        open(WIN_FILE, 'w').write('won %s\\n' % now())
        open(STOP_FILE, 'w').write('won %s\\n' % now())
    elif r == 'died':
        try:
            read_force_map(p)
        except Exception as e:
            log('after the death: enable listing unreadable (%r)' % (e,))
        S['duel_after'] = time.time() + 120
    else:
        S['duel_after'] = time.time() + 1800          # not ready, or no window left: train first
    save_state()
    return r
""")

rep("""            eat_food(p, st)
            act, lesson, (punch, brawl) = choose(p, st, sk, act, c)""", """            eat_food(p, st)
            if ready_for_duel(st, sk, c):
                r = duel_visit(p, st, sk, c, out)
                if r == 'win':
                    log('THE CHAMPION IS BEATEN - nothing more to do')
                    code = 0
                    return code
                continue
            act, lesson, (punch, brawl) = choose(p, st, sk, act, c)""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
