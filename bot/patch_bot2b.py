# -*- coding: utf-8 -*-
"""One-off patch: blade quest, attack mode and learning order for bot2.py."""
p = 'bot2.py'
s = open(p, encoding='utf-8').read()
BS = chr(92)          # backslash
NL = chr(10)

# --- levels / plan / build / quest ---
a = s[s.index("def levels(p):"):s.index("def learn(p, targets):")]
b = '''def levels(p):
    """(parry level, dodge level, spring-blade raw, parry raw, dodge raw)"""
    sk = p.skills
    sb = sk.get('spring-blade', (0, 0))[0]
    pr = sk.get('parry', (0, 0))[0]
    dg = sk.get('dodge', (0, 0))[0]
    return pr // 2 + sb, dg // 2, sb, pr, dg


BLADE_RE = re.compile(r'[(]Blade[)]')


def has_blade(p):
    t = p.cmd0('i', 2.0)
    p.has_blade = bool(BLADE_RE.search(t))
    p.inventory = [l.strip() for l in t.split(NL) if l.strip() and l.strip() != '>']
    return p.has_blade


BLADE_AT = 750                # exp at which we can beat 汤掌柜 and buy a real blade


def make_plan(p, band, lam=0.8):
    """Ask the simulator for skill levels, attack mode and number of bouts at this exp."""
    E = p.st['exp']
    lp0, ld0, sb0, pr0, dg0 = levels(p)
    cap = sim.cap_raw(E)
    atts = (0, sb0) if getattr(p, 'has_blade', False) else (0,)
    best = sim.search(E, band.npc_sim, 'blade', lo=(0, lp0, ld0), atts=atts, hbs=1500, lam=lam)
    val, e, pot, att, lp, ld, k = best[0]
    lp = max(lp, lp0)
    ld = max(ld, ld0)
    # raw split: spring-blade first (it counts for parry and, with a blade, attack)
    sb_raw = min(cap, lp)
    par_raw = max(pr0, min(cap, 2 * (lp - sb_raw)))
    return dict(rate=e, pot=pot, att=att, lp=lp, ld=ld, k=max(1, k),
                raw={'spring-blade': sb_raw, 'parry': par_raw, 'dodge': max(dg0, 2 * ld)})


def apply_build(p):
    """Hold the blade (double parry) and map spring-blade the way the plan wants."""
    if getattr(p, 'has_blade', False):
        p.cmd('wield blade', 2.0)
        p.cmd('enable parry spring-blade', 2.0)
        if getattr(p, 'plan', None) and p.plan['att'] > 0:
            p.cmd('enable blade spring-blade', 2.0)
        else:
            p.cmd('enable blade none', 2.0)
    else:
        p.cmd('wield sword', 2.0)
        if p.skills.get('spring-blade', (0, 0))[0] >= 1:
            p.cmd('enable parry spring-blade', 2.0)


def get_blade(p):
    """Earn the 500 coins for a real blade the ordinary way: defeat 汤掌柜 (exp 1000,
    carries 15 silver) in the inn and buy 单刀 from the weapon dealer."""
    if getattr(p, 'has_blade', False):
        return True
    log('quest: getting a blade (defeat 汤掌柜 for his silver, then buy from 兵器贩子)')
    for attempt in range(6):
        if not p.wait_healthy():
            return False
        if not p.navigate('福林酒楼'):
            return False
        p.cmd('kill tang', 3.0)
        t0 = time.time()
        while time.time() - t0 < 400:
            st = p.hp()
            lt = p.cmd0('look', 2.0)
            if '尸体' in lt:
                break
            if st['kee'] * 100 < 45 * st['eff_kee']:       # too rough: leave and come back
                log('quest: kee low (%d), retreating' % st['kee'])
                p.go('up')
                time.sleep(20)
                break
            time.sleep(1.0)
        else:
            log('quest: fight timed out')
            p.go('up')
            return False
        for cmd in ('get silver from corpse', 'get all from corpse', 'get silver'):
            p.cmd(cmd, 2.0)
        if not p.navigate('兵器屋'):
            return False
        p.cmd('buy blade from weaponor', 3.0)
        if has_blade(p):
            log('quest: blade bought; inventory: %s' % p.inventory)
            snapshot(p.c, 'B1', '购得单刀（春风快意刀可用于刀法与招架）', extra_cmds=('i', 'enable'))
            return True
        log('quest: could not buy the blade; inventory: %s' % p.inventory)
        return False
    return False


'''
s = s.replace(a, b)

