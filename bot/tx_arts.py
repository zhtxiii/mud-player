"""tx_arts.py - the bare-handed arts of the game and the NPCs who have them (teacher candidates)."""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'C:\Users\project\mud\MUD-ES2\mudlib')
arts = {}
for root in ('daemon/skill', 'd/skill'):
    for f in os.listdir(root):
        if f.endswith('.c'):
            t = open(os.path.join(root, f), encoding='utf-8', errors='replace').read()
            if re.search(r'usage\s*==\s*"unarmed"', t):
                arts[f[:-2]] = []
for root, ds, fs in os.walk('.'):
    for f in fs:
        if f.endswith('.c'):
            p = os.path.join(root, f)
            try:
                t = open(p, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            name = re.search(r'set_name\("([^"]+)"', t)
            fam = re.search(r'create_family\("([^"]+)"', t)
            master = 'F_MASTER' in t
            for a in arts:
                for m in re.finditer(r'set_skill\("' + re.escape(a) + r'",\s*(\d+)\)', t):
                    arts[a].append((int(m.group(1)), p[2:], name.group(1) if name else '?',
                                    fam.group(1) if fam else '-', master))
usage = sys.argv[1] if len(sys.argv) > 1 else 'unarmed'
for a, v in sorted(arts.items()):
    v.sort(reverse=True)
    print(a)
    for row in v[:7]:
        print('    level %3d  %-8s %-22s family=%-8s %s' % row)
