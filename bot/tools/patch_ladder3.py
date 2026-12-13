#!/usr/bin/env python3
"""patch_ladder3.py - the bodyguards of 张百万家2 as a prey behind prey_only, and the share of the bags hot.
2026-12-07 08:10.

    python3 -X utf8 bot/tools/patch_ladder3.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_ladder3.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.r): the bodyguards are the rung after the 衙役: five bodies of cor 56 with an attack power of
343,300, bare-handed, exp 10,000 - their blows are cut by thirds while our experience is above theirs, so at
130k four of them land less kee than heal_up brings, and pay three times what the 衙役 do.  Dangerous below
100k (44 % of their blows got through in the model at 50k), so: listed, not chosen (prey_only), measured
first with prey_k 1.
The bags: routine() gave a bag that pays the bouts' share - half the clock beside the prey (07:07 on
2026-12-07, four minutes at 29 pot/h against the melon growers' 1,900 exp/h).  A lesson costs one potential
and is worth three times as many points at 230k experience as now (learn.c), so the bags belong to the end:
their share is its own key now (bag_share), to be set when they are switched back on.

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
STAMP = 'before-ladder3-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    bag_minutes=15,          # how long one block with a bag may last (11 .. 34 rooms from the partners)
""", """    bag_minutes=15,          # how long one block with a bag may last (11 .. 34 rooms from the partners)
    bag_share=0.5,           # the share of the clock a paying bag gets (until 2026-12-07 it was the bouts' share, mix[0]).
                             # Hot: with the prey ladder on, a bag is for the end - a lesson is worth three times the
                             # points at 230k experience that it is at 29k (learn.c), and potential cannot be kept
""")
    s = sub1(s, """    if bag is not None:
        share['bag'] = c['mix'][0]
""", """    if bag is not None:
        share['bag'] = c.get('bag_share', c['mix'][0])
""")
    s = sub1(s, """        dict(room='县府衙门', id='judge guard', name='衙役', k=4, copies=4, A=341333, exp=8000, cor=18, hit=18,
             out='south', back='north', recover='十字路口3', eat=True, minutes=30, keep=60)]
""", """        # Measured 2026-12-07 08:05-08:13 at 29.7k with one of them (`--test prey 8 衙役`, prey_k 1): the kill is
        # understood, the 侍卫 do not stir, the kee holds - too few of his blows to be worth anything there.
        dict(room='县府衙门', id='judge guard', name='衙役', k=4, copies=4, A=341333, exp=8000, cor=18, hit=18,
             out='south', back='north', recover='十字路口3', eat=True, minutes=30, keep=60),
        # 2026-12-07 (E record 十八.r): the rung after the 衙役.  张百万家2 (u/cloud/rich; 21 rooms from the hall over
        # 卧龙岗, whose two robbers hold blades no art of theirs is on) holds five 保镖 (u/cloud/npc/room_gua.c): str 29,
        # int 14, cor 56 - the file sets them -, unarmed 200 without an art (the level is 100), parry 140, dodge 220,
        # exp 10,000: attack power 343,300, so it pays to where our dodge power passes it (well past the duel's gate).
        # Attitude heroism, no chat.  A blow is str alone, 14 .. 29, cut by thirds while our experience is above
        # 10,000 (do_attack): x 0.56 at 50k, 0.43 at 100k, 0.31 at 200k.  cor 56 is what they have over the 衙役 -
        # 0.85 blows a second a body against 0.27 - and what makes them dangerous low down: in the model 44 % of their
        # blows got through at 50k and one body lands 4 kee a second, so not before 100k, measured first (prey_k 1).
        # keep 65: five bodies strike in the same second now and then.  The north exit leads to 张百万家 (家丁 with
        # blades that have an art, 张百万): the recovery room is the street south, 绮云镇街道2; water 19 rooms off at
        # 南门广场 (绮云镇 has no well); the inn is at home.
        dict(room='张百万家2', id='guard', name='保镖', k=4, copies=5, A=343333, exp=10000, cor=56, hit=29,
             out='south', back='north', recover='绮云镇街道2', eat=True, minutes=30, keep=65)]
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