# --- learn(): finish with apply_build ---
i0 = s.index("    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))")
i1 = s.index("    return p.navigate(back)", i0)
s = s[:i0] + ("    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))" + NL +
              "    apply_build(p)" + NL) + s[i1:]

# --- next_skill: spring-blade, then parry, then dodge ---
a = s[s.index("def next_skill(cur, targets):"):s.index("def pick_band(p):")]
b = '''def next_skill(cur, targets):
    """Which skill to raise next: spring-blade (counts for parry and attack), then
    parry (half a level each), then dodge."""
    for sk in ('spring-blade', 'parry', 'dodge'):
        if cur.get(sk, (0, 0))[0] < targets.get(sk, 0):
            return sk
    return None


'''
s = s.replace(a, b)

# --- manage(): apply build, log with the new keys ---
a = "    need = {s: w for s, w in pl['raw'].items() if p.skills.get(s, (0, 0))[0] < w}" + NL + "    if not need:"
b = "    apply_build(p)" + NL + "    need = {s: w for s, w in pl['raw'].items() if p.skills.get(s, (0, 0))[0] < w}" + NL + "    if not need:"
assert a in s, 'manage need'
s = s.replace(a, b)
i0 = s.index("def manage(p, force_learn=False):")
i1 = s.index("def main():")
mid = s[i0:i1]
mid2 = mid.replace("lp=%d ld=%d k=%d", "pot~%.3f lp=%d ld=%d att=%s k=%d")
mid2 = mid2.replace("pl['rate'], pl['lp'], pl['ld'], band.k", "pl['rate'], pl['pot'], pl['lp'], pl['ld'], pl['att'], band.k")
assert mid2 != mid
s = s[:i0] + mid2 + s[i1:]

# --- main ---
a = "    band = pick_band(p)" + NL + "    p.band = band" + NL + "    p.cmd('wield sword', 2.0)" + NL
b = "    band = pick_band(p)" + NL + "    p.band = band" + NL + "    has_blade(p)" + NL + "    apply_build(p)" + NL
assert a in s, 'main band'
s = s.replace(a, b)
a = ("    # learn first (we start in the escort agency), then walk to the sparring room" + NL +
     "    if not p.navigate(TEACHER[0]):" + NL + "        return" + NL + "    manage(p, force_learn=True)" + NL +
     "    if 'spring-blade' in p.skills:" + NL + "        p.cmd('enable parry spring-blade', 2.0)" + NL)
b = ("    # learn first if there is something to learn, then walk to the sparring room" + NL +
     "    if p.st['pot'] >= 12 and p.navigate(TEACHER[0]):" + NL + "        manage(p, force_learn=True)" + NL +
     "    apply_build(p)" + NL)
assert a in s, 'main learn'
s = s.replace(a, b)
a = ("                stats.flush()" + NL + "                manage(p)" + NL)
b = ("                stats.flush()" + NL +
     "                if st['exp'] >= BLADE_AT and not getattr(p, 'has_blade', False):" + NL +
     "                    p.active = []" + NL +
     "                    if get_blade(p):" + NL +
     "                        p.read_skills()" + NL +
     "                        if not p.navigate(band.room):" + NL +
     "                            raise RuntimeError('cannot reach %s' % band.room)" + NL +
     "                manage(p)" + NL)
assert a in s, 'main manage'
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('bot2 patched')
