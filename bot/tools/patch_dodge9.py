#!/usr/bin/env python3
"""patch_dodge9.py - what the armor really takes off our dodge: 9 levels, not 3.  2026-12-07 03:45.

    python3 -X utf8 bot/tools/patch_dodge9.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_dodge9.py           # writes bot/tx_run.py and bot/tx_duel.py (backups first)

Why: d/city/npc/obj/armor1.c (紫铜战盔) sets armor_prop/dodge -8 and weighs 42,000 - but the armor base's
setup() (std/armor/armor.c, likewise boots/cloth/...) replaces the dodge of anything that sets no
armor_apply/dodge and weighs more than 3,000 with -weight()/3000: the helmet is -14.  The boots
(xiang_boot.c) weigh 1,000 and keep their +5; the cloth weighs exactly 3,000 and has none.  So
apply/dodge is -9 with the armor on: our dodge level is dodge/2 - 9 - 5 or 6 at dodge 29..31, a power
of 0.  Our dodge power is the experience itself.  (The three visitors that had levelled up stopped
paying at 24,895 / 24,915 / 24,940 on 2026-12-07 01:35 = 24,773 at unarmed 78 + the little experience
they had gained; with the -3 of the night before that read 25,400 and matched nothing.)

In tx_duel.py the dodge power gets the same -9 when the armor (>= 46) is worn: with sword 130,
封山剑法 130, 招架 84, dodge 130, exp 200,000 the model's figures move from win 71.2 / dead 3.4 to
70.4 / 3.5 - the conclusion stands.  A dodge art is not modelled yet (the argument is the raw skill).

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves
the files untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-dodge9-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch_run(s):
    s = sub1(s, '''def dodge_apply():
    """apply/dodge of the armor worn (found 2026-12-06 22:30).  The helmet of 紫铜战盔 carries armor_prop/dodge
    -8 and the boots of 象皮战靴 +5 (d/city/npc/obj/armor1.c, xiang_boot.c); wear() adds every armor_prop
    into apply (feature/equip.c) and query_skill counts apply/dodge (feature/skill.c).  With both on the
    dodge level of the fight is dodge/2 - 3: 11, not 14, at dodge 29 - the power 400, not 900.  That was
    the visitor paying up to 22,890 where the model, counting 900, put the end at 22,300."""
    return -3 if R.get('armor', 1) >= 46 else 0
''', '''def dodge_apply():
    """apply/dodge of the armor worn (found 2026-12-06 22:30; corrected 2026-12-07 03:40).  The boots of
    象皮战靴 carry armor_prop/dodge +5 and the helmet of 紫铜战盔 -8 in its file - but the armor base's
    setup() (std/armor/armor.c) replaces the dodge of anything over 3,000 that sets no armor_apply/dodge
    with -weight()/3000: the helmet weighs 42,000, so it is -14 (the boots weigh 1,000 and keep their +5;
    the cloth weighs exactly 3,000 and has none).  wear() adds every armor_prop into apply
    (feature/equip.c) and query_skill counts apply/dodge (feature/skill.c).  With both on the dodge level
    of the fight is dodge/2 - 9: at dodge 29..31 that is 5 or 6, a power of 0 - our dodge power is the
    experience itself, not + 400, and certainly not the + 900 the model counted until 2026-12-06 night.
    So the three visitors that had levelled up stopped paying at 24,895 / 24,915 / 24,940 on
    2026-12-07 01:35: their attack power, 24,773 at unarmed 78 plus the 120 .. 170 of experience gained."""
    return -9 if R.get('armor', 1) >= 46 else 0
''')
    s = sub1(s, '''# because it gave our dodge power the level dodge/2 = 14; the armor takes 3 off that (dodge_apply), so it
# is experience + 400 and the end was 22,890 - the fight paid 1,510 an hour up to 22,761 on 2026-12-06
# 21:33-21:50, as it should.
''', '''# because it gave our dodge power the level dodge/2 = 14; the armor takes 9 off that (dodge_apply: the
# helmet's file says -8 but the armor base's setup() makes it -14 by its weight, the boots give +5), so
# with the armor on our dodge power is the experience itself (dodge 29..31: level 5 or 6, power 0) and
# the end is 23,290 - the fight paid 1,510 an hour up to 22,761 on 2026-12-06 21:33-21:50, as it should.
# 【Corrected 2026-12-07 03:40: until then dodge_apply() said -3 and this said + 400 / 22,890.】
''')
    return s


def patch_duel(s):
    return sub1(s, "    md = E + cube(dodge // 2)\n",
                "    md = E + cube(max(0, dodge // 2 + (-9 if armor >= 46 else 0)))   # the armor's apply/dodge: -14 (helmet, by its\n"
                "    # weight: std/armor/armor.c setup()) + 5 (boots) - found 2026-12-07; without the armor 0\n")


def main(argv):
    dry = '--dry' in argv
    out = []
    for name, fn in (('tx_run.py', patch_run), ('tx_duel.py', patch_duel)):
        path = os.path.join(BOT, name)
        old = io.open(path, encoding='utf-8').read()
        new = fn(old)
        backup = os.path.join(BOT, 'backups', '%s.%s' % (name, STAMP))
        out.append((path, backup, old, new))
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        for path, backup, old, new in out:
            sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), path, path + ' (patched)', n=1))
        return 0
    for path, backup, old, new in out:
        assert os.path.exists(backup) is False or io.open(backup, encoding='utf-8').read() == old, 'the backup of %s is not this version' % path
        if not os.path.exists(backup):
            shutil.copy2(path, backup)
        io.open(path, 'w', encoding='utf-8').write(new)
        print('patched %s (%d -> %d lines); backup %s' % (path, old.count('\n'), new.count('\n'), backup))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
