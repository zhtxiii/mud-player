# -*- coding: utf-8 -*-
"""tx_fix_warnings.py (2026-11-28): clean up the compile-time warnings that the master
object forwards to every player who triggers a lazy compile.  Four kinds of change:

  1. adm/obj/master.c log_error(): warnings ("warning:") go to the log file only;
     real compile errors still reach the player who triggered the load.
  2. the BIG5 legacy escapes (`\\` before a CJK char, e.g. 功\\能): the compiler drops
     them anyway, so removing them changes no output - it only silences the warnings.
  3. replace_program() calls in files that contain function references: the driver
     refuses to replace such programs ("cannot replace a program with function
     references, ignored") - the call is a no-op, so remove it.
  4. unused local variables reported in the boot/lazy-compile log.

Every file is backed up first; every replacement is asserted.  Run from bot/.
"""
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


def patch(path, pairs, regexes=()):
    t = open(path, encoding='utf-8').read()
    backup(path)
    for old, new in pairs:
        assert t.count(old) == 1, '%s: %d x %r' % (path, t.count(old), old[:60])
        t = t.replace(old, new, 1)
    for rx, new in regexes:
        t, n = re.subn(rx, new, t)
        assert n, '%s: %s matched nothing' % (path, rx)
    open(path, 'w', encoding='utf-8', newline='').write(t)
    print('ok %s' % path)


# ---- 1. master.c: warnings only to the log ----------------------------------------------------------
patch('adm/obj/master.c', [(
    '\tif(this_player(1)) efun::write("编译时段错误：" + message+"\\n");',
    '\t// 2026-11-28: 编译警告（"warning:"）不再发给触发懒加载的玩家，只写日志文件；\n'
    '\t// 真正的编译错误仍然显示——否则加载失败的文件没有任何解释。\n'
    '\tif(this_player(1) && strsrch(message, "warning:") == -1)\n'
    '\t\tefun::write("编译时段错误：" + message+"\\n");')])

# ---- 2. the BIG5 legacy escapes ----------------------------------------------------------------------
n_files = n_esc = 0
for root, ds, fs in os.walk('.'):
    if 'data' in root or '.git' in root:
        continue
    for f in fs:
        if not f.endswith('.c'):
            continue
        p = os.path.join(root, f)
        t = open(p, encoding='utf-8').read()
        t2, n = re.subn(r'\\(?=[^\x00-\x7f])', '', t)
        if n:
            backup(p)
            open(p, 'w', encoding='utf-8', newline='').write(t2)
            n_files += 1
            n_esc += n
print('escapes removed: %d in %d files' % (n_esc, n_files))

# ---- 3. replace_program() calls that the driver refuses ----------------------------------------------
RP = ['d/latemoon/entrance.c', 'd/latemoon/gate.c', 'd/latemoon/latemoon7.c', 'd/oldpine/path3.c',
      'd/snow/school1.c', 'd/snow/school2.c', 'd/snow/npc/crazy_dog.c', 'd/snow/npc/farmer.c',
      'd/snow/npc/old_farmer.c', 'd/temple/square.c', 'd/temple/temple1.c', 'u/cloud/entrance.c']
for p in RP:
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

# ftpd get_path: drop the unused of `temp` / `j` (check which)
t = open('adm/daemons/ftpd.c', encoding='utf-8').read()
i0 = t.index('string get_path( int fd, string str )')
i1 = t.index('return str;\n}', i0)
body = t[i0:i1]
backup('adm/daemons/ftpd.c')
used_t = len(re.findall(r'\btemp\b', body)) > 1
used_j = len(re.findall(r'\bj\b', body)) > 1
decl = '	string *dirlist, *dirlist1, temp;\n	int i, j, s;'
assert t.count(decl) == 1
new = '	string *dirlist, *dirlist1%s;\n	int i%s, s;' % ('' if used_t else ', temp', '' if used_j else ', j')
if new != decl:
    t = t.replace(decl, new, 1)
    open('adm/daemons/ftpd.c', 'w', encoding='utf-8', newline='').write(t)
print('ok adm/daemons/ftpd.c (temp used: %s, j used: %s)' % (used_t, used_j))

# ftpdsupp.h: the `string file;` decl belongs to the GUEST_WIZARD_FTP branch only
patch('../include/net/ftpdsupp.h', [(
    '{\n  string file;\n\n#ifdef FTP_USERS',
    '{\n#ifdef FTP_USERS')])
t = open('../include/net/ftpdsupp.h', encoding='utf-8').read()
old = '#ifdef GUEST_WIZARD_FTP\n    // TMI-2 allows those wizards w/o directories to log in'
assert t.count(old) == 1
t = t.replace(old, '#ifdef GUEST_WIZARD_FTP\n    string file;\n    // TMI-2 allows those wizards w/o directories to log in', 1)
open('../include/net/ftpdsupp.h', 'w', encoding='utf-8', newline='').write(t)
print('ok include/net/ftpdsupp.h')
print('DONE')
