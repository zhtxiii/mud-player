"""npc_candidates.py - rank sparring partners for the armed (parry-only) stance.

Read-only analysis of the mudlib sources (regex, no LPC execution).  For every NPC
that appears in a room reachable from 内书房2 without crossing a hazard room it
estimates, per copy and heartbeat:

    q      chance to attack us   = (cor + bellicosity/50) / (3 * our cps(30))
    defend = P(dodge) + (1 - P(dodge)) * P(parry)          (combatd.c do_attack)
    exp    = q * defend * 0.608   if our dodge power (exp/2) < the NPC's attack power
    kee    = q * (1 - defend) * damage * exp-cut(exp_npc)   (the cut of combatd.c)

and how many copies our kee regeneration (1 per heartbeat) can sustain.
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = os.path.join('C:' + os.sep, 'Users', 'project', 'mud', 'MUD-ES2', 'mudlib')
WEAPON_SKILLS = ('unarmed', 'sword', 'blade', 'dagger', 'hammer', 'staff', 'whip', 'fork', 'axe', 'throwing', 'club')


def rd(p):
    return open(p, encoding='utf-8', errors='replace').read()


def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    return re.sub(r'//[^\n]*', '', s)


def num(d, key, default=None):
    m = re.search(r'set\("%s",\s*(\d+)\)' % re.escape(key), d)
    return int(m.group(1)) if m else default


def power(L, exp, sen=100):
    """COMBAT_D->skill_power for max_sen = sen = 100."""
    if not L:
        return exp // 2
    return ((L * L * L) // 3 // 100) * sen + exp


def cut(base, victim_exp, attacker_exp):
    """Expected damage after `while random(victim_exp) > attacker_exp: dmg -= dmg/3`."""
    # exact expectation over the few cut stages
    total, prob, dmg, df = 0.0, 1.0, float(base), victim_exp
    while df > 0:
        pc = max(0.0, df - 1 - attacker_exp) / df        # P(random(df) > attacker_exp)
        total += prob * (1 - pc) * dmg
        prob *= pc
        dmg -= dmg // 3                                  # LPC integer division
        df //= 2
    return total + prob * dmg


def analyse_npc(path):
    d = strip_comments(rd(path))
    name = re.search(r'set_name\(\s*"([^"]+)"', d)
    if not name:
        return None
    ids = re.search(r'set_name\(\s*"[^"]+",\s*\(\s*"([^"]+)"', d)
    skills = dict((k, int(v)) for k, v in re.findall(r'set_skill\("([^"]+)",\s*(\d+)\)', d))
    mapped = dict(re.findall(r'map_skill\("([^"]+)",\s*"([^"]+)"', d))
    # wielded weapons
    wielded = re.findall(r'carry_object\("([^"]+)"\)\s*->\s*wield\(\)', d)
    for w in re.findall(r'(\w+)\s*=\s*carry_object\("([^"]+)"\);.*?%s->wield\(\)' % 'XX', d):
        wielded.append(w)
    wskill, wdmg = None, 0
    for w in wielded:
        wf = w if w.startswith('/') else '/' + os.path.relpath(os.path.dirname(path), ROOT).replace(os.sep, '/') + '/' + w
        wf = os.path.join(ROOT, wf.lstrip('/'))
        if os.path.exists(wf):
            wd = strip_comments(rd(wf))
            st = re.search(r'set\("skill_type",\s*"([^"]+)"', wd)
            wskill = st.group(1) if st else None
            dm = re.search(r'set\("weapon/damage",\s*(\d+)', wd) or re.search(r'set\("damage",\s*(\d+)', wd)
            wdmg = int(dm.group(1)) if dm else 0
    attack_skill = wskill or 'unarmed'

    def lvl(sk):
        return skills.get(sk, 0) // 2 + skills.get(mapped.get(sk, ''), 0)

    exp = num(d, 'combat_exp', 0)
    str_ = num(d, "str", 20) or 20
    cor = num(d, 'cor', 20) or 20
    cps = num(d, 'cps', 20) or 20
    age = num(d, 'age', 30) or 30
    kee = num(d, 'max_kee')
    if kee is None:
        kee = (100 + (age - 14) * 20) if age <= 20 else 220
        kee += (num(d, 'max_force', 0) or 0) // 4
    apply_dmg = num(d, 'apply/damage', 0) or 0
    if wskill:
        base = wdmg * 0.75
    else:
        base = apply_dmg * 0.75
    dmg = base + str_ * 0.75
    ap = power(lvl(attack_skill) + (num(d, 'apply/attack', 0) or 0), exp)
    dp = power(lvl('dodge') + (num(d, 'apply/dodge', 0) or 0), exp)
    pp = power(lvl('parry'), exp) if wskill else power(lvl('unarmed'), exp)
    att = (re.search(r'set\("attitude",\s*"([^"]+)"', d) or [None, 'peaceful'])[1]
    bell = num(d, 'bellicosity', 0) or 0
    q = min(1.0, (cor + bell / 50.0) / 90.0)
    return dict(file=os.path.relpath(path, ROOT).replace(os.sep, '/'), name=name.group(1),
                ids=ids.group(1) if ids else '', exp=exp, ap=ap, dp=dp, pp=pp, dmg=dmg, kee=kee,
                cor=cor, cps=cps, att=att, q=q, skills=skills, mapped=mapped, weapon=wskill)


def rooms_with_npcs():
    """room title -> list of (npc path, count)"""
    out = {}
    for dp, dn, fn in os.walk(ROOT):
        for f in fn:
            if not f.endswith('.c'):
                continue
            p = os.path.join(dp, f)
            try:
                d = strip_comments(rd(p))
            except OSError:
                continue
            if 'set("objects"' not in d:
                continue
            m = re.search(r'set\(\s*"objects"\s*,\s*\(\[(.*?)\]\)', d, re.S)
            if not m:
                continue
            title = re.search(r'set\(\s*"short"\s*,\s*"([^"]+)"', d)
            if not title:
                continue
            rel = os.path.relpath(p, ROOT).replace(os.sep, '/')
            base = os.path.dirname(rel)
            for raw, sub, n in re.findall(r'(__DIR__\s*"([^"]+)"|"/d/[^"]+"|"/u/[^"]+"|"/kungfu/[^"]+")\s*:\s*(\d+)', m.group(1)):
                npath = (base + '/' + sub) if raw.startswith('__DIR__') else raw.strip('"').lstrip('/')
                out.setdefault(title.group(1), []).append((npath.lower(), int(n)))
    return out


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bot2
    E = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    lp = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    world = bot2.Player2()
    D = E // 2
    PP = 2 * power(lp, E)
    rows = []
    for title, lst in rooms_with_npcs().items():
        route = world.route('内书房2', title)
        if not route or any(step[1] in bot2.HAZARD for step in route):
            continue
        seen = {}
        for npath, n in lst:
            seen[npath] = seen.get(npath, 0) + n
        for npath, n in seen.items():
            full = os.path.join(ROOT, *npath.lstrip('/').split('/'))
            if not npath.endswith('.c'):
                full += '.c'
            if not os.path.exists(full):
                continue
            info = analyse_npc(full)
            if not info:
                continue
            info.update(room=title, count=n, dist=len(route))
            rows.append(info)
    res = []
    for i in rows:
        if i['att'] == 'friendly':
            continue
        pd_ = D / float(D + i['ap'])
        ppar = PP / float(PP + i['ap']) if PP else 0.0
        defend = pd_ + (1 - pd_) * ppar
        dmg = cut(i['dmg'], E, i['exp'])
        e_pc = i['q'] * defend * 0.608 if D < i['ap'] else 0.0
        k_pc = i['q'] * (1 - defend) * dmg
        k_sus = (1.0 / k_pc) if k_pc > 0 else 99.0
        K = min(i['count'], k_sus)
        res.append((e_pc * K, i, e_pc, k_pc, defend, dmg, K))
    res.sort(key=lambda r: -r[0])
    print('E=%d lp=%d  (our dodge power D=%d, armed parry power PP=%d)' % (E, lp, D, PP))
    print('%-6s %-8s %-10s %-22s %-26s %5s %6s %6s %5s %5s %6s %6s %5s %4s %3s %s' % (
        'rate', 'exp/hb', 'kee/hb', 'npc', 'room', 'n', 'npcExp', 'ap', 'def%', 'dmg', 'q', 'Ksus', 'cor', 'cps', 'dst', 'skills'))
    for rate, i, e_pc, k_pc, defend, dmg, K in res[:45]:
        print('%-6.3f %-8.3f %-10.2f %-10s %-12s %2d x%2d %6d %5d %5.1f %5.1f %6.2f %6.1f %5d %4d %3s %s%s' % (
            rate, e_pc, k_pc, i['name'], i['room'], 1, i['count'], i['exp'], i['ap'], defend * 100, dmg, i['q'], K, i['cor'], i['cps'], i['dist'],
            ','.join('%s%d%s' % (k, v, ('>' + i['mapped'][k]) if k in i['mapped'] else '') for k, v in sorted(i['skills'].items()))[:60],
            ' ' + i['att'] if i['att'] != 'peaceful' else ''))


if __name__ == '__main__':
    main()
