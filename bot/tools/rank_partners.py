#!/usr/bin/env python3
"""rank_partners.py - which NPCs would pay most as bout partners / prey at a given state of ours.

    python3 -I bot/tools/rank_partners.py <npc_survey.txt> --exp 23000 --dodge 12 --parry 30 --F 37
                                      [--force 61] [--min 300] [--prey] [--armor 46] [--top 40]

The table is the output of npc_survey.py (`--all`).  The numbers follow the model of tx_run.py
(_plan / defence / dmg_mult) and combatd.c do_attack:
  * one of his blows we dodge or parry: +1 exp with 59 % while HIS attack power A is above our
    dodge power (exp + (dodge/2)^3/3); parry power (with a weapon in hand) exp + ((parry/2 + F)^3/3),
    doubled against bare hands;
  * `fight`: a bout ends when one of his blows lands (it costs its damage in kee); every copy in
    the room is a bout of its own, and nothing in the mudlib caps how many may hit us at once
    (feature/attack.c: fight_ob appends; only the one WE attack is drawn from the first four);
  * `kill`: nothing ends; every landed blow also wounds when its damage is above our armor.
His blows a second: (cor + bellicosity 0) / (3 * cps).  A blow: (bonus + random(bonus)) / 2 with
bonus = str (+ force/20 + force_factor - our force/25 when a force art is mapped) (+ the weapon's
damage).  What an unarmed art's actions add (damage / force percentages, hit_ob) is NOT read here:
read the art of anything that ranks high.
"""
import re
import sys


def cube(level):
    return level ** 3 // 3 // 100 * 100 if level > 0 else 0


def dmg_mult(E, e):
    r, p, cur, df = 0.0, 1.0, 1.0, max(E, 1)
    while True:
        pk = max(0.0, df - e - 1) / df
        r += p * (1 - pk) * cur
        if pk <= 0:
            return r
        p, cur, df = p * pk, cur * 2 / 3, df // 2


