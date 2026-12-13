"""tx_containers.py - where liquid containers are, and what they cost."""
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')
os.chdir(r'C:\Users\project\mud\MUD-ES2\mudlib')

files = []
for root, ds, fs in os.walk('.'):
    for f in fs:
        if f.endswith('.c'):
            files.append(os.path.join(root, f))


def strip(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


src = {}
for p in files:
    try:
        src[p] = strip(open(p, encoding='utf-8', errors='replace').read())
    except OSError:
        pass

for p, t in src.items():
    if '"max_liquid"' not in t or not p.startswith('.\\o') and not p.startswith('.\\d'):
        continue
    name = re.search(r'set_name\("([^"]+)"', t)
    val = re.search(r'"value",\s*(\d+)', t)
    cap = re.search(r'"max_liquid",\s*(\d+)', t)
    base = p[2:].replace('\\', '/')
    users = []
    for q, u in src.items():
        if q == p:
            continue
        if base in u.replace('\\', '/') or os.path.basename(p) in u:
            role = 'ROOM-objects' if 'set("objects"' in u and os.path.basename(p) in (re.search(r'set\("objects".*?\]\)', u, flags=re.S).group(0) if re.search(r'set\("objects".*?\]\)', u, flags=re.S) else '') else ('NPC-carries' if re.search(r'carry_object\([^)]*' + re.escape(os.path.basename(p)), u) else 'vendor?' if 'vendor_goods' in u else 'other')
            nm = re.search(r'set_name\("([^"]+)"', u)
            sh = re.search(r'set\("short",\s*"([^"]+)"', u)
            users.append('%s %s %s' % (role, nm.group(1) if nm else '', sh.group(1) if sh else q[2:]))
    print('%s | %s | value %s | liquid %s' % (base, name.group(1) if name else '?', val.group(1) if val else '?', cap.group(1) if cap else '?'))
    for u in users[:5]:
        print('      ', u[:110])
