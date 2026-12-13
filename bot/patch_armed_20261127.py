# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 19:30): 昭仪 wields a blade (柳玉刀, 春风快刀) - her blows wound
(有效气 113 -> 23 in two and a half minutes).  Only partners verified bare-handed from their
sources stay in the table, and a brawl block ends at once when our effective kee drops."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)


a = s.index("PARTNERS = [")
b = s.index("]\n", a) + 2
s = s[:a] + r'''PARTNERS = [
    # verified from the sources: no wield() in the file, so their blows leave no wound.  昭仪
    # (后院书房) looked bare-handed in the old bot's table but wields a 柳玉刀: never again.
    ('棺材铺', 'waiter', '伙计', 8, 10000, 15200, 22.5, 0.39, 1000),     # unarmed 60, parry 60, dodge 70, str 30, cor 35
    ('天井2', 'shyuan', '玄和', 1, 1300, 1300, 19.0, 0.08, 350),        # cor low: 0.08 attacks a heartbeat (measured)
    ('镇北肉铺', 'butcher', '郑屠夫', 1, 44166, 44100, 21.5, 0.33, 220),   # unarmed 100 (not mapped), str 29
    ('江北渡口', 'boater', '船夫', 1, 43100, 43100, 20.0, 0.22, 220),    # unarmed 100 (not mapped), str 27
    ('张百万家2', 'guard', '保镖', 5, 343300, 453600, 21.5, 0.62, 800),   # unarmed 200 (not mapped), str 29, cor 56
]
''' + s[b:]

rep("""    wound = [0.0] * (copies + 2)
    last_hp = time.time()
    kee_now(st)
    log('brawl in %s vs %s x%d: D %.2f, k %d, about %.0f/h, %s; %s' % (""",
    """    wound = [0.0] * (copies + 2)
    last_hp = time.time()
    kee_now(st)
    eff0 = st['kee'][1]
    log('brawl in %s vs %s x%d: D %.2f, k %d, about %.0f/h, %s; %s' % (""")

rep("""            st = hp(p)
            kee = kee_now(st)
            if down or p.room() != room:
                log('brawl: knocked out or fled in %s: kee %s, in %s' % (room, st['kee'], p.room()))""",
    """            st = hp(p)
            kee = kee_now(st)
            if st['kee'][1] < eff0 - 8:
                # a bare-handed partner cannot wound: this one holds a weapon - leave, for good
                log('brawl: %s WOUNDS us (effective kee %d, was %d): armed, never again' % (name, st['kee'][1], eff0))
                BAD_ROOMS.add(room)
                armed.add(name)
                active_stop(p)
                break
            if down or p.room() != room:
                log('brawl: knocked out or fled in %s: kee %s, in %s' % (room, st['kee'], p.room()))""")

rep("""BAD_ROOMS = set()
WIN_FILE""", """BAD_ROOMS = set()
armed = set()                                   # partners that turned out to hold a weapon
WIN_FILE""")

rep("""    for pt in PARTNERS:
        if pt[0] in BAD_ROOMS:
            continue
        m = brawl_model(sk, st, pt)""", """    for pt in PARTNERS:
        if pt[0] in BAD_ROOMS or pt[2] in armed:
            continue
        m = brawl_model(sk, st, pt)""")

io.open(p, 'w', encoding='utf-8').write(s)

# ---- tests ----------------------------------------------------------------------------------------
p = 'tx_test_sched.py'
s = io.open(p, encoding='utf-8').read()
a = s.index("m = T.brawl_model(f21, st1, T.PARTNERS[1])")
b = s.index("f46 = dict(sk, **{'fonxansword': (46, 0, True)})")
s = s[:a] + r'''m = T.brawl_model(f21, st1, T.PARTNERS[3])
check('船夫 at exp 1000, F 21: D 0.29, one copy, about 48/h, dagger (kee 220 is too small for wounds)',
      (round(m['D'], 2), m['k'], round(m['rate']), m['sword']), (0.29, 1, 48, False))
bb = T.best_brawl(f21, st1, C)
check('best partner at exp 1000, F 21: 伙计 with the sword (deflected + hit: 280/h)', (bb[1][2], round(bb[0]['rate'])), ('伙计', 280))
check('昭仪 is not in the table (she wields a blade)', [x[2] for x in T.PARTNERS].count('昭仪'), 0)
''' + s[b:]
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
