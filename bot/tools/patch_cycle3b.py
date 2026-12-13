#!/usr/bin/env python3
"""patch_cycle3b.py - a bite that comes to nothing is tried again; food 0 sends the body out at once.  2026-12-09 09:10.

    python3 -X utf8 bot/tools/patch_cycle3b.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle3b.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.ee): on 2026-12-09 at 08:42:34 one `eat dumpling` was answered "什么？" (once in about seven,000
commands of the session; the game did not understand the line).  rest() took any answer but a bite for "no bun
carried" and gave up for the whole block: the food fell from 40 to 0 by 08:49, and without food the body grows no
inner strength (heal_up) - the stops next door were waited out by natural recovery alone, and the block paid 56 %
of its time in the fight (990 an hour).  Nothing sent the body out for food: the loop's way out for food wants no
bun carried, and buns were carried.
  * rest(): the bite is given up only on the game's words for nothing carried, or after four failures - anything
    else (a garbled line) is tried again at the next stop;
  * the loop's upkeep branch also fires when the food is 0 whatever is carried: upkeep() then eats what there is.
On top of patch_cycle3 (2026-12-09).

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
STAMP = 'before-cycle3b-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    t_sip = [0.0]                      # when the last sip of water was taken at a stop
""", """    t_sip = [0.0]                      # when the last sip of water was taken at a stop
    eat_fails = [0]                     # bites of a bun that came to nothing (patch_cycle3b)
""")
    s = sub1(s, """                if '咬了几口' not in r and '乾乾净净' not in r:
                    nofood = True
                    log('prey: eat -> %r (in %s)' % (r.strip()[-50:], p.room()))
""", """                if '咬了几口' not in r and '乾乾净净' not in r:
                    # no bun carried (the game's words) - or something else (2026-12-09 08:42: "什么？" once, a
                    # line the game did not understand): tried again at the next stop, four times at most.  Without
                    # food the body grows no inner strength (heal_up) and the stops grow long: on 08:49-08:55 the
                    # food stood at 0 and the block spent 56 % of its time in the fight (patch_cycle3b)
                    eat_fails[0] += 1
                    if '没有这样' in r or eat_fails[0] >= 4:        # 你身上没有这样东西 (the stub's says 这样的)
                        nofood = True
                    log('prey: eat -> %r (in %s)' % (r.strip()[-50:], p.room()))
""")
    s = sub1(s, """            elif t - t_upkeep >= 60 and ((st.get('water') and st['water'][0] < 70)
                                         or ((st.get('food') and st['food'][0] < 40) and not buns(p))):
""", """            elif t - t_upkeep >= 60 and ((st.get('water') and st['water'][0] < 70)
                                         or ((st.get('food') and st['food'][0] < 40) and not buns(p))
                                         or (st.get('food') and st['food'][0] < 1)):
                # ... or nothing is left in the belly though a bun is carried: upkeep() eats what there is (patch_cycle3b)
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
