# -*- coding: utf-8 -*-
"""One-off patch 3: correct NPC powers, no dodge, band choice by simulator, blade quest earlier."""
p = 'bot2.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)

# 1. bands with corrected powers (skill-less NPCs have attack/dodge power = exp/2)
a = s[s.index("BANDS = ["):s.index("TEACHER = (")]
b = '''# Sparring partners, in order of strength.  Powers follow COMBAT_D->skill_power exactly:
# a skill-less NPC has attack, dodge and parry power = combat_exp / 2.
BANDS = [
    Band('福林酒楼2', 'servant', 3, 500,
         sim.NPC('jiading', 250, 250, 250, 500, 15, 0.19, 0.45, 3)),
    Band('内书房2', 'girl', 1, 2000,
         sim.NPC('binyi', 1000, 1300, 1000, 1000, 15, 0.22, 0.6, 1, kee=220)),
    Band('棺材铺', 'waiter', 8, 10 ** 9,
         sim.NPC('huoji', 10000, 15200, 10000, 1000, 22, 0.39, 0.6, 8, kee=1000)),
]
'''
s = s.replace(a, b)

# 2. blade quest earlier
a = "BLADE_AT = 750                # exp at which we can beat 汤掌柜 and buy a real blade"
b = "BLADE_AT = 300                # exp at which we can beat 汤掌柜 (exp 1000, power 250) and buy a real blade"
assert a in s, 'blade_at'
s = s.replace(a, b)

# 3. make_plan: no dodge (any dodge level below 7 doubles our dodge power for nothing and
#    voids the 'dodge power < partner attack power' condition against weak partners).
a = ("    best = sim.search(E, band.npc_sim, 'blade', lo=(0, lp0, ld0), atts=atts, hbs=1500, lam=lam)" + NL +
     "    val, e, pot, att, lp, ld, k = best[0]" + NL +
     "    lp = max(lp, lp0)" + NL +
     "    ld = max(ld, ld0)" + NL)
b = ("    # dodge is deliberately kept at level 0: dodge power is exp/2 then, which keeps" + NL +
     "    # 'dodge power < partner attack power' true for much longer." + NL +
     "    ld = 0" + NL +
     "    best = sim.search(E, band.npc_sim, 'blade', lo=(0, lp0, 0), atts=atts, hbs=1500, lam=lam)" + NL +
     "    val, e, pot, att, lp, ld_, k = best[0]" + NL +
     "    lp = max(lp, lp0)" + NL)
assert a in s, 'make_plan'
s = s.replace(a, b)
a = "def make_plan(p, band, lam=0.8):"
b = ("def make_plan(p, band, lam=None):" + NL +
     "    if lam is None:                      # value of 1 potential point in exp" + NL +
     "        lam = 2.0 if p.st['exp'] < 3000 else 0.3")
assert a in s, 'lam'
s = s.replace(a, b)
a = "                raw={'spring-blade': sb_raw, 'parry': par_raw, 'dodge': max(dg0, 2 * ld)})"
b = "                raw={'spring-blade': sb_raw, 'parry': par_raw, 'dodge': 0})"
assert a in s, 'raw'
s = s.replace(a, b)

# 4. band choice by simulator
a = s[s.index("def pick_band(p):"):s.index("def join_agency(p):")]
b = '''def pick_band(p, compare=False):
    """The best sparring room for our current exp and skills (simulator's verdict)."""
    E = p.st['exp']
    cands = [b for b in BANDS if E < b.max_exp] or [BANDS[-1]]
    if not compare or len(cands) == 1:
        return cands[0] if not compare or p.band not in cands else p.band
    best, best_rate = p.band, -1.0
    for b in cands:
        try:
            r = make_plan(p, b)['rate']
        except Exception as e:                  # keep going with the other candidates
            log('plan for %s failed: %s' % (b.room, e))
            continue
        log('candidate %-8s rate~%.3f/hb' % (b.room, r))
        if r > best_rate:
            best, best_rate = b, r
    return best


'''
s = s.replace(a, b)
a = ("                if st['exp'] >= band.max_exp:             # time for the next sparring partner" + NL +
     "                    band = pick_band(p)" + NL)
b = ("                if st['exp'] >= band.max_exp or cycle % 600 == 0:   # (re)pick the sparring room" + NL +
     "                    nb = pick_band(p, compare=True)" + NL +
     "                    if nb is not band and make_plan(p, nb)['rate'] > make_plan(p, band)['rate'] * 1.2:" + NL +
     "                        band = nb" + NL +
     "                    else:" + NL +
     "                        band = p.band" + NL +
     "                if band is not p.band:")
assert a in s, 'band switch'
s = s.replace(a, b)

# 5. abandon dodge at startup
a = "    has_blade(p)" + NL + "    log('inventory: %s (blade=%s)' % (p.inventory, p.has_blade))" + NL
b = ("    has_blade(p)" + NL + "    log('inventory: %s (blade=%s)' % (p.inventory, p.has_blade))" + NL +
     "    if 'dodge' in p.skills:                 # see make_plan: dodge must stay at level 0" + NL +
     "        log('abandon dodge -> %r' % p.cmd('abandon dodge', 2.0).strip()[-40:])" + NL +
     "        p.read_skills()" + NL)
assert a in s, 'abandon'
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
