#!/usr/bin/env python3
r"""patch_duel_lab2.py - tx_duel.py's arithmetic made what the duel lab measured (the model of 12-05 had four things
wrong, two each way).

    python3 -I bot/tools/patch_duel_lab2.py          (from anywhere; run once)

Why (2026-12-10 22:10, the duel lab, E record 十八.qq (18) e).  The lab fought 86 bouts against the champion made
anew before each (tools/duel_lab.py; every blow of every bout counted by tools/duel_lab_ticks.py) and the model
was read again from the files that are really loaded.  What was wrong:

  * his second chat does nothing: "recover" has no file.  SKILL_D is /daemon/skill/ (include/globals.h), and
    daemon/skill/celestial.c points at daemon/class/fighter/celestial/, which holds powerup, powerfade and roar -
    the model had been read from d/skill/celestial/, a copy that is never loaded.  The model gave us a strike for
    certain in one heartbeat out of two (busy 1) that never comes: against us.
  * our heartbeat comes before his in every tick (84 of the 86 bouts begin with our line: we guard, he attacks, we
    answer).  The model had his first: against us.
  * the power-up adds a third of his inner art's level to attack and dodge - +50, not +75 - and nothing to the
    damage (the model: +75 to attack, dodge and damage): for us.
  * 春风拂人醉 adds 200 percent (daemon/skill/spring-blade.c), not 300: for us.  His dodge reads 125 as the helper
    reads him made anew (the file says 80 / 2 + 90 = 130): for us.
  The two sides weigh about the same at the figures of the plan's end: the old model says won 0.635, dead 0.066,
    won of the decided 0.905; the lab measured (86 bouts, mixed armor) won 0.651, dead 0.081, won of the decided
    0.889; the new model (tools/duel_model2.py, the same arithmetic) says 0.658, 0.061, 0.915.

What is right as it was, by the lab's count: his regular blow lands 24 of 56 (model 0.40), ours 13 of 53 (0.27);
of ours that did not land he dodged 71 and parried 29 percent (74 / 30), of his that did not land we dodged 28
and parried 72 (20 / 80);  his power-up comes in a third of his heartbeats (the code: 0.8 chat, one of two).

bout_chance()'s name and arguments are as they were (E, sword, F, parry, dodge, bel, eff_kee, armor, force,
his_force, n, seed), so tx_run.duel_verdict() and the command line are untouched; it still answers (win, lost
and alive, dead, surrendered).  visit(), bout() and the rest of the file are not touched (the file from def clean()
on is kept as it is).

Backups: backups/tx_duel.py.before-lab2-20261210.
The sim: python3 -X utf8 tools/sim_isolated.py test_duel_sim.py
The model, bound to a lab name: python3 -X utf8 tools/sim_isolated.py tx_duel.py 215000 56 129 84 52 749 307 46 350 4000
"""
import io
import os
import py_compile
import shutil
import sys

BOT = sys.argv[1] if len(sys.argv) > 1 else '.'
PATH = os.path.join(BOT, 'tx_duel.py')
os.makedirs(os.path.join(BOT, 'backups'), exist_ok=True)
shutil.copyfile(PATH, os.path.join(BOT, 'backups', 'tx_duel.py.before-lab2-20261210'))
s = io.open(PATH, encoding='utf-8').read()
n0 = len(s)

i = s.index('def clean(s):')                          # the first function after the model: kept from here on
head, tail = s[:i], s[i:]
for marker in ('POWER_LEVEL = 75', 'def verdict(', 'RIPOSTE = 1 - 5.0 / HIS_CPS', 'def bout_chance(', 'def blow(',
               'MOVES = (300, 40, 20, 0, 40, 40, 40)', 'NONE_AFTER = 60.0', 'LISTEN = 0.15'):
    assert marker in head, marker
assert head.count('def ') == 4, head.count('def ')    # cube, bout_chance, blow, verdict (and none else)

