# -*- coding: utf-8 -*-
"""One-off patch 4: two stances (unarmed with working attacks / armed with double
parry but no attacks), simulator picks the stance; learning order per phase."""
p = 'bot2.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)

# (1) levels / plan / build
i0 = s.index("def levels(p):")
i1 = s.index("def refill_water(p):")
new_block = '''def levels(p):
    """raw levels: (unarmed, liuh-ken, parry, spring-blade)"""
    sk = p.skills
    return (sk.get('unarmed', (0, 0))[0], sk.get('liuh-ken', (0, 0))[0],
            sk.get('parry', (0, 0))[0], sk.get('spring-blade', (0, 0))[0])


BLADE_RE = re.compile(r'[(]Blade[)]')


def has_blade(p):
    t = p.cmd0('i', 2.0)
    p.has_blade = bool(BLADE_RE.search(t))
    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return p.has_blade


# A real blade is pointless in this mudlib: holding any standard weapon makes our
# attacks void (the weapon daemon returns no action), so the free bamboo sword is all
# we need for the double parry.  The blade-quest hook below therefore never fires.
BLADE_AT = 10 ** 9
TARGET = 10000                # stop once combat experience reaches this
# rooms with free water (feature/liquid.c: `fill <container>` needs resource/water)
WATER_ROOMS = ('南门广场', '小花池')
MAP_LK_AT = 1300              # exp from which liuh-ken is enabled as unarmed attack
LA_TOP = 33                   # unarmed level with the best hit / potential rate in the coffin shop


def learn_targets(E, u, k, pr, sb):
    """Raw skill levels to aim for.

    Below MAP_LK_AT only liuh-ken is learned and it is *not* enabled: our bare
    attack power is then just combat_exp, low enough to 'out-skill' the latemoon
    maid, which is the only partner that gives potential at this stage.
    Afterwards unarmed + liuh-ken come first (potential income), then spring-blade
    and parry (armed parry power).
    """
    cap = sim.cap_raw(E)
    if E < MAP_LK_AT:
        return {'liuh-ken': cap}
    la_t = min(LA_TOP, cap // 2 + cap)
    u_t = min(cap, int(round(0.526 * la_t)))
    k_t = min(cap, la_t - u_t // 2)
    return {'liuh-ken': k_t, 'unarmed': u_t, 'spring-blade': cap, 'parry': cap}


def make_plan(p, band, lam=None):
    """Simulator verdict: stance, number of bouts and skill targets at this exp.

    stance 'U' (unarmed): attacks work (exp + potential per landed hit), parry x1.
    stance 'A' (armed with the bamboo sword): parry x2 against unarmed partners,
    but no attacks at all.
    value = exp per heartbeat + lam * potential per heartbeat.
    """
    E = p.st['exp']
    if lam is None:
        lam = 2.5 if E < 3000 else 0.3
    u, k, pr, sb = levels(p)
    lp = pr // 2 + sb
    cands = []
    for map_lk in (False, True):
        if map_lk and (k < 1 or E < MAP_LK_AT):
            continue
        la = u // 2 + (k if map_lk else 0)
        val, e, pot, att, par, ld, kk = sim.search(E, band.npc_sim, 'unarmed', lo=(la, la, 0), atts=(la,),
                                                    hbs=1500, lam=lam, lds=(0,))[0]
        cands.append(dict(mode='U', map_lk=map_lk, val=val, rate=e, pot=pot, k=max(1, kk), la=la, lp=lp))
    val, e, pot, att, par, ld, kk = sim.search(E, band.npc_sim, 'blade', lo=(0, lp, 0), atts=(0,), hbs=1500,
                                                lam=lam, lds=(0,), no_attack=True)[0]
    cands.append(dict(mode='A', val=val, rate=e, pot=pot, k=max(1, kk), la=u // 2 + k, lp=lp))
    cands.sort(key=lambda c: -c['val'])
    pl = cands[0]
    pl['others'] = ' '.join('%s%s:%.3f+%.3f' % (c['mode'], '+lk' if c.get('map_lk') else '', c['rate'], c['pot'])
                            for c in cands)
    pl['raw'] = learn_targets(E, u, k, pr, sb)
    return pl


def apply_build(p):
    """Equip / map skills for the planned stance."""
    pl = getattr(p, 'plan', None)
    if pl and pl['mode'] == 'A' and pl['lp'] >= 1:
        p.cmd('wield sword', 2.0)
        if p.skills.get('spring-blade', (0, 0))[0] >= 1:
            p.cmd('enable parry spring-blade', 2.0)
    else:
        p.cmd('unwield sword', 2.0)
        if pl and pl.get('map_lk') and p.skills.get('liuh-ken', (0, 0))[0] >= 1:
            p.cmd('enable unarmed liuh-ken', 2.0)
        else:
            p.cmd('enable unarmed none', 2.0)


'''
s = s[:i0] + new_block + s[i1:]

