"""tx_survey.py - harmless bout targets, straight from the NPC sources.

An NPC that wields a weapon whose base skill is not mapped (or none at all) and whose
unarmed skill is not mapped never lands a blow: the weapon daemon returns no action for
an attacker without `verbs` (adm/daemons/weapond.c), and COMBAT_D->do_attack gives up.
Such NPCs are safe to `fight`.  Their dodge power must be above our attack power for a
landed blow to be worth a point of potential.

Usage:  python -X utf8 tx_survey.py [min dodge power] [max exp]
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
os.chdir(ROOT)
min_dp = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
max_exp = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9


def strip(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


def power(level, exp):
    return (level ** 3 // 3 // 100) * 100 + exp if level > 0 else exp // 2


def scan(path):
    t = strip(open(path, encoding='utf-8', errors='replace').read())
    name = re.search(r'set_name\("([^"]+)"', t)
    me = re.search(r'set\("combat_exp",\s*(\d+)\)', t)
    if not name or not me:
        return None
    exp = int(me.group(1))
    att = re.search(r'set\("attitude",\s*"(\w+)"', t)
    skills = dict((a, int(b)) for a, b in re.findall(r'set_skill\("([a-z-]+)",\s*(\d+)\)', t))
    mapped = dict(re.findall(r'map_skill\("([a-z-]+)",\s*"([a-z-]+)"', t))
    wielded = re.findall(r'carry_object\([^)]*\)\s*->\s*wield\(\)', t)
    weapon_skill = None
    for w in wielded:
        f = re.search(r'carry_object\(\s*(?:"([^"]+)"|__DIR__"([^"]+)")', w)
        if f:
            wp = (f.group(1) or os.path.dirname(path).replace('\\', '/') + '/' + f.group(2))
            if not wp.startswith('/'):
                wp = '/' + wp
            wf = os.path.join(ROOT, wp.lstrip('/'))
            if os.path.exists(wf + '.c'):
                wt = strip(open(wf + '.c', encoding='utf-8', errors='replace').read())
                m = re.search(r'"skill_type",\s*"([a-z-]+)"', wt) or re.search(r'inherit\s+[A-Z_]*WEAPON_(\w+)', wt)
                weapon_skill = m.group(1) if m else '?'
            else:
                m = re.search(r'weapon/(\w+)', wp)
                weapon_skill = m.group(1) if m else '?'
    speaks = 'can_speak' in t
    override = re.search(r'int accept_fight\(', t) is not None
    kills = 'kill_ob(' in t and 'int accept_fight' in t
    dodge_l = skills.get('dodge', 0) // 2 + (skills.get(mapped['dodge'], 0) if 'dodge' in mapped else 0)
    parry_l = skills.get('parry', 0) // 2 + (skills.get(mapped['parry'], 0) if 'parry' in mapped else 0)
    unarmed_l = skills.get('unarmed', 0) // 2 + (skills.get(mapped['unarmed'], 0) if 'unarmed' in mapped else 0)
    harmless = (weapon_skill is None or weapon_skill not in mapped) and 'unarmed' not in mapped and not kills
    kee = re.search(r'set\("max_kee",\s*(\d+)\)', t)
    return dict(file=path[2:].replace('\\', '/'), name=name.group(1), exp=exp, attitude=att.group(1) if att else '-',
                dp=power(dodge_l, exp), pp=power(parry_l, exp) if weapon_skill else power(unarmed_l, exp),
                armed=weapon_skill is not None, harmless=harmless, speaks=speaks or not re.search(r'set\("can_speak",\s*0', t),
                dumb=bool(re.search(r'set\("can_speak",\s*0', t)), override=override, kee=int(kee.group(1)) if kee else None,
                strv=(re.search(r'set\("str",\s*(\d+)\)', t).group(1) if re.search(r'set\("str",\s*(\d+)\)', t) else '?'),
                skills=skills, mapped=mapped)


rooms = {}
for root, ds, fs in os.walk('.'):
    for f in fs:
        if f.endswith('.c') and (root.startswith('.\\d') or root.startswith('.\\u')):
            p = os.path.join(root, f)
            t = strip(open(p, encoding='utf-8', errors='replace').read())
            m = re.search(r'set\("short",\s*"([^"]+)"', t)
            om = re.search(r'set\("objects",\s*\(\[(.*?)\]\)', t, flags=re.S)
            if not m or not om:
                continue
            for npc, cnt in re.findall(r'([A-Za-z_"][^:\n]*?\.c|[A-Z_]+\("[a-z]+"\)\s*\+\s*"[^"]+")\s*:\s*(\d+)', om.group(1)):
                rooms.setdefault(npc.strip(), []).append('%s x%s' % (m.group(1), cnt))

npcs = []
for root, ds, fs in os.walk('.'):
    for f in fs:
        if f.endswith('.c') and ('\\npc' in root or '\\class' in root):
            r = scan(os.path.join(root, f))
            if r:
                npcs.append(r)

sel = [r for r in npcs if r['harmless'] and r['dp'] >= min_dp and r['exp'] <= max_exp and r['attitude'] != 'friendly']
sel.sort(key=lambda r: r['dp'])
for r in sel:
    print('%-10s exp=%-8d dp=%-8d pp=%-8d kee=%-5s str=%-3s %-9s armed=%d %s | %s' % (
        r['name'], r['exp'], r['dp'], r['pp'], r['kee'], r['strv'], r['attitude'], r['armed'],
        'ACCEPT-OVERRIDE' if r['override'] else '', r['file']))
print('%d harmless NPCs with dodge power >= %d (of %d scanned); "armed" = holds a weapon (parry counts)' % (
    len(sel), min_dp, len(npcs)))
