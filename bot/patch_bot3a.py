# -*- coding: utf-8 -*-
"""One-off patch: a timed blade window (one window in three) while spring-blade is below the cap.

With the blade every hit of ours wounds the waiter hit and the eight waiters only grow
back one eff_kee per heal tick each, so the blade can only be carried part of the time;
the bamboo sword (void attacks) is carried the rest of the time."""
p = 'bot3.py'
s = open(p, encoding='utf-8', newline='').read()
crlf = '\r\n' in s
t = s.replace('\r\n', '\n')


def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:70])
    t = t.replace(a, b)


rep("    if pl and pl.get('attack') and HAVE_BLADE and USE_BLADE:\n",
    "    if pl and pl.get('attack') and HAVE_BLADE:\n")

rep("def apply_build(p):\n", '''BLADE_PERIOD = 100         # seconds: one window in BLADE_EVERY carries the blade
BLADE_EVERY = 3


def both_plans(pt, E, lp, sb):
    """(plan with the bamboo sword, plan with the blade).  The parry is the same with
    either weapon - spring-blade is mapped for parry in both cases - only the attack
    differs: void with the bamboo sword, real with the blade."""
    global USE_BLADE
    USE_BLADE = False
    ps = assess(pt, E, lp, sb)
    USE_BLADE = HAVE_BLADE
    pb = assess(pt, E, lp, sb)
    USE_BLADE = False
    return ps, pb


def blade_window(p, now=None):
    """True while the blade should be carried.

    Every hit of ours wounds the waiter hit (see USE_BLADE); the eight of them grow back
    8 eff_kee per heal tick, which pays for roughly one hit per 26 heartbeats.  One blade
    window of BLADE_PERIOD seconds in every BLADE_EVERY keeps our hits at about half that
    budget while spring-blade is below the level the experience allows (raw^3 / 10 <= exp);
    the rest of the time the bamboo sword spares the partners.  The potential from those
    hits lets spring-blade follow the cap, and each of its levels is a level of parry.
    """
    pb = getattr(p, 'plan_blade', None)
    if not HAVE_BLADE or not pb or not pb['attack']:
        return False
    if sb_level(p) >= b.sim.cap_raw(p.st['exp']):
        return False
    return (int((now or time.time()) // BLADE_PERIOD) % BLADE_EVERY) == 0


def replan(p):
    """Assess both stances for the current partner and select the one for right now."""
    ps, pb = both_plans(p.pt, p.st['exp'], parry_level(p), sb_level(p))
    p.plan_sword, p.plan_blade = ps, pb
    p.plan = pb if blade_window(p) else ps
    p.blade_now = p.plan is pb
    return p.plan


def apply_build(p):
''')

rep("""def spar_cycle(p):
    \"\"\"One round: keep the planned number of bouts going.\"\"\"
    pt = p.pt
    st = p.st
    pl = p.plan
""", """def spar_cycle(p):
    \"\"\"One round: keep the planned number of bouts going.\"\"\"
    pt = p.pt
    st = p.st
    want = blade_window(p)                           # the blade window opens / closes
    if want != getattr(p, 'blade_now', False):
        p.plan = p.plan_blade if want else p.plan_sword
        p.blade_now = want
        apply_build(p)
    pl = p.plan
""")

rep("""    pl = assess(p.pt, E, lp, sb)
    p.plan = pl
    apply_build(p)
    best, vals = choose_partner(p)
""", """    pl = replan(p)
    apply_build(p)
    best, vals = choose_partner(p)
""")

rep("""            p.plan = assess(p.pt, E, lp, sb)
            apply_build(p)
            snapshot(p.c, 'T%d' % E,""", """            replan(p)
            apply_build(p)
            snapshot(p.c, 'T%d' % E,""")

rep("""    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))
    p.plan = assess(p.pt, p.st['exp'], parry_level(p), sb_level(p))
    apply_build(p)
    return p.navigate(back)
""", """    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))
    replan(p)
    apply_build(p)
    return p.navigate(back)
""")

rep("""        learn_skills(p)
        st = p.hp()
        p.read_skills()
        p.plan = assess(p.pt, st['exp'], parry_level(p), sb_level(p))
        apply_build(p)
""", """        learn_skills(p)
        st = p.hp()
        p.read_skills()
        replan(p)
        apply_build(p)
""")

rep("""    E, lp, sb = p.st['exp'], parry_level(p), sb_level(p)
    p.plan = assess(p.pt, E, lp, sb)
    apply_build(p)
    log('starting: ' + describe(p.pt, p.plan, E, lp, sb)""", """    E, lp, sb = p.st['exp'], parry_level(p), sb_level(p)
    p.plan = replan(p)
    apply_build(p)
    log('starting: ' + describe(p.pt, p.plan, E, lp, sb)""")

rep("""        learn_skills(p)
        p.hp()
        p.read_skills()
        p.plan = assess(p.pt, p.st['exp'], parry_level(p), sb_level(p))
        apply_build(p)
""", """        learn_skills(p)
        p.hp()
        p.read_skills()
        replan(p)
        apply_build(p)
""")

if crlf:
    t = t.replace('\n', '\r\n')
open(p, 'w', encoding='utf-8', newline='').write(t)
import ast
ast.parse(t)
print('patched; remaining assess(p.pt calls:', t.count('assess(p.pt'))
