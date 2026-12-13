"""tx_targets.py - candidates for bare-handed bouts, from the NPC table of the first goal.

Usage: python -X utf8 tx_targets.py [max exp] [min dodge power]
Prints the NPCs whose experience is small (so the experience rule cuts the damage of
their blows) and whose dodge power is not tiny, with the rooms they are cloned in.
"""
import re
import sys

max_exp = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
min_dp = int(sys.argv[2]) if len(sys.argv) > 2 else 300
rows = []
cur = None
for line in open(r'C:\Users\project\mud\bot\logs\npc_table.txt', encoding='utf-8', errors='replace'):
    s = line.rstrip('\n')
    if not s.startswith(' '):
        head, _, rest = s.partition('|')
        info, _, name = head.rpartition('   ')
        f = dict(re.findall(r'(\w+)=(\S+)', info))
        cur = dict(f, name=name.strip(), rest=rest.strip(), rooms=[], file=rest.strip())
        rows.append(cur)
    elif cur is not None:
        cur['rooms'].append(s.strip())
sel = [r for r in rows if r.get('exp', '').isdigit() and r.get('dp', '').isdigit()
       and int(r['exp']) <= max_exp and int(r['dp']) >= min_dp]
sel.sort(key=lambda r: (int(r['exp']), -int(r['dp'])))
for r in sel:
    print('exp=%-6s dp=%-8s ap=%-8s kee=%-5s str=%-4s cor=%-4s cps=%-4s con=%-4s armor=%-3s %-9s %s | %s | %s' % (
        r['exp'], r['dp'], r['ap'], r.get('kee'), r.get('str'), r.get('cor'), r.get('cps'), r.get('con'), r.get('aArm'),
        r.get('attitude', '-'), r['name'], r['rest'], r['file']))
    for room in r['rooms'][:4]:
        print('        %s' % room)
print('%d of %d NPCs' % (len(sel), len(rows)))
