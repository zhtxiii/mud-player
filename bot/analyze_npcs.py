"""analyze_npcs.py - read-only survey of every NPC in the mudlib.

Parses NPC source files and room files with regexes (no LPC execution) and
prints a table used to choose sparring partners.  Reads only; writes nothing
inside the repository.
"""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = sys.argv[1]


def rd(p):
    return open(p, encoding='utf-8', errors='replace').read()


def num(d, key):
    m = re.search(r'(?:set|set_temp)\("%s",\s*(-?\d+)\)' % key, d)
    return int(m.group(1)) if m else None


def main():
    npcs = {}
    rooms_with = {}
    for dp, dn, fn in os.walk(ROOT):
        for f in fn:
            if not f.endswith('.c'):
                continue
            p = os.path.join(dp, f)
            d = rd(p)
            if 'inherit NPC' in d or 'inherit CHARACTER' in d:
                name = re.search(r'set_name\(\s*"([^"]+)"', d)
                if not name:
                    continue
                skills = dict((k, int(v)) for k, v in re.findall(r'set_skill\("([^"]+)",\s*(\d+)\)', d))
                mapped = dict(re.findall(r'map_skill\("([^"]+)",\s*"([^"]+)"\)', d))
                info = dict(
                    file=os.path.relpath(p, ROOT).replace('\\', '/'),
                    name=name.group(1),
                    exp=num(d, 'combat_exp') or 0,
                    skills=skills, mapped=mapped,
                    str=num(d, 'str'), cor=num(d, 'cor'), cps=num(d, 'cps'),
                    con=num(d, 'con'), int=num(d, 'int'),
                    att=num(d, 'max_kee'),
                    a_att=num(d, 'apply/attack'), a_dmg=num(d, 'apply/damage'),
                    a_arm=num(d, 'apply/armor'), a_dod=num(d, 'apply/dodge'),
                    att_type=(re.search(r'set\("attitude",\s*"([^"]+)"', d) or [None, None])[1],
                    no_fight=('int accept_fight' in d and 'return 0' in d.split('int accept_fight')[1][:600]),
                )
                npcs[info['file'].lower()] = info
            if 'set("objects"' in d:
                m = re.search(r'set\("objects",\s*\(\[(.*?)\]\)', d, re.S)
                if m:
                    body = re.sub(r'/\*.*?\*/', '', m.group(1), flags=re.S)  # drop commented lines
                    base = os.path.dirname(os.path.relpath(p, ROOT)).replace('\\', '/') + '/'
                    for path, cnt in re.findall(r'((?:__DIR__|CLASS_D\("[^"]+"\)|QUEST_D\("[^"]+"\))?\s*"?[^\s:,"]+"?)\s*:\s*(\d+)', body):
                        path = re.sub(r'\s+', '', path.replace('"', ''))
                        room_file = os.path.relpath(p, ROOT).replace('\\', '/')
                        base = os.path.dirname(room_file) + '/'
                        if path.startswith('__DIR__'):
                            path = base + path[len('__DIR__'):]
                        elif path.startswith('CLASS_D('):
                            path = 'daemon/class/' + path[len('CLASS_D('):-1]
                        elif path.startswith('/'):
                            path = path[1:]
                        else:
                            continue
                        path = path.lower()
                        if not path.endswith('.c'):
                            path += '.c'
                        rooms_with.setdefault(path, []).append((os.path.relpath(p, ROOT).replace('\\', '/'), int(cnt)))
    rows = []
    for k, i in npcs.items():
        # effective level = apply/<skill> + raw/2 + mapped special (F_SKILL::query_skill)
        def lvl_of(sk):
            raw = i['skills'].get(sk, 0)
            return raw // 2 + i['skills'].get(i['mapped'].get(sk, ''), 0)

        def power(level, usage):
            level += i['a_att'] if usage == 'A' and i['a_att'] else 0
            level += i['a_dod'] if usage == 'D' and i['a_dod'] else 0
            return (level ** 3 // 3) + i['exp'] if level else i['exp'] // 2

        dp = power(lvl_of('dodge'), 'D')
        best = 0
        for sk in ('unarmed', 'sword', 'blade', 'dagger', 'hammer', 'staff', 'whip', 'fork', 'axe', 'throwing'):
            best = max(best, lvl_of(sk))
        ap = power(best, 'A')
        rooms = rooms_with.get(k, [])
        rows.append((dp, ap, i, rooms))
    rows.sort(key=lambda r: r[0])
    want = sys.argv[2] if len(sys.argv) > 2 else None
    for dp, ap, i, rooms in rows:
        if want and want not in i['file'] and want not in i['name']:
            continue
        if not rooms and not want:
            continue
        sk = ','.join('%s%d%s' % (k, v, ('>' + i['mapped'][k]) if k in i['mapped'] else '') for k, v in sorted(i['skills'].items()))
        print('dp=%-7d ap=%-7d exp=%-8d kee=%-4s str=%-3s cor=%-3s cps=%-3s con=%-3s aA=%-3s aD=%-3s aArm=%-3s %-11s %s | %s | %s' % (
            dp, ap, i['exp'], i['att'], i['str'], i['cor'], i['cps'], i['con'], i['a_att'], i['a_dmg'], i['a_arm'],
            i['att_type'] or '-', i['name'], sk or '-', i['file']))
        for r, c in rooms[:4]:
            print('        in %s x%d' % (r, c))


if __name__ == '__main__':
    main()
