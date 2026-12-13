#!/usr/bin/env python3
"""patch_village_prey.py - the growth fight of the visitors is worth its hard blows only; the village
beyond the canyon gives two more prey to kill.  2026-12-07 04:50.

    python3 -X utf8 bot/tools/patch_village_prey.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_village_prey.py           # writes bot/tx_run.py (a backup first)

1. PREY[0] (游客): grow 1200 -> 15.  The ladder stopped for good at 01:35 on 2026-12-07 (141 minutes of
   fight with nothing but the hard blows).  The reason is in combatd.c do_attack: an NPC grows only while
   his attack power is BELOW our dodge power and pays only while it is ABOVE - at equality he does
   neither, for ever, and a visitor behind the line gains one experience with every blow that lands, up
   to the line and not over it.  After the first stretch of pay every payer sits there.  The blow by blow
   sim (tools/cohort_sim.py) reproduces the measured cohort (64 minutes / 1,272 / 21 an hour after it;
   measured 59 / 1,230 / 19) and says a fresh cohort at 25,100 and above pays 40 an hour of the clock for
   half of them, 276 for one in ten.  With grow 15 prey_plan says 15 an hour past the line, and
   best_prey - which with 1,200 took the ladder over the bouts (974 against 736) - keeps away from it.

2. PREY[2] 瓜农 x3 (瓜棚) and PREY[3] 渔夫 x3 (玉螺湖畔): the village south of the canyon, 22 rooms from
   the hall, which the survey of 2026-12-06 could not route to before the chain was open.  FAR_SIDE gets
   the rooms of the way (the well of 营火区 is the water there; the buns are bought in town).

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves the
file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-village-prey-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """FAR_SIDE = ('黄石隘口尾', '隘口小路', '隘口小路2', '隘口中道', '关外小路', '天驼关谷地', '天驼关谷地2',
            '军营入口', '小兵营帐', '小兵营帐2', '营火区', '小队长营帐', '小队长营帐2', '副将营帐', '将军营帐', '兵器库')
""", """FAR_SIDE = ('黄石隘口尾', '隘口小路', '隘口小路2', '隘口中道', '关外小路', '天驼关谷地', '天驼关谷地2',
            '军营入口', '小兵营帐', '小兵营帐2', '营火区', '小队长营帐', '小队长营帐2', '副将营帐', '将军营帐', '兵器库',
            # the village south of the canyon (2026-12-07): the way to 瓜棚 and 玉螺湖畔, all of it without water
            '黄土大道2', '三叉路口3', '青石小路7', '青石小路5', '瓜地', '瓜棚', '青石小路6', '玉螺湖畔')
""")
    s = sub1(s, """# Past that line combatd.c do_attack turns the fight around: an NPC that fails to hit while HIS attack
# power is below our dodge power gains experience, and his attack skill grows with every blow of his we
# DODGE - the branch sits in the dodge arm, not the parry arm (read again 2026-12-07 00:20) -
# (improve_skill(unarmed, random(int)); a level of the base skill every (level+1)^2 points, 5,930 and
# 6,085 for the first two, which are +1 of the level in his attack power = about +1,500).  We dodge half
# of his blows, 0.38 a second, so that is 37 min of fight at int 30, 56 at int 20, 117 at int 10 - int
# is drawn 10..30 when the body is made - and longer at every level.  While he is below our line nothing
# is paid; once
# he is above it again, every blow turned aside is paid until our experience has climbed his gain, and
# then he grows again.  So all four of 曲桥3 are set on at once (k): they grow side by side in the unpaid
# time, and the paid time pays four fights.  `grow` is what his attack power gains an hour of fight, in
# experience of ours; prey_plan makes the steady state of the two.  The game's own rule for NPCs at
# work: nothing in the mudlib is changed, the client only sends `kill visitor N`.
""", """# Past that line combatd.c do_attack turns the fight around: an NPC that fails to hit while HIS attack
# power is below our dodge power gains experience, and his attack skill grows with every blow of his we
# DODGE - the branch sits in the dodge arm, not the parry arm (read again 2026-12-07 00:20) -
# (improve_skill(unarmed, random(int)); a level of the base skill every (level+1)^2 points).
# 【2026-12-07 04:40, E record 十八.10: that works once, from far below, and never again.  A visitor
# behind the line gains his experience one point at a time - with every blow of his that lands - up to
# the line and not over it: at equality (ap == dp) he neither grows (the branch wants ap < dp) nor pays
# (that wants dp < ap), for ever.  On 2026-12-07 three of int about 17 reached unarmed 78 together after
# 59 minutes of fight: the jump of their level carried 1,017 over our line and paid 1,230 (01:01-01:35);
# then all four sat at the line, and 141 minutes of fight followed with nothing but the hard blows (19
# an hour).  The blow by blow sim (tools/cohort_sim.py) gives the same: 64 minutes, 1,272, then 21 an
# hour.  A fresh cohort (the room is made anew after twenty minutes without a player) at 25,100 and
# more does not even pay once: the first jump no longer reaches over the line, they cross it by
# experience alone and sit down on it at once - 40 an hour of the clock for half of them, 276 for one
# in ten; at 40,000 nothing in five hours.  So the fight past the line is worth its hard blows and
# nothing else: `grow` is 15 an hour (17-33 measured in the fight 02:00-03:56) and best_prey keeps away
# from it (prey_min 400, the bouts 736).  Until 2026-12-07 04:40 grow was 1,200 and this promised a
# cycle of 70 minutes unpaid and 40 paid, which the 141 minutes disproved.】
# All four of 曲桥3 are set on at once (k): below the line they grow side by side.  The game's own rule
# for NPCs at work: nothing in the mudlib is changed, the client only sends `kill visitor N`.
""")
    s = sub1(s, "             out='east', back='west', eat=True, minutes=30, grow=1200),   # the room to recover in (曲桥5: two 书生, peaceful) and the way back\n",
             "             out='east', back='west', eat=True, minutes=30, grow=15),   # the room to recover in (曲桥5: two 书生, peaceful) and the way back\n")
    s = sub1(s, """             cor=20, hit=26, out='north', back='south', chain=True, eat=True, stop=0.22, minutes=30, calib=0.48)]