def load(path):
    L = open(path, encoding='utf-8', errors='replace').read().split('\n')
    head = re.compile(r'^(.*?) (\S+\.c)\s+exp=(\d+)\s+cor=(\d+)\s+cps=(\d+)\s+str=(\d+)\s+A=(\d+)\s+dp=(\d+)\s+pp=(\d+)'
                      r'\s+lv=\(([^)]*)\)\s+att=(\S+)\s+wpn=(\S+)$')
    out = []
    for i, l in enumerate(L):
        if not l.startswith('           skills=') or i == 0:
            continue
        m = head.match(L[i - 1].rstrip('\n'))
        if not m:
            continue
        rooms = [(r, int(n), bool(u)) for r, n, u in re.findall(r'(.+?) x(\d+)(\(未通\))?(?=; |$)', l.split('rooms=', 1)[1])]
        sk = dict((a, int(b)) for a, b in re.findall(r'([a-z_-]+)(\d+)', re.search(r'skills=(\S*) map=', l).group(1)))
        mp = dict(re.findall(r'([a-z_-]+)>([a-z_-]+)', re.search(r' map=(\S*) ', l).group(1)))
        ff = int((re.search(r'ff=(\d+)', l) or [None, '0'])[1])
        fo = int((re.search(r' force=(\d+)', l) or [None, '0'])[1])
        d = dict(name=m.group(1).strip(), file=m.group(2), exp=int(m.group(3)), cor=int(m.group(4)), cps=int(m.group(5)),
                 str=int(m.group(6)), A=int(m.group(7)), dp=int(m.group(8)), pp=int(m.group(9)), lv=m.group(10),
                 att=m.group(11).strip('"'), wpn=None if m.group(12) == '-' else m.group(12), rooms=rooms, sk=sk, mp=mp,
                 ff=ff, force=fo, accept='own_accept=y' in l)
        # the survey prints combat_chat=0 only; force / force_factor are not in its line -> read again below
        out.append(d)
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    o = dict(exp=23000, dodge=12, parry=30, F=37, force=61, armor=46, minr=300, prey=False, top=40, regen=1.06, copies=8)
    a = argv[1:]
    i = 0
    while i < len(a):
        k = a[i]
        if k == '--prey':
            o['prey'] = True
            i += 1
        elif k == '--debug':
            o['debug'] = True
            i += 1
        elif k.startswith('--'):
            o[k[2:]] = float(a[i + 1]) if k == '--regen' else int(a[i + 1])
            i += 2
        else:
            i += 1
    rows = load(argv[1])
    E, o['exp'] = o['exp'], o['exp']
    md = E + cube(o['dodge'])
    pp = E + cube(o['parry'] // 2 + o['F'])
    res = []
    for d in rows:
        A = d['A']
        if A <= md or d['att'] in ('aggressive', 'berserk'):
            continue
        bare = d['wpn'] is None
        pd = md / float(md + A)
        q = 2 * pp if bare else pp
        D = pd + (1 - pd) * q / float(q + A)
        per_bout = D / (1 - D) * 0.59
        r = d['cor'] / (3.0 * max(d['cps'], 1))
        bonus = d['str']
        if d['wpn']:
            bonus += int(d['wpn'].split('/')[1] or 0)
        art = ''
        # the survey's line does not carry force / force_factor: a mapped force art means
        # +force/20 + factor - our force/25 (std/force.c hit_ob) - about 25 - not added, only flagged
        if 'force' in d['mp']:
            bonus += 25
            art += 'FORCEART '
        if bare and 'unarmed' in d['mp']:
            art += 'art:' + d['mp']['unarmed'] + ' '
        dmg = max(1.0, 0.75 * bonus * dmg_mult(E, d['exp']))
        reach = [(room, n) for room, n, u in d['rooms'] if not u]
        k = max([n for room, n in reach] or [0])
        k = min(k or 1, o['copies'])
        blows = 3600.0 * k * r
        if o['prey']:
            rate = blows * D * 0.59
            kee = blows * (1 - D) * dmg
        else:
            bout = 1.0 / max(k * r * (1 - D), 0.01) + 1.2 + 0.4 * k
            rate = 3600.0 / bout * per_bout
            kee = 3600.0 / bout * (1 - D) * dmg
        kee_rate = o['regen'] * 3600.0 / max(0.01, (1 - D) * dmg) * per_bout if not o['prey'] else o['regen'] * 3600.0 / max(0.01, dmg)
        res.append((min(rate, kee_rate), rate, kee_rate, D, k, blows, dmg, kee, art, d, reach))
    res.sort(key=lambda x: -x[0])
    print('ours: exp %d, dodge level %d (md %d), parry %d F %d (pp %d); kee regen %.2f/s = %d/h (no recover); %s' % (
        E, o['dodge'], md, o['parry'], o['F'], pp, o['regen'], int(o['regen'] * 3600), 'KILL prey' if o['prey'] else 'FIGHT bouts'))
    n = 0
    if o.get('debug'):
        for x in res[:12]:
            print('DBG est %.0f clock %.0f kee %.0f D %.2f k %d blows %.0f dmg %.0f %s %s A %d rooms %s' % (
                x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[8], x[9]['name'], x[9]['A'], x[10][:2]))
    for est, rate, kee_rate, D, k, blows, dmg, kee, art, d, reach in res:
        if est < o['minr']:
            break
        w = max(0.75 * (d['str'] + (int(d['wpn'].split('/')[1] or 0) if d['wpn'] else 0)) * dmg_mult(E, d['exp']), 1)
        print('%5d/h  clock %5d  kee %6d | D %.2f k %d blows %5d dmg %.0f kee/h %6d %s| %-8s %-30s exp %-7d cor %d str %d A %-7d dp %-8d pp %-7d att %-9s wpn %s' % (
            est, rate, kee_rate, D, k, blows, dmg, kee, 'WOUND ' if w > o['armor'] else '      ', d['name'], d['file'],
            d['exp'], d['cor'], d['str'], d['A'], d['dp'], d['pp'], d['att'], d['wpn'] or '-'))
        print('        %s lv=%s map=%s %s rooms=%s' % (art, d['lv'], d['mp'], 'own_accept ' if d['accept'] else '',
                                                        '; '.join('%s x%d' % x for x in reach[:3])))
        n += 1
        if n >= o['top']:
            break
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv))