NEW = r'''"""tx_duel.py - a visit to the hall of 水烟阁: the bout against 於兰天武 (rewritten 2026-12-05; its arithmetic
made what the duel lab measured, 2026-12-10 - tools/patch_duel_lab2.py).

The arithmetic is bout_chance() below, read from adm/daemons/combatd.c, feature/attack.c, std/char.c heart_beat,
daemon/class/fighter/champion.c, daemon/class/fighter/celestial/powerup.c and daemon/skill/spring-blade.c, and
checked against the bouts of the duel lab (tools/duel_lab.py: 86 bouts by 21:45, every blow of every bout counted
by tools/duel_lab_ticks.py); in short:

  * each heartbeat he attacks with 30 / (3 x our composure 22) = 0.45, else he guards.  A blow of his that
    lands ends the bout at once (a non-lethal fight ends with the first damage) and wounds us, for he holds
    a blade: 140 .. 515 less the armor, of which about a quarter are above the effective kee this body can
    ever have (307) - those kill (feature/damage.c receive_wound, std/char.c heart_beat); the others knock
    us out or leave a wound, and he then stops;
  * in every heartbeat in which he is not powered up, eight in ten he "chats", and one chat in two is the
    power-up "运起天邪神功": busy for three heartbeats, in which we strike every heartbeat for certain and
    his dodge and parry powers count a third.  His other chat, "recover", has no file and does nothing (the
    model of 12-05, read from d/skill/ instead of daemon/skill/, gave us a strike for certain for it).
    The windows are where three wins in five come from; the rest from our regular strikes and the answers
    to his misses;
  * the power-up lasts 150 heartbeats; during it there is no second window and his attack and his dodge are
    50 levels higher (not his damage), so after a window without a hit the bout is surrendered (WINDOW
    seconds after his line, before his fourth heartbeat) and he is left alone until the power-up is over;
  * the order within a heartbeat is ours, then his (the older object's heart beats first: 84 of the lab's
    86 bouts begin with our line): we guard, he attacks, we answer.  The answer to a missed blow is struck
    at once inside the heartbeat of the one who missed (combatd.c do_attack: the guarding victim's blow);
  * waiting for a window outside a bout gains nothing (every heartbeat is the same draw): the bout is begun,
    and it is decided within two or three heartbeats.

So a visit is: bouts until one is won.  After a blow of his that we survive the wound is let heal first
(heal_up closes one a tick, so a big wound is half an hour): with a lower effective kee the next blow is the
likelier to kill.  Death costs a tenth of the experience, a level of every skill and all the bellicosity
(killer_reward, skill_death_penalty); the scheduler then trains on for a while before the next visit.

When the visit is made is decided by tx_run.duel_ready() on verdict() of the same model; the figures are read
into the record with every visit and every bout.

Every bout is written to evidence/於兰天武/duel/, a win also to D-胜利.txt and into the STOP file ("won ..."),
which ends the training for good (tx_keep.py).

Called by tx_run.py: visit(p, sk, st, c, out) -> 'win' / 'died' / 'nowin' / 'notready' / 'stop'.
`tx_run.py --test duel` walks there and back without a bout.  `python3 tx_duel.py` prints what the model says of
the figures given: tx_duel.py E sword F parry [dodge bel eff_kee armor force his_force [n]].  The script of
2026-11-27 is kept in backups/tx_duel-20261127/, that of 12-05 to 12-10 in backups/tx_duel.py.before-lab2-20261210.
"""
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tx_boot
import txlib
from txlib import ANSI, MYLOG, go_to, hp, log, now, snapshot, write_record
import tx_sched as T
X = sys.modules.get('tx_run') or sys.modules['__main__']   # the scheduler that calls: its log, state and helpers

HALL, HIM, HID = '水烟阁正厅', '於兰天武', 'champion'
DUEL = os.path.join(txlib.EV, 'duel')
POWER = '运起天邪神功'
MY_BLOWS = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')
HIS_BLOWS = ('春风拂人醉', '远山伴人痴', '飞花逐人香', '柳叶随人笑', '倩影惹人怜', '芦雪碎人影', '彩蝶灼人衣')
POWERED_FOR = 150                                    # heartbeats: the life of his power-up
WINDOW = 3.0                                         # seconds after his power-up line: then the bout is given up
NONE_AFTER = 60.0                                    # seconds without a decision: the bout is given up
LISTEN = 0.15                                        # seconds of one stretch of listening in a bout (patch_duel1): the
                                                     # surrender after a power-up is sent at 3.0 .. 3.0 + LISTEN s


# ---- the bout as arithmetic (combatd.c skill_power and do_attack, std/char.c heart_beat, feature/attack.c) ------
# His numbers, from daemon/class/fighter/champion.c (the one the hall loads), the blade in
# daemon/class/fighter/houndbane.c, daemon/skill/spring-blade.c, daemon/class/fighter/celestial/powerup.c - as the
# helper of the duel lab reads him made anew (tools/duel_lab.py, 2026-12-10):
#   combat_exp 1,000,000; str 30, cor 30, cps 30; force_factor 30, so query_str() is str + force_factor = 60
#   (feature/attribute.c); force (inner strength) 4000 when he is made, max_force 2200 - heal_up adds half his
#   inner art a tick up to that, and nothing brings the 4000 down but spending it: 100 a power-up, 30 a blow that
#   lands (std/force.c hit_ob).
#   blade 80 + 春风快刀 80 -> attack level 120; dodge 125 as read (80 / 2 + 90 would be 130); parry 100 with no
#   art mapped -> 50.  The blade 妖刀狗屠: damage 96 (init_blade(96)).
# A blow of his that lands (combatd.c do_attack): (96 + rand(96)) / 2, plus the move's share (200, 40, 20, 0, 40,
# 40, 40 percent - one of seven at a time, daemon/skill/spring-blade.c), plus (bonus + rand(bonus)) / 2 with
# bonus = 60 + force / 20 + 30 - our force / 25 (std/force.c hit_ob: the factor is spent before it reckons, and it
# comes whole whenever random(his inner art's level 150) is below it - always, at his strength).  The wound is
# that less our armor, and it kills when it is above the effective kee (feature/damage.c receive_wound,
# std/char.c heart_beat); a blow that only drops the kee below zero knocks us out.
#   While he is powered up (150 heartbeats) his attack and dodge levels are 50 higher (a third of his inner art's
#   level 150) and his bellicosity 175 (100 + 150 / 2): his attack chance is then (30 + 175 / 50) / 66.  Nothing
#   he does adds to the damage.
# The course of a heartbeat (std/char.c heart_beat -> feature/attack.c -> combatd.c fight), ours first:
#   we attack with (cor + bellicosity / 50) / (3 x his cps 30), else we guard;  our blow that misses is
#   answered at once by him if he was guarding (a quick blow when random(our cps) < 5, else a riposte: one to
#   do_attack).  Then his heartbeat: a busy body neither attacks nor chats;  he attacks with (his cor + his
#   bellicosity / 50) / (3 x our cps), else guards;  his blow that misses is answered by us if we were guarding.
#   Then his chat, eight in ten heartbeats: one of two - the power-up (busy for three heartbeats: three strikes of
#   ours for certain - only when he is not powered up), or "recover", which has no file and does nothing.
#   When he is busy our next heartbeat is a strike for certain with his dodge and parry powers a third.
#   (SKILL_D is /daemon/skill/ - include/globals.h: d/skill/ holds other copies of these files, never loaded.)
# Our figures are read by tx_run.duel_figure: sword and parry are the base skills, F the art mapped to both (the
# level the game reckons with is half the base skill plus the art, F_SKILL::query_skill); the armor's apply/dodge
# is -14 (helmet, by its weight: std/armor/armor.c setup()) + 5 (boots) - found 2026-12-07.

HIS_EXP, HIS_CPS, HIS_COR, HIS_STR = 1_000_000, 30, 30, 30
HIS_ATTACK, HIS_DODGE, HIS_PARRY = 120, 125, 50      # his skill levels: (base / 2 + art) as the helper reads him
HIS_ART = 150                                        # his inner art's level (query_skill("force")), the power-up's measure
POWER_LEVEL = 50                                     # what the power-up adds to his attack and dodge: a third of 150
POWER_BEL = 175                                      # the bellicosity it adds (100 + 150 / 2)
POWER_FORCE = 100                                    # what it costs of his inner strength
FORCE_FACTOR = 30                                    # champion.c force_factor: in query_str(), spent by a blow that lands
MOVES = (200, 40, 20, 0, 40, 40, 40)                 # the shares of 春风快刀's seven moves
CPS_US, COR_US = 22, 18                              # this body (the save file)


def cube(level):
    return level ** 3 // 3 if level > 0 else 0       # skill_power's part: level^3 / 3 / max_sen * sen


def bout_chance(E, sword, F, parry, dodge=10, bel=0, eff_kee=280, armor=1, force=240, his_force=3000,
                n=20000, seed=20261205):
    """One bout as Monte-Carlo: (win, lost and alive, dead, surrendered).  E our combat experience; sword, F
    (封山剑法) and parry our base levels; dodge our base dodge; bel our bellicosity; eff_kee the effective kee we
    bring; armor our apply/armor; force our inner strength; his_force his (2200 .. 4000, see above).  A bout is
    given up as soon as his three busy heartbeats after the power-up are over without a strike of ours landing
    (visit(): the rest of the power-up is his).  Our heartbeat comes before his in every tick (the lab's
    records; the model of 12-05 had it the other way).  With the figures of the plan's end (exp 215,000, sword
    56, F 129, parry 84, dodge 52, bellicosity 749, effective kee 307, armor 46, inner strength 350, his 4000)
    it says won 0.66, dead 0.06 a bout, won of the decided 0.92; the lab measured in its 86 bouts of 12-10
    (won 0.65, dead 0.08, won of the decided 0.89)."""
    rnd = random.Random(seed)
    ap = E + cube(sword // 2 + F)
    md = E + cube(max(0, dodge // 2 + (-9 if armor >= 46 else 0)))   # the armor's apply/dodge: -14 (helmet, by its
    # weight: std/armor/armor.c setup()) + 5 (boots) - found 2026-12-07; without the armor 0
    pp = E + cube(parry // 2 + F)
    A = (HIS_EXP + cube(HIS_ATTACK), HIS_EXP + cube(HIS_ATTACK + POWER_LEVEL))   # his attack power, his power-up
    D = (HIS_EXP + cube(HIS_DODGE), HIS_EXP + cube(HIS_DODGE + POWER_LEVEL))     # on and off
    P = HIS_EXP + cube(HIS_PARRY)                    # the power-up adds no parry
    a_us = min(1.0, (COR_US + bel / 50.0) / (3.0 * HIS_CPS))
    our_lands = lambda on, third: ap / float(ap + (D[on] // 3 if third else D[on])) * ap / float(
        ap + (P // 3 if third else P))               # do_attack: dodge roll, then parry; a busy victim's powers a third
    his_lands = lambda on: (1 - md / float(md + A[on])) * (1 - pp / float(pp + A[on]))
    win = lost = dead = window = 0
    for _ in range(n):
        g_us = g_his = False                          # guarding (combatd.c fight): the one who did not attack
        busy, on, his = 0, 0, his_force               # his busy heartbeats left; powered up; his inner strength
        while True:
            if busy:                                  # his heartbeat: nothing; ours: a strike for certain
                busy -= 1
                g_us = False
                if rnd.random() < our_lands(on, True):
                    win += 1
                    break
                if not busy:                          # the three strikes are over: surrendered (visit())
                    window += 1
                    break
                continue
            if rnd.random() < a_us:                   # our heartbeat: we attack
                g_us = False
                if rnd.random() < our_lands(on, False):
                    win += 1
                    break
                if g_his and rnd.random() < his_lands(on):   # he was guarding: his answer, at once
                    g_his = False
                    his -= FORCE_FACTOR
                    if blow(rnd, eff_kee, armor, his, force):
                        dead += 1
                    else:
                        lost += 1
                    break
            else:
                g_us = True
            if rnd.random() < (HIS_COR + (POWER_BEL if on else 0) / 50.0) / (3.0 * CPS_US):   # his heartbeat: he attacks
                g_his = False
                if rnd.random() < his_lands(on):
                    his -= FORCE_FACTOR
                    if blow(rnd, eff_kee, armor, his, force):
                        dead += 1
                    else:
                        lost += 1
                    break
                if g_us and rnd.random() < our_lands(on, False):   # we were guarding: our answer
                    g_us = False
                    win += 1
                    break
            else:
                g_his = True
            if not on and his >= POWER_FORCE and rnd.random() < 0.8 and rnd.random() < 0.5:   # his chat: the power-up
                on, busy, his = 1, 3, his - POWER_FORCE
    return win / float(n), lost / float(n), dead / float(n), window / float(n)


def blow(rnd, eff_kee, armor, his_force, our_force):
    """A blow of his that lands: True when it kills - the wound (the damage less our armor) is above the
    effective kee."""
    d = (96 + rnd.randrange(96)) // 2
    d += rnd.choice(MOVES) * d // 100
    bonus = HIS_STR + FORCE_FACTOR                    # query_str(): str + force_factor
    hit = his_force // 20 + FORCE_FACTOR - our_force // 25   # std/force.c hit_ob, the factor spent before
    if rnd.randrange(HIS_ART) < hit:
        bonus += hit
    d += (bonus + rnd.randrange(bonus)) // 2
    return (d - armor if rnd.randrange(d) > armor else 0) > eff_kee


def verdict(E, sword, F, parry, **kw):
    """The figures the gate reads, of one bout: win, dead, first (the share of wins among the
    decided bouts: a visit goes on until one of the two) and window (surrendered)."""
    w, l, d, s = bout_chance(E, sword, F, parry, **kw)
    return dict(win=w, dead=d, first=w / (w + d) if w + d else 0.0, window=s)


'''
s = NEW + tail
with io.open(PATH, 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH, doraise=True)
print('patched tx_duel.py (%d -> %d); it compiles' % (n0, len(s)))
