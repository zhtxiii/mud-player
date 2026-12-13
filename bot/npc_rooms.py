"""npc_rooms.py - per-room estimate of the armed-stance exp rate.

For a given combat experience E and effective parry level lp it prints, for every
room reachable from 内书房2 without crossing a hazard room, the exp per heartbeat we
can expect in the armed (parry only) stance, both sparring normally and using the
'busy' rule of COMBAT_D->fight():  while we are busy the partner attacks every
heartbeat (instead of with q = cor / (3 * cps)) but our dodge and parry power are
divided by 3 and we regenerate no kee.

Usage: python -I npc_rooms.py E lp [top]
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import npc_candidates as nc
import bot2

REGEN = 1.05              # kee per heartbeat: 10 every 5 + rnd(10) heartbeats
WIN = 0.608               # P(exp for a defended attack): rnd(100 + 30) > 50


def weapon_of(path, d):
    """(skill_type, damage) of the first weapon the NPC wields right away."""
    for w in re.findall(r'carry_object\(\s*(?:__DIR__\s*)?"([^"]+)"\s*\)\s*->\s*wield\(\)', d):
        if w.startswith('/'):
            wf = os.path.join(nc.ROOT, *w.lstrip('/').split('/'))
        else:
            wf = os.path.join(os.path.dirname(path), *w.split('/'))
        if not wf.endswith('.c'):
            wf += '.c'
        if not os.path.exists(wf):
            continue
        wd = nc.strip_comments(nc.rd(wf))
        skill, damage = None, 0
        m = re.search(r'set\(\s*"skill_type"\s*,\s*"([^"]+)"', wd)
        if m:
            skill = m.group(1)
        m = re.search(r'set\(\s*"weapon_prop/damage"\s*,\s*(\d+)', wd)
        if m:
            damage = int(m.group(1))
        m = re.search(r'init_(\w+)\(\s*(\d+)', wd)          # std/weapon: init_<type>(damage)
        if m:
            skill = skill or m.group(1)
            damage = damage or int(m.group(2))
        if skill:
            return (skill, damage)
    return (None, 0)


def rooms():
    out = {}
    for dp, dn, fn in os.walk(nc.ROOT):
        for f in fn:
            if not f.endswith('.c'):
                continue
            p = os.path.join(dp, f)
            try:
                d = nc.strip_comments(nc.rd(p))
            except OSError:
                continue
            if 'set("objects"' not in d:
                continue
            m = re.search(r'set\(\s*"objects"\s*,\s*\(\[(.*?)\]\)', d, re.S)
            title = re.search(r'set\(\s*"short"\s*,\s*"([^"]+)"', d)
            if not m or not title:
                continue
            rel = os.path.relpath(p, nc.ROOT).replace(os.sep, '/')
            base = os.path.dirname(rel)
            lst = []
            for raw, sub, n in re.findall(r'(__DIR__\s*"([^"]+)"|"/d/[^"]+"|"/u/[^"]+"|"/kungfu/[^"]+")\s*:\s*(\d+)', m.group(1)):
                npath = (base + '/' + sub) if raw.startswith('__DIR__') else raw.strip('"').lstrip('/')
                lst.append((npath.lower(), int(n)))
            out[title.group(1)] = dict(file=rel, npcs=lst, no_fight=bool(re.search(r'set\(\s*"no_fight"\s*,\s*"1"', d)))
    return out


def npc(full):
    info = nc.analyse_npc(full)
    if not info:
        return None
    d = nc.strip_comments(nc.rd(full))
    wskill, wdmg = weapon_of(full, d)
    if wskill:
        skills, mapped = info['skills'], info['mapped']

        def lvl(sk):
            return skills.get(sk, 0) // 2 + skills.get(mapped.get(sk, ''), 0)

        info['ap'] = nc.power(lvl(wskill), info['exp'])
        info['pp'] = nc.power(lvl('parry'), info['exp'])
        str_ = nc.num(d, 'str', 20) or 20
        info['str'] = str_
        info['dmg'] = wdmg * 0.75 + str_ * 0.75        # wield adds the weapon's damage to apply/damage
    else:
        info['str'] = nc.num(d, 'str', 20) or 20
    return info


def main():
    E = int(sys.argv[1]); lp = int(sys.argv[2]); top = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    world = bot2.Player2()
    D = E // 2
    PP = 2 * nc.power(lp, E)
    rows = []
    cache = {}
    for title, r in rooms().items():
        route = world.route('内书房2', title)
        if route is None or any(step[1] in bot2.HAZARD for step in route):
            continue
        seen = {}
        for npath, n in r['npcs']:
            seen[npath] = seen.get(npath, 0) + n
        items = []
        for npath, n in seen.items():
            full = os.path.join(nc.ROOT, *npath.lstrip('/').split('/'))
            if not npath.endswith('.c'):
                full += '.c'
            if not os.path.exists(full):
                continue
            if full not in cache:
                cache[full] = npc(full)
            i = cache[full]
            if not i:
                continue
            armed = bool(i['weapon'])
            pp_our = PP // 2 if armed else PP           # parry is doubled only against bare-handed attackers
            pd_n = D / float(D + i['ap']); ppar_n = pp_our / float(pp_our + i['ap'])
            D3, P3 = max(D // 3, 1), max(pp_our // 3, 1)
            pd_b = D3 / float(D3 + i['ap']); ppar_b = P3 / float(P3 + i['ap'])
            def_n = pd_n + (1 - pd_n) * ppar_n
            def_b = pd_b + (1 - pd_b) * ppar_b
            dmg = nc.cut(i['dmg'], E, i['exp'])
            ok = D < i['ap'] and i['att'] != 'friendly' and not r['no_fight']
            e_n = i['q'] * def_n * WIN if ok else 0.0
            k_n = i['q'] * (1 - def_n) * dmg
            e_b = def_b * WIN if ok else 0.0
            k_b = (1 - def_b) * dmg
            items.append(dict(i, n=n, def_n=def_n, def_b=def_b, dmg=dmg, e_n=e_n, k_n=k_n, e_b=e_b, k_b=k_b,
                              eff=(e_n / k_n) if k_n > 0 else 99, armed=armed))
        items.sort(key=lambda it: -it['eff'])
        budget, e_norm, k_norm, used = REGEN, 0.0, 0.0, []
        for it in items:
            if it['e_n'] <= 0 or it['k_n'] <= 0:
                continue
            k = min(it['n'], budget / it['k_n'])
            budget -= k * it['k_n']
            e_norm += k * it['e_n']
            k_norm += k * it['k_n']
            used.append('%s x%.1f' % (it['name'], k))
        e_busy = k_busy = 0.0
        for it, u in zip(items, used):
            k = float(u.split('x')[1])
            e_busy += k * it['e_b']
            k_busy += k * it['k_b']
        f = 0.0
        if e_busy > 0 and k_busy > 0:
            f = max(0.0, min(1.0, (REGEN - k_norm) / (k_busy + REGEN - k_norm)))
        rate = f * e_busy + (1 - f) * e_norm
        if rate > 0:
            rows.append((rate, title, len(route), used, items, f, e_norm))
    rows.sort(key=lambda r: -r[0])
    print('E=%d lp=%d  D=%d PP=%d   (rate with busy share f; normal-only rate in brackets)' % (E, lp, D, PP))
    for rate, title, dist, used, items, f, e_norm in rows[:top]:
        print('%6.3f/hb f=%.2f [norm %.3f]  %-10s dist %2d  %s' % (rate, f, e_norm, title, dist, ', '.join(used)))
        for it in items:
            print('        %-8s x%d exp=%-6d ap=%-6d def n=%.2f b=%.2f dmg=%4.1f q=%.2f %s%s | %s' % (
                it['name'], it['n'], it['exp'], it['ap'], it['def_n'], it['def_b'], it['dmg'], it['q'],
                it['att'][:7], ' ARMED' if it['armed'] else '',
                ','.join('%s%d%s' % (k, v, ('>' + it['mapped'][k]) if k in it['mapped'] else '') for k, v in sorted(it['skills'].items()))[:60]))


if __name__ == '__main__':
    main()
