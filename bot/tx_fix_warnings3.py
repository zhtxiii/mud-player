# -*- coding: utf-8 -*-
"""tx_fix_warnings3.py (2026-11-28): the last five files of the warning cleanup
(combatd.c, dancer/master.c, logind.c, ftpd.c, ftpdsupp.h).  Run from bot/."""
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'C:\Users\project\mud\MUD-ES2\mudlib'
BAK = r'C:\Users\project\mud\evidence\於兰天武\compile-warnings\backup'
os.chdir(ROOT)
BSLASH = chr(92)


def backup(path):
    dst = os.path.join(BAK, path.replace(BSLASH, '/').lstrip('/'))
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


patch('adm/daemons/combatd.c', [
    ('        int wounded = 0;\n        int cost;\n', '        int wounded = 0;\n'),
    ('void fight(object me, object victim)\n{\n        object ob;\n',
     'void fight(object me, object victim)\n{\n'),
    ('\tint bonus, exp, pot, score,factor,tfinished;\n        string test;\n',
     '\tint bonus, exp, pot, score,factor,tfinished;\n')])
patch('daemon/class/dancer/master.c', [('        object *enemy, ob;\n        string msg;', '        object *enemy, ob;')])
patch('adm/daemons/logind.c', [('        object cloth, room;', '        object cloth;')])

t = open('adm/daemons/ftpd.c', encoding='utf-8').read()
i0 = t.index('string get_path( int fd, string str )')
i1 = t.index('return str;\n}', i0)
body = t[i0:i1]
used_t = len(re.findall(r'\btemp\b', body)) > 1
used_j = len(re.findall(r'\bj\b', body)) > 1
backup('adm/daemons/ftpd.c')
decl = '\tstring *dirlist, *dirlist1, temp;\n\tint i, j, s;'
assert t.count(decl) == 1, t.count(decl)
new = '\tstring *dirlist, *dirlist1%s;\n\tint i%s, s;' % ('' if used_t else ', temp', '' if used_j else ', j')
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
print('ALL DONE')