# (2) next_skill
i0 = s.index("def next_skill(cur, targets):")
i1 = s.index("def pick_band(p, compare=False):")
s = s[:i0] + '''def next_skill(p, targets):
    """Which skill to raise next, following learn_targets()."""
    cur = p.skills
    g = lambda sk: cur.get(sk, (0, 0))[0]
    if p.st['exp'] < MAP_LK_AT:
        return 'liuh-ken' if g('liuh-ken') < targets.get('liuh-ken', 0) else None
    # unarmed / liuh-ken: keep liuh-ken at about 1.41 x unarmed (cheapest mix per level)
    if g('liuh-ken') < targets.get('liuh-ken', 0) and g('liuh-ken') <= round(1.414 * g('unarmed')):
        return 'liuh-ken'
    if g('unarmed') < targets.get('unarmed', 0):
        return 'unarmed'
    if g('liuh-ken') < targets.get('liuh-ken', 0):
        return 'liuh-ken'
    for sk in ('spring-blade', 'parry'):
        if g(sk) < targets.get(sk, 0):
            return sk
    return None


''' + s[i1:]

# (3) learn(): call signature
a = "        todo = next_skill(cur, targets)"
assert a in s, 'learn next_skill'
s = s.replace(a, "        todo = next_skill(p, targets)")

# (4) pick_band compares by value
a = "            r = make_plan(p, b)['rate']"
assert a in s, 'pick_band rate'
s = s.replace(a, "            r = make_plan(p, b)['val']")
a = "                    if nb is not band and make_plan(p, nb)['rate'] > make_plan(p, band)['rate'] * 1.2:"
assert a in s, 'switch cond'
s = s.replace(a, "                    if nb is not band and make_plan(p, nb)['val'] > make_plan(p, band)['val'] * 1.2:")

# (5) manage()
i0 = s.index("def manage(p, force_learn=False):")
i1 = s.index("def main():")
s = s[:i0] + '''def manage(p, force_learn=False):
    st = p.hp()
    band = p.band
    pl = make_plan(p, band)
    p.plan = pl
    band.k = min(pl['k'], band.count)
    apply_build(p)
    desc = '%s%s rate~%.3f pot~%.3f la=%d lp=%d k=%d [%s]' % (
        pl['mode'], '+lk' if pl.get('map_lk') else '', pl['rate'], pl['pot'], pl['la'], pl['lp'], band.k, pl['others'])
    need = {sk: w for sk, w in pl['raw'].items() if p.skills.get(sk, (0, 0))[0] < w}
    if not need:
        log('plan exp=%d: %s (skills ok)' % (st['exp'], desc))
        return
    # Learning is limited by gin (11 per lesson, ~1 per second back) and by potential
    # (1 per landed hit, at most 100 stored), so lessons are taken in batches whenever
    # both are available.  Never sit idle waiting for either.
    due = (force_learn or st['pot'] >= 97 or (st['pot'] >= 12 and st['gin'] >= 86))
    if due:
        log('plan exp=%d: %s -> learning %s' % (st['exp'], desc, need))
        learn(p, pl['raw'])
        p.hp()
    else:
        log('plan exp=%d: %s (learning later: %s, pot=%d gin=%d)' % (st['exp'], desc, need, st['pot'], st['gin']))


''' + s[i1:]
open(p, 'w', encoding='utf-8').write(s)
print('patched')
