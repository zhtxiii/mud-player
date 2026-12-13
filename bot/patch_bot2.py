p = 'bot2.py'
s = open(p, encoding='utf-8').read()

# --- levels / plan / build ---
a = s[s.index("def levels(p):"):s.index("def learn(p, targets):")]
b = '''def levels(p):
    """(parry level, dodge level, spring-blade raw, parry raw, dodge raw)"""
    sk = p.skills
    sb = sk.get('spring-blade', (0, 0))[0]
    pr = sk.get('parry', (0, 0))[0]
    dg = sk.get('dodge', (0, 0))[0]
    return pr // 2 + sb, dg // 2, sb, pr, dg


def has_blade(p):
    t = p.cmd0('i', 2.0)
    p.has_blade = bool(re.search(r'\(Blade\)', t))
    p.inventory = [l.strip() for l in t.split(chr(10)) if l.strip() and l.strip() != '>']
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
    # raw split: spring-blade first (it counts for both parry and, with a blade, attack)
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
    log('quest: getting a blade (kill 汤掌柜 for silver, then buy from 兵器贩子)')
    for attempt in range(6):
        if not p.wait_healthy():
            return False
        if not p.navigate('福林酒楼'):
            return False
        p.cmd('kill tang', 3.0)
        t0 = time.time()
        while time.time() - t0 < 400:
            st = p.hp()
            if '死了' in p.cmd0('look', 2.0) or '尸体' in p.cmd0('look', 2.0):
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
        if has_blade(p):
            break
        if not p.navigate('兵器屋'):
            return False
        p.cmd('buy blade from weaponor', 3.0)
        if has_blade(p):
            log('quest: blade bought; inventory: %s' % p.inventory)
            snapshot(p.c, 'B1', '购得单刀（春风快意刀可用于刀法与招架）', extra_cmds=('i', 'enable'))
            return True
        log('quest: could not buy the blade; inventory: %s' % p.inventory)
        p.cmd('list', 2.0)
        return False
    return False


'''
s = s.replace(a, b)

# --- learn(): finish with apply_build ---
a = ("    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))\n    p.last_trip_exp = p.st['exp']\n"
     "    if p.skills.get('spring-blade', (0, 0))[0] >= 1:\n        p.cmd('enable parry spring-blade', 2.0)\n    p.cmd('wield sword', 2.0)\n    return p.navigate(back)\n")
b = ("    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))\n    p.last_trip_exp = p.st['exp']\n"
     "    apply_build(p)\n    return p.navigate(back)\n")
assert a in s; s = s.replace(a, b)

# --- next_skill: spring-blade, then parry, then dodge ---
a = s[s.index("def next_skill(cur, targets):"):s.index("def pick_band(p):")]
b = '''def next_skill(cur, targets):
    """Which skill to raise next: spring-blade (counts for parry and attack), then
    parry (half a level each), then dodge."""
    for s in ('spring-blade', 'parry', 'dodge'):
        if cur.get(s, (0, 0))[0] < targets.get(s, 0):
            return s
    return None


'''
s = s.replace(a, b)

# --- manage(): log pot, plan summary uses new keys ---
a = ("        log('plan exp=%d: rate~%.3f/hb lp=%d ld=%d k=%d -> learning %s' % (\n"
     "            st['exp'], pl['rate'], pl['lp'], pl['ld'], band.k, need))")
b = ("        log('plan exp=%d: rate~%.3f/hb pot~%.3f lp=%d ld=%d att=%s k=%d -> learning %s' % (\n"
     "            st['exp'], pl['rate'], pl['pot'], pl['lp'], pl['ld'], pl['att'], band.k, need))")
assert a in s; s = s.replace(a, b)
a = ("        log('plan exp=%d: rate~%.3f/hb lp=%d ld=%d k=%d (learning later: %s, pot=%d gin=%d)' % (\n"
     "            st['exp'], pl['rate'], pl['lp'], pl['ld'], band.k, need, st['pot'], st['gin']))")
b = ("        log('plan exp=%d: rate~%.3f/hb pot~%.3f lp=%d ld=%d att=%s k=%d (learning later: %s, pot=%d gin=%d)' % (\n"
     "            st['exp'], pl['rate'], pl['pot'], pl['lp'], pl['ld'], pl['att'], band.k, need, st['pot'], st['gin']))")
assert a in s; s = s.replace(a, b)
a = ("        log('plan exp=%d: rate~%.3f/hb lp=%d ld=%d k=%d (skills ok)' % (st['exp'], pl['rate'], pl['lp'], pl['ld'], band.k))")
b = ("        log('plan exp=%d: rate~%.3f/hb pot~%.3f lp=%d ld=%d att=%s k=%d (skills ok)' % (\n"
     "            st['exp'], pl['rate'], pl['pot'], pl['lp'], pl['ld'], pl['att'], band.k))")
assert a in s; s = s.replace(a, b)
a = ("    need = {s: w for s, w in pl['raw'].items() if p.skills.get(s, (0, 0))[0] < w}\n    if not need:")
b = ("    apply_build(p)\n    need = {s: w for s, w in pl['raw'].items() if p.skills.get(s, (0, 0))[0] < w}\n    if not need:")
assert a in s; s = s.replace(a, b)

# --- main: inventory/blade at startup; quest hook; apply_build instead of wield sword ---
a = ("    band = pick_band(p)\n    p.band = band\n    p.cmd('wield sword', 2.0)\n")
b = ("    band = pick_band(p)\n    p.band = band\n    has_blade(p)\n    apply_build(p)\n")
assert a in s; s = s.replace(a, b)
a = ("    if p.st['pot'] >= 12 and p.navigate(TEACHER[0]):\n        manage(p, force_learn=True)\n    if 'spring-blade' in p.skills:\n        p.cmd('enable parry spring-blade', 2.0)\n")
b = ("    if p.st['pot'] >= 12 and p.navigate(TEACHER[0]):\n        manage(p, force_learn=True)\n    apply_build(p)\n")
assert a in s; s = s.replace(a, b)
a = ("            if cycle % 15 == 0:\n                wr.writerow([time.strftime('%H:%M:%S'), st['exp'], st['pot'], st['kee'], st['eff_kee'], st['gin'], st['water']])\n                stats.flush()\n                manage(p)\n")
b = ("            if cycle % 15 == 0:\n                wr.writerow([time.strftime('%H:%M:%S'), st['exp'], st['pot'], st['kee'], st['eff_kee'], st['gin'], st['water']])\n                stats.flush()\n"
     "                if st['exp'] >= BLADE_AT and not getattr(p, 'has_blade', False):\n"
     "                    p.active = []\n"
     "                    if get_blade(p):\n"
     "                        p.read_skills()\n"
     "                        if not p.navigate(band.room):\n                            raise RuntimeError('cannot reach %s' % band.room)\n"
     "                manage(p)\n")
assert a in s; s = s.replace(a, b)

# --- startup: skip the teacher visit unless there is 
