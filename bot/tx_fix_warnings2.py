# -*- coding: utf-8 -*-
"""tx_fix_warnings2.py (2026-11-28): the part of tx_fix_warnings.py after its assertion
failure at d/oldpine/path3.c (whose replace_program call is commented out anyway):
the remaining replace_program removals and all the unused-local fixes."""
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
BAK = r'C:\Users\project\mud\evidence\於兰天武\compile-warnings\backup'
os.chdir(ROOT)


def backup(path):
    dst = os.path.join(BAK, path.replace('\\', '/').lstrip('/'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(path, dst)


def patch(path, pairs):
    t = open(path, encoding='utf-8').read()
    backup(path)
    for old, new in pairs:
        assert t.count(old) == 1, '%s: %d x %r' % (path, t.count(old), old[:60])
        t = t.replace(old, new, 1)
    open(path, 'w', encoding='utf-8', newline='').write(t)
    print('ok %s' % path)


# ---- 3b. active replace_program calls in files with function references ------------------------------
for p in ['d/snow/school1.c', 'd/snow/school2.c', 'd/snow/npc/old_farmer.c']:
    t = open(p, encoding='utf-8').read()
    backup(p)
    t2, n = re.subn(r'\n[ \t]*replace_program\([^)]*\);', '', t)
    assert n == 1, '%s: %d replace_program lines' % (p, n)
    open(p, 'w', encoding='utf-8', newline='').write(t2)
    print('ok %s (replace_program removed)' % p)

# ---- 4. unused locals --------------------------------------------------------------------------------
patch('cmds/usr/score.c', [('	string line, str, skill_type;', '	string line, skill_type;')])
patch('cmds/usr/inventory.c', [('	int i;\n	object *inv, ob;', '	object *inv, ob;')])
patch('cmds/std/unwield.c', [('	object ob, *inv;\n	string str;\n	int i;', '	object ob;\n	string str;')])
patch('cmds/usr/id.c', [('        int i, j;\n        object obj, *inv;\n        string *id;', '        int i;\n        object *inv;')])
patch('cmds/std/enable.c', [('        string *types, *skill, ski, map_to;', '        string *skill, ski, map_to;')])
patch('cmds/std/get.c', [('	object old_env, *enemy;', '	object old_env;')])
patch('cmds/std/learn.c', [('        string skill, teacher, master;', '        string skill, teacher;')])
patch('adm/simul_efun/path.c', [('    string t1,t2,t3,t4;', '    string t1;')])
patch('adm/daemons/combatd.c', [
    ('        int wounded = 0;\n        int cost;', '        int wounded = 0;'),
    ('void fight(object me, object victim)\n{\n        object ob;\n', 'void fight(object me, object victim)\n{\n'),
    ('        int bonus, exp, pot, score,factor,tfinished;\n        string test;',
     '        int bonus, exp, pot, score,factor,tfinished;')])
patch('daemon/class/dancer/master.c', [('        object *enemy, ob;\n        string msg;', '        object *enemy, ob;')])
patch('adm/daemons/logind.c', [('        object cloth, room;', '        object cloth;')])

t = open('adm/daemons/ftpd.c', encoding='utf-8').read()
i0 = t.index('string get_path( int fd, string str )')
i1 = t.index('return str;\n}', i0)
body = t[i0:i1]
used_t = len(re.findall(r'\btemp\b', body)) > 1
used_j = len(re.findall(r'\bj\b', body)) > 1
backup('adm/daemons/ftpd.c')
decl = '	string *dirlist, *dirlist1, temp;\n	int i, j, s;'
assert t.count(decl) == 1, t.count(decl)
new = '	string *dirlist, *dirlist1%s;\n	int i%s, s;' % ('' if used_t else ', temp', '' if used_j else ', j')
if new != decl:
    t = t.replace(decl, new, 1)
    open('adm/daemons/ftpd.c', 'w', encoding='utf-8', newline='').write(t)
print('ok adm/daemons/ftpd.c (temp used: %s, j used: %s)' % (used_t, used_j))

t = open('../include/net/ftpdsupp.h', encoding='utf-8').read()
old = '{\n  string file;\n\n#ifdef FTP_USERS'
assert t.count(old) == 1, t.count(old)
backup('../include/net/ftpdsupp.h')
t = t.replace(old, '{\n#ifdef FTP_USERS', 1)
old2 = '#ifdef GUEST_WIZARD_FTP\n    // TMI-2 allows those wizards w/o directories to log in'
assert t.count(old2) == 1
t = t.replace(old2, '#ifdef GUEST_WIZARD_FTP\n    string file;\n    // TMI-2 allows those wizards w/o directories to log in', 1)
open('../include/net/ftpdsupp.h', 'w', encoding='utf-8', newline='').write(t)
print('ok include/net/ftpdsupp.h')
print('DONE')
