#!/usr/bin/env python3
"""patch_cycle8.py - a question the teacher does not answer pauses the lessons for ten minutes.  2026-12-09 21:00.

    python3 -X utf8 bot/tools/patch_cycle8.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle8.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.mm): after the rollover of 2026-12-09 20:43 the lesson code of cycle6b was read once more against
cmds/std/learn.c.  Every answer learn.c gives BEFORE the "请教有关" line is a real refusal, and those pause the visits
for half an hour since cycle6b.  The answers that come AFTER the question was posed were only logged
('lesson X not taught: ...') and the visit ended - and the main loop asks for the next visit the moment one ends,
which is the fault that drew 106 empty visits on 2026-12-09 12:37:
  * "但是柳淳风现在并不准备回答你的问题。" (env/no_teach),
  * "但是柳淳风显然太累了，没有办法教你什么。" (his sen - a player only, an NPC teacher never tires),
  * "也许是缺乏实战经验，你对柳淳风的回答总是无法领会。" (level^3 / 10 > experience; cap_raw is that rule, so
    next_lesson never asks for such a level),
  * "你今天太累了，结果什麽也没有学到。" (the gin gone; lessons_here asks only with 38 % of the bar).
None of them can happen to this body today - the branch is closed because a path the main loop retries at once must
have a pause (the rule of E record 十八.ii (7c)).
  * lessons_here: an answer with "请教有关" and no "有些心得" is logged as before and R['lesson_pause'] is set to ten
    minutes ahead (saved); lesson_due is False till then.
On top of patch_cycle7 (2026-12-09).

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
STAMP = 'before-cycle8-20261209'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """        if '有些心得' not in t:
            if '请教有关' in t:
                log('lesson %s not taught: %r' % (need[0], t.strip()[-90:]))
            elif t.strip():
""", """        if '有些心得' not in t:
            if '请教有关' in t:
                # the question was posed and nothing came of it: he does not answer now (env/no_teach), is too tired
                # (his sen - a player only), the level is past what the experience allows, or the gin was gone after
                # all (learn.c) - not asked for again at once (patch_cycle8, 2026-12-09): ten minutes.  None of these
                # can happen to this body today (the pre-checks above, cap_raw = the rule of learn.c); the branch is
                # closed because the main loop asks for the next visit the moment one ends
                log('lesson %s not taught: %r' % (need[0], t.strip()[-90:]))
                R['lesson_pause'] = time.time() + 600
                save_state()
            elif t.strip():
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
