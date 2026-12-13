#!/usr/bin/env python3
"""patch_ladder2.py - the next two rungs of the prey ladder (渔夫 x3, 衙役 x4) behind a hot allow-list, hot
`prey_calib` / `prey_k`, and a goal for the all-the-time phase of the exercise.  2026-12-07 06:40.

    python3 -X utf8 bot/tools/patch_ladder2.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_ladder2.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.p): the fight with prey pays three times what the bouts pay, and the survey of 2026-12-06 has
bare-handed NPCs whose attack power carries the pay line far up: 渔夫 x3 of 玉螺湖畔 (341,333 is the 衙役's, 92,000
the 渔夫's) and 衙役 x4 of 县府衙门.  Both are written from the source and have not been measured - so they are
listed, but not chosen until their names are in run_cfg.json's prey_only; what a fight really pays is set
hot (prey_calib, in place of the entry's `calib`), and how many bodies are set on at once (prey_k, in place of
`k`).  exercise_goal: the inner strength's maximum that exercise_due's all-the-time phase goes to (0: the cap).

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
STAMP = 'before-ladder2-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    prey_keep=50,            # percent of the effective kee to leave the room for at (the body flees at 25)
    prey_back=85,            # ... and to come back from
""", """    prey_keep=50,            # percent of the effective kee to leave the room for at (the body flees at 25)
    prey_back=85,            # ... and to come back from
    prey_only=[],            # the prey that may be chosen, by name (游客, 小兵, 瓜农, 渔夫, 衙役); empty: all of PREY.
                             # A prey that is not named here is measured first: `--test prey N <name>` does not look here
    prey_calib={},           # per name: what its fight really pays over what prey_plan says, in place of the entry's
                             # `calib` - a measurement is used without a restart (2026-12-07)
    prey_k={},               # per name: how many bodies are set on us at once, in place of the entry's `k` - the kee a
                             # fight costs is decided by it, and the inner strength decides what it can carry
""")
    s = sub1(s, """    exercise_minutes=10,     # how long one block of exercise may last
""", """    exercise_minutes=10,     # how long one block of exercise may last
    exercise_goal=0,         # the inner strength's maximum that the all-the-time phase of exercise_due goes to (0: the
                             # cap of exercise_cap, 270 on 2026-12-07).  A stage of it can be had before the cap: the
                             # fights with prey are limited by the kee where many strong bodies land more of it than
                             # heal_up and recover bring back (prey_plan: `have` against `need`)
""")
    s = sub1(s, """    pay = [(prey_plan(pt, sk, st, c)[0], pt) for pt in PREY
           if pt['room'] not in R['bad_rooms'] and now >= R['prey_lost'].get(pt['room'], 0.0)]
""", """    only = c.get('prey_only') or ()
    pay = [(prey_plan(pt, sk, st, c)[0], pt) for pt in PREY
           if pt['room'] not in R['bad_rooms'] and now >= R['prey_lost'].get(pt['room'], 0.0)
           and (not only or pt['name'] in only)]      # prey_only: a prey not measured yet is not chosen
""")
    s = sub1(s, """    k = pt.get('k', 1)
    r = min(float(k), k * pt['cor'] / 66.0)           # his blows a second: k bodies at once (cor over 3 x our cps)
""", """    k = c.get('prey_k', {}).get(pt['name'], pt.get('k', 1))   # bodies at once: the entry, or run_cfg.json's prey_k
    r = min(float(k), k * pt['cor'] / 66.0)           # his blows a second: k bodies at once (cor over 3 x our cps)
""")
    s = sub1(s, """    rate = 3600.0 * r * D * 0.59 * duty * pt.get('calib', 1.0)   # calib: measured over model, where it was measured
""", """    # calib: measured over model, where it was measured - the entry's, or run_cfg.json's prey_calib for this name
    rate = 3600.0 * r * D * 0.59 * duty * c.get('prey_calib', {}).get(pt['name'], pt.get('calib', 1.0))
""")
    s = sub1(s, """    k = pt.get('k', 1)                             # bodies of the prey set on us at once
""", """    k = c.get('prey_k', {}).get(pt['name'], pt.get('k', 1))   # bodies of the prey set on us at once (prey_k is hot)
""")
    s = sub1(s, """    cap, E = exercise_cap(sk), st['exp'][0]
    if st['force'][1] >= cap or duel_ready(st, sk, c):
        return False
""", """    cap, E = c.get('exercise_goal') or exercise_cap(sk), st['exp'][0]   # exercise_goal: a stage of it before the cap
    if st['force'][1] >= cap or duel_ready(st, sk, c):
        return False
""")
    s = sub1(s, """        if st['force'][1] >= exercise_cap(sk):
            break
""", """        if st['force'][1] >= (c.get('exercise_goal') or exercise_cap(sk)):
            break
""")
    s = sub1(s, """        dict(room='瓜棚', id='meloner', name='瓜农', k=3, copies=3, A=29333, exp=8000, cor=26, hit=29,
             out='northwest', back='southeast', recover='青石小路6', chain=True, eat=True, minutes=30)]
        # 玉螺湖畔 (d/village/lakeside.c), two rooms on through 青石小路6, holds three 渔夫 (npc/fisher.c): int, cor
        # and str drawn 10..30 when the body is made, unarmed 120 without an art, exp 20,000: attack power
        # 92,000, so it would pay to 91,928 experience.  NOT LISTED (2026-12-07 05:12): its one trial
        # (`--test prey 6 渔夫`) lasted 0.7 minutes and took the kee from 145 to 53 - a quarter to a half of
        # their blows get through and each takes up to 30 -, and nothing else was measured.  To be measured
        # with `--test prey 10 渔夫` when its line comes (about 44,000 experience) before it is listed again.
""", """        dict(room='瓜棚', id='meloner', name='瓜农', k=3, copies=3, A=29333, exp=8000, cor=26, hit=29,
             out='northwest', back='southeast', recover='青石小路6', chain=True, eat=True, minutes=30),
        # 2026-12-07 (E record 十八.p): the two next rungs, written from the source.  Neither is chosen until its name is
        # in run_cfg.json's prey_only - a measurement comes first (`--test prey N <name>`, which does not look there).
        # 玉螺湖畔 (d/village/lakeside.c): its east exit is 青石小路6 (where the kee of the 瓜农 fight is recovered too),
        # its west exit 玉螺湖.  Three 渔夫 (npc/fisher.c): str, cor and int drawn 10..30 when the body is made, unarmed
        # 120 without an art (the level is 60), exp 20,000: attack power 92,000, so it pays to 91,928 experience.
        # Friendly (kill passes the refusal); the combat chat (10 %) is a sentence; force_factor is 0.  A blow is str
        # alone, 5 .. 29.  The model, with the art one level per 1.5k of experience: a quarter of their blows get through
        # at 30k, a fifth at 42k, a tenth at 65k - the kee takes a share of the clock below 50k and little above.
        # The trial of 05:11-05:12 on 2026-12-07 (at 25.3k, cut short by a lesson that was due: 0.7 min, kee 145 -> 53)
        # is what the model says for that experience; nothing else was measured.
        dict(room='玉螺湖畔', id='fisher', name='渔夫', k=3, copies=3, A=92000, exp=20000, cor=20, hit=20,
             out='east', back='west', recover='青石小路6', chain=True, eat=True, minutes=30),
        # 县府衙门 (d/choyin/court1), the north end of 十字路口3, four rooms from the water of 南门广场 (乔阴县): four
        # 衙役 (d/choyin/npc/judge_gu.c) - str 18, cor 18, cps 21, int 25, unarmed 40 with liuh-ken 80 on it (the level
        # is 100; the art has no hit_ob, so a blow is str alone, 9 .. 17), exp 8,000: attack power 341,333, so it pays
        # to 341,261 experience, past the duel's gate.  Attitude heroism (a second fight is taken while fighting); the
        # combat chat (15 %) is sentences.  Two 带刀侍卫 (npc/magistra.c: str 45, a blade, exp 1,000,000) stand in the
        # same room and are left alone: kill.c sets only the one it names on us, and nothing in the mudlib makes a
        # bystander join (feature/attack.c init: hatred, vendetta, aggressive, berserk); their id is not "guard", so
        # `kill judge guard N` never names them.  Were one to strike after all (45 of str behind a blade wounds),
        # stranger() leaves the room at his first line and the room is left alone for six hours.
        # The model, the art as above: 44 % of their blows get through at 50k, 28 % at 80k, 21 % at 100k, 13 % at 130k,
        # 8 % from 170k - and their blows are cut by thirds while our experience is above theirs (do_attack), so four
        # of them land 1.3 kee a second at 100k.  keep 60: the room is left with more kee than usual, four bodies strike
        # in the same second now and then.
        dict(room='县府衙门', id='judge guard', name='衙役', k=4, copies=4, A=341333, exp=8000, cor=18, hit=18,
             out='south', back='north', recover='十字路口3', eat=True, minutes=30, keep=60)]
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