""", """             cor=20, hit=26, out='north', back='south', chain=True, eat=True, stop=0.22, minutes=30, calib=0.48),
        # 2026-12-07 (E record 十八.11): the village south of the canyon, where the survey of 2026-12-06 could
        # not route ("未通") because the chain was not open yet.  瓜棚 (d/village/melonguard.c: 22 rooms from
        # the hall through the chain, 11 from the well of 营火区; nothing else in it) holds three 瓜农
        # (npc/meloner.c): str 29, cor 26, int 22 - the same for all three, the file sets them -, unarmed 80
        # without an art, exp 8,000: attack power 29,333; friendly.  What its combat chat does (50 %) is
        # `heihei`: no blow, no helper, no spell (force_factor is not set).  A blow is 14 .. 29, cut by
        # thirds while random(our experience) > 8,000 - too light for a wound through armor 46, as every
        # blow of the village is (渔夫: str 10..30).  Never `pick melon` in 瓜地: a 瓜农 follows a thief
        # and the room cannot be left.  The blow by blow sim (tools/cohort_sim.py) says 2,316 an hour in
        # the fight at 25,100 for 76 of kee a minute - more than heal_up brings in a fight (60), less than
        # heal_up and recover bring next door (117) -, so the fight takes about three quarters of the
        # clock: about 1,700 an hour where the bouts bring 747.  It pays to 29,261 experience (29,333
        # less the 72 of dodge 30).  The way and the fight were measured: see the record.
        dict(room='瓜棚', id='meloner', name='瓜农', k=3, copies=3, A=29333, exp=8000, cor=26, hit=29,
             out='northwest', back='southeast', chain=True, eat=True, minutes=30),
        # 玉螺湖畔 (d/village/lakeside.c), two rooms on through 青石小路6: three 渔夫 (npc/fisher.c): int, cor
        # and str drawn 10..30 when the body is made, unarmed 120 without an art, exp 20,000: attack power
        # 92,000; friendly; its combat chat (10 %) is a sentence; force_factor 0.  cor 20 on the average:
        # 0.91 blows a second, a quarter to a half of which get through, so the kee limits the fight - and
        # the stops for it cost more of the clock than the model counts (calib 0.79: the fight with the four
        # visitors took 69 % of the clock where prey_plan said 88 %, 2026-12-07 00:57-01:27).  So it is taken
        # from about 44,000 experience, where it pays more than the bouts, and the fight itself is watched
        # (PAY_WATCH).  It pays to 91,928.
        dict(room='玉螺湖畔', id='fisher', name='渔夫', k=3, copies=3, A=92000, exp=20000, cor=20, hit=20,
             out='east', back='west', chain=True, eat=True, minutes=30, calib=0.79)]
""")
    s = sub1(s, """                             # than the camp's 584) leave the ladder alone there; the bouts brought 711-766.
""", """                             # than the camp's 584) leave the ladder alone there; the bouts brought 711-766.
                             # 【2026-12-07 04:40: there is no second cycle - after the first stretch every payer
                             # sits at the line (PREY[0]).  With grow 15 the ladder is not chosen past the line at
                             # all; the watches stay as they are for a prey that is tried again one day.】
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
