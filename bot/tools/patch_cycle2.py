#!/usr/bin/env python3
"""patch_cycle2.py - the bouts against the bouts' model: two hot keys, and a wrong note set right.  2026-12-07 23:20.

    python3 -X utf8 bot/tools/patch_cycle2.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle2.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.z): best_prey sets the prey against the best partner's bouts, and spar_plan x SPAR_REAL 1.5 says
that from about 60k experience on the bouts with the 保镖 of 张百万家2 pay more than the 渔夫, and from 80k on more
than the 衙役 - for every experience up to the gate (the model: 908 at 62k, 1,854 at 120k, 3,363 at 230k an hour).
The 1.5 was measured once, with 船夫, whose bouts last a minute and whose composure is drawn (the model counts 20).
The 保镖 were measured on 2026-12-07 22:57-23:04 at 45.7k (`--test spar 7 guard`): 73 bouts, one body at a time,
5.6 seconds a bout of which the bout itself 1.1 - 246 an hour where the model said 547.  What the model gets wrong
is the restart: it allows 1.2 s and 0.4 s a bout at once; the real one is about 4.4 s (the end read, the kee read,
a recover, the next `fight`, its answer).  With 4.4 the model gives 240 for that hour - and even with no restart at
all the 保镖's bouts stay under the prey (the bout is over after the first blow that lands, one avoided blow pays
0.59): so the bouts must not win the comparison while a prey pays.
  * `spar_restart` (hot, default 1.2): the seconds of the restart in _plan;
  * `spar_real` (hot, default SPAR_REAL 1.5): the factor of best_prey;
  run_cfg.json gets spar_restart 4.4 and spar_real 1.0.  (With both the model reproduces the measured hour.)
Also: the note of PREY's introduction said "衙役 (+5 crime)" - the +5 is the 捕头's die() (d/choyin/npc/yamen_po.c),
not theirs; set right in place.

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves the file
untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-cycle2-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    session_hours=8,        # a fresh login recomputes max_kee / max_gin from the age
)
""", """    session_hours=8,        # a fresh login recomputes max_kee / max_gin from the age
    spar_real=1.5,           # hot (2026-12-07 23:20): what the bouts really pay over what spar_plan says - SPAR_REAL;
                             # 1.0 in run_cfg.json since the bouts with the 保镖 were measured (E record 十八.z)
    spar_restart=1.2,        # hot: the seconds the restart of a bout and the reading take in _plan (4.4 measured then)
)
""")
    s = sub1(s, """# world), 衙役 (+5 crime), 护草神兽 (a blow every heartbeat: more kee than heal_up brings), 杀手 (a
""", """# world), 衙役 (【2026-12-07 更正: "+5 crime" was wrong - that is the 捕头's die() in d/choyin/npc/yamen_po.c,
# not theirs; they are prey since that day, PREY below】), 护草神兽 (a blow every heartbeat: more kee than heal_up brings), 杀手 (a
""")
    s = sub1(s, """        bout = 1.0 / max(k * r * (1 - D), 0.01) + 1.2 + 0.4 * k   # the bout, its restart and the reading
""", """        # the bout, its restart and the reading.  The restart was put at 1.2 s (and 0.4 s a bout at once) when
        # this was written; measured 2026-12-07 22:57-23:04 with the 保镖 (73 bouts, one body at a time): 5.6 s a
        # bout, the bout itself 1.1 - `spar_restart` is that 1.2 (hot; 4.4 in run_cfg.json since)
        bout = 1.0 / max(k * r * (1 - D), 0.01) + float(c.get('spar_restart', 1.2)) + 0.4 * k
""")
    s = sub1(s, """SPAR_REAL = 1.5              # what the bouts really pay over what spar_plan says (measured once, 2026-12-06)
""", """SPAR_REAL = 1.5              # what the bouts really pay over what spar_plan says (measured once, 2026-12-06, with
                             # 船夫: bouts of a minute, a composure that is drawn).  Hot since 2026-12-07 23:20:
                             # `spar_real` in run_cfg.json goes before it (1.0: the 保镖's bouts came out as the
                             # model says once the restart was measured - E record 十八.z)
""")
    s = sub1(s, """    spar = SPAR_REAL * max([spar_plan(pt, sk, st, c)[0] for pt in PARTNERS if pt['room'] not in R['bad_rooms']] or [0.0])
""", """    spar = float(c.get('spar_real', SPAR_REAL)) * max([spar_plan(pt, sk, st, c)[0] for pt in PARTNERS if pt['room'] not in R['bad_rooms']] or [0.0])
""")
    return s


def main(argv):
    dry = '--dry' in argv
    path = os.path.join(BOT, 'tx_run.py')
    old = io.open(path, encoding='utf-8').read()
    new = patch(old)
    backup = os.path.join(BOT, 'backups', 'tx_run.py.%s' % STAMP)
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), path, path + ' (patched)', n=1))
        return 0
    assert os.path.exists(backup) is False or io.open(backup, encoding='utf-8').read() == old, 'the backup is not this version'
    if not os.path.exists(backup):
        shutil.copy2(path, backup)
    io.open(path, 'w', encoding='utf-8').write(new)
    print('patched %s (%d -> %d lines); backup %s' % (path, old.count('\n'), new.count('\n'), backup))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
