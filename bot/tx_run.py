"""tx_run.py - the long training of 顾星尘 for the bout against 於兰天武 (scheduler of 2026-12-05).

It replaces tx_sched.py (2026-11-27).  Two defects of that program, both read off its
session logs of 2026-11-30, held the training to a fraction of what the game allows:
a bout that ended inside the reading window of its own `fight` command was never seen
ending by the sparring loop, so the copy stayed "active" and nothing more was started
for the rest of a 25-minute block; and every command took the pending text off the
connection itself (Player.cmd0 consumes it), so whatever the game said while a block
loop was not reading was lost.  Here the connection is read in one place (Events):
every line the game sends goes into a log that the activities read, and a command
only returns its own answer.

What the mudlib does (read in the sources):

  powers      COMBAT_D->skill_power: combat_exp + (base/2 + mapped art)^3 / 3; a skill
              without a level behind it is combat_exp / 2.  Every roll is A / (A + B).
  experience  do_attack: +1 for a blow of ours that lands while our attack power is
              below the other's dodge power (3 in 4), +1 for a blow of his that we turn
              aside while HIS attack power is above OUR dodge power (59 %), +1 for a
              blow of his that lands hard; a quest kill pays half to all of the quest's
              bonus (COMBAT_D->killer_reward) and +1 bellicosity, which is 1/50 of an
              attack a heartbeat more in every later fight (fight()).
  bouts       a non-lethal fight ends with the first blow that does damage (do_attack).
              An NPC takes `fight` at 90 % of gin, kee and sen unless its attitude is
              friendly or it fights already.  The dagger is a shield only: its own
              attack is void (reset_action: no art is mapped on "dagger"), so the bouts
              are pure defence.
  death       a blow wounds while the attacker kills or holds a weapon; a wound larger
              than the effective kee is death at once (heart_beat: eff_kee < 0).  So a
              kill fight is only taken against an opponent who cannot reach that.
  quests      u/cloud/npc/god.c: `quest` in 场院前厅 draws from the tier the combat
              experience puts us in (qlist2000 from 2000), three finished in a row go
              one tier up, an expired one one tier down and halves the kee.  The reward
              settles on the kill; the target must die before task_time.
  limits      potential that is not spent stops at 100; gin limits the lessons (12 each,
              con/3 per heal tick); kee limits the sparring (con/3 + INNER STRENGTH/10 per tick - the
              pool carried, not the skill: feature/damage.c heal_up, read right on 2026-12-10; so the
              kee comes back the faster the more inner strength is carried; `exert recover`: 20 inner
              strength for force-skill/3 + 10 kee).

The loop, decided again after every block from what the game reports:
  lessons  when the unspent potential has come near its cap (lesson_pot): one gin bar at
           柳淳风's turns 7 or so of it into lessons (12 gin each; a lesson is worth more points
           the higher the experience - learn.c - so the potential is spent as late as it can
           be), spare kee into `practice` meanwhile (封山剑法 towards the base skill, for kee
           instead of potential);
  quests   one after the other; a target that is not worth its risk cannot be refused,
           so its clock is waited out where the waiting pays (棺材铺 is two rooms from
           朱鸿雪, and the 伙计 there are bare-handed);
  spar     the dagger in hand, one bout after the other, wherever a wait has to be filled.
The bout against the champion is attempted only when duel_enable is set (see duel_* in
DEFAULT_CFG); tx_duel.py has the arithmetic of the windows.

Usage:  python -X utf8 tx_run.py [minutes]
        python -X utf8 tx_run.py --test gear|spar|quest|lesson|exercise|duel|vermin|pot [minutes]
        python -X utf8 tx_run.py --test bag|shuttle|prey|jade [minutes]
Settings that may be changed while it runs: logs/xingchen/run_cfg.json.
Ends with the STOP file or the time limit; then it walks to 淳风武馆大厅, saves and quits.
"""
import json
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot
import bot2 as b
import tx_boot
import tx_sched as T
import txlib
from txlib import ANSI, CNAME, MYLOG, Player2, connect, go_to, hp, log, now, skills, snapshot, write_record
from bot import Danger

STOP_FILE = tx_boot.STOP_FILE
STATUS = os.path.join(MYLOG, 'status.txt')
CFG_FILE = os.path.join(MYLOG, 'run_cfg.json')
STATE_FILE = os.path.join(MYLOG, 'run_state.json')
EVENTS = os.path.join(MYLOG, 'run_events.log')
ZHU, HALL, INN, STORAGE = T.ZHU, T.HALL_S, '饮风客栈', T.STORAGE

DEFAULT_CFG = dict(
    lesson_cost=150,        # lessons one level of a skill may cost now (a level costs more later)
    lesson_gin=999,         # (was 120: a visit whenever the gin was back) - the gin no longer starts
                            # a visit: a lesson is worth random(int + exp / (1000 + exp / 1000)) points,
                            # 15 at 6k experience and 127 at 300k, so potential is spent as late as it
                            # can be - but it cannot be kept beyond its cap: a blow that would give
                            # +1 gives nothing while 100 are unspent (combatd.c do_attack)
    lesson_pot=85,          # unspent potential from which the visit is made (85 since 2026-12-06 01:05, with
                            # the vermin before the teacher: a round brings up to 14, 85 + 14 stays under
                            # 100, and at 77 there was a visit every three minutes).
                            # A full bar of gin is eleven lessons and a vermin round brings up to 12 - 77 + 11 + 12
                            # stayed under 100 as well.
                            # (Until 2026-12-05 23:50 it was 96: the potential sat at 92 .. 95 for an
                            # hour and the first two rounds of the long run paid 5 and 0 of 22)
    lesson_gin_full=0.85,   # a visit on potential needs the gin at this share of its bar as well
    lesson_minutes=12,      # how long one visit to the teacher may last at most
    spar_keep=0.55,         # a bout starts only above this share of the effective kee (0.70 with two at once)
    practice=True,           # kee the bouts leave unused goes into 封山剑法 (`practice`: 30 kee and 3 inner
                            # strength for (基本剑法 or 招架) / 5 + 1 points, up to the level of that base skill -
                            # cmds/std/practice.c) whenever the model leaves half the kee spare (kee_spare)
    practice_gap=6,          # seconds between two turns of practice in the bouts: a turn is taken
                            # whenever the art is below its base skill, the model leaves kee unused
                            # and the kee is one turn above the bouts' floor (2026-12-06 00:05; before:
                            # 15 seconds and 80 % of the kee)
    lesson_lead=(8, 4),     # 基本剑法 may lead 封山剑法 by so many levels; beyond that the potential goes to the
                            # art (practice can raise the art only to the base skill's level).  The first
                            # number while the bouts against the best partner leave kee unused (practice
                            # closes a gap of several levels within hours: the potential goes to the ceiling),
                            # the second while the kee limits them (2026-12-06; until then one number, 5,
                            # and from 00:00 to 03:50 the single 8).  A level of the art is worth twice
                            # one of the base for the parry power (half the base plus the art, cubed).
    recover=True,           # `exert recover`: 20 inner strength for kee, when kee is low
    vermin=True,             # the rats of the inn and the flies of the butcher's (VERMIN) killed whenever
                            # they are back: +1 bellicosity a kill, and while our attack power is below
                            # their dodge power +1 experience, +1 potential and +1 point of 剑法 a blow
    vermin_again=420,        # a room is looked at again this many seconds after its vermin were killed (the
                            # rooms are reset 400 .. 800 s after their last reset: run/config.linux
                            # "time to reset: 800", randomized) ...
    vermin_recheck=240,      # ... and this many seconds after a look that found it empty
    vermin_exp_min=0,        # always on.  (Until 2026-12-05 23:39 it was 10,000, "there the eight 伙计 stop
                            # paying, and before it their bouts are worth three times a round": they stopped at
                            # 9,700, and every landed blow is +1 exp +1 potential +1 sword point, every kill
                            # +1 bellicosity, i.e. attack speed - which limits the bouts from 10k on)
    pot_exp_min=190000,      # from this experience on a share of the time goes to 采药老者 (pot_fight):
                            # bare-handed blows against a dodge power of 205k are +1 potential each,
                            # and potential is what the skill levels are bought with.  Every blow of
                            # his we dodge makes him stronger and that never comes down (POT_PARTNER),
                            # so the stretch pays the more the higher our experience is when it begins:
                            # about 200 an hour at 30k, 600 at 100k for 2.6 h, 800 at 200k for 6 h
                            # (model; 90 measured at 9k).  And a blow pays nothing while our bare
                            # attack power (experience + the cube of the fists: 2.3k on 12-06, 7.3k
                            # on 12-12) is above HIS dodge power - 205k for a fresh copy, more for one
                            # that has grown (patch_potwarm: POT_AP_MAX; pot_open looks at that).
                            # Until 2026-12-06 04:10 it was 80,000 - his least
                            # valuable hour; a lesson gives 95 points at 200k and 57 at 100k.
    pot_sword_stop=200,      # ... while the base sword skill is below this (it can be learned to 130)
    regenerate=True,         # `exert regenerate` at the teacher's: 20 inner strength for 20 gin
                            # (d/force/regenerate.c; inner strength grows back 10 in 10 s).  A lesson
                            # costs 12 gin and the bar refills by con / 3 = 5 in 10 s (heal_up), so
                            # without it at most about 150 lessons an hour - less than the old man
                            # brings, and unspent potential is lost past 100 (2026-12-06)
    regen_pot=50,            # ... while this much potential is still unspent: lower, the inner
                            # strength is left for `exert recover` and practice in the bouts; and none
                            # at all (101) while the all-the-time exercise goes on, in every lesson
                            # path (regen_floor, patch_cycle10e, 2026-12-10): the strength above the
                            # maximum is the exercise's own work
    lesson_pot_fast=93,      # a visit to the teacher also when the potential has come this near its
                            # cap while the gin is still low, as long as there is strength to turn
                            # into gin (bags and the old man bring it faster than the bar refills)
    pot_minutes=45,          # how long one stretch with him may last
    pot_gap_min=25,          # between two stretches: the room is cleaned up 1200 s after the last
                            # player left it and he is made anew at home (feature/clean_up.c)
    pot_wait_s=420,          # when he was lost after all: waited for at home for this long (the room's
                            # reset, every 400 .. 800 s, brings him back: return_home)
    pot_spent_min=360,       # after he landed more blows than we did: this many hours without him
    bag=True,                # bags (BAGS, bag_fight): NPCs that hold a weapon they have no art for - they
                             # never strike - take a bout while their kee is at 90 % or more and dodge
                             # better than we strike: +1 experience, +1 potential and +1 point of 基本拳脚
                             # for every blow of ours that lands, and it costs us no kee (2026-12-06)
    bag_min=30,              # ... when the best of them promises this much potential an hour (bag_rate)
    bag_minutes=15,          # how long one block with a bag may last (11 .. 34 rooms from the partners)
    bag_share=0.5,           # the share of the clock a paying bag gets (until 2026-12-07 it was the bouts' share, mix[0]).
                             # Hot: with the prey ladder on, a bag is for the end - a lesson is worth three times the
                             # points at 230k experience that it is at 29k (learn.c), and potential cannot be kept
    bag_lost_min=20,         # a bag that was not in its room: this many minutes without it
    prey=True,               # prey (PREY, prey_fight): an NPC to `kill` that attacks fast and lightly and
                             # cannot be worn down - the fight goes on while the kee lasts (2026-12-06)
    prey_min=400,            # ... when its fight promises this much experience an hour and more than the bouts
    prey_minutes=12,         # how long one block with prey may last (33 rooms from the hall)
    prey_keep=50,            # percent of the effective kee to leave the room for at (the body flees at 25)
    prey_back=85,            # ... and to come back from
    prey_back_min=85,        # hot (2026-12-09 08:30): rest() also ends here when no cast is to be had without
                             # waiting - fewer than 20 inner strength left (see rest(); E record 十八.ee)
    prey_drink=0,            # hot (2026-12-09 09:00): at a stop for the kee a sip of water when the water is below this
                             # (0: off) - the loop need not leave the room for it (see rest(); E record 十八.ee)
    prey_wimpy_out=0,        # hot (2026-12-09 10:30): the body's flee line next door to the prey; 0 = the road's (wimpy).
                             # The prey's own line there saves two `set wimpy` a stop (see line_to; E record 十八.ff)
    prey_gin_fill=0,         # hot (2026-12-09 11:00): at a stop next door, the gin below this share of its bar and the
                             # kee up to its line: `exert regenerate` for the inner strength carried, none waited for
                             # (0: off; see rest(); E record 十八.gg) - combatd.c pays by the gin's percentage
    prey_wimpy=50,           # the body's own flee line while it fights prey (`set wimpy`, for the block only): what the
                             # prey can land in ONE heartbeat must stay below it.  heart_beat looks at kee, sen or gin
                             # every second before anything else; a body knocked below zero in a KILL fight is dead
                             # (feature/attack.c remove_enemy refuses while it is killing us; COMBAT_D->fight hits an
                             # unconscious victim every beat).  2026-12-07 08:17: six blows of the camp in fourteen
                             # seconds took the kee from 153 to 29 - the line of 25 held by 16.
    prey_only=[],            # the prey that may be chosen, by name (游客, 小兵, 瓜农, 渔夫, 衙役); empty: all of PREY.
                             # A prey that is not named here is measured first: `--test prey N <name>` does not look here
    prey_calib={},           # per name: what its fight really pays over what prey_plan says, in place of the entry's
                             # `calib` - a measurement is used without a restart (2026-12-07)
    prey_k={},               # per name: how many bodies are set on us at once, in place of the entry's `k` - the kee a
                             # fight costs is decided by it, and the inner strength decides what it can carry
    mix=(0.5, 0.5),          # shares of the time (bouts, the old man) while he is on the list
    lesson_sword=True,       # whether lessons may raise 剑法, the base sword (patch_cycle9c): the prey's do as
                             # before; the shuttle's never do - by the duel model 54 -> 80 is worth +0.006 of the
                             # bouts won first, a level of 封山剑法 about +0.002
    shuttle=False,           # hot (patch_cycle9, 2026-12-09): the shuttle - potential from the old man or a bag,
                            # spent at the hall, exercise rounds in between - instead of the prey and the shares
    shuttle_minutes=45,     # ... how long one call of it may last (routine calls it again while the key is on)
    shuttle_lead=1,         # ... it runs while 封山剑法 is this many levels below what the experience allows
                            # (cap_raw).  At the cap its lessons would go into the base sword alone, and the prey
                            # pays more there: its experience lifts the cap, a level of it in about three hours,
                            # and the shuttle comes back by itself
    shuttle_exercise=True,  # ... its exercise rounds: the maximum of the inner strength, and with it the kee's;
                            # while they go on (the maximum below its goal) no strength is turned into gin
    shuttle_gin=80,         # ... the source is left when the potential is at its cap AND the gin is here (percent):
                            # exercise asks for 70 % of the gin, and with a fast source (芙云, the old man) a
                            # round trip is two minutes - the gin would never come up to it.  What the source
                            # gives in the wait runs into the cap of 100 (it is in surplus there); its
                            # experience does not, so the wait is taken at the source and not at the hall
    shuttle_gin_ex=95,       # ... the same while the shuttle's exercise goes on (patch_cycle10c, 2026-12-10).  The lessons an
                            # hour are set by the gin's healing alone (about five a tick, eleven a lesson: 140 .. 150), whatever
                            # the length of a leg; `exercise` asks for 70 % of the gin and a leg starts at 40 % of the bar, so
                            # the kee that heals before the gin is up there is lost: the last 40 seconds of a leg can be
                            # turned into inner strength at 80, the last 110 at 95 (240 .. 290 points an hour, about 480)
    mix_quest=0.0,           # share of the quests when they are on (attack power >= quest_min_ap): 0 - a quest
                            # then is a walk, a wait for the clock of a skipped one and a risk, for about as much
                            # potential as a quarter of an hour with the old man (2026-12-05: 4 done, 127 skipped)
    quest_min_ap=60000,      # quests only from this attack power on: below it most of a quest is a
                            # walk and the wait for a skipped one's clock (2026-12-05: 3 done, 98
                            # skipped in four hours), and the bouts and the vermin pay more
    skill_target=110, parry_target=60,
    food_keep=3,            # buns carried
    bel_cap=900,            # bellicosity (杀气) up to which quests are still killed: from 960 on the body
                            # turns berserk at whoever walks in (feature/attack.c init: random(杀气/40) > cps)
    wimpy=25,                # the body's own flee line (percent of kee, gin, sen) - kept from the old runs
    duel_enable=1,           # the bout against 於兰天武 (tx_duel.py): when the model of the bout says so
    duel_exp_min=230000,     # ... and not below this experience (was 300k: the model of 2026-12-05
                             # evening says the skills decide - with 剑法 and 封山剑法 130, 招架 84,
                             # effective kee 295 and inner strength 298 ours are 89.0 % of the decided
                             # bouts at 150k (dead 8.7 %), 89.6 % at 200k (8.4 %), 90.5 % at 300k).
                             # 230k since 2026-12-06 (was 200k): learn.c lets a martial skill rise only
                             # while level^3 / 10 <= experience, and 130^3 / 10 = 219,700
    duel_first_min=0.90,     # of the decided bouts (a win of ours or our death) at least this share ours
    duel_dead_max=0.08,      # and at most this share of all bouts deadly
    duel_first_floor=0.85,   # the same share once nothing has improved for duel_patience_h hours
    duel_patience_h=24,
    duel_armor=46,           # our apply/armor in the model at most: 1 is the cloth alone, 46 with 象皮战靴 and
                             # 紫铜战盔 worn (京师, bought and put on 2026-12-06 05:33); the model counts the
                             # lesser of it and R['armor'], which gear_up reads from what is worn
    duel_his_force=3000,     # his inner strength in the model: 2200 is his cap, 4000 what he is made with
    duel_eff_min=95,         # percent of effective kee a bout is started with (a wound heals slowly)
    duel_minutes=120,        # how long one visit to the hall may last
    duel_pause_hours=6,      # training again after a death in the hall before the next visit
    shield=False,            # hot (patch_shield1, 2026-12-11): the 牛皮盾 (leather shield, 340 wen at 京师武器店;
                             # armor 5, apply/defense 3, apply/dodge -2) - bought and put on once at the start of a
                             # session (shield_trip), taken up and put on again by gear_up and salvage like the boots
                             # and the helmet.  The duel model keeps counting duel_armor (46): the shield is not in it
    literate_goal=0,         # hot (patch_cycle10, 2026-12-10): 读书识字 up to this level from 魏无极 of 雪亭镇书院 (five
                             # silver once; a lesson costs 11 gin and 1 potential and is worth at most one level) - 0: never.
                             # It is what the jade below needs: a study of it gives 读书识字/5 + 1 points of 基本内功, and
                             # the cap of the inner strength's maximum is ten more with every level of that skill
                             # (基本内功 26: 360, 40: 520).  40 is about 350 lessons, 45 about 480
    literate_gin=55,         # ... the lessons are made down to this share of the gin bar (percent); what is left of the
                             # bar goes into the lessons of the hall as before
    jade=False,              # hot: 青石村's 玉佩 - the quest for it (three marks that are not saved: again in every
                             # session) and `study jade` in the waits while 基本内功 is below force_goal.  A study
                             # costs 21 sen and the sen grows back by 5 a tick: about 80 an hour, beside everything else
    force_goal=40,           # ... the jade teaches 基本内功 up to 40 (d/green/obj/jade.c, cmds/std/study.c)
    study_floor=40,          # ... no study below this share of the sen: the body flees from any fight below a quarter of it
    jade_again_min=10,       # ... a step that did not succeed yet (the drunk still has wine of his own): the quest is
                             # tried again after this many minutes
    exercise_gin=72,         # hot (patch_cycle10b, 2026-12-10): the share of the gin (percent) an exercise round between two
                             # bouts with a bag, or in a refusal gap, asks for - exercise.c asks for 70; the round where a
                             # shuttle leg ends keeps 75.  The gin is below it for the first two thirds of a leg (the lessons
                             # took it): from here on the kee that healed since goes into the inner strength as well
    exercise_exp_min=340000, # from this experience on the bouts pay little (保镖 and 水烟阁司事 need our
                             # dodge power below their attack power, 343k / 346k): all the kee goes into
                             # the inner strength then - a quarter of its maximum is added to the kee
    exercise_early_goal=200, # before that, a share of the time while the maximum is below this: every
                             # point makes heal_up give a tenth of a kee more a tick, and the bouts are
                             # what the kee limits from 45k experience on
    exercise_share=0.34,     # that share of the time (a block of exercise_minutes, then thrice that of bouts)
    exercise_minutes=10,     # how long one block of exercise may last
    exercise_bag=True,       # ... taken beside the best bag while one pays (patch_cycle10d, 2026-12-10): the bag never
                             # strikes, so the kee heals for the exercise as in the hall, and its bouts pay experience
                             # (about 550 an hour) for the waits between two rounds; with the hall's lessons left out
                             # the gin stays whole and a round is made whenever the kee is spare.  No bag, or the
                             # key off: the round in 淳风武馆大厅 as before
    exercise_goal=0,         # the inner strength's maximum that the all-the-time phase of exercise_due goes to (0: the
                             # cap of exercise_cap, 270 on 2026-12-07).  A stage of it can be had before the cap: the
                             # fights with prey are limited by the kee where many strong bodies land more of it than
                             # heal_up and recover bring back (prey_plan: `have` against `need`)
    session_hours=8,        # a fresh login recomputes max_kee / max_gin from the age
    spar_real=1.5,           # hot (2026-12-07 23:20): what the bouts really pay over what spar_plan says - SPAR_REAL;
                             # 1.0 in run_cfg.json since the bouts with the 保镖 were measured (E record 十八.z)
    spar_restart=1.2,        # hot: the seconds the restart of a bout and the reading take in _plan (4.4 measured then)
)

# What this run has seen: rooms without a route, targets with a grudge (they attack on sight
# once a kill was begun and not finished: is_killing survives until the NPC is gone), counters.
R = dict(bad_rooms=[], wanted={}, kills={}, hit={}, quest_done=0, quest_skip=0, quest_fail=0,
         spar_bouts=0, spar_lost=0, lessons=0, practices=0, deaths=0, bel=0, vermin_t={}, vermin_empty={}, vermin_kills=0,
         mix_t={}, pot_end_t=0.0, pot_spent_t=0.0, pot_bouts=0, pot_landed=0, regens=0,
         bag_bouts=0, bag_landed=0, bag_lost={}, armor=1, prey_fights=0, prey_left=0, prey_lost={},
         shield_after=0.0)     # (patch_shield1) when a shield trip may be asked for again
EV = None                     # the Events log of the current connection
SESSION_END = None            # when the session is to end (main): waits are cut short there


def cfg():
    c = dict(DEFAULT_CFG)
    try:
        c.update(json.load(open(CFG_FILE, encoding='utf-8')))
    except (OSError, ValueError):
        pass
    return c


def load_state():
    try:
        d = json.load(open(STATE_FILE, encoding='utf-8'))
    except (OSError, ValueError):
        d = {}
    for k in ('bad_rooms',):
        R[k] = list(d.get(k, []))
    for k in ('wanted', 'kills', 'hit'):
        R[k] = dict(d.get(k, {}))
    for k in ('quest_done', 'quest_skip', 'quest_fail', 'spar_bouts', 'spar_lost', 'lessons',
              'practices', 'deaths', 'bel', 'duel_deaths', 'vermin_kills', 'regens'):
        R[k] = int(d.get(k, 0))
    for k in ('duel_after', 'duel_progress_t', 'exercise_end', 'pot_end_t', 'pot_spent_t',   # moments of the book-keeping
              'shield_after'):
        R[k] = float(d.get(k, 0))
    for k in ('vermin_t', 'vermin_empty'):        # per vermin room: when its vermin were killed last / it was seen empty last
        R[k] = dict(d.get(k, {})) if isinstance(d.get(k), dict) else {}
    for k in ('mix_t',):                           # seconds given to each kind of block since the mix was last reset
        R[k] = dict(d.get(k, {})) if isinstance(d.get(k), dict) else {}
    for k in ('pot_bouts', 'pot_landed', 'bag_bouts', 'bag_landed', 'prey_fights', 'prey_left'):
        R[k] = int(d.get(k, 0))
    R['armor'] = int(d.get('armor', 1))            # the cloth alone until gear_up has seen what is worn
    R['spar_meas'] = dict((k, list(v)) for k, v in d['spar_meas'].items() if isinstance(v, list) and len(v) == 3)         if isinstance(d.get('spar_meas'), dict) else {}   # per room of a partner: [blows, seconds, when] (measured_cor)
    for k in ('bag_lost', 'prey_lost'):             # a room to leave alone for a while: until when (bag not there / prey lost)
        R[k] = dict(d.get(k, {})) if isinstance(d.get(k), dict) else {}
    for k in ('duel_best', 'duel_fig'):
        R[k] = list(d.get(k, []))


def save_state():
    json.dump(R, open(STATE_FILE, 'w', encoding='utf-8'))


def event(kind, text):
    """One line per finished block: the record the rates are read from."""
    with open(EVENTS, 'a', encoding='utf-8') as fh:
        fh.write('%s\t%s\t%s\n' % (now(), kind, ANSI.sub('', text)))
    log('%s: %s' % (kind, text))


# ---- numbers of the game ---------------------------------------------------------------------------

CN = {'一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}


def cn_int(s):
    """CHINESE_D->chinese_number read back: 十五 / 四十 / 一百 / 一百零五."""
    total = cur = 0
    for ch in s:
        if ch == '十':
            total += (cur or 1) * 10
            cur = 0
        elif ch == '百':
            total += (cur or 1) * 100
            cur = 0
        elif ch == '零':
            continue
        elif ch in CN:
            cur = CN[ch]
    return total + cur


def cn_time(s):
    """Seconds in "五分零秒" / "五十秒" / "一分四十秒"."""
    sec = 0
    for num, unit in re.findall(r'([一二两三四五六七八九十百零]+)(秒|分|小时|天)', s):
        sec += {'秒': 1, '分': 60, '小时': 3600, '天': 86400}[unit] * cn_int(num)
    return sec


def lv(sk, name):
    return sk.get(name, (0, 0))[0]


def cube(level):
    """skill_power's cube part: (level^3 / 3 / max_sen) * sen with max_sen = sen = 100."""
    return level ** 3 // 3 // 100 * 100 if level > 0 else 0


def dodge_apply():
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


def powers(sk, E):
    """(attack power with the sword, dodge power, parry power with a weapon in hand)."""
    ap = E + cube(lv(sk, 'sword') // 2 + lv(sk, 'fonxansword')) if T.sword_mode(sk) else E // 2
    md = E + cube(max(0, lv(sk, 'dodge') // 2 + dodge_apply()))
    pp = E + cube(lv(sk, 'parry') // 2 + max(lv(sk, 'fonxansword'), lv(sk, 'spring-blade')))
    return ap, md, pp


def defence(A, md, pp, bare):
    """Share of his blows we turn aside: the dodge roll first, then the parry (doubled
    against a bare-handed attacker while we hold a weapon: do_attack)."""
    if A <= 0:
        return 1.0
    pd = md / float(md + A)
    pp = 2 * pp if bare else pp
    return pd + (1 - pd) * pp / float(pp + A)


# ---- the quest targets --------------------------------------------------------------------------------
# name: ([(room, copies), ...] nearest first, id, kind, attack power, his damage a blow, his kee,
#        his dodge power, his parry power against a weapon, wanders, wimpy)
# wimpy  the NPC's env/wimpy (percent of kee): at or below it he runs from the fight at every
#        heartbeat (std/char.c heart_beat -> GO_CMD->do_flee).  Up to 15 the chase below still
#        finishes him; from 20 on he is never low enough for one blow to take him below zero.
# kind  'void'  holds a weapon no art of his is mapped on: such a wielder never strikes
#              (reset_action hands the weapon's "actions" on, which only "verbs" exist as)
#       'bare'  bare hands: his blows can land - and wound, for we are killing him
#       'armed' strikes with a mapped weapon
# The powers follow skill_power from the NPC files (attributes not set there are random: the
# middle of 10..30 is assumed); see qtargets.py / ktargets.py of the evidence.
QUESTS = {
    '农夫': ((('雪亭镇街道4', 2),), 'farmer', 'bare', 10, 18, 200, 10, 0, False, 60),
    '鸨母': ((('怡红院', 1),), 'mother', 'bare', 41600, 8, 200, 5, 0, False, 0),
    '樵夫': ((('桑邻药铺', 1),), 'woodcutter', 'bare', 70, 20, 200, 70, 0, True, 10),
    '书生': ((('曲桥5', 2),), 'scholar', 'bare', 5, 16, 200, 5, 0, False, 100),
    '仆役': ((('柴房', 2),), 'servant', 'bare', 50, 18, 200, 50, 0, False, 0),
    '旅客': ((('饮风客栈', 2),), 'traveller', 'bare', 3600, 14, 250, 5400, 0, True, 0),
    '玄真': ((('石英岩石阶2', 1),), 'xuan', 'bare', 750, 15, 400, 1600, 0, False, 0),
    '知客僧': ((('山烟寺山门', 2), ('山烟寺前广场', 2)), 'bonze', 'bare', 4600, 16, 300, 4600, 0, False, 0),
    '圆春': ((('后厅', 1),), 'yuan', 'bare', 6600, 13, 220, 6600, 0, False, 0),
    '惜春': ((('内书房2', 1),), 'shi-chung', 'bare', 14000, 14, 220, 10200, 0, False, 0),
    '跛僧人': ((('庭园', 1),), 'bonze', 'bare', 5100, 16, 450, 5100, 0, True, 0),
    '药僧': ((('流云轩', 1),), 'bonze', 'bare', 8300, 20, 300, 5300, 0, False, 0),
    '船夫': ((('江北渡口', 1),), 'boater', 'bare', 43100, 16, 220, 2600, 0, False, 0),
    '李火狮': ((('淳风武馆教练场', 1),), 'trainer', 'bare', 17200, 16, 250, 4100, 0, False, 0),
    '化缘和尚': ((('斋院', 1),), 'monk', 'bare', 31300, 18, 350, 12600, 0, False, 0),
    '郑屠夫': ((('镇北肉铺', 1),), 'butcher', 'bare', 44100, 18, 300, 44100, 0, False, 0),
    '袭人': ((('沁芳亭', 1),), 'shi', 'bare', 16000, 13, 220, 9600, 0, False, 0),
    '昭仪': ((('后院书房', 1),), 'zauyi', 'armed', 4500, 28, 270, 5100, 2000, False, 0),
    '弈者': ((('香茗坊二楼', 1),), 'player', 'void', 0, 0, 200, 21800, 0, False, 0),
    '宝官': ((('赌场2', 1),), 'judge', 'void', 0, 0, 200, 250, 3500, False, 0),
    '裁缝': ((('布庄', 1),), 'tailor', 'void', 0, 0, 200, 1600, 1600, False, 0),
    '杂货贩': ((('杂货铺', 1),), 'seller', 'void', 0, 0, 200, 6200, 0, False, 0),
    '贵公子': ((('福林酒楼2', 1),), 'youngman', 'void', 0, 0, 220, 5100, 5100, False, 50),
    '芳绫': ((('禁闭房', 1),), 'funlin', 'void', 0, 0, 250, 16200, 1000, False, 0),
    '王铁匠': ((('打铁铺子', 1),), 'wang', 'void', 0, 0, 200, 200, 0, False, 0),
    '扫地僧': ((('塔林', 1),), 'bonze', 'void', 0, 0, 200, 200, 0, False, 0),
    '茶工': ((('茶场', 6),), 'worker', 'void', 0, 0, 200, 800, 800, False, 0),
    '柳绘心': ((('书房', 1),), 'liuh', 'armed', 56458, 25, 170, 286791, 73000, False, 0),   # see NEVER
    '趟子手': ((('镖局', 1),), 'bfighter', 'void', 0, 0, 300, 11100, 15200, False, 30),
    '兵器贩子': ((('兵器屋', 1),), 'weaponor', 'void', 0, 0, 300, 61600, 10000, False, 0),
    '独眼头陀': ((('石板大道', 1),), 'monk', 'void', 0, 0, 600, 81300, 30000, False, 0),
    '卧龙岗强盗': ((('卧龙岗', 2),), 'gangster', 'void', 0, 0, 300, 12600, 15200, False, 0),
    '刘安禄': ((('淳风武馆大门', 1),), 'liu', 'void', 0, 0, 400, 25000, 76600, False, 0),
    # added 2026-12-05 evening (bot/tools/npc_survey.py: the powers from the NPC files, the kee from
    # the age as race/human.c sets it) - they were "not in the table" and so skipped at every draw
    '郑屠夫': ((('镇北肉铺', 1),), 'butcher', 'bare', 44166, 22, 220, 44166, 44166, False, 0),
    '明心': ((('练功房', 1),), 'ming-shin', 'bare', 5333, 30, 295, 5333, 5333, False, 0),
    '清虚': ((('练功房', 1),), 'ching-shiu', 'bare', 11125, 24, 320, 11125, 10576, False, 0),
    '彩衣少女': ((('碎石小径', 2),), 'girl', 'armed', 42666, 32, 140, 73000, 1333, False, 0),
}
# Never attacked, whatever the numbers say: 柳淳风's only daughter (d/snow/npc/girl.c: her dodge power is
# 287k with 身法 70, not the 12k the table had from the first reading, and she strikes back with a sword)
NEVER = {'柳绘心'}

# bare-handed partners for the bouts (combatd.c: a blow wounds only while the attacker kills or
# holds a weapon, so nobody is ever hurt here).  From the NPC files: attack power A = exp +
# (unarmed/2 + art)^3/3, cor (not set in the file: the middle of the random 10..30), copies in
# the room, and `bonus`: what do_attack calls damage_bonus - str + force_factor, plus the inner
# art's hit_ob for the two 天邪神功 fighters (force/20 + factor - our force/25).  A blow does
# (bonus + random(bonus))/2 at most, less by dmg_mult.
PARTNERS = [
    dict(room='棺材铺', id='waiter', name='伙计', copies=8, A=10000, exp=1000, bonus=30, cor=35),
    dict(room='镇北肉铺', id='butcher', name='郑屠夫', copies=1, A=44100, exp=2500, bonus=29, cor=20),
    dict(room='淳风武馆教练场', id='trainer', name='李火狮', copies=1, A=17200, exp=3000, bonus=27, cor=20),
    dict(room='江北渡口', id='boater', name='船夫', copies=1, A=43100, exp=1500, bonus=27, cor=20),
    # 2026-12-06: between 船夫 (43k) and 保镖 (343k) there was nothing, and a single bare-handed
    # partner whose blows are weak leaves the whole kee to practice.  Read from their files (the
    # attributes they do not set are drawn at random 10..30 when the game makes them: the middle):
    # 上官钰翎, d/latemoon/park/npc/girl_yu.c - 紫翎小轩, 30 rooms from the hall through 晚月庄's
    # park; unarmed 20, no art on it, no force art mapped (force_factor 20 does nothing then):
    # a blow is str alone.  attitude peaceful: npc.c's accept_fight (奉陪) while her kee is above 90 % -
    # we hold only the dagger, with which nobody strikes, so nothing wounds her.
    dict(room='紫翎小轩', id='yulin', name='上官钰翎', copies=1, A=80333, exp=80000, bonus=20, cor=20),
    # 苗郁淑, d/latemoon/room/npc/yushou.c - 后厅 (with 圆春, 6.9k, who keeps out of it); unarmed 40
    # with 柔虹指 60 mapped: the art's actions carry "force" 80 .. 140, i.e. damage_bonus x 1.8 .. 2.4,
    # and it has no hit_ob; armor 100 (we do not strike anyway); default attitude.
    dict(room='后厅', id='yushou', name='苗郁淑', copies=1, A=185666, exp=15000, bonus=38, cor=20),
    dict(room='张百万家2', id='guard', name='保镖', copies=5, A=343300, exp=10000, bonus=29, cor=56),
    dict(room='水烟阁半山亭', id='watcher', name='水烟阁司事', copies=1, A=345700, exp=60000, bonus=89, cor=23),
    dict(room='聆啸厅', id='yen wei', name='颜违', copies=1, A=846000, exp=270000, bonus=119, cor=23),
]


def dmg_mult(E, e):
    """What is left of a blow's damage after "Let combat exp take effect" (do_attack): while
    random(defender's exp) > attacker's exp the damage loses a third, the roll halving each
    time - so a weak NPC's blow shrinks as our experience grows."""
    r, p, cur, df = 0.0, 1.0, 1.0, max(E, 1)
    while True:
        pk = max(0.0, df - e - 1) / df
        r += p * (1 - pk) * cur
        if pk <= 0:
            return r
        p, cur, df = p * pk, cur * 2 / 3, df // 2


STEP = 0.7                 # seconds a room costs on a walk (measured 2026-12-05: 0.5 .. 0.6)
BLOW = 35                  # our damage a blow with the bamboo sword (checked against the kills)
RATE = 0.29                # our blows a heartbeat: (cor 18 + bellicosity / 50) / (3 * cps 20.5)
ACCEPT = ('奉陪', '出招吧', '进招', '加油')   # what an NPC says when it takes `fight` (npc.c)
END_WORDS = ('承让', '佩服，佩服', '果然高明')   # winner_msg / loser_msg of combatd.c


# ---- the event log ------------------------------------------------------------------------------------

class Dead(Exception):
    """The game declared the character dead (你死了)."""


DIED_IN = [None]           # (room, inventory listing before the fight) of the fight that is on - tx_duel.visit,
                          # prey_fight; cleared at the top of a turn of the loop.  A death leaves all we carried
                          # in a corpse in that room (after_death -> salvage)


class Events:
    """Every line the game sends, in one place.  The text of the connection is cumulative
    (MudClient.text); whatever was pumped - by a command or by drain() - is taken here and
    cut into lines, complete ones only."""

    def __init__(self, c):
        self.c, self.seen, self.pending, self.buf, self.last = c, len(c.text), '', [], time.time()

    def check(self):
        c = self.c
        if len(c.text) > self.seen:
            self.pending += ANSI.sub('', c.text[self.seen:])
            self.seen = len(c.text)
            self.last = time.time()
            if '\n' in self.pending:
                lines = self.pending.split('\n')
                self.pending = lines.pop()
                self.buf.extend(l.strip() for l in lines)
        return self.buf

    def take(self):
        lines, self.buf = self.buf, []
        return lines

    def drain(self, quiet=0.2, limit=2.0):
        """The lines since the last take; waits until the game has been silent for `quiet`
        seconds (at most `limit`).  _pump blocks up to 0.2 s when nothing arrives, so an
        idle caller is paced by it."""
        t0 = time.time()
        while True:
            self.c._pump()
            self.check()
            if self.c.closed or time.time() - self.last >= quiet or time.time() - t0 >= limit:
                break
        return self.take()


def ask(p, cmd, quiet=0.25, limit=2.0):
    """One command and its answer.  The answer has gone through the event log as well, so a
    caller that watches for events must look at it too (the answer may already hold them)."""
    t = p.cmd(cmd, 2.5)
    p.c.consume()
    EV.check()
    return ANSI.sub('', t) + '\n' + '\n'.join(EV.drain(quiet, limit))


def watch(lines):
    """Lines of the log: what they mean for a fight we are in.
    ('end', won) a bout ended (the winner says 承让, the loser 佩服 - our own words are
    shown to us as 你…), 'down', 'fled', 'dead' (raises), 'won' (a quest kill paid),
    or None."""
    for s in lines:
        if not s:
            continue
        if '眼前一黑' in s:
            return 'down'
        if '慌里慌张' in s:
            return 'fled'
        if '你死了' in s:
            raise Dead('killed')
        if '恭喜你' in s or '你被奖励了' in s:
            return 'won'
    for s in lines:
        if any(k in s for k in END_WORDS):
            return 'end', (s.startswith('你') == ('承让' in s))
    return None


def stopped():
    return os.path.exists(STOP_FILE)


# status_msg of combatd.c: what the game prints about us after every blow that lands, with
# the band of the kee (in percent of the maximum) that each line means
BANDS = (('充满活力', 100, 100), ('似乎有些疲惫', 95, 100), ('看起来可能有些累了', 90, 95),
         ('动作似乎开始有点不太灵光', 80, 90), ('气喘嘘嘘', 60, 80), ('似乎十分疲惫', 40, 60),
         ('头重脚轻', 30, 40), ('力不从心', 20, 30), ('摇头晃脑', 10, 20))


def kee_band(lines, eff):
    """(low, high) of the kee at the moment of a blow, from the status line after it; None."""
    for s in lines:
        if '( 你' in s:
            for key, low, top in BANDS:
                if key in s:
                    return low * eff // 100, top * eff // 100
    return None


# ---- upkeep ------------------------------------------------------------------------------------------

def restock(p, c, back):
    """Buns from the inn (15 coins each): food is what makes the inner strength grow back
    (heal_up), and the inner strength is kee (`exert recover`).  Back to `back` afterwards."""
    if not go_to(p, INN):
        return False
    for _ in range(3):
        # The inn keeps coins on its floor (its room reset makes them anew); taking them is allowed
        # (the user, 2026-12-06).  A bun is paid in coins only (no change: feature/finance.c), and
        # on 2026-12-06 16:30 the last bun was eaten with twelve coins left: nothing could be bought,
        # and the bouts with the prey left the room for the inn every half minute for an hour and a half.
        if tx_boot.coins(p) >= 30 * c['food_keep']:
            break
        ask(p, 'get all', 0.4, 2.0)
    have = carried(p)
    n = c['food_keep'] * 2 - sum('Dumpling' in l for l in have.split('\n'))
    n = min(n, tx_boot.coins(p) // 15)
    for _ in range(max(0, n)):
        if '买下' not in ask(p, 'buy dumpling from waiter', 0.3, 1.5):
            break
    if back and back != INN:
        go_to(p, back)
    return True


RESTOCK_NEXT = [0.0]       # when a restock may be tried again after one that got nothing


def buns(p):
    """How many buns (包子, Dumpling) are carried."""
    return sum('Dumpling' in l for l in carried(p).split('\n'))


def upkeep(p, st, c, back):
    """Water and food, from whatever `hp` says (heal_up: without water nothing grows back,
    without food no inner strength)."""
    if st.get('water') and st['water'][0] < 70:
        if p.room() is None or not T.water(p, back):
            raise RuntimeError('no water (in %s)' % p.room())
        st = hp(p)
        T.kee_now(st)
    if st.get('food') and st['food'][0] < 40 and not buns(p):
        if time.time() >= RESTOCK_NEXT[0]:
            restock(p, c, back)
            st = hp(p)
            T.kee_now(st)
            if not buns(p):                   # nothing was to be had: no walk to the inn every loop
                RESTOCK_NEXT[0] = time.time() + 600
                log('upkeep: no buns to be had (in %s, %d coins) - not again for ten minutes' % (p.room(), tx_boot.coins(p)))
    if st.get('food') and st['food'][0] < 1:
        T.eat_food(p, st)
    return st


REPEAT = ['', 0]           # the last input and how often it was sent in a row
CMD0 = bot.Player.cmd0    # the original, kept before the guard below replaces it


def cmd0(self, line, timeout=2.0):
    """Every input of this program goes through Player.cmd0 (txlib.hp and txlib.skills call
    it directly).  The game kicks a player after 31 identical inputs in a row (feature/alias.c
    process_input: the 侮天鬼王 sends it off with `quit` - on 2026-12-05 15:23 that ended a
    lesson wait in which only `hp` had been sent for six minutes), so the 24th repetition is
    preceded by another harmless reading."""
    if line == REPEAT[0]:
        REPEAT[1] += 1
        if REPEAT[1] >= 24:
            REPEAT[0], REPEAT[1] = None, 0
            CMD0(self, 'skills' if line == 'hp' else 'hp', timeout)
    else:
        REPEAT[0], REPEAT[1] = line, 1
    return CMD0(self, line, timeout)


def read_force_map(p):
    """Which inner art is mapped, from the `enable` listing.  (tx_sched.read_force_map's
    pattern expects the colon right after "(force)"; the listing has columns of spaces
    there, so it always answered None - and the first `enable force` of a session then threw
    the inner strength away, which every enable does.)"""
    t = ask(p, 'enable', 0.3, 1.5)
    m = re.search(r'\(force\)\s*：\s*(\S+)', t)
    if not m or '无' in m.group(1):
        T.S['force_map'] = None
    elif 'celestial' in m.group(1) or '天邪神功' in m.group(1):
        T.S['force_map'] = 'celestial'
    else:
        T.S['force_map'] = 'fonxanforce'
    T.save_state()
    return T.S['force_map']


def read_score(p):
    """杀气 (bellicosity: +1 for every kill, zeroed by death), our age and the kill count, from
    `score` (cmds/usr/score.c)."""
    t = ask(p, 'score', 0.3, 1.5)
    m = re.search(r'杀\s*气：\s*(-?\d+)', t)
    if m:
        R['bel'] = int(m.group(1))
    age = re.search(r'\n\s*([^\s，]+岁)', t)
    kills = re.search(r'总共杀过\s*(\d+)\s*个人', t)
    return R['bel'], (age.group(1) if age else '?'), (int(kills.group(1)) if kills else -1)


def recover(p, st, c):
    """`exert recover` while the kee is low: 20 inner strength for force-skill/3 + 10 kee.
    The kee track is read again afterwards (the game does not say how much it gave)."""
    if not c['recover'] or st.get('force') is None or st['force'][0] < 20:
        return False
    t = ask(p, 'exert recover', 0.2, 1.0)
    if '脸色看起来好多了' not in t:
        return False
    T.kee_now(hp(p))
    return True


def practice_burst(p, sk, st, c, out, floor, limit=12):
    """Spare kee into 封山剑法 while it is below its base skill: `practice` gives base/5 + 1
    points for 30 kee and 3 inner strength (cmds/std/practice.c, fonxansword.c)."""
    if not c['practice']:
        return 0
    n = 0
    while n < limit and not stopped() and T.practice_open(sk, st) and st['kee'][0] - 30 >= floor:
        if T.one_practice(p, sk, out, st) != 'done':
            break
        T.kee_spend(30)
        n += 1
        R['practices'] += 1
        st = hp(p)
        T.kee_now(st)
    return n


# ---- lessons -----------------------------------------------------------------------------------------

def next_lesson(sk, st, c=None):
    """(skill, goal) of the next lesson, or None - the contract of tx_sched.lesson_plan,
    which tx_sched's lesson loop calls with ITS configuration: the targets are read from
    this file's.  A lesson gives random(int + exp / (1000 + exp / 1000)) points (learn.c)
    and a level costs the square of its number: so a level is bought while it costs at
    most lesson_cost lessons, which keeps the skills near what the experience allows
    (level^3 / 10 <= exp).  In order: the inner art to 20 (every level makes `exert
    recover` give a third of a kee more, 3,855 points in all); 剑法, the base sword skill,
    as long as it leads 封山剑法 by less than lesson_lead levels - it is the ceiling of
    `practice`, which raises the sword art only to the level of its base skill, so the
    potential goes to the base and the spare kee to the art (spar); 封山剑法 when it lags
    behind its base skill (practice only pays where the bouts leave kee unused); the inner
    art to 40 (the inner strength's cap is 220 + 2 x its level, and the kee a quarter of
    that: wanted before the exercise that precedes the duel, so it is bought from
    exercise_exp_min - 100,000 on whether it is cheap or not); nothing cheap: potential
    left unspent stops at 100, so the cheapest level goes.  招架 grows by itself, a point
    for every blow turned aside, and is a second ceiling for practice."""
    mc = cfg()
    E = st['exp'][0]
    top = min(T.cap_raw(E), 129)              # he teaches a betrayer up to his own level - 20
    pts = (24 + E / (1000.0 + E / 1000.0)) / 2.0      # points a lesson gives at this experience
    S_, F, fo, ff = lv(sk, 'sword'), lv(sk, 'fonxansword'), lv(sk, 'force'), lv(sk, 'fonxanforce')
    if fo < 1:
        return 'force', 1
    if ff < 1:
        return 'fonxanforce', 1
    afford = lambda level: (level + 1) ** 2 / max(pts, 1.0) <= mc['lesson_cost']
    if ff < 20:
        return 'fonxanforce', 20
    lead = mc['lesson_lead']
    if isinstance(lead, (tuple, list)):
        paying = [pt for pt in PARTNERS if pt['room'] not in R['bad_rooms'] and spar_plan(pt, sk, st, c)[0] > 0]
        tight = paying and kee_limited(max(paying, key=lambda pt: spar_plan(pt, sk, st, c)[0]), sk, st, c)
        lead = lead[1] if tight else lead[0]
    sword = (c or {}).get('lesson_sword', True)       # the shuttle's lessons leave the base sword alone (patch_cycle9c)
    if sword and S_ < top and S_ < F + lead and afford(S_):
        return 'sword', min(top, F + lead)
    if F < top and afford(F):
        return 'fonxansword', top
    if ff < min(40, top) and (afford(ff) or E >= mc['exercise_exp_min'] - 100000):
        return 'fonxanforce', min(40, top)
    # nothing is cheap: potential left unspent stops at 100, so the cheapest level goes - the candidates
    # are kept with their names and left out by name, not by number: a test by number dropped 封山剑法 too
    # whenever it was level with the base sword, and whenever it was level with the inner art (patch_cycle9e)
    left = [(F, 'fonxansword'), (S_, 'sword'), (ff, 'fonxanforce')]
    left = [(x, name) for x, name in left if x < top and (name != 'sword' or sword) and (name != 'fonxanforce' or ff < 40)]
    if not left:
        return None
    x, name = min(left, key=lambda t: (t[0] + 1) ** 2)      # of equals the first: 封山剑法
    return name, min(top, x + 1)


def lesson_due(st, c, sk=None):
    """Whether a walk to the teacher pays now.  Lessons cost potential (5 .. 20 of it a quest)
    and give random(int + exp / (1000 + exp / 1000)) points (learn.c): 15 at 6k experience,
    127 at 300k.  Unspent potential stops at 100, so it cannot be kept for later than that:
    the visit is made when the rest has come near the cap (lesson_pot) and takes one gin bar
    off it (until 2026-12-05 evening the refilled gin started a visit whenever 21 were left,
    which spent the potential at once and walked to the teacher every few minutes)."""
    if time.time() < R.get('lesson_pause', 0):
        return False                     # a lesson was refused: half an hour, then the plan is asked again (patch_cycle6b)
    force = st.get('force')
    if c.get('shuttle') and force and force[0] > force[1]:
        # the shuttle spends the potential itself (its next hall leg); a visit of the loop's own would cast the
        # strength into gin - the surplus the exercise has piled up above the maximum (patch_cycle9h): measured
        # 12-10 00:25-06:27, 18 casts at seven round ends = 360 of strength, a fifth of the exercise's work
        return False
    pot, gin = st['pot'][0], st['gin'][0]
    if pot < c['lesson_pot'] // 4 or (sk is not None and not next_lesson(sk, st, c)):
        return False                     # less than a batch: the gin bar may sit full, nothing is lost
    # with the gin nearly full as well: one visit is then most of a bar (six .. eight lessons)
    # instead of one lesson per few seconds of regenerated gin (2026-12-05 23:50: with the bar at
    # 30 .. 40 % twelve visits of 0 .. 1 lessons followed within a minute)
    if (pot >= c['lesson_pot'] and gin >= c['lesson_gin_full'] * st['gin'][1]) or gin >= c['lesson_gin']:
        return True
    return c['regenerate'] and bool(force) and force[0] >= 20 and pot >= c['lesson_pot_fast']   # near the cap, the gin low


def regen_floor(sk, st, c):
    """The unspent potential a cast of `exert regenerate` asks for: regen_pot - or 101, none, while the
    all-the-time exercise goes on (patch_cycle10e, 2026-12-10): the strength above its maximum is the
    exercise's own work (exercise.c, heal_up fills up to the maximum and no further) and every cast takes
    20 of it.  Until now the shuttle set regen_pot 101 for its hall visit alone, and the main loop's own
    lesson_visit was protected only while the strength was ABOVE the maximum (patch_cycle9h) - beside a
    bag the maximum grows by one at every level and the strength is then exactly AT it."""
    return 101 if exercise_wanted(sk, st, c) else c['regen_pot']


def regenerate(p, st, c, sk=None):
    """`exert regenerate` at the teacher's: 20 inner strength for (基本内功/2 + 封山内功)/3 + 10
    gin (d/force/regenerate.c), repeated until the bar is back at 38 %, while at least regen_pot
    of potential is unspent - a lesson costs 12 gin, the bar grows back by 5 in 10 s and unspent
    potential is lost past 100.  The inner strength grows back by 基本内功 / 2 in 10 s (heal_up).
    With `sk` (the lesson paths): regen_floor - no cast while the all-the-time exercise goes on.
    Returns whether a lesson can go on now."""
    if not c['regenerate'] or not st.get('force'):
        return False
    floor = regen_floor(sk, st, c) if sk is not None else c['regen_pot']
    for _ in range(8):
        if st['force'][0] < 20 or st['pot'][0] < floor:
            break
        t = ask(p, 'exert regenerate', 0.2, 1.0)
        if '活力多了' not in t:
            log('regenerate -> %r' % t.strip()[-80:])
            break
        R['regens'] += 1
        st = hp(p)
        T.kee_now(st)
        if st['gin'][0] >= 0.38 * st['gin'][1]:
            return st['pot'][0] >= 1
    return False


def lessons_here(p, sk, st, c, out, deadline):
    """柳淳风's lessons while the gin, the potential and the plan allow.  The gin is left
    at 30 % of the bar: the body runs from any fight below a quarter of kee, gin or sen
    (env/wimpy, std/char.c heart_beat), and a bout started with the gin low is fled from in
    its first heartbeat.  Returns the number of lessons."""
    n = 0
    while time.time() < deadline and not stopped():
        st = hp(p)
        T.kee_now(st)
        need = next_lesson(sk, st, c)
        if not need or st['pot'][0] < 1:
            break
        if st['gin'][0] < 0.38 * st['gin'][1]:
            if not regenerate(p, st, c, sk):
                break
            continue
        if T.teacher(need[0])[0] != p.room():
            break
        # the sword art is only taught with a sword in hand (valid_learn), the rest empty-handed
        if need[0] == 'fonxansword':
            T.sword_stance(p, sk, force=True)
        else:
            T.bare_stance(p)
        t = ask(p, 'learn %s from %s' % (need[0], T.teacher(need[0])[1]), 0.3, 1.5)
        if '有些心得' not in t:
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
                # refused before the lesson began - "不愿意教你这项技能" and the like (learn.c and std/char/master.c
                # answer before the "请教有关" line).  A betrayer is taught a skill only up to the teacher's level
                # less 20, and on 2026-12-09 12:37 a plan that asked for force 25 of a master whose limit is 20 drew
                # 106 empty visits in three minutes.  Logged, and the visits pause for half an hour (lesson_due;
                # patch_cycle6b)
                log('lesson %s refused: %r' % (need[0], t.strip()[-120:]))
                R['lesson_pause'] = time.time() + 1800
                save_state()
            break                           # too tired, or nothing offered
        n += 1
        R['lessons'] += 1
        if n % 10 == 1:
            out.extend(['', '> learn %s from %s' % (need[0], T.teacher(need[0])[1]), t.strip()])
        if '进步了' in t:
            sk[need[0]] = (lv(sk, need[0]) + 1, 0)
    return n


def lesson_visit(p, sk, st, c, out):
    """柳淳风's room: the potential the quests brought becomes skill levels (lessons_here),
    and spare kee goes into `practice` (封山剑法 towards the base skill, for kee instead of
    potential).  The visit is short - one gin bar is seven lessons - and comes when the
    unspent potential has come near its cap of 100 (lesson_due): what is left over waits for
    a higher experience, where a lesson gives more points."""
    if p.room() != HALL and not go_to(p, HALL):
        # no way to the hall: not asked for again at once (patch_cycle7, 2026-12-09) - ten minutes
        R['lesson_pause'] = time.time() + 600
        log('lesson: no way to %s (in %s) - ten minutes' % (HALL, p.room()))
        save_state()
        return None
    deadline = time.time() + c['lesson_minutes'] * 60
    n0, t0, idle = R['lessons'], time.time(), 0
    stuck = False                               # lessons_here was tried and taught nothing: no second try this visit
    wait = False                                # one gin bar, then back: the potential that is left
                                                # waits for a higher experience (it cannot pile up past 100)
    liu = [pt for pt in PARTNERS if pt['id'] == 'trainer'][0]
    while time.time() < deadline and not stopped():
        if not p.alive():
            raise ConnectionError('closed')
        st = hp(p)
        T.kee_now(st)
        if not next_lesson(sk, st, c) or st['pot'][0] < 1:
            break
        st = upkeep(p, st, c, HALL)
        strong = (c['regenerate'] and bool(st.get('force')) and st['force'][0] >= 20
                  and st['pot'][0] >= regen_floor(sk, st, c))      # no cast while the exercise goes on (patch_cycle10e)
        if not stuck and (st['gin'][0] >= 0.38 * st['gin'][1] or strong):
            idle = 0
            done = R['lessons']                 # with the gin low and strength in hand lessons_here begins by
            lessons_here(p, sk, st, c, out, deadline)   # turning the strength into gin (regenerate)
            stuck = R['lessons'] == done
            continue
        if T.practice_open(sk, st) and st['kee'][0] >= 60:
            practice_burst(p, sk, st, c, out, floor=45, limit=8)
        if not wait:
            break
        idle += 1
        if idle > 12:
            break                           # potential left, but no gin for a quarter hour
        if spar_plan(liu, sk, st, c)[0] > 0:
            if go_to(p, liu['room']):
                spar(p, sk, st, c, time.time() + 240, pt=liu, until_gin=110)
                go_to(p, HALL)
        else:
            time.sleep(30)
    n = R['lessons'] - n0
    mins = (time.time() - t0) / 60.0
    sk = skills(p)
    st = hp(p)
    event('lesson', '%d lessons in %.1f min (pot %d left, gin %d) | sword %d F %d parry %d force %d fonxanforce %d' % (
        n, mins, st['pot'][0], st['gin'][0], lv(sk, 'sword'), lv(sk, 'fonxansword'), lv(sk, 'parry'),
        lv(sk, 'force'), lv(sk, 'fonxanforce')))
    return n


def spar_plan(pt, sk, st, c):
    """(experience an hour, bouts at once) against one partner, or (0, 1) when its blows no
    longer pay.  +1 experience for every blow turned aside (59 %) while his attack power is
    above our dodge power; a bout lasts until one of his blows lands and then costs the
    damage of that blow in kee; several bouts at once only shorten a bout (the same blows
    before one lands, in less time), so they are taken when the clock and not the kee is
    the limit."""
    return _plan(pt, sk, st, c)[:2]


def kee_limited(pt, sk, st, c):
    """Whether the kee and not the clock limits the bouts against this partner (then more
    inner strength - a faster heal_up - would make them pay more, see exercise_due)."""
    rate, _k, clock, kee = _plan(pt, sk, st, c)
    return rate > 0 and kee < clock


def kee_spare(pt, sk, st, c):
    """The share of the kee heal_up brings that the bouts against this partner would leave
    unused (the model in _plan): what `practice` may spend."""
    rate, _k, clock, kee = _plan(pt, sk, st, c)
    return max(0.0, 1.0 - clock / kee) if rate > 0 and kee > 0 else 0.0


def _plan(pt, sk, st, c):
    """(experience an hour, bouts at once, what the clock allows, what the kee allows)."""
    E = st['exp'][0]
    ap, md, pp = powers(sk, E)
    if md >= pt['A']:
        return 0.0, 1, 0.0, 0.0
    D = defence(pt['A'], md, pp, bare=True)
    r = (pt['cor'] or 20) / 66.0                      # his blows a second (cor over 3 * our cps)
    per_bout = D / (1 - D) * 0.59
    dmg = max(1.0, 0.75 * pt['bonus'] * dmg_mult(E, pt['exp']))
    # heal_up (feature/damage.c), every 5..15 heartbeats: kee += con/3 + inner strength/10, inner
    # strength += base force/2 (con is 17 for this body); `exert recover`: 20 of it for
    # (base force/2 + art)/3 + 10 kee
    heal = (lv(sk, 'force') // 2 + lv(sk, 'fonxanforce')) // 3 + 10
    inner = 0.9 * (st.get('force') or (0, 0, 0))[1]       # the strength `exert recover` leaves the track at
    regen = (5 + inner / 10.0) / 10.5 + ((lv(sk, 'force') / 2.0) / 10.5) * (heal / 20.0 if c['recover'] else 0.0)
    best = (0.0, 1, 0.0, 0.0)
    for k in (1, 2, 3, 4):                              # four is the game's MAX_OPPONENT
        if k > pt['copies']:
            break
        # the bout, its restart and the reading.  The restart was put at 1.2 s (and 0.4 s a bout at once) when
        # this was written; measured 2026-12-07 22:57-23:04 with the 保镖 (73 bouts, one body at a time): 5.6 s a
        # bout, the bout itself 1.1 - `spar_restart` is that 1.2 (hot; 4.4 in run_cfg.json since)
        bout = 1.0 / max(k * r * (1 - D), 0.01) + float(c.get('spar_restart', 1.2)) + 0.4 * k
        clock = 3600.0 / bout                           # bouts an hour if the kee never ran short
        kee = regen * 3600.0 / max(0.01, (1 - D) * dmg) # only a lost bout costs its blow: (1 - D) of them
        rate = min(clock, kee) * per_bout
        if rate > best[0] + 1.0:
            best = (rate, k, clock * per_bout, kee * per_bout)
    return best


SPAR_EXPLORE = 1.3            # a partner whose present body has not been counted yet is taken as if it struck
                              # 30 % oftener than the model says, until SPAR_MEASURE seconds of its bouts are counted
SPAR_MEASURE = 60.0           # ... that is about two to four minutes of bouts
BODY_TTL = 20 * 60            # a room without a player for this long loses its NPCs (feature/clean_up.c, time to
                              # clean up 1200 s): the body is another one then, with another composure


def measured_cor(pt):
    """The composure of the partner's present body, from the blows it struck in its bouts (fight(): a body
    strikes with the chance cor / (3 x our cps of 22) a second); None when there are less than
    SPAR_MEASURE seconds of them, or when the room was not fought in for BODY_TTL - then the count is
    dropped, for the body may be another one (2026-12-07: 船夫 struck 0.45 times a second, 郑屠夫 0.16)."""
    m = R.get('spar_meas', {}).get(pt['room'])
    if not m:
        return None
    if time.time() - m[2] > BODY_TTL:
        del R['spar_meas'][pt['room']]
        return None
    return None if m[1] < SPAR_MEASURE else min(70.0, max(5.0, 66.0 * m[0] / m[1]))


def pick_partner(p, sk, st, c, here=None, budget=None):
    """The partner whose bouts pay most just now - by the counted composure of its present body where
    there is one, by the model (a little optimistic) where there is none; with a clock running
    (`budget` seconds) only rooms that are close enough for the walk there and back to cost less than a
    third of it, and the walk is taken off the rate."""
    best = None
    for pt in PARTNERS:
        if pt['room'] in R['bad_rooms']:
            continue
        rate = spar_plan(pt, sk, st, c)[0]
        if rate <= 0:
            continue
        cor = measured_cor(pt)
        if cor is not None:
            rate = spar_plan(dict(pt, cor=cor), sk, st, c)[0]
        else:
            rate *= SPAR_EXPLORE
        if budget and here:
            # the partner in the room we stand in counts first of all (until 2026-12-05 22:30 the empty
            # list of steps of such a room was taken for "no way": with a clock running the bouts went
            # to whichever partner was reachable - in the first evening of the train mode that was
            # 李火狮 at 408 exp/h for every second quarter of an hour, with the eight 伙计 next door)
            steps = [] if pt['room'] == here else route(p, here, pt['room'])
            if pt['room'] != here and not steps:
                continue
            walk = 2 * (STEP * len(steps) + 4)
            if walk > 0.35 * budget:
                continue
            rate *= 1.0 - walk / budget
        elif pt['room'] == here:
            rate *= 1.25
        if best is None or rate > best[0]:
            best = (rate, pt)
    return best[1] if best else None


def spar(p, sk, st, c, deadline, pt=None, until_gin=None, hold_pot=False):
    """Bouts against the copies of one bare-handed partner, the dagger in hand, until
    `deadline`.  Every line the game sends is read here, whoever sent the last command: a
    bout that ends inside its own command's answer is seen as well.
    The kee is not read after every bout (a reading, a pause and the next command cost as
    much as the bout itself): a lost bout costs one of his blows in the track, the status
    line the game prints after every blow that lands pins the track to its band
    (kee_band), and `hp` corrects it every twelve seconds.
    Returns why it ended: 'time', 'stop', 'pot' (unspent potential at its cap), 'gin' (a
    visit to the teacher is due), 'lost', 'none'.  With hold_pot the cap of the unspent potential
    does not end the bouts (routine: the visit to the teacher waits for the gin meanwhile)."""
    if pt is None:
        pt = pick_partner(p, sk, st, c, here=p.room(), budget=deadline - time.time())
    if pt is None:
        return 'none'
    room, tid, name, copies = pt['room'], pt['id'], pt['name'], pt['copies']
    if p.room() != room:
        if not go_to(p, room):
            R['bad_rooms'].append(room)
            return 'lost'
    try:                                            # the count of this body's blows begins here (measured_cor)
        now = time.time()
        m = R.setdefault('spar_meas', {}).get(room)
        if m is None or now - m[2] > BODY_TTL:      # another body, perhaps: not mixed with the old count
            R['spar_meas'][room] = m = [0.0, 0.0, now]
        m[2] = now
    except Exception as e:
        log('spar: the count of the blows could not be begun: %r' % (e,))
    if not T.dagger_carried(p) and not T.ensure_dagger(p):
        return 'lost'
    # spare kee first: the sword art towards its base skill (it wields the sword for a moment)
    spare = kee_spare(pt, sk, st, c)
    if c['practice'] and spare >= 0.5 and T.practice_open(sk, st) and st['kee'][0] >= 0.85 * st['kee'][1]:
        practice_burst(p, sk, st, c, None, floor=0.70 * st['kee'][1], limit=10)
    T.shield_stance(p, sk)
    T.kee_now(st)
    eff = st['kee'][1]
    hit = pt['bonus']                             # the most one of his blows takes (12 .. 24 seen)
    heal = (lv(sk, 'force') // 2 + lv(sk, 'fonxanforce')) // 3 + 10     # d/force/recover.c
    k = 1
    exp0, t0 = st['exp'][0], time.time()
    bouts = lost = refused = 0
    active, t_bout, t_next, t_maint, t_sk = [], 0.0, time.time() + 1.0, 0.0, 0.0
    rest, rot, down, t_poll = {}, 0, False, 0.0
    fought = 0.0                                  # seconds a bout was running (the measure of the overhead)
    blows = 0                                     # of his blow lines while a bout ran: his composure (measured_cor)
    t_act = None
    t_pract = time.time() + 60                       # no practice before the bouts have had their turn
    t_verm = 0.0                                    # when the room was last looked at for vermin (VERMIN)
    practised = 0
    ends_top = ends_ans = 0                       # bouts ended: seen by the loop / inside a command's answer
    fest0, t_f = st.get('force', (0, 0))[0], time.time()      # inner strength since the last reading
    fmax = st.get('force', (0, 0))[1]
    frate = lv(sk, 'force') / 2.0 / 10.5         # heal_up: base force/2 a tick, a tick 10.5 s
    result = 'time'

    def regain():
        """`exert recover` between two bouts: 20 inner strength for `heal` kee.  In a fight
        it makes busy for a heartbeat (recover.c) and a busy defender's powers count a
        third (do_attack) - so never while a bout runs."""
        nonlocal fest0, t_f
        if not c['recover'] or T.kee_now() >= eff - 5:
            return False
        fest = min(fmax, fest0 + frate * (time.time() - t_f))
        if fest < 20:
            return False
        t_f = time.time()
        fest0 = fest - 20
        if '脸色看起来好多了' not in ask(p, 'exert recover', 0.1, 0.5):
            fest0 = 0                              # less than the track thought: read it again later
            return False
        T.kee_spend(-heal)
        return True

    def practise(t_end, floor):
        """A turn or two of `practice`: the sword in hand, 30 kee and 3 inner strength a turn for
        (base skill / 5 + 1) points of 封山剑法, while the art is below its base skill and the kee,
        less the turn, still at `floor` of the effective kee (cmds/std/practice.c,
        d/skill/fonxansword.c).  The bouts leave kee spare (kee_spare), so the top of it is turned
        into the art instead of being left unused; the levels are read every tenth turn, for
        practice only raises the art to its base skill's level."""
        nonlocal sk, practised
        T.sword_stance(p, sk)
        n = 0
        while time.time() < t_end and not stopped() and T.practice_open(sk, st) and T.kee_now() - 30 >= floor * eff:
            if T.one_practice(p, sk, None, st) != 'done':
                break
            T.kee_spend(30)
            n += 1
            if n % 10 == 0:
                sk = skills(p)
        T.shield_stance(p, sk)
        practised += n
        return n

    def note(w, lines):
        """One event of the log applied to the bookkeeping; True when the bout is over."""
        nonlocal active, down, lost, t_maint, fought, t_act, ends_top, ends_ans
        if w and active and t_act is not None:       # only an event ends the measured bout
            fought += time.time() - t_act
            t_act = None
        if w == 'down':
            down = True
            active = []
            log('spar: knocked out by %s' % name)
            return True
        if w == 'fled':
            log('spar: fled (kee %.0f, gin %d)' % (T.kee_now(), st['gin'][0]))
            active = []
            t_maint = 0.0                         # back into the room at once
            return True
        if w and w[0] == 'end':
            if not w[1]:                          # a blow of his landed: the kee track knows it even
                T.kee_spend(hit)                  # when the bout was not seen starting
                band = kee_band(lines, eff)
                if band:
                    T.S['kee0'] = min(max(T.kee_now(), band[0]), band[1])
                    T.S['kee_t'] = time.time()
            if active:
                lost += 0 if w[1] else 1
                if len(active) > 1:
                    p.cmd('surrender', 2.0)       # the others go on fighting; a bout is won as a whole
                    p.c.consume()
                active = []
                return True
        return False

    while time.time() < deadline:
        if stopped():
            result = 'stop'
            break
        if not p.alive():
            raise ConnectionError('closed')
        lines = EV.drain(0.15, 0.6) if active else EV.drain(0.4, 2.0)
        if active:                                # his blows (the line of an attack names us: 往你 / 向你)
            blows += sum(1 for s in lines if s.lstrip('> ').startswith(name) and ('往你' in s or '向你' in s))
        w = watch(lines)
        if w and note(w, lines):
            ends_top += 1
            t_next = time.time() + 0.3
        t = time.time()
        if down:
            if t >= t_poll:                       # unconscious: 30..100 heartbeats, then revive
                t_poll = t + 5
                st = hp(p)
                if st['kee'][0] > 0:
                    down = False
                    T.kee_now(st)
            time.sleep(4)
            continue
        if t - t_maint >= 12:
            t_maint = t
            st = hp(p)
            T.kee_now(st)
            eff = st['kee'][1]
            fest0, t_f = st.get('force', (0, 0))[0], t
            if st['pot'][0] >= 97 and not hold_pot:
                result = 'pot'
                break
            if until_gin is not None and st['gin'][0] >= until_gin:
                result = 'gin'
                break
            if until_gin is None and not hold_pot and lesson_due(st, c, sk):
                result = 'gin'                    # the walk to the teacher pays now
                break
            st = upkeep(p, st, c, room)
            if p.room() != room:
                log('spar: not in %s any more (%s) - back' % (room, p.room()))
                if not go_to(p, room):
                    result = 'lost'
                    break
                active = []
            if t - t_sk >= 300:
                t_sk = t
                sk = skills(p)
            status(p, 'spar %s x%d' % (name, copies), sk)
            k = spar_plan(pt, sk, st, c)[1]
        # one landed blow costs up to 30 kee and the body runs from a fight at 25 % of kee,
        # gin or sen (env/wimpy: std/char.c heart_beat) - and the game pays no experience
        # for a blow turned aside while the gin is low (do_attack): a bout starts only well
        # above both
        keep = c['spar_keep'] if k == 1 else max(c['spar_keep'], 0.70)
        if not active and c['practice'] and t >= t_pract and T.practice_open(sk, st) \
                and kee_spare(pt, sk, st, c) >= 0.4 and T.kee_now() - 30 >= keep * eff:
            # the art below its base skill: a turn goes into it whenever the kee is one turn above
            # the floor the bouts keep - they leave the kee (kee_spare), and while the art is below
            # its base skill a turn is worth more than the bout it costs: every level of the art
            # turns more blows aside.  (Until 2026-12-06 00:05 the kee had to be 80 % full as well,
            # which against 李火狮 - 20 of 155 gone with every bout, one every 15 seconds - came
            # true 40 .. 90 times an hour: 300 points of the art an hour, where the model leaves
            # 70 % of the kee unused.)
            practise(min(deadline, t + 20), floor=keep)
            t_pract = time.time() + c['practice_gap']
            t_maint = 0.0                          # a reading first: the track and the room again
        if len(active) < k and t >= t_next:
            if not active and vermin_on(st, c) and vermin_pays(sk, st, c) and room in VERMIN_ROOMS and t - t_verm >= 60:
                # the room makes its vermin anew at its reset (400 .. 800 s): seen between two bouts,
                # they are killed at once - no walk, and the bouts go on afterwards (main: train)
                t_verm = t
                if VERMIN_ROOMS[room].search(ask(p, 'look', 0.2, 1.0)):
                    R['vermin_t'][room] = 0.0
                    R['vermin_empty'].pop(room, None)
                    log('spar: vermin in %s - the round first' % room)
                    result = 'vermin'
                    break
            if T.kee_now() >= keep * eff and T.kee_now() - hit > 0.30 * eff \
                    and st['gin'][0] >= 0.30 * st['gin'][1] and st['sen'][0] >= 0.5 * st['sen'][1]:
                free = [i for i in range(1, copies + 1) if i not in active and rest.get(i, 0) < t]
                if free:
                    i = free[rot % len(free)]
                    rot += 1
                    r = ask(p, 'fight %s %d' % (tid, i), 0.25, 1.0)
                    rl = r.split('\n')
                    taken = any(x in r for x in ACCEPT)
                    if taken:
                        # taken - and perhaps already decided inside this very answer
                        bouts += 1
                        active.append(i)
                        if len(active) == 1:
                            t_bout, t_act = t, time.time()
                    if note(watch(rl), rl):       # ended inside the answer (or the last one's end came late)
                        ends_ans += 1
                        t_next = t + 0.6
                    elif not taken and '并不想' in r:
                        rest[i] = t + 45                      # below 90 %: not before it has recovered
                        refused += 1
                        if len(free) == 1:
                            t_next = t + 15
                    elif not taken and '倚多为胜' in r:
                        rest[i] = t + 3
                    elif not taken and ('这里没有这个人' in r or '你想攻击谁' in r):
                        log('spar: no %s in %s' % (tid, room))
                        t_next = t + 30
                    elif not taken:
                        rest[i] = t + 8
                        if '无法战斗' not in r:
                            log('spar: fight -> %r' % r.strip()[-60:])
                else:
                    t_next = t + 10
            elif not active:
                regain()
        elif not active:
            regain()
        elif active and t - t_bout > 150 * k + 30:
            log('spar: no end of the bout for %d s - surrender' % (150 * k + 30))
            p.cmd('surrender', 2.0)
            p.c.consume()
            active = []
    mins = (time.time() - t0) / 60.0
    st = hp(p)
    T.kee_now(st)
    gain = st['exp'][0] - exp0
    cor = None
    try:                                            # into the count of the body (measured_cor): a copy's blows a second
        m = R.setdefault('spar_meas', {}).setdefault(room, [0.0, 0.0, time.time()])
        if fought > 0:
            m[0] += blows / float(max(k, 1))
            m[1] += fought
        m[2] = time.time()
        if m[1] >= SPAR_MEASURE and m[0] > 0:
            cor = min(70.0, max(5.0, 66.0 * m[0] / m[1]))
    except Exception as e:
        log('spar: the blows could not be counted: %r' % (e,))
    R['spar_bouts'] += bouts
    R['spar_lost'] += lost
    if active:
        p.cmd('surrender', 2.0)
        p.c.consume()
    event('spar', '%s: %d bouts, %d lost, %d refused, %+d exp in %.0f min (%.0f/h, %.1f s a bout, %.1f of it in the bout%s)' % (
        name, bouts, lost, refused, gain, mins, gain * 60.0 / max(mins, 1.0),
        mins * 60.0 / max(bouts, 1.0), fought / max(bouts, 1.0),
        '; %d practices, art %d' % (practised, lv(sk, 'fonxansword')) if practised else '')
        + ('; cor %.0f' % cor if cor is not None else ''))     # the composure of this body, counted (measured_cor)
    if ends_ans or fought < 0.5 * mins * 60:
        log('spar: ends seen by the loop %d, inside an answer %d; a bout ran %.1f s' % (
            ends_top, ends_ans, fought / max(ends_top + ends_ans, 1.0)))
    return result


# ---- vermin: what a landed blow is paid for -----------------------------------------------------------

# d/snow/npc/rat.c and u/cloud/npc/fly.c: beasts of no experience - their attack power is 1 (they
# never land a blow, and "let combat exp take effect" would take their damage to nothing anyway),
# their dodge 120 / 100 (dodge power 72k / 41.7k: skill_power, level^3 / 3), their kee 50 (race/
# beast.c: age 1) - two blows of the bamboo sword.  combatd.c do_attack gives +1 experience,
# +1 potential (75 %: the roll on gin and int) and +1 point of the attack skill for every blow of
# ours that lands while our attack power is below the victim's dodge power; killer_reward gives
# +1 bellicosity a kill, and bellicosity is courage: attack chance (cor + 杀气 / 50) / (3 x cps).
# With a beast `fight` is a kill (cmds/std/fight.c: it cannot speak).  The rooms make the six anew
# at every reset (std/room.c update).
VERMIN = [
    dict(room='镇北肉铺', id='fly', name='苍蝇', copies=6, dp=41666),
    dict(room='饮风客栈二楼', id='rat', name='老鼠', copies=6, dp=72000),
]


VERMIN_ROOMS = {v['room']: re.compile(re.escape(v['name']) + r'\(') for v in VERMIN}   # a living one: 苍蝇(Fly)


def vermin_on(st, c):
    """Whether the vermin rounds are on at all (from vermin_exp_min of experience)."""
    return bool(c['vermin']) and st['exp'][0] >= c['vermin_exp_min']


def vermin_pays(sk, st, c):
    """Whether anything is still to be had there: the bellicosity is below its cap, or our attack
    power is still below the highest dodge power of theirs (then every blow that lands pays)."""
    return R['bel'] < c['bel_cap'] or powers(sk, st['exp'][0])[0] < max(v['dp'] for v in VERMIN)


def vermin_next(c):
    """When the earliest vermin room is to be looked at again (None: never)."""
    best = None
    for v in VERMIN:
        room = v['room']
        t = max(R['vermin_t'].get(room, 0.0) + c['vermin_again'], R['vermin_empty'].get(room, 0.0) + c['vermin_recheck'])
        best = t if best is None else min(best, t)
    return best


def vermin_due(st, sk, c):
    """Whether a vermin room is to be looked at: vermin_again seconds after its vermin were killed,
    or vermin_recheck seconds after a look that found it empty."""
    if not vermin_on(st, c) or not vermin_pays(sk, st, c):
        return False
    # the gin at more than half: a blow pays its potential with random(gin % + int) > 30, and the
    # round leaves at half - right after the lessons the bar stands at a third
    if st['gin'][0] < 0.55 * st['gin'][1]:
        return False
    return vermin_next(c) <= time.time()


def vermin_round(p, sk, st, c, out):
    """The vermin rooms in turn, the nearer first: what is there is killed with the sword.  The
    blows that landed are read from the experience (a blow is +1), the kills from the words of
    death; the round leaves us in the last room that was due."""
    here0 = p.room()

    def distance(v):
        if v['room'] == here0:
            return 0
        steps = route(p, here0, v['room'])
        return len(steps) if steps else 999

    for v in sorted(VERMIN, key=distance):
        if stopped() or (SESSION_END and time.time() > SESSION_END - 150):
            break
        if time.time() < max(R['vermin_t'].get(v['room'], 0.0) + c['vermin_again'],
                             R['vermin_empty'].get(v['room'], 0.0) + c['vermin_recheck']):
            continue                                # killed lately, or seen empty lately: not before its time
        if v['room'] != p.room() and not go_to(p, v['room']):
            log('vermin: no way to %s' % v['room'])
            continue
        here = VERMIN_ROOMS[v['room']]              # a living one is 苍蝇(Fly), not a corpse
        n = len(here.findall(ask(p, 'look', 0.3, 2.0)))
        if not n:
            R['vermin_empty'][v['room']] = time.time()
            continue
        st = upkeep(p, hp(p), c, v['room'])
        T.kee_now(st)
        # with the sword as long as its blows still pay: a landed blow is experience and potential
        # only while our attack power is below theirs (combatd.c do_attack), and the sword's grows
        # with 基本剑法 and 封山剑法 - past the dodge power of the flies (41.7k) at level 45, of the
        # rats (72k) at 66.  Then the fists (about 2k more than the experience): they land four
        # times less often and need three blows for a body of 50 instead of two, so such a round
        # takes minutes instead of one - and still pays what nothing else does.
        ap_sword, ap_fist = powers(sk, st['exp'][0])[0], T.punch_power(st['exp'][0], sk)
        fists = ap_sword >= v['dp'] > ap_fist
        if fists:
            T.fist_stance(p, sk)
        elif not T.sword_stance(p, sk, force=True):
            break
        st = hp(p)
        T.kee_now(st)
        exp0, pot0, eff = st['exp'][0], st['pot'][0], st['kee'][1]
        kee0 = st['kee'][0]
        t0 = time.time()
        # all of them at once, the commands back to back: `kill rat 3` means the third rat at
        # this moment, and one sent a second later may mean another - or nobody: the first rat
        # dies after two of our blows.  (Until 2026-12-06 the commands waited for their echoes;
        # the sixth then met "这里没有这个人" or left one rat that nobody struck.)
        p.c.consume()
        for i in range(1, n + 1):
            p.c.send('kill %s %d' % (v['id'], i))
            time.sleep(0.02)
        dead, t_hp, t_kill, why = 0, time.time(), time.time(), 'none left'
        t_end = t0 + (120 + 25 * n) * (5 if fists else 1)
        while time.time() < t_end and not stopped():
            # the listing every other second or so; what came with it is read from the log (once
            # each - ask() would show a line of it twice), the words of death included
            t = p.cmd('look', 2.5)
            p.c.consume()
            lines = EV.drain(0.3, 1.5)
            w = watch(lines)
            if w in ('down', 'fled'):
                why = w
                break
            dead += sum(1 for x in lines if v['name'] in x and '死了' in x)
            left = len(here.findall(ANSI.sub('', t)))
            if not here.search(ANSI.sub('', t) + '\n' + '\n'.join(lines)):
                break
            t_now = time.time()
            if t_now - t_kill >= 6 and left:
                # once more against every one that is left: those we already fight answer "加油",
                # one that was passed over (its number changed under the command) is taken up now
                t_kill = t_now
                p.c.consume()
                for i in range(1, min(left, 8) + 1):
                    p.c.send('kill %s %d' % (v['id'], i))
                    time.sleep(0.02)
            if t_now - t_hp >= 10:                   # nothing should touch us: if it does, we leave
                t_hp = t_now
                st = hp(p)
                T.kee_now(st)
                # the kee may stand low from practice and the bouts when the round begins: what
                # counts is that it does not FALL here (2026-12-05 23:51 and 23:56: one rat and
                # one fly killed, then "kee 82" - the five others were left standing)
                if st['kee'][0] < max(0.45 * eff, kee0 - 15) or st['gin'][0] < 0.5 * st['gin'][1]:
                    why = 'kee %d gin %d' % (st['kee'][0], st['gin'][0])
                    break
        else:
            why = 'not finished in time'
        st = hp(p)
        T.kee_now(st)
        blown, gained = max(0, st['exp'][0] - exp0), max(0, st['pot'][0] - pot0)
        R['vermin_kills'] += dead
        R['bel'] += dead
        mins = (time.time() - t0) / 60.0
        event('vermin', '%s in %s: %d killed, %d blows landed, %+d exp %+d pot in %.1f min (%s, %s); bellicosity %d' % (
            v['name'], v['room'], dead, blown, blown, gained, mins, why, 'fists' if fists else 'sword', R['bel']))
        out.extend(['', '> kill %s 1 .. %d  (%s, %s)' % (v['id'], n, v['room'], now()), ''])
        R['vermin_t'][v['room']] = time.time()
        R['vermin_empty'].pop(v['room'], None)
        if why != 'none left' and p.room() == v['room']:
            # some are left and still fighting - a kill fight cannot be surrendered (surrender.c
            # refuses it) - so a step out of the room ends it on our side (go.c: remove_all_enemy)
            # and theirs dries up when we are gone (attack.c: clean_up_enemy)
            away = here0 if here0 != v['room'] else next((w['room'] for w in VERMIN if w['room'] != v['room']), HALL)
            if go_to(p, away) and not go_to(p, v['room']):
                break
    T.shield_stance(p, sk)
    bel, _age, _kills = read_score(p)                # the count of words may have missed some: `score`
    if bel != R['bel']:
        log('vermin: bellicosity read back as %d (counted %d)' % (bel, R['bel']))
        R['bel'] = bel
    save_state()
    return R['vermin_kills']


# ---- the herb gatherer: potential for bare-handed blows --------------------------------------------------

# d/choyin/npc/oldman.c, 采药老者 of 青石峪 (read again 2026-12-05 night; measured 23:13-23:19):
#  *  combat_exp 0, dodge 150 (+ apply 10): a dodge power of 205k.  A blow of our bare hands lands
#     with attack power / (attack power + 205k) - our attack power is the experience plus the fists
#     ((基本拳脚 / 2 + 柳家拳法)^3 / 3: 2.3k on 12-06, 6.6k on 2026-12-12, a level more every 1,500 .. 2,000
#     paid blows) - and is +1 experience, +1 potential (75 %) and +1 point
#     of 基本拳脚 (combatd.c do_attack).  Unspent potential caps at 100.  Measured at 9,461
#     experience: 19 bouts in 6 minutes, 13 of ours landed, +9 exp +9 pot - 90 an hour, as much as
#     the vermin.
#  *  his attack power was 444 (unarmed 1, apply/attack 10) and "let combat exp take effect" takes
#     his damage to 1 .. 2; the fight ends with the first damage.  Nothing can happen to us.
#  *  but every blow of his we dodge is +1 experience for him (62 %: random(int 42) > 15) and
#     random(42) points of 基本拳脚 - about 30,000 points, i.e. ten levels, in an hour of fighting.
#     His attack power is (unarmed / 2 + 10 + apply/attack)^3 / 3 + experience, and his reset() (every
#     400 .. 800 s) turns the potential our landed blows give him (random(his max kee + kee) < our damage)
#     into apply/attack, apply/dodge and apply/damage alike: his dodge power grows as well, and a blow
#     of ours lands less and less often.  Measured 2026-12-12 04:50-07:35 at 133k experience: 2,000
#     landed an hour at the start, 385 after two hours; his landed blows a stretch 1, then 14, 38, 142;
#     about 900 of potential and 1,100 of experience in 2.2 hours from one copy.  Then our body ran
#     ('fled' twice), and that is 'spent' now (patch_potspent): he is left alone for pot_spent_min, and
#     the room, without a player for 20 .. 40 minutes, makes him anew - he has no save at all.
#  *  he walks only outside a fight (chat() reads chat_chance_combat in a fight and he has only
#     chat_chance: 17.5 % a heartbeat), and one heartbeat passes between two of his moves.  A bout
#     that ended is taken up again at once; when he has walked off, the line of his leaving names the
#     way and the step and the next `fight` take less than a second: he cannot have gone on.  Only
#     when he goes beyond POT_AREA he is lost - then we wait at home for the room's reset (every
#     400 .. 800 s), which sends him back (return_home).
#  *  1200 s after the last player left it the room is cleaned up with him in it
#     (feature/clean_up.c) and he is made anew - at home, as new - when we come
#     (pot_gap_min).
#  *  accept_fight answers 1 whenever he is not fighting, without a word; his short becomes
#     "桐柏山妖  山药蛋(yam)" with the first fight (the ids stay; the leave lines say 老者).
#     `kill` is his script that kills the attacker on the spot (kill_ob); a weapon wounds in a
#     fight as well (do_attack: is_killing or weapon) - bare hands only.  With his greeting he
#     puts a 山药蛋 (a food) into the hands of a player who carries none.
POT_PARTNER = dict(room='青石峪', id='old man', name='老者', dp=204958)
# ... and up to this bare attack power a FRESH copy is worth fighting although its first blows pay nothing
# (patch_potwarm, 2026-12-12): the dodge power of a copy that has gained 24 of potential, (85 + 8)^3 / 3 - 2,000.
# His dodge power is not fixed.  A blow of ours that hits him hard (random(his max kee + kee) < our damage,
# whatever our attack power is: do_attack (7)) gives him potential, and his reset() turns it into apply/attack,
# apply/dodge and apply/damage alike - 3 of potential a point of each, 7.4k of dodge power a point at his
# level 85 (query_skill counts apply/dodge: feature/skill.c).  That is what wears a copy out: his blows that
# land double every twenty minutes (a leg 1, then 14, 38, 142) until two of three bouts are his.  So once our
# attack power is above the 204.7k of a fresh copy the copy pays nothing at first, and begins to pay when
# its dodge power has passed us: 9 of potential (3 points) at 220k, 15 at 240k, 24 at 260k - by the model of
# his powers on the fourth copy of 12-12 (763 blows of ours landed in 2.1 h, about 160 of his potential at
# the end) one of five of ours hits hard: 45 .. 120 of our blows that land, two .. eight minutes and a
# reset (400 .. 800 s).  Never watched yet (12-12): our attack power has always been below 204.7k at a copy's start.
POT_AP_MAX = 260000
# followed this far and no further: rooms that load no NPC (their sources, 2026-12-05 night).  Beyond
# them: 东城门 (守城官兵 x2, 孤魂野鬼), 荒野小径 -> 云梦大泽 (黑冠巨蟒 x4, aggressive).  草堂 forbids fights.
POT_AREA = ('青石峪', '青石小路9', '青石小路10', '竹林', '桐柏山', '草堂', '庭院', '土路2')
POT_NOFIGHT = ('草堂',)
DIR_WORDS = {'north': '北', 'south': '南', 'east': '东', 'west': '西', 'northup': '北边', 'southup': '南边',
             'eastup': '东边', 'westup': '西边', 'northdown': '北边', 'southdown': '南边', 'eastdown': '东边',
             'westdown': '西边', 'northeast': '东北', 'northwest': '西北', 'southeast': '东南', 'southwest': '西南',
             'up': '上', 'down': '下', 'out': '外', 'enter': '里'}       # cmds/std/go.c default_dirs: what a leave line says
BACK = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east', 'northup': 'southdown',
        'southdown': 'northup', 'southup': 'northdown', 'northdown': 'southup', 'eastup': 'westdown',
        'westdown': 'eastup', 'westup': 'eastdown', 'eastdown': 'westup', 'up': 'down', 'down': 'up'}


def bare_ap(sk):
    """Our attack power empty-handed less the experience: (基本拳脚/2 + 柳家拳法)^3/3
    (COMBAT_D->skill_power over query_skill: half the base plus the mapped art)."""
    return cube(lv(sk, 'unarmed') // 2 + lv(sk, 'liuh-ken'))


def pot_open(sk, st, c):
    """Whether a stretch with the old man is on the list now (routine): from pot_exp_min, while
    the base sword skill is below pot_sword_stop, pot_gap_min minutes after the last stretch and
    pot_spent_min hours after he was found spent - and only while our bare attack power is below
    POT_AP_MAX: a blow of ours pays only while it is below his dodge power (combatd.c do_attack:
    ap < dp), and above the 204.7k of a fresh copy the copy has to grow past us first (POT_AP_MAX;
    patch_potwarm)."""
    t = time.time()
    return st['exp'][0] >= c['pot_exp_min'] and lv(sk, 'sword') < c['pot_sword_stop'] \
        and st['exp'][0] + bare_ap(sk) < POT_AP_MAX \
        and t - R.get('pot_end_t', 0.0) >= c['pot_gap_min'] * 60 \
        and t - R.get('pot_spent_t', 0.0) >= c['pot_spent_min'] * 60


def pot_worn(mins, gain, lost, landed):
    """Whether a stretch showed this copy of 采药老者 to be worn out (patch_potspent, 2026-12-12): five minutes
    or more, less than five of potential a minute, and he landed at least as many blows as we did.  The legs
    of 12-12 04:51-07:35 through it: 3.0 min / +47 / 1 : 56, 6.9 / +48 / 3 : 74, 9.8 / +48 / 38 : 71 are not,
    13.0 / +49 / 142 : 75 is - and after that one the body fled twice."""
    return mins >= 5 and lost >= landed and gain < 5.0 * mins


def pot_fight(p, sk, st, c, out, deadline):
    """Bare-handed bouts with 采药老者 until `deadline`.  Returns 'time', 'pot' (the unspent
    potential at its cap), 'spent' (he landed more blows than we did), 'lost' (not to be found
    any more), 'stop'."""
    v = POT_PARTNER
    result = 'time'
    t_block = time.time()
    exp0, pot0 = st['exp'][0], st['pot'][0]
    R['pot_end_t'] = time.time()                    # whatever comes: the next stretch waits pot_gap_min
    save_state()
    if p.room() != v['room'] and not go_to(p, v['room']):
        log('pot: no way to %s' % v['room'])
        return 'lost'
    T.bare_stance(p)
    st = upkeep(p, st, c, v['room'])               # water and food for the stretch: with the look and the inventory here
    here = re.compile(r'(?:老者|山药蛋)\((?:old man|yam)\)', re.I)     # a living one: 老者(Old man) / 山药蛋(Yam)
    gone = re.compile(r'老者往(\S+?)(?:落荒而逃了|离开)。')
    bouts = landed = followed = waits = 0
    active, t_probe, t_maint, word = False, 0.0, 0.0, None

    def scan(lines):
        """The lines of the log: did he walk off?  The word of the way is kept for the next move."""
        nonlocal word
        for x in lines:
            m = gone.search(x)
            if m:
                word = m.group(1)

    def step(way):
        """One step through `way`: whether he is in the room it led to (the lines the game sent
        with the step are scanned for his going on)."""
        p.go(way)
        ls = EV.drain(0.05, 0.3)
        scan(ls)
        return any(here.search(x) for x in ls)

    def after(w):
        """After him through the exit the leave line names; when he is not where it led (a
        second heartbeat went by after all), through one more of that room's ways into POT_AREA.
        Whether he is where we stand now."""
        nonlocal followed
        room = p.cur or p.room()
        ways = [d for d, nxt in p.world.get(room, {}).items()
                if DIR_WORDS.get(d, d) == w and nxt in POT_AREA]
        if not ways:
            log('pot: he went %s from %s - not followed' % (w, room))
            return False
        followed += 1
        if step(ways[0]):
            return True
        now = p.cur or room
        others = [d for d, nxt in p.world.get(now, {}).items() if nxt in POT_AREA and nxt != room]
        if not others and ways[0] in BACK:          # a dead end: he can only have turned back
            others = [BACK[ways[0]]]
        return step(others[0]) if others else False

    def home_again(seconds):
        """Lost: back to his room and waiting there for him (the room's reset brings him back)."""
        nonlocal waits
        waits += 1
        if p.cur != v['room'] and not go_to(p, v['room']):
            return False
        t_end = min(time.time() + seconds, deadline)
        while time.time() < t_end and not stopped():
            if here.search(ask(p, 'look', 0.2, 1.0)):
                log('pot: he is back')
                return True
            time.sleep(1.5)
        return False

    def end(w):
        """A bout that ended: counted.  True when it was lost or worse."""
        nonlocal active, bouts, landed, result
        if w in ('down', 'fled'):
            log('pot: %s' % w)
            if bouts - landed > landed:              # he landed more than we did: this one is too strong for
                result = 'spent'                     # us now (patch_potspent: 07:17 and 07:35 on 12-12)
            return True
        if w and w[0] == 'end':
            active = False
            if w[1]:
                landed += 1
            else:
                T.kee_spend(2)                     # his blow: 1 .. 2 (keep the kee track true)
        return False

    while time.time() < deadline:
        if stopped():
            result = 'stop'
            break
        if not p.alive():
            raise ConnectionError('closed')
        t = time.time()
        lines = EV.drain(0.1, 0.5) if active else EV.drain(0.1, 0.3)
        scan(lines)
        if end(watch(lines)):
            break
        # the readings every ten seconds, in a bout as well: a bout that ended is taken up again at
        # once (every second between two bouts is a heartbeat in which he may walk off), and no
        # look is spent on where we are (the walk keeps p.cur)
        if t - t_maint >= 10:
            t_maint = t
            st = hp(p)
            T.kee_now(st)
            if st['pot'][0] >= 97 and not (c.get('shuttle') and c.get('shuttle_gin')
                                              and len(st.get('gin') or ()) >= 3 and st['gin'][2] < c['shuttle_gin']):     # the gin: the shuttle (patch_cycle9)
                result = 'pot'
                break
            if st.get('water') and st['water'][0] < 70:
                T.water(p, p.cur or v['room'])     # from the bag; refilled at a water room when it is empty
            if st.get('food') and st['food'][0] < 1:
                T.eat_food(p, st)
            status(p, 'pot 老者', sk)
        if p.cur and p.cur not in POT_AREA:        # the way to the water, perhaps
            log('pot: not in his rooms any more (%s) - back' % p.cur)
            active = False
            if not go_to(p, v['room']):
                result = 'lost'
                break
            continue
        if active:
            if t - t_probe >= 90:                  # no end for long: ask the game whether we still fight
                t_probe = t
                r = ask(p, 'fight %s' % v['id'], 0.1, 0.5)
                scan(r.split('\n'))
                if '加油' not in r:                # "加油！" - already fighting him
                    active = False
                    end(watch(r.split('\n')))
            continue
        if word is not None:                       # no bout on: after him
            w, word = word, None
            if not after(w):
                log('pot: lost him near %s' % (p.cur or '?'))
                if not home_again(c['pot_wait_s']):
                    result = 'lost'
                    break
                continue
        elif p.cur in POT_NOFIGHT:                 # he cannot be fought here: he walks on within seconds
            scan(EV.drain(0.5, 2.0))
            continue
        r = ask(p, 'fight %s' % v['id'], 0.1, 0.5)
        rl = r.split('\n')
        scan(rl)
        if '加油' in r:                            # still going from before
            active, t_probe = True, t
            continue
        if word is not None:                       # he left in the very moment of the command
            continue
        w = watch(rl)
        if '你想攻击谁' in r or '这里没有这个人' in r or '看清楚' in r:
            log('pot: not in %s (%s) - waiting at home' % (p.room(), r.strip()[-40:]))
            if not home_again(120 if bouts == 0 else c['pot_wait_s']):
                result = 'lost'
                break
            continue
        if '这里禁止战斗' in r:
            log('pot: no fights in %s' % p.cur)
            if not home_again(c['pot_wait_s']):
                result = 'lost'
                break
            continue
        if '并不想' in r or '无法战斗' in r:          # fighting another at this moment
            time.sleep(1.5)
            continue
        bouts += 1                                 # taken: accept_fight answers 1 without a word
        active, t_probe = True, time.time()
        if end(w):
            break
    if active:
        p.cmd('surrender', 2.0)
        p.c.consume()
    T.shield_stance(p, sk)                         # armed again for the walk
    mins = (time.time() - t_block) / 60.0
    R['pot_end_t'] = time.time()
    R['pot_bouts'] += bouts
    R['pot_landed'] += landed
    R['mix_t']['pot'] = R['mix_t'].get('pot', 0.0) + time.time() - t_block
    st = hp(p)
    T.kee_now(st)
    lost = bouts - landed
    if result == 'time' and bouts >= 30 and lost >= 2 * landed:
        result = 'spent'
    if result != 'spent' and pot_worn(mins, st['pot'][0] - pot0, lost, landed):
        result = 'spent'
    if result == 'spent':
        R['pot_spent_t'] = time.time()
    event('pot', '老者: %d bouts, %d of ours landed, %d of his (%.0f/h), %+d exp %+d pot in %.1f min, followed %d, waited %d; sword %d unarmed %d (%s)' % (
        bouts, landed, lost, landed * 60.0 / max(mins, 0.1), max(0, st['exp'][0] - exp0), max(0, st['pot'][0] - pot0),
        mins, followed, waits, lv(sk, 'sword'), lv(sk, 'unarmed'), result))
    save_state()
    return result


# ---- bags ---------------------------------------------------------------------------------------------
# NPCs that hold a weapon for which they have no mapped art never strike (feature/attack.c
# reset_action hands the weapon's actions to its holder, and WEAPON_D->query_action finds none
# for a skill without an art: do_attack returns on "bad action"), they take a bout whenever their
# kee, gin and sen are at 90 % or more (std/char/npc.c accept_fight - the attitude must not be
# friendly), and they dodge better than we strike.  Every blow of ours that lands is +1 experience,
# +1 potential (75 %) and +1 point of 基本拳脚 (combatd.c do_attack, ap < dp) and ends the bout (the
# first damage does).  Bare-handed, for a weapon would leave wounds on them.  The powers are as
# COMBAT_D->skill_power computes them: experience + (base / 2 + art)^3 / 3 - 芙云: dodge 70 with
# stormdance 30; empty-handed she parries with 拳脚 50 (do_attack), doubled against our bare hands.
# The source of each was read on 2026-12-06: no accept_fight of its own, no combat chat, a sword
# with no sword art.  Not bags: 僵尸侍者 and 僵尸护法 (灵心观: they cast in a fight), 独眼头陀 (walks
# off within a few heartbeats of a fight), the guards of the towns (apply/defense +70: a dodge
# power of 486k - a blow of ours lands against them from about 150k experience on), 酒楼守卫 and
# 刘老农 (they refuse), 卧龙岗强盗 and 飞贼 (their accept_fight kills), 修炼傀儡 (an accelerator).
# The Windows trainer (bot/tx_train.py, TARGETS) lived on these: measured 2026-11-27/30 against
# 玄真, 1,460 blows an hour of which 10.7 % landed - about 120 experience and 120 potential an hour.
BAGS = [
    dict(room='客房6', id='fuyun', name='芙云', exp=50000, dp=141541, pp=55208),
    dict(room='内厅2', id='zauron', name='昭蓉', exp=200000, dp=443000, pp=214291),
]
# 蓝筱薇 (内厅3) is the same as 昭蓉 but her room is entered through 内厅穿堂2 only, where 龙韶吟
# poisons every male visitor (rose_poison 2, sen -20: her greeting) - so she is not on the list.


def bag_rate(bag, sk, st):
    """Potential an hour the bag would give now: our blows an hour (RATE a heartbeat) times the
    chance that one lands (the dodge roll, then the doubled parry roll: do_attack) times the 75 %
    of the gin roll - 0 once our bare attack power has passed its dodge power."""
    ap = st['exp'][0] + bare_ap(sk)
    if ap >= bag['dp'] - 1000:
        return 0.0
    hit = ap / float(ap + bag['dp']) * ap / float(ap + 2 * bag['pp'])
    return 0.75 * RATE * 3600 * hit


def best_bag(sk, st, c):
    """The bag that would pay most just now and is worth a walk (bag_min), or None."""
    t = time.time()
    pay = [(bag_rate(b, sk, st), b) for b in BAGS if b['room'] not in R['bad_rooms'] and t >= R['bag_lost'].get(b['room'], 0.0)]
    pay = [(r, b) for r, b in pay if r >= c['bag_min']]
    return max(pay, key=lambda x: x[0])[1] if pay else None


def bag_fight(p, sk, st, c, out, deadline, bag=None, stay=False):
    """Bare-handed bouts with a bag until `deadline`.  A bout lasts until a blow of ours lands
    (+1 experience, +1 potential, +1 point of 基本拳脚) and is taken up again at once, or as soon
    as the bag has 90 % of its kee back (accept_fight).  The bag never strikes, so our kee stays
    whole: the spare kee goes into practice here.  Returns 'time', 'pot' (the unspent potential
    at its cap), 'lost' (the bag is not in its room, or it struck after all), 'none', 'stop'.
    `stay` (patch_cycle10d): the leg is ended by neither potential nor gin - only by the time, a
    lost bag, or the exercise that has reached its goal ('cap')."""
    v = bag or best_bag(sk, st, c)
    if v is None:
        return 'none'
    result = 'time'
    t_block = time.time()
    exp0, pot0 = st['exp'][0], st['pot'][0]
    if p.room() != v['room'] and not go_to(p, v['room']):
        R['bad_rooms'].append(v['room'])
        return 'lost'
    T.fist_stance(p, sk)
    st = upkeep(p, st, c, v['room'])
    bouts = landed = refused = practices = 0
    active, t_probe, t_maint, t_practice = False, 0.0, 0.0, 0.0
    ex_fail = [0]                                   # rounds between two bouts that were not exercises: three end them for this leg

    def ended(w):
        """A bout that ended is counted; False when the bag struck after all."""
        nonlocal active
        if w and w[0] == 'end':
            active = False
            if w[1]:
                return True
            log('bag: %s landed a blow - it is no bag, left alone (%s)' % (v['name'], v['room']))
            return False
        return True

    while time.time() < deadline:
        if stopped():
            result = 'stop'
            break
        if not p.alive():
            raise ConnectionError('closed')
        t = time.time()
        lines = EV.drain(0.1, 0.5) if active else EV.drain(0.1, 0.3)
        w = watch(lines)
        if w in ('down', 'fled', 'dead'):
            log('bag: %s' % w)
            result = 'lost'
            break
        if not ended(w):
            R['bad_rooms'].append(v['room'])
            result = 'lost'
            break
        if w and w[0] == 'end' and w[1]:
            landed += 1
        if t - t_maint >= 10:                        # the readings every ten seconds, in a bout as well
            t_maint = t
            st = hp(p)
            T.kee_now(st)
            if stay and not exercise_wanted(sk, st, c):      # the maximum is where it should be (patch_cycle10d)
                result = 'cap'
                break
            if not stay and st['pot'][0] >= 97 and not (c.get('shuttle') and c.get('shuttle_gin')
                                              and len(st.get('gin') or ()) >= 3 and st['gin'][2] < leg_gin(sk, st, c)):     # the gin: the shuttle (patch_cycle9)
                result = 'pot'
                break
            if st.get('water') and st['water'][0] < 70:
                T.water(p, p.cur or v['room'])       # from the bag; refilled at a water room when it is empty
            if st.get('food') and st['food'][0] < 1:
                T.eat_food(p, st)
            status(p, 'bag %s' % v['name'], sk)
            if not active and study_round(p, sk, st, c):   # the sen is spare here, between two bouts (patch_cycle10)
                continue
        if active:
            if t - t_probe >= 60:                    # no end for long (a blow lands rarely): ask whether we still fight
                t_probe = t
                r = ask(p, 'fight %s' % v['id'], 0.1, 0.5)
                if '加油' not in r:                  # "加油！" - already fighting it
                    active = False
                    ended(watch(r.split('\n')))
            continue
        if c['practice'] and t - t_practice >= c['practice_gap'] and st['kee'][0] >= 60 and T.practice_open(sk, st):
            t_practice = time.time()                 # the kee is whole here: one turn of practice, then on
            if practice_burst(p, sk, st, c, out, floor=45, limit=1):
                practices += 1
            T.fist_stance(p, sk)
            continue
        if ex_fail[0] < 3 and exercise_wanted(sk, st, c) and len(st.get('gin') or ()) >= 3 \
                and st['gin'][2] >= c.get('exercise_gin', 72) and t - t_maint <= 12 \
                and T.kee_now() - max(45, 0.40 * (st['kee'][1] or 1)) >= 60:
            # between two bouts, wherever the gin allows an exercise (patch_cycle10b): the kee heals the whole leg and
            # one round a leg left most of it unused.  The reading is at most ten seconds old and the gin only grows
            # between two lessons; the kee is what has been tracked since.  The body has just left a bout: a heartbeat
            # is waited for the bag's enemy list to be cleaned; an answer that is not an exercise is counted
            d = dict(st)
            d['kee'] = (int(T.kee_now()),) + tuple(st['kee'][1:])
            time.sleep(1.0)
            done = R.get('shuttle_ex', 0)
            exercise_round(p, sk, d, c, gin=c.get('exercise_gin', 72))
            ex_fail[0] = 0 if R.get('shuttle_ex', 0) > done else ex_fail[0] + 1
        r = ask(p, 'fight %s' % v['id'], 0.1, 0.5)
        if '加油' in r:                              # still going from before
            active, t_probe = True, time.time()
            continue
        w = watch(r.split('\n'))
        if w and w[0] == 'end':                      # landed within the answer
            bouts += 1
            if w[1]:
                landed += 1
            continue
        if '你想攻击谁' in r or '这里没有这个人' in r or '看清楚' in r:
            log('bag: %s not in %s (%s)' % (v['name'], p.room(), r.strip()[-30:]))
            R['bag_lost'][v['room']] = time.time() + c['bag_lost_min'] * 60
            result = 'lost'
            break
        if '这里禁止战斗' in r:
            R['bad_rooms'].append(v['room'])
            result = 'lost'
            break
        if '并不想' in r or '无法战斗' in r:          # below 90 % of its kee: back by heal_up within seconds
            refused += 1
            may = exercise_wanted(sk, st, c) and len(st.get('gin') or ()) >= 3 and st['gin'][2] >= c.get('exercise_gin', 72)
            if may:
                # the seconds it needs are the body's: one exercise round with the kee that is spare
                # (patch_cycle9, 2026-12-09).  The reading is ten seconds old at most and says whether the gin
                # allows one (it only grows between two readings); the kee is what has been tracked since
                d = dict(st)
                d['kee'] = (int(T.kee_now()),) + tuple(st['kee'][1:])
                if exercise_round(p, sk, d, c, gin=c.get('exercise_gin', 72)):
                    continue
            time.sleep(4)
            continue
        bouts += 1                                   # accepted: std/char/npc.c says 奉陪
        active, t_probe = True, time.time()
    if active:
        p.cmd('surrender', 2.0)
        p.c.consume()
    T.shield_stance(p, sk)                           # armed again for the walk
    mins = (time.time() - t_block) / 60.0
    R['bag_bouts'] += bouts
    R['bag_landed'] += landed
    R['mix_t']['bag'] = R['mix_t'].get('bag', 0.0) + time.time() - t_block
    st = hp(p)
    T.kee_now(st)
    event('bag', '%s: %d bouts, %d landed (%.0f/h), %d refused, %d practices, %+d exp %+d pot in %.1f min (%s)' % (
        v['name'], bouts, landed, landed * 60.0 / max(mins, 0.1), refused, practices,
        max(0, st['exp'][0] - exp0), max(0, st['pot'][0] - pot0), mins, result))
    save_state()
    return result

def exercise_wanted(sk, st, c):
    """Whether the shuttle's exercise goes on: its key is on and the maximum of the inner strength
    is still below its goal (patch_cycle9b)."""
    return bool(c.get('shuttle_exercise') and st.get('force')
                and st['force'][1] < (c.get('exercise_goal') or exercise_cap(sk)))


def leg_gin(sk, st, c):
    """The share of the gin (percent) at which a leg with a bag ends (patch_cycle10c, 2026-12-10):
    shuttle_gin_ex while the shuttle's exercise goes on, shuttle_gin once it is over - the lessons
    an hour do not depend on the length of a leg (they are set by the gin's healing), the kee that
    can be turned into inner strength does: only from 70 % of the gin up."""
    return c['shuttle_gin_ex'] if exercise_wanted(sk, st, c) else c['shuttle_gin']


def exercise_round(p, sk, st, c, gin=75, floor=60):
    """One `exercise` with the kee that is spare - for the shuttle (patch_cycle9, 2026-12-09): where a
    leg has ended, before the walk to the hall (the gin is at its highest then, and nobody takes kee on
    the way: the place does not matter), and between two bouts with a bag while it will not take one
    yet.  `exercise` turns kee x (基本内功 + 根骨) / 300 into inner
    strength, asks for 70 % of the sen and of the gin and no fight, and whenever the strength is above
    twice its maximum the maximum grows by one and the strength falls back to it (cmds/std/exercise.c).
    False when nothing was turned: the key is off, the maximum is where it should be, or there was no
    spare kee - or the gin was too low.  The stance does not matter: the inner art stays mapped under
    every stance (tx_sched.map_force).  `gin`: the share of the gin the caller allows (75; 72 between two bouts
    with a bag, patch_cycle10b - exercise.c asks for 70).  `floor`: the least kee that is spare for a round
    to be made (60; 30 where a shuttle leg has ended - what healed since a round between two bouts goes
    as well, patch_cycle10c)."""
    if not exercise_wanted(sk, st, c) or not st.get('kee') \
            or len(st.get('gin') or ()) < 3 or len(st.get('sen') or ()) < 3:
        return False
    spare = T.kee_now(st) - max(45, 0.40 * (st['kee'][1] or 1))
    if spare < floor or st['sen'][2] < 75 or st['gin'][2] < gin:
        return False
    k = int(min(spare, 250))
    t = ask(p, 'exercise %d' % k, 0.4, 3.0)
    if '坐下来' not in t:                         # only a done exercise begins with 你坐下来运气用功
        log('exercise -> %r' % t.strip()[-80:])
        if '必须先用' in t:                         # no inner art mapped: mapped, once
            T.map_force(p, sk, T.default_art(sk))
        return False
    T.kee_spend(k)
    R['shuttle_ex'] = R.get('shuttle_ex', 0) + 1
    if '内力增强了' in t:
        R['shuttle_gained'] = R.get('shuttle_gained', 0) + 1
    return True


def shuttle_open(sk, st, c):
    """Whether the shuttle has something to buy (patch_cycle9c): 封山剑法 at least shuttle_lead levels
    below what the experience allows (cap_raw, the rule of learn.c).  At the cap a lesson would go into
    the base sword, which the duel model hardly counts, while the prey lifts the cap - and the shuttle
    comes back by itself.  The exercise is not a reason to stay: the prey needs the kee whole."""
    return min(T.cap_raw(st['exp'][0]), 129) - lv(sk, 'fonxansword') >= c.get('shuttle_lead', 1)


def shuttle(p, sk, st, c, out, until):
    """The shuttle (patch_cycle9, 2026-12-09): the phase before the duel, instead of the prey (hot
    `shuttle`).  Potential is brought from the old man - while he pays: it is one-time, and a point of
    it buys the most at a high experience - or from the best bag, until it is at its cap and the gin is
    at shuttle_gin (shuttle_gin_ex while the exercise goes on: from 70 % of the gin up the kee that heals
    can be turned into inner strength between two bouts, patch_cycle10b/c, and the lessons an hour stay the
    same); then an exercise round with the kee that is spare, and the hall, where the
    potential is spent: lessons until the gin is gone - on the gin heal_up brings alone while the
    exercise goes on,
    for every `exert regenerate` would take 20 of the strength the exercise piles up above its
    maximum, and only above twice the maximum does the maximum grow (patch_cycle9b); and so back.
    What this pays an hour is set by the gin, not by the source: the bar grows back by 5 in 10 s, a
    lesson takes 12 of it, and it has to come back up to 80 % between two visits - about 150 of
    potential an hour, where the mix of shares gave about a hundred (E record 十八.oo); with the casts,
    once the exercise is over, 215 .. 230.  The exercise rides along at its full rate:
    its raw material is the kee the body heals anyway, and nothing else lays claim to it here.  A bag
    refuses a bout while its kee is below 90 %: those seconds go to an exercise round as well
    (bag_fight); the old man has to be taken up again at once (he walks off between two bouts), so with
    him there is no round between two bouts.  The potential a source gives while the body waits for the gin
    is in surplus there and runs into the cap of 100: its experience does not (combatd.c), and that is
    why the wait is at the source and not at the hall.
    Every way out that the main loop would take at once has its pause: a source that was lost or spent
    keeps off by itself (bag_lost, bad_rooms, pot_end_t, pot_spent_t); two legs without potential end
    the phase with 'none', and routine() then goes on with the shares; no way to the hall sets
    lesson_pause and ends with 'lost'; nothing left to learn ends it at once (patch_cycle9d).
    Returns 'time', 'stop', 'none' or 'lost'."""
    result, kind = 'time', None
    t0 = time.time()
    exp0, pot0, l0, f0 = st['exp'][0], st['pot'][0], R['lessons'], st['force'][1]
    ex0, g0, legs, blind = R.get('shuttle_ex', 0), R.get('shuttle_gained', 0), 0, 0
    deaf = 0                                        # hall legs in a row without a lesson (patch_cycle9g)
    while time.time() < until and not stopped():
        if time.time() < R.get('lesson_pause', 0):
            result = 'none'                       # the hall could not be reached last time: nothing to spend with
            break
        if jade_due(sk, c):                       # the jade of 青石村, before the next leg (patch_cycle10)
            jade_quest(p, sk, st, c, out)
            sk = skills(p)
            st = hp(p)
            T.kee_now(st)
        was = st['pot'][0]
        if pot_open(sk, st, c):
            r, kind = pot_fight(p, sk, st, c, out, min(until, time.time() + c['pot_minutes'] * 60)), 'pot'
        else:
            bag = best_bag(sk, st, c)
            if bag is None:
                result = 'none'                   # nothing pays now
                break
            r, kind = bag_fight(p, sk, st, c, out, min(until, time.time() + c['bag_minutes'] * 60), bag), 'bag'
        if r == 'stop':
            result = 'stop'
            break
        legs += 1
        st = hp(p)
        T.kee_now(st)
        status(p, 'shuttle: back from %s with pot %d' % (kind, st['pot'][0]), sk)
        if st['pot'][0] - was >= 5 or st['pot'][0] >= c['lesson_pot']:
            blind = 0
            if st['pot'][0] >= c['regen_pot']:
                # an exercise round with the kee that is spare, here where the leg has ended; then the hall and
                # the lessons (the visit walks there itself).  While the exercise goes on no inner strength is turned into gin (patch_cycle9b): the
                # maximum grows only above twice itself (exercise.c), the strength above it comes from the
                # exercise alone (heal_up fills up to the maximum and no further), and every `exert
                # regenerate` takes 20 of it - with the casts between the rounds the strength never came
                # near twice the maximum in the simulation.  The lessons then live on the gin heal_up brings,
                # 160 an hour at most; once the maximum is where it should be, the casts come back
                cs = dict(c, lesson_sword=False,      # the potential goes into the inner art and 封山剑法 (patch_cycle9c)
                          regen_pot=regen_floor(sk, st, c))   # ... and the exercise's strength is not cast away (patch_cycle10e)
                taught = R['lessons']
                exercise_round(p, sk, st, cs, floor=30)     # what is left since a round between two bouts goes as well (patch_cycle10c)
                if literacy_due(sk, st, cs):      # 读书识字 first, down to literate_gin of the bar (patch_cycle10):
                    if literacy_visit(p, sk, st, cs, out) is None:   # its rest goes into the hall's lessons as before
                        result = 'lost'
                        break
                    st = hp(p)
                    T.kee_now(st)
                study_round(p, sk, st, cs)        # a study where the sen is spare (patch_cycle10)
                if lesson_visit(p, sk, st, cs, out) is None:
                    result = 'lost'               # no way to the hall: lesson_pause is set
                    break
                st = hp(p)
                T.kee_now(st)
                if not next_lesson(sk, st, cs):
                    result = 'none'               # 封山剑法 at its cap: nothing to buy until the experience has grown
                    break
                deaf = deaf + 1 if R['lessons'] == taught else 0
                if deaf >= 2:                     # two hall legs in a row without a lesson, and no refusal that
                    result = 'none'               # pauses: the potential would only be carried to and fro
                    break
        else:
            blind += 1
            if blind >= 2:                        # two legs without potential: over for now
                result = 'none'
                if kind == 'pot' and exp0 + bare_ap(sk) >= POT_PARTNER['dp']:
                    # (patch_potwarm) above the dodge power of a fresh copy: two stretches and not a
                    # point of potential - this copy did not grow past us.  Spent, as a worn one is:
                    # pot_spent_min off, the room is made anew meanwhile, the next copy gets its two.
                    R['pot_spent_t'] = time.time()
                break
    st = hp(p)
    T.kee_now(st)
    R['mix_t'] = {}                               # the shuttle is not part of the accounting of the shares
    event('shuttle', '%s: %d legs, %+d exp, %+d pot, %d lessons, %d exercises (%d levels), inner strength %d -> %d in %.1f min (%s)' % (
        kind or '-', legs, st['exp'][0] - exp0, st['pot'][0] - pot0, R['lessons'] - l0, R.get('shuttle_ex', 0) - ex0,
        R.get('shuttle_gained', 0) - g0, f0, st['force'][1], (time.time() - t0) / 60.0, result))
    save_state()
    return result


# ---- 读书识字, the jade of 青石村 and `study` (patch_cycle10, 2026-12-10) ----------------------------------
# The maximum of the inner strength is capped at (基本内功 + (基本内功 / 2 + 封山内功) / 5) x 10 (cmds/std/exercise.c):
# 360 with the base skill at 26, 520 at 40 - and a quarter of it is the effective kee, which is what decides
# whether a blow of his kills (E record 十八.qq).  柳淳风 teaches a betrayer the base skill only to 20
# (std/char/master.c prevent_learn) and by itself it grows no faster than a level in eighteen hours (every
# fourth `exert` gives a point).  青石村's 玉佩 teaches it by `study` up to 40: a study costs 21 sen
# (20 + difficulty 25 - int 24) and gives 读书识字 / 5 + 1 points (cmds/std/study.c); the sen grows back by 5
# a tick, so about 80 studies an hour, 21 .. 30 hours for 26 -> 40 - in the waits, beside everything else.
# 读书识字 is taught by 魏无极 of 雪亭镇书院 for five silver once (d/snow/npc/teacher.c; the mark is saved with
# the character), 11 gin and 1 potential a lesson (learn.c), and the skill has no cap of experience.
# The jade itself: 沈万年 gives it to whom the 村长 has told of it and who has brought wine to the drunk of
# 雪亭镇 (d/green/npc/oldman2.c, s.c; d/snow/npc/drunk.c) - three marks that are not saved, so the quest is
# made again in every session; the jade is dropped in the hall at logout and gear_up picks it up.

SCHOOL, ELDER, DRUNK, SHEN, DINING = '书院', '村长的家', '雪亭镇街道', '沈记商行', '膳房2'


def study_wanted(sk, c):
    """Whether `study jade` goes on (patch_cycle10): the key is on, the jade is carried and 基本内功 is below its goal."""
    return bool(c.get('jade') and R.get('jade') and lv(sk, 'force') < c['force_goal'])


def study_round(p, sk, st, c):
    """One `study jade` where the sen is spare (patch_cycle10, 2026-12-10): 21 sen for 读书识字 / 5 + 1 points of
    基本内功, not in a fight.  The sen is left at study_floor of its bar - the body flees from any fight below
    a quarter of kee, gin or sen.  The reading is the caller's (fresh wherever this is called: the bag's
    every ten seconds, the exercise's and the prey's stops, the shuttle's hall leg).  False when nothing was
    studied; an answer that is not a study keeps the next one off for two minutes, and one that says the
    jade is not carried does so until gear_up has it again."""
    if not study_wanted(sk, c) or time.time() < R.get('study_after', 0) \
            or not st.get('sen') or len(st['sen']) < 3 or st['sen'][2] < c['study_floor'] + 21:
        return False
    t = ask(p, 'study jade', 0.3, 2.0)
    if '有点心得' not in t:
        log('study -> %r' % t.strip()[-80:])
        if '你要读' in t or '没有这样' in t:
            R['jade'] = False                      # dropped at a logout: the hall floor has it (gear_up)
        R['study_after'] = time.time() + 120
        return False
    R['studies'] = R.get('studies', 0) + 1
    if '进步了' in t:
        sk['force'] = (lv(sk, 'force') + 1, 0)
        log('study: 基本内功 %d (%d studies; the cap of the inner strength %d)' % (
            lv(sk, 'force'), R['studies'], exercise_cap(sk)))
    return True


def have_jade(p):
    """Whether the jade is carried (one `i`); keeps R['jade']."""
    R['jade'] = '玉佩' in carried(p)
    return R['jade']


def jade_due(sk, c):
    """Whether the quest for the jade is to be made now: the key is on, it is not carried, 读书识字 is known
    (the study needs it) and 基本内功 below its goal; a step that did not succeed keeps it off until
    jade_after, and after six the quest is given up for this session."""
    return (bool(c.get('jade')) and not R.get('jade') and lv(sk, 'literate') >= 1 and lv(sk, 'force') < c['force_goal']
            and time.time() >= R.get('jade_after', 0) and R.get('jade_fail', 0) < 6)


def jade_quest(p, sk, st, c, out):
    """The jade of 青石村 (patch_cycle10, 2026-12-10).  The jar of 女儿红 that lies in 晚月庄's 膳房2 (an
    object of the room, like the coins of the inn the user allowed; 30 sips of alcohol, weight 20,000 of
    the 120,000 this body may carry); the 村长, asked for the jade, remembers the young man who drinks
    away his days; the drunk of 雪亭镇 takes the jar - only once his own bag is empty, he drinks a sip
    every few minutes, so "我还有酒" is not a fault but a wait - and tells of 沈记商行; 沈万年 hands the
    jade over.  Every way that fails keeps the quest off for a while and counts (jade_due).
    Returns whether the jade is carried."""
    def again(wait, text):
        log('jade: %s' % text)
        R['jade_after'] = time.time() + wait
        R['jade_fail'] = R.get('jade_fail', 0) + 1
        save_state()
        return False

    t0 = time.time()
    if not R.get('jar'):
        if p.room() != DINING and not go_to(p, DINING):
            return again(1800, 'no way to %s (in %s)' % (DINING, p.room()))
        ask(p, 'get wine', 0.3, 1.5)
        if '女儿红' not in carried(p):
            return again(1800, 'no jar of wine to be had in %s' % p.room())
        R['jar'] = True
    if p.room() != ELDER and not go_to(p, ELDER):
        return again(1800, 'no way to %s (in %s)' % (ELDER, p.room()))
    t = ask(p, 'ask elder about 玉佩', 1.5, 10.0)
    out.extend(['', '> ask elder about 玉佩', t.strip()])
    if '古墓' not in t:
        return again(900, 'the elder (in %s): %r' % (p.room(), t.strip()[-80:]))
    if p.room() != DRUNK and not go_to(p, DRUNK):
        return again(1800, 'no way to %s (in %s)' % (DRUNK, p.room()))
    t = ask(p, 'give wine to drunk', 0.5, 3.0)
    out.extend(['', '> give wine to drunk', t.strip()])
    if '玉佩的事' not in t:
        if '我还有酒' in t:                       # his own bag is not empty yet: a sip every few minutes
            return again(c['jade_again_min'] * 60, 'the drunk still has wine of his own - again in %d min' % c['jade_again_min'])
        if '多谢' in t:                           # taken without the elder's mark: the elder again, and a new jar
            R['jar'] = False
            return again(600, 'the drunk took the wine without the elder\'s mark: %r' % t.strip()[-80:])
        return again(1200, 'the drunk (in %s): %r' % (p.room(), t.strip()[-80:]))
    R['jar'] = False
    if p.room() != SHEN and not go_to(p, SHEN):
        return again(1800, 'no way to %s (in %s)' % (SHEN, p.room()))
    t = ask(p, 'ask shen about 玉佩', 0.5, 3.0)
    if not have_jade(p):
        return again(1800, '沈万年 (in %s): %r' % (p.room(), t.strip()[-80:]))
    R['jade_fail'] = 0
    event('jade', 'the jade is carried (%.1f min, in %s)' % ((time.time() - t0) / 60.0, p.room()))
    save_state()
    return True


def literacy_due(sk, st, c):
    """Whether the potential goes to 读书识字 now (patch_cycle10): its goal is not reached, and a visit would
    be made for the hall's lessons as well (lesson_pot of potential, no pause)."""
    goal = c.get('literate_goal', 0)
    return (goal > lv(sk, 'literate') and st['pot'][0] >= c['lesson_pot'] and time.time() >= R.get('literacy_after', 0)
            and time.time() >= R.get('lesson_pause', 0))


def literacy_visit(p, sk, st, c, out):
    """魏无极's lessons in 书院 while the goal, the potential and literate_gin of the gin allow, then back to
    the hall (patch_cycle10, 2026-12-10).  The fee of five silver is paid at the first refusal (learn.c:
    recognize_apprentice - the mark is saved with the character; give.c takes an amount of the coin pile).
    A lesson costs 11 gin (150 / his int 26 + 150 / ours) and 1 potential and is worth one level at the
    most, whatever the points (improve_skill drops what is left of them).
    The number of lessons; None when he cannot be reached (literacy_after) or the hall cannot (lesson_pause)."""
    if p.room() != SCHOOL and not go_to(p, SCHOOL):
        R['literacy_after'] = time.time() + 600
        log('literacy: no way to %s (in %s) - ten minutes' % (SCHOOL, p.room()))
        save_state()
        return None
    deadline = time.time() + c['lesson_minutes'] * 60
    t0, n = time.time(), 0
    while time.time() < deadline and not stopped():
        if not p.alive():
            raise ConnectionError('closed')
        st = hp(p)
        T.kee_now(st)
        if lv(sk, 'literate') >= c['literate_goal'] or st['pot'][0] < 1 or st['gin'][2] < c['literate_gin']:
            break
        t = ask(p, 'learn literate from teacher', 0.3, 1.5)
        if '不记得收过' in t:
            # the fee, once: five silver (learn.c asked recognize_apprentice; the mark stays with the character)
            t = ask(p, 'give 5 silver to teacher', 0.4, 2.0)
            if '从今天起' not in t:
                log('literacy: the fee was not taken: %r' % t.strip()[-90:])
                R['literacy_after'] = time.time() + 1800      # not asked again at once (a pause for every way out)
                save_state()
                break
            log('literacy: 魏无极 has taken the fee of five silver')
            continue
        if '有些心得' not in t:
            log('literacy not taught: %r' % t.strip()[-90:])
            R['literacy_after'] = time.time() + 1800
            save_state()
            break
        n += 1
        R['lessons'] += 1
        if n % 10 == 1:
            out.extend(['', '> learn literate from teacher', t.strip()])
        if '进步了' in t:
            sk['literate'] = (lv(sk, 'literate') + 1, 0)
    st = hp(p)
    if p.room() != HALL and not go_to(p, HALL):
        R['lesson_pause'] = time.time() + 600
        log('literacy: no way back to %s (in %s) - ten minutes' % (HALL, p.room()))
        save_state()
        return None
    event('lesson', '%d lessons in %.1f min (pot %d left, gin %d) | 读书识字 %d' % (
        n, (time.time() - t0) / 60.0, st['pot'][0], st['gin'][0], lv(sk, 'literate')))
    return n


def routine(p, sk, st, c, out):
    """What the loop does while nothing else is due: bouts with the best partner and stretches
    with the old man, in shares of the time (mix; every block cut short when a vermin room is to
    be looked at again - vermin_due takes it first - except the old man's: the way back to him
    would begin with a wait), and quests when mix_quest is set."""
    if c.get('shuttle') and shuttle_open(sk, st, c):
        # the shuttle (patch_cycle9, 2026-12-09): potential from the old man or a bag, spent at the hall,
        # exercise rounds in between - instead of everything below.  'none' (nothing pays now) and a fault
        # fall through to the shares, 'lost' too (lesson_pause keeps the shuttle off for ten minutes);
        # 'stop' and 'time' go back to the loop like any block; at the cap of 封山剑法 the prey is gone on
        # with instead (shuttle_open, patch_cycle9c)
        until = time.time() + c.get('shuttle_minutes', 45) * 60
        if SESSION_END:
            until = min(until, SESSION_END - 150)
        if until - time.time() >= 120:
            try:
                r = shuttle(p, sk, st, c, out, until)
            except (ConnectionError, Dead):
                raise
            except Exception as e:                  # a fault of this code: the shares go on
                log('shuttle: %r' % (e,))
                traceback.print_exc()
                r = 'lost'
            if r not in ('none', 'lost'):
                return r
    share = {'spar': c['mix'][0], 'pot': c['mix'][1]}
    if not pot_open(sk, st, c):
        share.pop('pot')
    bag = best_bag(sk, st, c) if c['bag'] else None      # a bag that pays: the same share as the bouts
    if bag is not None:
        share['bag'] = c.get('bag_share', c['mix'][0])
    prey = best_prey(sk, st, c)            # prey to `kill` while its fight pays more than the bouts: their share
    if prey is not None:
        share['prey'] = c['mix'][0]
        share.pop('spar')                  # the bouts only while nothing pays more than they do (the art is
                                           # practised next door to the prey, every practice_gap)
    if c['mix_quest'] > 0 and powers(sk, st['exp'][0])[0] >= c['quest_min_ap']:
        share['quest'] = c['mix_quest']
    total = sum(share.values())
    done = sum(R['mix_t'].get(k, 0.0) for k in share)
    kind = max(share, key=lambda k: share[k] / total * done - R['mix_t'].get(k, 0.0))
    if done > 6 * 3600:                            # the shares are kept over some hours, not for ever
        R['mix_t'] = {}
    if kind == 'quest':
        return quest_cycle(p, sk, st, c, out)
    if kind == 'pot':
        until = time.time() + c['pot_minutes'] * 60
        if SESSION_END:
            until = min(until, SESSION_END - 150)   # the walk back to the hall is 35 rooms
        try:
            return pot_fight(p, sk, st, c, out, until)
        except (ConnectionError, Dead):
            raise
        except Exception as e:                      # a fault of this code: no trial of it every few minutes
            log('pot: %r - six hours without him' % (e,))
            traceback.print_exc()
            R['pot_spent_t'] = time.time()
            save_state()
            return 'lost'
    if kind == 'bag':
        until = time.time() + c['bag_minutes'] * 60
        if SESSION_END:
            until = min(until, SESSION_END)
        edge = vermin_next(c) if vermin_on(st, c) and vermin_pays(sk, st, c) else None
        if edge:
            until = min(until, edge)
        if until - time.time() < 60:                # too short for the walk
            time.sleep(max(1.0, min(until - time.time(), 60.0)))
            return 'time'
        try:
            return bag_fight(p, sk, st, c, out, until, bag)
        except (ConnectionError, Dead):
            raise
        except Exception as e:                      # a fault of this code: no trial of it every few minutes
            log('bag: %r - six hours without %s' % (e, bag['name']))
            traceback.print_exc()
            R['bag_lost'][bag['room']] = time.time() + 6 * 3600
            save_state()
            return 'lost'
    if kind == 'prey':
        until = time.time() + prey.get('minutes', c['prey_minutes']) * 60
        if SESSION_END:
            until = min(until, SESSION_END - 60)    # the way back to the hall is 33 rooms
        edge = vermin_next(c) if vermin_on(st, c) and vermin_pays(sk, st, c) else None
        if edge:
            until = min(until, edge)
        if until - time.time() < 150:               # too short for the walk, a fight and the way back
            time.sleep(max(1.0, min(until - time.time(), 60.0)))
            return 'time'
        try:
            return prey_fight(p, sk, st, c, out, until, prey)
        except (ConnectionError, Dead):
            raise
        except Exception as e:                      # a fault of this code: the room is left alone then
            log('prey: %r' % (e,))
            traceback.print_exc()
            prey_lost(prey['room'])
            save_state()
            return 'lost'
    edge = vermin_next(c) if vermin_on(st, c) and vermin_pays(sk, st, c) else None
    until = time.time() + 900
    if SESSION_END:
        until = min(until, SESSION_END)
    if edge:
        until = min(until, edge)
    left = until - time.time()
    if left < 45:                                  # too short for a walk and a bout: the time is given to the clock
        time.sleep(max(1.0, min(left, 45.0)))
        return 'time'
    t_block = time.time()
    r = spar(p, sk, st, c, until)
    if r == 'pot' and time.time() < until - 20:
        # the unspent potential at its cap while the visit to the teacher still waits for the gin
        # (lesson_due): the bouts go on until the gin is back.  Until 2026-12-06 03:40 they stopped
        # and began again every three seconds meanwhile (up to eight events of "0 bouts" in a row).
        st = hp(p)
        T.kee_now(st)
        r2 = spar(p, sk, st, c, until, until_gin=int(0.85 * st['gin'][1]), hold_pot=True)
        if r2 != 'time':
            r = r2
    R['mix_t']['spar'] = R['mix_t'].get('spar', 0.0) + time.time() - t_block
    if r == 'none':
        time.sleep(min(30.0, max(1.0, until - time.time())))
    return r


# ---- prey: an NPC to `kill` for a fight that does not end and that it cannot lose (2026-12-06) ------------
# Asked for by the user on 2026-12-06 ("可以使用 kill 功能，持续对战，但又基本打不死的").  A `fight`
# ends with the first blow that lands; a `kill` fight goes on, and the experience is the same in
# both: +1 for every blow of his that we turn aside while his attack power is above our dodge power
# (combatd.c do_attack).  Such an NPC has to attack often (fight(): random(3 x our composure 22) <
# his cor), hit too lightly to wound through the armor (receive_wound only when random(damage) >
# apply/armor 46; the blow of an NPC without an art is (str + random(str)) / 2), have nothing else
# (no art, spell, theft or pursuit) and never lose kee, for we hold only the dagger and strike
# nothing.  Every NPC of the mudlib was read for this (npc_survey; E record 十五).  The one that
# fits is 游客 (d/choyin/npc/visitor.c: friendly, so `fight` is refused and `kill` is the way):
# cor 50, str 20, unarmed 76 without an art - attack power 23.3k, dodge power 35.4k -, kee 1000,
# armor 30, runs at 20 % kee; four on 曲桥3 (33 rooms from the hall, next door to 南门广场) and four
# on 曲桥.  It pays until our dodge power passes 23.3k: to about 22,500 experience.
# Not usable: 颜慧如 (revives when killed, but no room makes her), 侮天鬼王 and 观想兽 (not of this
# world), 衙役 (【2026-12-07 更正: "+5 crime" was wrong - that is the 捕头's die() in d/choyin/npc/yamen_po.c,
# not theirs; they are prey since that day, PREY below】), 护草神兽 (a blow every heartbeat: more kee than heal_up brings), 杀手 (a
# sword: wounds), 疯老头子 (spells), the bags (wounded to death by a kill fight), the masters.
# 化缘和尚 (u/cloud/npc/monk.c, 斋院: cor 26, attack power 31.3k) would pay from 22,500 to 31,000
# experience: not listed yet - a friendly monk in a temple whose 护寺武僧 (heroism) are next door.
FAR_SIDE = ('黄石隘口尾', '隘口小路', '隘口小路2', '隘口中道', '关外小路', '天驼关谷地', '天驼关谷地2',
            '军营入口', '小兵营帐', '小兵营帐2', '营火区', '小队长营帐', '小队长营帐2', '副将营帐', '将军营帐', '兵器库',
            # the village south of the canyon (2026-12-07): the way to 瓜棚 and 玉螺湖畔, all of it without water
            '黄土大道2', '三叉路口3', '青石小路7', '青石小路5', '瓜地', '瓜棚', '青石小路6', '玉螺湖畔')


def chain_open(p):
    """The chain of 碎石小路 in the walkable world, both ways (armor_trip adds the same two edges)."""
    for a, d, b_ in CHAIN:
        p.world.setdefault(a, {})[d] = b_
        p.world.setdefault(b_, {})[d] = a


def beyond(p, c):
    """Before the walk to a prey beyond the chain (2026-12-06: the camp): the way is made walkable, and
    the buns for the stay are bought while still in town - the inn is two climbs away."""
    chain_open(p)
    if buns(p) < c['food_keep'] and p.room() not in FAR_SIDE:
        restock(p, c, None)


_T_REFILL = T.refill


def refill(p, back):
    """T.refill with the water rooms of the side of the chain we are on: the well of 营火区 beyond it
    (resource/water, two rooms from the camp), 南门广场 in town.  T.refill takes the nearest water room
    it is told of - told of both, a refill in town would go over the chain."""
    was = b.WATER_ROOMS
    if p.room() in FAR_SIDE:                      # beyond the chain only that well; in town what is configured
        b.WATER_ROOMS = ('营火区',)
    try:
        return _T_REFILL(p, back)
    finally:
        b.WATER_ROOMS = was


T.refill = refill

# The visitor (E record 十五 and 十八).  His attack power is what the file says: exp 5,000 + 38^3/3 = 23,290
# (unarmed 76 without an art, so the level is 38).  The first model put the end of his pay at 22,390
# because it gave our dodge power the level dodge/2 = 14; the armor takes 9 off that (dodge_apply: the
# helmet's file says -8 but the armor base's setup() makes it -14 by its weight, the boots give +5), so
# with the armor on our dodge power is the experience itself (dodge 29..31: level 5 or 6, power 0) and
# the end is 23,290 - the fight paid 1,510 an hour up to 22,761 on 2026-12-06 21:33-21:50, as it should.
# 【Corrected 2026-12-07 03:40: until then dodge_apply() said -3 and this said + 400 / 22,890.】
# Past that line combatd.c do_attack turns the fight around: an NPC that fails to hit while HIS attack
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
# He is the lightest prey there is (str 20: 10 .. 19 a blow), so the kee lasts longest here; with four
# it still runs out, hence the stops next door with a bite (eat), as with the camp.
PREY = [dict(room='曲桥3', id='visitor', name='游客', copies=4, k=4, A=23290, exp=5000, cor=50, hit=19,
             out='east', back='west', recover='曲桥5', eat=True, minutes=30, grow=15),   # recover: the room next door
             # (曲桥5: two 书生, peaceful), where the way in begins (2026-12-07)
        # 2026-12-06 evening (E record 十八): the three bare-handed soldiers of the canyon camp.  小兵营帐2 holds
        # two 小兵 (d/canyon/npc/guard1.c) and one 老兵 (guard2.c): both id "guard", str 26, unarmed 40, parry 60,
        # dodge 50, combat_exp 40,000, no art on anything, attitude peaceful - attack power 42,666, so it pays
        # from where the visitor stops (23.3k) to about 42,000 experience, at cor 20 each (a blow is str alone,
        # 26 at most: too light for a wound through armor 46).  Nothing in the mudlib caps how many may hit us
        # at once (feature/attack.c: fight_ob appends to the enemy list; MAX_OPPONENT only draws whom WE
        # attack), so all three are set on at once (k): three times the blows of a single partner.  No pursuit,
        # no chat in a fight, no helper; the room's only exit leads to 军营入口 (two 小兵 with a 军刀 no art of
        # theirs is on: they never strike) - that is where the kee is recovered.  15 rooms from the hall
        # through the chain of 碎石小路 (climb chain: gin 20, kee 30, sen 10 going down, 30/40/20 up), 营火区
        # two rooms on has a well for the bag (resource/water), the inn is two climbs away: the buns for the
        # stay are bought in town (chain).  With three of them the kee drains faster than heal_up brings it
        # back, so the room is left every minute or so for `exert recover` and a bite of a bun (eat): `stop`
        # is the share of the hour the model takes off for that; `minutes` the length of a block.
        # Measured 22:12-23:06 on 2026-12-06: 1,162 an hour in the fight, 584 over the block (the kee stops take
        # half the time; the cor of these three is ≈ 41-47 of the 60 the model counts) - `calib` is 584 over
        # what the model said (1,223).  So calibrated it loses to the bouts (711-766 measured the same night),
        # and best_prey keeps away from it unless the bouts stop paying.
        dict(room='小兵营帐2', id='guard', name='小兵', names=('小兵', '老兵'), k=3, copies=3, A=42666, exp=40000,
             cor=20, hit=26, out='north', back='south', recover='军营入口', chain=True, eat=True, stop=0.22, minutes=30,
             calib=0.48),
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
        # less the 72 of dodge 30).  Measured 2026-12-07 05:00-05:10: 27 fights, 7.7 min in the fight of
        # 10.0, +273 (2,124 an hour in the fight, 1,638 over the block); of 499 blows 47.5 % dodged, 42.1 %
        # turned aside, 10.4 % landed.  Its greeting ("要不要买个西瓜") is all the chat does.
        dict(room='瓜棚', id='meloner', name='瓜农', k=3, copies=3, A=29333, exp=8000, cor=26, hit=29,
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
        # Measured 2026-12-07 07:52-08:04 at 29.6k (`--test prey 12 渔夫`): 320 blows, 26.6 % got through (the model
        # 25.9), 26 .. 35 seconds of fight for 80 .. 90 of kee, 675 an hour over the block - too hard there; from about
        # 42k (a sixth get through) the better rung.  wimpy 40: its three can land at most 3 x 29 x 0.62 = 54 in one
        # heartbeat, below 40 % of 175 - and its room has a second exit (玉螺湖), so the line is kept lower than the
        # camp's and the walk (keep 60) is what ends the fights.
        dict(room='玉螺湖畔', id='fisher', name='渔夫', k=3, copies=3, A=92000, exp=20000, cor=20, hit=20,
             out='east', back='west', recover='青石小路6', chain=True, eat=True, minutes=30, wimpy=40),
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
        # Measured 2026-12-07 08:05-08:13 at 29.7k with one of them (`--test prey 8 衙役`, prey_k 1): the kill is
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
PAY_WATCH = (240, 0.35)      # the fight itself is watched: after this many seconds in it, less than this share of
                             # what prey_plan promised means the pay is over (where the line of combatd.c really lies
                             # the model has been wrong once, see A of the visitor); the sim shortens the seconds.
                             # Not for prey that grows: its fight is unpaid by design for a time.
GROW_FIRST = 150 * 60       # prey that grows: before its first pay this many seconds of fight ...
GROW_WATCH = 240 * 60       # ... and afterwards this many (a level of his takes 35 min of fight at int 30, 114 at
GROW_PAID = 100             # int 10, and longer at every level) ... with less than GROW_PAID of experience mean
                             # the growth does not work as read - out, and the room is left alone for six hours.
                             # (A blow of theirs that lands hard is +1 experience too, about 20 an hour with four:
                             # the count begins again only when the fight has really paid.)
GROW_SPAN, GROW_RATE = 6 * 3600, 700   # and the ladder must be worth its kee: from the first pay on, less than this
                             # an hour of fight over that much fight - out as well.  Measured 2026-12-07 01:01-01:33:
                             # a cycle is about 70 min of unpaid fight and 40 of paid, so the rate counted from the
                             # first pay dips at the end of every unpaid stretch - at four hours about 680, under
                             # the 900 it was compared with.  Six hours and 700 (about 490 over the wall clock, less
                             # than the camp's 584) leave the ladder alone there; the bouts brought 711-766.
                             # 【2026-12-07 04:40: there is no second cycle - after the first stretch every payer
                             # sits at the line (PREY[0]).  With grow 15 the ladder is not chosen past the line at
                             # all; the watches stay as they are for a prey that is tried again one day.】
PREY_ARMOR = 46              # the boots and the helmet (R['armor']): a kill fight wounds with every blow that
                             # lands (do_attack: random(damage) > apply/armor), his are 19 at most
PREY_GIN = 0.55                # the room of prey is entered with prey_back of the kee and this share of the gin, never
                             # (0.55 since 2026-12-07 08:30: above prey_wimpy, or the body would flee at the first beat; 0.40 before)
                             # with less: the body flees from a fight at a quarter of either (env/wimpy, std/char.c
                             # heart_beat).  2026-12-07 05:18: back from a lesson with 51 of 175 kee and 38 of 160
                             # gin it was made to flee at the door of 瓜棚, twice, between two blows.


def stranger(lines, name):
    """The start of the first line in which anyone but the prey sets on to kill or strikes.  The
    check of bot.py is off in the fight (`rushing`), so it is made here: what the bare-handed prey
    does is "游客往你的…一抓/踢了一脚", "游客提起拳头往你的…捶去" - it begins with his name;
    one with an art begins with his own ("李火狮左手虚晃，右拳「孤崖听涛」往你的胸口击出",
    "…使出「荒山虎吟」击向你胸口").
    `name` is the prey's name, or several: the 小兵 and the 老兵 of the camp are both the prey (2026-12-06)."""
    names = (name,) if isinstance(name, str) else tuple(name)
    for s in lines:
        s = s.lstrip('> ').strip()
        if '想杀死你' in s and not any(n + '想杀死你' in s for n in names):
            return s[:s.find('想杀死你')][-10:]
        if '看招' in s and not s.startswith('你') and not any(s.startswith(n) for n in names):
            return s[:10]
        if ('往你' in s or '向你' in s) and not s.startswith('你') and not any(s.startswith(n) for n in names):
            return s[:10]
    return None


def prey_plan(pt, sk, st, c):
    """(experience an hour, kee an hour the blows of his that land cost, kee an hour heal_up and
    `exert recover` bring) in the kill fight with prey: no bout to begin again, and a blow that
    lands does not end the fight - it only costs kee.  Where the kee would not last the hour the
    rate is cut to the share of it that does.  k bodies at once: their blows add up; `stop` is the share
    of the hour the kee stops next door take when the kee of the hour would be enough (the camp)."""
    E = st['exp'][0]
    ap, md, pp = powers(sk, E)
    grow = pt.get('grow')
    if md >= pt['A'] and not grow:
        return 0.0, 0.0, 0.0
    # a prey that grows is paid again from a little above our dodge power: that is his power there
    D = defence(md if md >= pt['A'] else pt['A'], md, pp, bare=True)
    k = c.get('prey_k', {}).get(pt['name'], pt.get('k', 1))   # bodies at once: the entry, or run_cfg.json's prey_k
    r = min(float(k), k * pt['cor'] / 66.0)           # his blows a second: k bodies at once (cor over 3 x our cps)
    dmg = max(1.0, 0.75 * pt['hit'] * dmg_mult(E, pt['exp']))
    heal = (lv(sk, 'force') // 2 + lv(sk, 'fonxanforce')) // 3 + 10     # 'fonxansforce' until 2026-12-06 22:55: a typo that read 0
    inner = 0.9 * (st.get('force') or (0, 0, 0))[1]
    regen = (5 + inner / 10.0) / 10.5 + ((lv(sk, 'force') / 2.0) / 10.5) * (heal / 20.0 if c['recover'] else 0.0)
    need = 3600.0 * r * (1 - D) * dmg
    have = 3600.0 * regen
    duty = min(1.0, have / max(need, 1.0))       # the kee over the hour: where it is short, the fight is fought
    if duty >= 1.0 and pt.get('stop'):            # that share of the time (the stops next door make room for it);
        duty = 1.0 - pt['stop']                   # enough over the hour: what the stops cost is `stop`
    # calib: measured over model, where it was measured - the entry's, or run_cfg.json's prey_calib for this name
    rate = 3600.0 * r * D * 0.59 * duty * c.get('prey_calib', {}).get(pt['name'], pt.get('calib', 1.0))
    if md >= pt['A']:
        # the steady state of a prey that grows: the paid time climbs his gain at `rate` an hour of fight,
        # the unpaid time makes it at `grow` - f x rate = (1 - f) x grow
        rate = rate * grow / (rate + grow)
    return rate, need, have


SPAR_REAL = 1.5              # what the bouts really pay over what spar_plan says (measured once, 2026-12-06, with
                             # 船夫: bouts of a minute, a composure that is drawn).  Hot since 2026-12-07 23:20:
                             # `spar_real` in run_cfg.json goes before it (1.0: the 保镖's bouts came out as the
                             # model says once the restart was measured - E record 十八.z)


def best_prey(sk, st, c):
    """The prey whose fight would pay most now - at least prey_min an hour and more than the best
    partner's bouts - or None."""
    if not c['prey'] or R.get('armor', 1) < PREY_ARMOR:
        return None
    # the bouts' model is low: 船夫 paid 711-766 an hour on 2026-12-06 21:50-22:08 where it said 488
    spar = float(c.get('spar_real', SPAR_REAL)) * max([spar_plan(pt, sk, st, c)[0] for pt in PARTNERS if pt['room'] not in R['bad_rooms']] or [0.0])
    now = time.time()
    only = c.get('prey_only') or ()
    pay = [(prey_plan(pt, sk, st, c)[0], pt) for pt in PREY
           if pt['room'] not in R['bad_rooms'] and now >= R['prey_lost'].get(pt['room'], 0.0)
           and (not only or pt['name'] in only)]      # prey_only: a prey not measured yet is not chosen
    pay = [(r, pt) for r, pt in pay if r >= c['prey_min'] and r > spar]
    return max(pay, key=lambda x: x[0])[1] if pay else None


def prey_fight(p, sk, st, c, out, deadline, pt):
    """The kill fight with prey until `deadline`: the dagger in hand (the sword art on parry,
    doubled against a bare-handed attacker), nothing struck - so it never loses kee and never runs.
    A blow of his that lands costs kee (10 .. 19: too light for a wound through the armor).  At
    prey_keep of the kee the room is left for the one next door - the fight ends with the room and
    nothing pursues -, the kee is recovered there and the fight is begun again from prey_back.
    Returns 'time', 'gin' (a visit to the teacher pays now), 'pot' (the potential at its cap),
    'none' (it would not pay), 'lost', 'stop'."""
    if prey_plan(pt, sk, st, c)[0] <= 0:
        return 'none'
    if R.get('armor', 1) < PREY_ARMOR:
        log('prey: armor %d - a blow of his that lands would wound' % R.get('armor', 1))
        return 'none'
    was = p.rushing
    p.rushing = True                 # the prey attacks to kill by design: "想杀死你" must not raise Danger
    DIED_IN[0] = (pt['room'], carried(p))     # where a death would leave all we carry (after_death, patch_death1)
    # the body leaves by itself at this share of kee, sen or gin: the entry's line, or prey_wimpy - in
    # the room of the prey only (line_to in _prey_fight, 2026-12-07 09:40)
    try:
        return _prey_fight(p, sk, st, c, out, deadline, pt)
    finally:
        p.rushing = was
        try:
            ask(p, 'set wimpy %d' % c['wimpy'], 0.2, 1.0)      # the line of the bouts and of the road again
        except Exception:
            pass                                   # the connection is gone: the session start sets the line anew


def prey_lost(room, hours=6.0):
    """The room of the prey is left alone for some hours, not for good as R['bad_rooms'] means:
    a `--test` run writes the same state file as the training unit (2026-12-06 12:02: two failed
    tests had put 曲桥3 on that list, and the unit went back to the bouts without a word)."""
    R['prey_lost'][room] = time.time() + hours * 3600
    save_state()


def forget_events():
    """What has come so far is not news for the fight: the bandits' threats of 卧龙岗 on the way, the
    listings of the rooms.  It is read into the event log and dropped there - take() alone leaves it
    unread for the next drain (2026-12-06 11:41 and 11:47: taken for a stranger, out again at once)."""
    EV.check()
    EV.take()


def _prey_fight(p, sk, st, c, out, deadline, pt):
    result = 'time'
    exp0, t_block = st['exp'][0], time.time()
    fights = lefts = fails = practised = 0
    low = 101
    fought, t_act = 0.0, None
    t_pract = time.time() + min(120, c['practice_gap'] * 30)   # the fight has its turn first
    k = c.get('prey_k', {}).get(pt['name'], pt.get('k', 1))   # bodies of the prey set on us at once (prey_k is hot)
    names = pt.get('names') or (pt['name'],)       # what they are called: all of them are "the prey" below
    model = prey_plan(pt, sk, st, c)[0]            # what the fight is expected to pay an hour (the watch below)
    label = pt['name'] + (' x%d' % k if k > 1 else '')
    keep = pt.get('keep', c['prey_keep'])          # percent of the kee the room is left at
    line = pt.get('wimpy', c.get('prey_wimpy', 50))   # the body's own flee line in the room of the prey
    out_line = c.get('prey_wimpy_out', 0) or c['wimpy']   # ... and next door (patch_cycle4)
    heal = (lv(sk, 'force') // 2 + lv(sk, 'fonxanforce')) // 3 + 10   # the kee of one `exert recover` (recover.c, query_skill)
    armed = [False]                    # the line stands at c['wimpy']: the session start set it so
    fresh = [False]                    # rest() has just ended with a reading of its own and the body has not moved since
    cyc = dict(rest=0.0, way=0.0, casts=0, floor=0, n=0, ginstops=0, regens=0)   # the stops for the kee, measured (2026-12-09 09:00): their rest,
    t_way = [0.0]                      # casts and the way back in are logged once per block - where the time outside goes
    one = dict(t=0.0, casts=0, floor=0)   # the rest() that is running: its seconds, its casts, whether the floor ended it
    t_sip = [0.0]                      # when the last sip of water was taken at a stop
    eat_fails = [0]                     # bites of a bun that came to nothing (patch_cycle3b)
    gin_fill = [0]                      # rounds of `exert regenerate` in the rest() that is running (patch_cycle5)

    def line_to(in_room):
        """The body's flee line: `line` in the room of the prey only, c['wimpy'] everywhere else.  The line
        is what keeps a burst of blows from knocking the body out - but a flee goes out of ANY exit at
        random (go.c do_flee), and the room of the prey is the one room whose exit is ours.  (2026-12-07:
        the soldiers at the camp's gate remember us as killers since two queued kills fell on them there,
        so every stay at the gate is a fight - with the prey's line a body below it was thrown out of
        one of the four exits.)"""
        if armed[0] != in_room:
            # next door the prey's line may stand too (hot `prey_wimpy_out`, patch_cycle4): then nothing is sent
            # there - the line is set on the way in alone (2026-12-09: two commands and about a second a stop)
            if in_room or out_line != line:
                ask(p, 'set wimpy %d' % (line if in_room else out_line), 0.2, 1.0)
            armed[0] = in_room

    def line_down():
        """The road's line again - only once the body is SEEN to be out of the room of the prey: a leave
        can fail and a flee can fail (busy), and then the blows still fall."""
        where = p.room()                          # None (no room header in the look): not known to be out
        if where is not None and where != pt['room']:
            line_to(False)

    nofood = False                                 # a bite was not to be had (no bun carried): not tried again
    grow = pt.get('grow')                          # a prey that grows is unpaid by design: watched by GROW_WATCH
    if pt.get('chain'):
        beyond(p, c)
    # the way in begins next door (2026-12-07 05:18): the prey remembers us and sets on us as we enter
    if p.room() != pt['room'] and pt.get('recover') and p.room() != pt['recover'] \
            and not go_to(p, pt['recover']):
        prey_lost(pt['room'])
        return 'lost'
    T.shield_stance(p, sk)
    st = hp(p)
    T.kee_now(st)
    eff = st['kee'][1]
    forget_events()                               # the walk is over: the bandits' threats of 卧龙岗 are not news
    active = False
    t_maint = 0.0
    t_upkeep = 0.0

    def leave():
        """Out of the room, and so out of the fight: True when another room was reached."""
        nonlocal active, t_act, lefts, fought
        where = None
        for _ in range(3):
            # the header of the room the step led to is in the answer itself; a look for it cost half a
            # second a stay (2026-12-07 20:40).  A step that led nowhere has no header in its answer: looked
            r = ask(p, pt['out'], 0.3, 1.5)
            m = re.search(r'▲\s*(\S+)', r)
            where = m.group(1) if m else p.room()
            if where != pt['room']:
                break
            time.sleep(1.0)
        if t_act is not None:
            fought += time.time() - t_act
            t_act = None
        active = False
        lefts += 1
        out = where != pt['room']                # (None: counted as out, as before)
        if where is not None and out:            # outside the room of the prey the line is the road's
            line_to(False)
        time.sleep(0.5)                           # its enemy list is cleaned in its next heartbeats
        return out

    def rest():
        """The kee back next door, by heal_up and `exert recover`, until prey_back and PREY_GIN of the gin,
        or the deadline.  A body
        without food regenerates no inner strength (heal_up), and eating or drinking in a fight makes busy
        for two heartbeats - a busy defender's powers count a third, and every attacker strikes at once
        (do_attack, fight) - so the bite is taken here, outside the room of the prey."""
        nonlocal nofood
        t0 = time.time()
        one.update(t=0.0, casts=0, floor=0)
        gin_fill[0] = 0
        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            study_round(p, sk, st, c)            # the sen is spare at a stop (patch_cycle10)
            if pt.get('eat') and not nofood and st.get('food') and st['food'][0] < 40:
                r = ask(p, 'eat dumpling', 0.3, 1.5)  # a bite: +60 food (feature/food.c); a bun has three
                if '咬了几口' not in r and '乾乾净净' not in r:
                    # no bun carried (the game's words) - or something else (2026-12-09 08:42: "什么？" once, a
                    # line the game did not understand): tried again at the next stop, four times at most.  Without
                    # food the body grows no inner strength (heal_up) and the stops grow long: on 08:49-08:55 the
                    # food stood at 0 and the block spent 56 % of its time in the fight (patch_cycle3b)
                    eat_fails[0] += 1
                    if '没有这样' in r or eat_fails[0] >= 4:        # 你身上没有这样东西 (the stub's says 这样的)
                        nofood = True
                    log('prey: eat -> %r (in %s)' % (r.strip()[-50:], p.room()))
            if st.get('water') and st['water'][0] < c.get('prey_drink', 0) and time.time() - t_sip[0] >= 50:
                t_sip[0] = time.time()               # a sip at the stop: the loop below need not leave the room for it
                T.water(p, pt.get('recover') or p.room())   # (2026-12-09: eight ways out an hour for water, twelve seconds
                                                            # each; rest() runs where the body rests, next door)
            if c.get('prey_gin_fill', 0) and gin_fill[0] < 3 and c['recover'] and st.get('force') \
                    and st['force'][0] >= 20 and st['gin'][0] < c['prey_gin_fill'] * st['gin'][1] \
                    and st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0:
                # the gin low and the kee up to its line - after a visit to the teacher (17 lessons, about 130 gin;
                # hot `prey_gin_fill`, patch_cycle5): `exert regenerate`, 20 inner strength for as much gin as a
                # recover gives kee (regenerate.c; busy in a fight only), for every 20 carried - none waited for.
                # combatd.c pays a turned-aside blow only when random(gin in percent + int) > 50, and until
                # 2026-12-09 the body stood here with a full pool, reading hp, while the gin crawled back to
                # PREY_GIN (09:52: 92 -> 107 in about two minutes, 58-62 of inner strength carried).  The kee's
                # casts keep the first claim on the pool in the branch below; three rounds at most per rest.
                gin_fill[0] += 1
                cyc['ginstops'] += int(gin_fill[0] == 1)
                for _ in range(int(st['force'][0] // 20)):
                    if '活力多了' not in ask(p, 'exert regenerate', 0.2, 1.0):
                        break
                    cyc['regens'] += 1
                continue                                # the next reading tells what it gave
            if st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                one['t'] = time.time() - t0
                return True                             # the gin as well: the body flees from a fight at a quarter of it
            if c['recover'] and st.get('force') and st['force'][0] >= 20:
                # every cast the reading allows, one after the other without a reading between them, and none after
                # the last one when the kee they give is known to be enough (patch_cycle4; 2026-12-09 09:51: a rest
                # took 7.2 s for 2.5 casts, a reading costs half a second to a second).  A cast gives `heal` kee, the
                # pool only grows and the kee is capped at the effective maximum - all known after the reading.  A
                # cast that is not answered as one ends the count: the next reading tells what happened then.
                # No more casts than bring the kee to the back line.
                want = c['prey_back'] * eff / 100.0 - st['kee'][0]
                n = min(max(1, int(st['force'][0] // 20)), int(-((-want) // heal)))
                kee = st['kee'][0]
                for _ in range(n):
                    if '脸色看起来好多了' not in ask(p, 'exert recover', 0.2, 1.0):
                        break
                    one['casts'] += 1
                    kee = min(eff, kee + heal)
                else:
                    if kee >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \
                            and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                        one['t'] = time.time() - t0
                        one['floor'] = int(kee < c['prey_back'] * eff / 100.0)
                        return True
            elif st['kee'][0] >= c.get('prey_back_min', c['prey_back']) * eff / 100.0 \
                    and st['gin'][0] >= PREY_GIN * st['gin'][1]:
                one['t'] = time.time() - t0
                one['floor'] = 1
                # no cast to be had without waiting (fewer than 20 inner strength left): the room is entered
                # all the same (2026-12-09 08:30).  With the 衙役 x4 the stop at prey_back 85 waited seven
                # seconds for a third cast of 20 kee - a stay of 30.5 s and a stop of 18.2 s, 60 % of the time
                # in the fight; without that wait 32 s and 11 s, 74 %.  The fight inside refills the inner
                # strength (about 1.2 a second): the two casts of the next stop come out of what the stay brings
                return True
            else:
                time.sleep(2.5)                  # was five: the inner strength grows about one a second, a long
        return False                            # sleep overshot the moment of the next recover

    def rested():
        """Whether the room of the prey may be entered: the kee at prey_back, the gin at PREY_GIN."""
        st = hp(p)
        T.kee_now(st)
        return st['kee'][0] >= c['prey_back'] * eff / 100.0 and st['gin'][0] >= PREY_GIN * st['gin'][1]

    def start_many():
        """k bodies at once: "kill guard 1", "kill guard 2", ... - the numbers follow the order of the room.
        False when none of them answered, which the loop counts as a failed start."""
        nonlocal active, t_act, fights, fails
        started, r, gone = 0, '', False
        for i in range(1, k + 1):
            # looked at before the second kill - that is where the body fled on 2026-12-07 08:43 - and whenever
            # the last kill was not answered by the prey; before every kill it cost a look of half a second
            if started and (i == 2 or '喝道' not in r) and p.room() != pt['room']:
                # the body fled between two kills (2026-12-07 08:43: the gin below the line at the first
                # beat, and the kills still queued fell on the soldiers at the camp's gate, who remember
                # a killer by name for good - feature/attack.c): the rest would fall on whoever is there
                gone = True
                break
            r = ask(p, 'kill %s %d' % (pt['id'], i), 0.15, 0.6)
            if '喝道' in r:
                started += 1
            elif '这里没有这个人' in r or '看清楚' in r:
                log('prey: %s %d not in %s (%s)' % (pt['id'], i, pt['room'], r.strip()[-40:]))
        if not started:
            log('prey: kill -> %r' % r.strip()[-60:])
            return False
        fights += started
        fails = 0
        if gone:
            log('prey: the body left %s between the kills (%d of %d %s set on us) - back' % (
                pt['room'], started, k, pt['name']))
            return True                 # not active: the loop sees where the body is and begins next door
        active, t_act = True, time.time()
        if started < k:
            log('prey: %d of %d %s set on us (kee %d)' % (started, k, pt['name'], T.kee_now()))
        return True

    while time.time() < deadline:
        if stopped():
            result = 'stop'
            break
        if not p.alive():
            raise ConnectionError('closed')
        lines = EV.drain(0.15, 0.5) if active else EV.drain(0.3, 1.0)
        w = watch(lines)
        if w == 'down':
            log('prey: knocked out by %s' % label)
            result = 'lost'
            break
        who = stranger(lines, names)
        if who:                                    # one with a sword would wound: the room is left alone
            log('prey: "%s" - someone else sets on us: out' % who)
            prey_lost(pt['room'])
            result = 'lost'
            break
        if w == 'won' or any(s.lstrip('> ').strip().startswith(tuple('( ' + n for n in names)) for s in lines):
            # the game's status line about him: a blow of ours landed after all - not to be worn down
            log('prey: %s hurt by a blow of ours - out' % label)
            prey_lost(pt['room'])
            result = 'lost'
            break
        if w == 'fled':
            log('prey: %s fled' % label)
            if t_act is not None:
                # the fight is over here and now: the next start may come before the next reading below,
                # which was the only place that counted the time of a fled fight (2026-12-07: 99 fights
                # of a block showed 9 minutes instead of about seventeen)
                fought += time.time() - t_act
                t_act = None
            active = False
            line_down()                # at once (once the body is seen to be out): it is at any share of its kee
        t = time.time()
        if active and t_act is None:
            t_act = t
        if t - t_maint >= 4:                      # the readings: kee, where we are, what else is due
            t_maint = t
            st = hp(p)
            T.kee_now(st)
            eff = st['kee'][1]
            low = min(low, 100 * st['kee'][0] // max(eff, 1))
            here = p.room()
            run = fought + ((t - t_act) if active and t_act is not None else 0.0)
            if grow:
                # not unpaid for good: the seconds of fight since the window began, counted over the blocks in
                # a cumulative clock of the fight (R['grow']: off = the fight of the earlier blocks, mark = where
                # the window begins, exp = our experience there); GROW_PAID of experience begin a new window
                gw = R.setdefault('grow', {})
                cum = gw.get('off', 0.0) + run
                if 'exp' not in gw:                              # the first reading begins a window
                    gw.update(exp=st['exp'][0], mark=cum)
                if st['exp'][0] - gw['exp'] >= GROW_PAID:
                    gw['exp'], gw['mark'] = st['exp'][0], cum
                    if not gw.get('paid'):                      # the long window of the rate begins with the first pay
                        gw.update(paid=True, exp6=st['exp'][0], mark6=cum)
                gw['fought'] = cum - gw['mark']
                slow = False
                if gw.get('paid'):
                    gw['rate'] = (st['exp'][0] - gw['exp6']) * 3600.0 / max(cum - gw['mark6'], 1.0)
                    slow = cum - gw['mark6'] >= GROW_SPAN and gw['rate'] < GROW_RATE
                if gw['fought'] >= (GROW_WATCH if gw.get('paid') else GROW_FIRST) or slow:
                    log('prey: %s %s (%+d experience in %.0f min of the fight%s; experience %d, dodge power %d, his at first %d) - out' % (
                        label, 'too slow' if slow else 'unpaid', st['exp'][0] - gw['exp6' if slow else 'exp'],
                        (cum - gw['mark6']) / 60.0 if slow else gw['fought'] / 60.0,
                        '; %.0f an hour of the fight' % gw['rate'] if slow else '', st['exp'][0],
                        powers(sk, st['exp'][0])[1], pt['A']))
                    prey_lost(pt['room'], 6.0)
                    R['grow'] = {}                             # the next trial, in six hours, begins with a clean count
                    result = 'lost'
                    break
            if model > 0 and not grow and run >= PAY_WATCH[0] \
                    and (st['exp'][0] - exp0) * 3600.0 / run < PAY_WATCH[1] * model:
                # combatd.c: a blow of his that we turn aside is paid only while our dodge power is below his
                # attack power - and where that line really lies the model has been wrong once (PREY[0]).  So
                # the fight itself is watched: four minutes of it at less than a third of what it should pay
                # means it is over - out, and the room is left alone for two hours (then it is tried again)
                log('prey: %s pays no more: %+d exp in %.1f min of the fight (%.0f/h; the model %.0f/h; experience %d, dodge power %d) - out' % (
                    label, st['exp'][0] - exp0, run / 60.0, (st['exp'][0] - exp0) * 3600.0 / run, model,
                    st['exp'][0], powers(sk, st['exp'][0])[1]))
                prey_lost(pt['room'], 2.0)
                result = 'lost'
                break
            if st['pot'][0] >= 97:
                result = 'pot'
                break
            if lesson_due(st, c, sk):
                result = 'gin'
                break
            if here is not None:                 # a look without a room header leaves the line where it is
                line_to(here == pt['room'])       # the prey's line in its room only
            if here != pt['room']:                # fled by the body's own wimpy, or moved otherwise
                if lefts or fought:                   # (not at the start, when the way in begins next door)
                    log('prey: not in %s but %s (kee %d) - back' % (pt['room'], here, st['kee'][0]))
                active = False
                if t_act is not None:
                    fought += t - t_act
                    t_act = None
            elif st['kee'][0] < keep * eff / 100.0 or (pt.get('eat') and not nofood and st.get('food')
                                                       and st['food'][0] < 15):
                # keep and prey_back are percentages; a body without food regenerates no inner strength
                # (heal_up): the stop for the kee is where a bite is taken
                if not leave():
                    log('prey: could not leave %s' % pt['room'])
                    result = 'lost'
                    break
                log('prey: kee %d, food %d - out to recover' % (st['kee'][0], st['food'][0] if st.get('food') else -1))
                if not rest():
                    break
                fresh[0] = True                 # its last line was an hp with kee and gin up to the marks
                t_way[0] = time.time()               # the way back in begins here (patch_cycle3)
                cyc['rest'] += one['t']             # only the rests after a stop for the kee are counted
                cyc['casts'] += one['casts']
                cyc['floor'] += one['floor']
            elif c['practice'] and t - t_pract >= c['practice_gap'] * 60 and T.practice_open(sk, st) \
                    and st['kee'][0] >= 0.70 * eff:
                # the art below its base skill: every practice_gap a few turns of it, next door - a turn
                # wants the sword in hand, and with the sword in hand we would strike the prey
                if not leave():
                    log('prey: could not leave %s' % pt['room'])
                    result = 'lost'
                    break
                practised += practice_burst(p, sk, st, c, out, floor=0.60 * eff, limit=3)
                T.shield_stance(p, sk)              # the dagger again before the room of the prey
                t_pract = time.time()
                log('prey: %d turns of practice next door (kee %d)' % (practised, T.kee_now()))
            elif t - t_upkeep >= 60 and ((st.get('water') and st['water'][0] < 70)
                                         or ((st.get('food') and st['food'][0] < 40) and not buns(p))
                                         or (st.get('food') and st['food'][0] < 1)):
                # ... or nothing is left in the belly though a bun is carried: upkeep() eats what there is (patch_cycle3b)
                t_upkeep = t
                log('prey: out - water %s, food %s' % (st['water'][0], st['food'][0] if st.get('food') else '?'))
                leave()
                upkeep(p, st, c, pt['room'])
                st = hp(p)
                T.kee_now(st)
                if st.get('food') and st['food'][0] < 40 and not buns(p):
                    t_upkeep = time.time() + 540     # nothing was to be had: not again for ten minutes
            status(p, 'prey %s' % label, sk)
        if not active:
            if fresh[0]:
                # the stop for the kee is over and rest() has just read kee and gin: the body has not moved
                # since, so the room is not looked at four times and nothing is read twice on the way back
                # (2026-12-07 20:40: of the fourteen seconds a stay took outside, about seven were such)
                fresh[0] = False
                here = 'out'                     # not the room of the prey (leave() made sure of that)
            else:
                here = p.room()
                if here != pt['room'] and pt.get('recover') and here != pt['recover'] and not go_to(p, pt['recover']):
                    prey_lost(pt['room'])          # fled into another room: the way in begins next door all the same
                    result = 'lost'
                    break
                if here != pt['room'] and not rested():
                    if not rest():
                        break                      # the deadline, or the STOP file: not into the room unrested
                    log('prey: rested next door before going in (kee %d)' % T.kee_now())
            if here != pt['room'] and not go_to(p, pt['room']):
                prey_lost(pt['room'])
                result = 'lost'
                break
            line_to(True)                           # the prey's line from here to the door
            forget_events()                         # nothing of the way back counts as an attack
            if k > 1:
                if not start_many():                # nobody answered: counted like a failed start
                    fails += 1
                    if fails >= 3:
                        prey_lost(pt['room'])
                        result = 'lost'
                        break
                    time.sleep(3)
                if t_way[0]:                         # the way in after a stop for the kee (not after a flee or practice)
                    cyc['way'] += time.time() - t_way[0]
                    cyc['n'] += 1
                    t_way[0] = 0.0
                continue
            r = ask(p, 'kill %s' % pt['id'], 0.2, 1.0)
            if '这里没有这个人' in r or '看清楚' in r:
                log('prey: %s not in %s (%s)' % (pt['name'], pt['room'], r.strip()[-40:]))
                prey_lost(pt['room'])
                result = 'lost'
                break
            if '喝道' in r:
                fights += 1
                fails = 0
                active, t_act = True, time.time()
            else:                                  # not understood: no third equal input in a row (the robot check)
                fails += 1
                log('prey: kill -> %r' % r.strip()[-60:])
                if fails >= 3:
                    result = 'lost'
                    break
                time.sleep(3)
    if active or p.room() == pt['room']:
        leave()
    R['prey_fights'] += fights
    R['prey_left'] += lefts
    R['mix_t']['prey'] = R['mix_t'].get('prey', 0.0) + time.time() - t_block
    st = hp(p)
    mins = (time.time() - t_block) / 60.0
    unpaid = ''
    if grow:                                      # the count of the unpaid fight goes on in the next block
        gw = R.setdefault('grow', {})
        gw['off'] = gw.get('off', 0.0) + fought
        unpaid = '; unpaid fight %.0f min' % (gw.get('fought', 0.0) / 60.0)
        if gw.get('paid'):                        # what the ladder has paid since its first pay, an hour of fight
            unpaid += ', %.0f/h of the fight since the first pay' % gw.get('rate', 0.0)
    if cyc['regens']:                                # the gin after a visit to the teacher (patch_cycle5; the session log only)
        log('prey: the gin refilled at %d stops with %d regenerate' % (cyc['ginstops'], cyc['regens']))
    if cyc['n']:                                     # where the time outside went (2026-12-09 09:00; the session log only)
        log('prey: a stop next door took %.1f s of rest (%.1f casts, %d of %d ended by the floor) and %.1f s on the way in; a stay %.1f s' % (
            cyc['rest'] / cyc['n'], cyc['casts'] / float(cyc['n']), cyc['floor'], cyc['n'], cyc['way'] / cyc['n'],
            fought / 60.0 * 60.0 / max(lefts, 1)))
    event('prey', '%s: %d fights, %.1f min in the fight of %.1f, out %d times, kee low %d %%, %d practices, %+d exp (%.0f/h in the fight; %s%s)' % (
        label, fights, fought / 60.0, mins, lefts, low, practised, max(0, st['exp'][0] - exp0),
        (st['exp'][0] - exp0) * 3600.0 / max(fought, 1.0), result, unpaid))
    save_state()
    return result


# ---- the armor of the duel (one trip, 2026-12-06) ------------------------------------------------------
# The duel model (tx_duel.py) at the figures the training aims at: with armor 1 (the cloth) 8.4 % of
# the bouts kill and ours are 89.7 % of the decided ones; with armor 46 3.3 % and 95.7 % (the gate
# wants 90).  For sale, in 京师: 象皮战靴 (armor 15, dodge +5, 12,000 文; 李记鞋店) and 紫铜战盔
# (armor 30, dodge -8, 10,000 文; 京师武器店 - a body armor, the cloth stays on: two slots).
#  * 京师 is reached through /d/canyon/road (碎石小路, southwest of 青石官道): `climb chain` there
#    and in 黄石隘口尾 back (add_action in the room sources, so the graph has neither edge; costs
#    gin 20, kee 30, sen 10 and passes anyway), then seven rooms south to /d/village/road1.  The
#    gate 京师北门 is in the hazard list of the old bot; its three guards hold a sword without an
#    art: they never strike (they only stop `out` without a token: their init).
#  * The shops give no change (feature/finance.c can_afford: what is paid in silver and coins must
#    cover the price modulo 10,000): 12,000 is 1 gold and 20 silver.  The bank 安记钱庄 of the home
#    town changes gold into silver (`convert 1 gold to silver`, std/room/bank.c).
#  * The gold: the two 卧龙岗强盗 carry one each.  They attack whoever enters without their mark
#    (greeting -> kill_passenger -> kill_ob), but their blade has no art: they never strike.  A
#    `kill` of ours with the sword ends them; the corpses are searched for the gold.
#  * A logout drops what is worn and carried (cmds/usr/quit.c -> do_drop: move() unequips first),
#    and every login gives a new cloth (logind.c enter_world) - so gear_up picks the armor up
#    again from the floor of the hall at the start of a session and wears it.
CHAIN = (('碎石小路', 'climb chain', '黄石隘口尾'), ('黄石隘口尾', 'climb chain', '碎石小路'))
GATES = ('京师北门',)
BANK = '安记钱庄'
BANDITS = dict(room='卧龙岗', id='gangster', name='卧龙岗强盗')
BANDIT_LOOK = 60                # seconds between two looks while the room's reset is waited for
ARMOR = [('李记鞋店', 'seller', 'elephant boots', 'boots', '战靴', 12000),
         ('京师武器店', 'weaponor', '紫铜战盔', 'armor', '战盔', 10000)]
WORN = (('战靴', 15), ('战盔', 30), ('牛皮盾', 5))   # armor_prop/armor of each, as the duel model counts it (R['armor']);
                                                     # the 牛皮盾 since patch_shield1 (2026-12-11)
SHIELD = ('京师武器店', 'weaponor', 'leather shield', 'shield', '牛皮盾', 340)   # as a line of ARMOR: the shop, the
                                                     # seller, what `buy` is given, the id `wear` is given, the name
                                                     # the inventory lists, the price in wen
SHIELD_ARMOR = 51                                     # R['armor'] with the shield on (PREY_ARMOR and its 5)


def money(p):
    """{gold, silver, coin} carried, read from the inventory listing (一两黄金 / 五两银子 / 一百文钱)."""
    out = {'gold': 0, 'silver': 0, 'coin': 0}
    t = ANSI.sub('', carried(p))
    for word, key, unit in (('黄金', 'gold', '两'), ('银子', 'silver', '两'), ('文钱', 'coin', '')):
        m = re.search(r'([一二三四五六七八九十百千零两]+)' + unit + word, t)
        if m:
            num = m.group(1)
            if len(num) > 1 and num.endswith('两'):      # the unit of gold and silver, not the digit 2
                num = num[:-1]
            out[key] = cn_int(num)
    return out


def kill_bandits(p, sk, st, c, out, deadline, want=3):
    """The bandits of 卧龙岗 with the sword in hand, the gold out of their corpses, and - while
    fewer than `want` coins are had - a wait where they stand for the room's reset (every 400 ..
    800 s: std/room.c reset makes two anew; they did not see us come in, so the fight is begun
    again).  Returns the number of gold coins taken."""
    v = BANDITS
    living = re.compile(re.escape(v['name']) + r'\(')          # the listing names a living one 名字(Id)
    if not go_to(p, v['room']):
        return 0
    was = p.rushing
    p.rushing = True                      # they "attack" on sight (never a blow): no Danger
    gold = 0
    try:
        t_look = 0.0
        while gold < want and time.time() < deadline and not stopped():
            if not p.alive():
                raise ConnectionError('closed')
            t = time.time()
            if t - t_look < BANDIT_LOOK:
                time.sleep(min(5.0, max(0.5, BANDIT_LOOK - (t - t_look))))
                continue
            t_look = time.time()
            EV.drain(0.2, 0.5)             # what came in while we waited: an old listing must not count
            n = len(living.findall(ask(p, 'look', 0.3, 2.0)))
            if n == 0:                    # none here just now: the room makes two anew at its reset
                continue
            log('armor: %d %s in %s' % (n, v['name'], v['room']))
            if not T.sword_stance(p, sk, force=True):
                break
            st = hp(p)
            T.kee_now(st)
            eff = st['kee'][1]
            ask(p, 'kill %s' % v['id'], 0.3, 2.0)
            t0 = t_fight = time.time()
            done = False
            while time.time() < min(deadline, t0 + 240) and not stopped():
                if not p.alive():
                    raise ConnectionError('closed')
                w = watch(EV.drain(0.2, 0.5))          # '你死了' raises in watch; a bandit's end is not ours
                if w in ('down', 'fled', 'dead'):
                    log('armor: %s while fighting the bandits' % w)
                    break
                t = time.time()
                if t - t_fight >= 3:
                    t_fight = t
                    st = hp(p)
                    T.kee_now(st)
                    if st['kee'][0] < 0.45 * eff:
                        log('armor: kee %d - leaving the bandits' % st['kee'][0])
                        break
                    if not living.search(ask(p, 'look', 0.2, 1.0)):     # none left on its feet
                        done = True
                        break
                    if '加油' not in ask(p, 'fight %s' % v['id'], 0.1, 0.5):   # it is not fighting us
                        ask(p, 'kill %s' % v['id'], 0.2, 1.0)               # (made anew: no greeting)
            if not done:
                break
            time.sleep(1.0)
            got = 0
            k = len(re.findall('尸体\\(', ask(p, 'look', 0.2, 1.0)))   # every corpse still a corpse, the empty
            for i in range(1, k + 1):                                  # old ones too: they shift the numbers
                r = ask(p, 'get gold from corpse %d' % i if k > 1 else 'get gold from corpse', 0.15, 0.8)
                got += 1 if ('黄金' in r or 'Gold' in r) else 0
            r = ask(p, 'get gold', 0.15, 0.8)                         # one that lay in a corpse gone to dust
            got += 1 if ('黄金' in r or 'Gold' in r) else 0
            gold += got
            log('armor: %d gold out of %d corpses' % (got, k))
            if got == 0:
                break
    finally:
        p.rushing = was
        T.shield_stance(p, sk)
    return gold


def armor_trip(p, sk, st, c, out, deadline):
    """The gold of the bandits, one of it changed into silver, the walk to 京师 and back with
    象皮战靴 and 紫铜战盔 worn.  `--test armor 60`.  Returns 'done', 'part' (not everything
    bought), 'poor' (the gold was not to be had), 'lost' (no way), 'stop'."""
    for a, d, b in CHAIN:
        p.world.setdefault(a, {})[d] = b
        p.world.setdefault(b, {})[d] = a
    t_block = time.time()
    st = upkeep(p, st, c, HALL)
    have = money(p)
    log('armor trip: money %s' % have)
    small = have['silver'] * 100 + have['coin']
    if not (have['gold'] >= 2 and (small >= 2000 or have['gold'] >= 3)):
        # three coins in all are enough (two for the armor, a third for the bank if there is no small
        # money): what is carried counts - no wait of 400 .. 800 s for a reset to take a third coin
        got = kill_bandits(p, sk, st, c, out, min(deadline, time.time() + 1500), want=3 - have['gold'])
        st = upkeep(p, hp(p), c, BANK)       # after as much as 25 minutes: water and food for the road
        have = money(p)
        small = have['silver'] * 100 + have['coin']
        log('armor trip: %d gold taken, now %s' % (got, have))
    if not (have['gold'] >= 2 and (small >= 2000 or have['gold'] >= 3)):
        event('gear', 'armor trip: not enough money (%s)' % have)
        go_to(p, HALL)
        return 'poor'
    if small < 2000 and not go_to(p, BANK):
        return 'lost'
    if small < 2000:
        r = ask(p, 'convert 1 gold to silver', 0.3, 1.5)
        log('armor trip: convert -> %r; %s' % (r.strip()[-60:], money(p)))
    bought = []
    worn = [l.strip() for l in ANSI.sub('', carried(p)).splitlines() if l.strip().startswith('□')]
    for room, seller, item, wear_id, name, price in ARMOR:
        if stopped() or time.time() > deadline:
            break
        if any(name in l for l in worn):          # one of the two survived (a session that began with a crash): not twice
            log('armor trip: %s is worn already' % name)
            bought.append(name)
            continue
        if not go_to(p, room, allow=GATES):
            log('armor trip: no way to %s (in %s)' % (room, p.room()))
            break
        r = ask(p, 'buy %s from %s' % (item, seller), 0.4, 2.0)
        out.extend(['> buy %s from %s' % (item, seller), ANSI.sub('', r).strip()])
        if '买下' not in r:
            log('armor trip: %s -> %r' % (item, r.strip()[-70:]))
            continue
        r = ask(p, 'wear %s' % wear_id, 0.3, 1.5)
        bought.append(name)
        log('armor trip: bought and put on %s (%s)' % (name, ANSI.sub('', r).strip()[-40:]))
    go_to(p, HALL, allow=GATES)
    have = money(p)
    event('gear', 'armor trip: bought %s; money left %s; in %s; %.1f min' % (
        ' and '.join(bought) or 'nothing', have, p.room(), (time.time() - t_block) / 60.0))
    return 'done' if len(bought) == len(ARMOR) else ('part' if bought else 'lost')


def shield_due(c, t_end):
    """Whether the main loop asks for the shield trip at the start of a session (patch_shield1, 2026-12-11):
    switched on (shield), the armor whole, the shield not on, more than half an hour of the session left,
    and no trip that failed in the last six hours (R['shield_after'])."""
    return bool(c['shield'] and PREY_ARMOR <= R['armor'] < SHIELD_ARMOR and t_end - time.time() > 1800
                and time.time() >= R.get('shield_after', 0))


def shield_trip(p, sk, st, c, out, deadline):
    """The 牛皮盾 (patch_shield1, 2026-12-11): worn already - nothing; carried and not on - put on; otherwise
    bought at 京师武器店 (340 wen: the shop of the helmet), put on, and we walk home.  A price is paid in
    the coins there are for its wen (feature/finance.c can_afford: the silver and the coins together for
    the part under a gold, the coins alone for the part under a silver) - when they are not enough, one
    silver is changed into coins at the bank (std/room/bank.c convert, any direction).  Returns 'worn',
    'done', 'poor' (the purse holds less than the price), 'lost' (no way), 'part' (not bought, or not put
    on), 'stop'."""
    for a, d, b in CHAIN:
        p.world.setdefault(a, {})[d] = b
        p.world.setdefault(b, {})[d] = a
    room, seller, item, wear_id, name, price = SHIELD
    have_text = ANSI.sub('', carried(p)).splitlines()
    if any(name in l and l.strip().startswith('□') for l in have_text):
        return 'worn'
    if any(name in l for l in have_text):             # carried and not on: gear_up and salvage put it on - this is
        r = ask(p, 'wear %s' % wear_id, 0.3, 1.5)      # for when that did not take
        on = any(name in l and l.strip().startswith('□') for l in ANSI.sub('', carried(p)).splitlines())
        log('shield trip: the %s carried put on again (%s)' % (name, ANSI.sub('', r).strip()[-40:]))
        return 'worn' if on else 'part'
    st = upkeep(p, st, c, HALL)
    have = money(p)
    log('shield trip: money %s' % have)
    if have['gold'] * 10000 + have['silver'] * 100 + have['coin'] < price:
        event('gear', 'shield trip: not enough money (%s)' % have)
        return 'poor'
    if have['coin'] < price % 100 or have['silver'] * 100 + have['coin'] < price:
        if not go_to(p, BANK):
            log('shield trip: no way to %s (in %s)' % (BANK, p.room()))
            return 'lost'
        if have['silver'] < 1:
            ask(p, 'convert 1 gold to silver', 0.3, 1.5)
        ask(p, 'convert 1 silver to coin', 0.3, 1.5)
        log('shield trip: coins changed at the bank; now %s' % money(p))
    if stopped() or time.time() > deadline:
        return 'stop'
    if not go_to(p, room, allow=GATES):
        log('shield trip: no way to %s (in %s)' % (room, p.room()))
        return 'lost'
    r = ask(p, 'buy %s from %s' % (item, seller), 0.4, 2.0)
    out.extend(['> buy %s from %s' % (item, seller), ANSI.sub('', r).strip()])
    if '买下' not in r:
        log('shield trip: %s -> %r' % (item, r.strip()[-70:]))
        go_to(p, HALL, allow=GATES)
        return 'part'
    r = ask(p, 'wear %s' % wear_id, 0.3, 1.5)
    on = any(name in l and l.strip().startswith('□') for l in ANSI.sub('', carried(p)).splitlines())
    log('shield trip: bought and put on the %s (%s)' % (name, ANSI.sub('', r).strip()[-40:]))
    go_to(p, HALL, allow=GATES)
    have = money(p)
    event('gear', 'shield trip: bought and put on the %s; money left %s; in %s' % (name, have, p.room()))
    return 'done' if on else 'part'


def shield_at_start(p, sk, st, c, out, t_end):
    """The main loop at the start of a session (patch_shield1): the shield trip when shield_due() says so.
    A fault of this code does not end the session (it goes on without the shield), a trip that did not get
    the shield is not asked for again for six hours, and what is worn is read anew whatever came of it.
    The figures after it."""
    if not shield_due(c, t_end):
        return st, sk
    try:
        r = shield_trip(p, sk, st, c, out, time.time() + 1200)
    except (ConnectionError, Dead):
        raise
    except Exception:
        log('shield trip: %s' % traceback.format_exc().replace('\n', ' | '))
        r = 'lost'
    R['armor'] = 1 + sum(pts for name, pts in WORN if any(
        name in l and l.strip().startswith('□') for l in carried(p).splitlines()))
    if r not in ('done', 'worn'):
        R['shield_after'] = time.time() + 6 * 3600
    log('shield trip at the session start: %r; armor %d; in %s' % (r, R['armor'], p.room()))
    save_state()
    return T.sync(p), skills(p)


# ---- quests ------------------------------------------------------------------------------------------

def quest_cmd(p):
    """`quest` at 朱鸿雪's.  His own action hands out what is new (or expired); with an
    unexpired quest it returns 0 and the user command of the same name tells the status.
    Returns (name, limit seconds, fresh) / 'refused' / 'none'."""
    t = ask(p, 'quest', 0.4, 2.5)
    if '还不快滚' in t:
        return 'refused'
    m = re.search(r'替我杀了『(.+?)』', t)
    fresh = m is not None
    if m is None:
        m = re.search(r'任务是杀『(.+?)』', t)
    if m is None:
        return 'none'
    m2 = re.search(r'请在(.+?)内', t) if fresh else re.search(r'你还有(.+?)去完成', t)
    limit = cn_time(m2.group(1)) if m2 else 120
    if '真没用' in t:
        log('quest: the old one had expired - kee halved, the tier back by one')
    return m.group(1), limit, fresh


def route(p, a, b_):
    """The steps from a to b_ with the bandit hill 卧龙岗 passable: it is the only link
    between the two towns (雪亭镇 with the school and the inn, 绮云镇 with 朱鸿雪), and its
    bandits hold weapons no art of theirs is mapped on - they never strike (go_to does
    the same and walks it with `rushing` set)."""
    H = b.HAZARD
    b.HAZARD = H - {'卧龙岗'}
    try:
        return p.route(a, b_)
    finally:
        b.HAZARD = H


def nearest(p, rooms):
    """(steps, room) of the first reachable room of the list, or (None, None)."""
    cur = p.room()
    if cur is None:
        return None, None
    best = None
    for room, _n in rooms:
        if room in R['bad_rooms']:
            continue
        steps = route(p, cur, room)
        if steps and (best is None or len(steps) < best[0]):
            best = (len(steps), room)
    return best if best else (None, None)


def quest_verdict(name, sk, st, c, limit, steps):
    """('kill', reason) or ('skip', reason) for a drawn target: the clock and the danger.
    A bout with a kill opponent is only taken when the damage he is expected to do is a
    small share of the kee and no single blow can reach half of it."""
    tgt = QUESTS.get(name)
    if name in NEVER:
        return 'skip', 'not to be attacked (the master\'s daughter)'
    if tgt is None:
        return 'skip', 'not in the table'
    rooms, tid, kind, A, dmg, kee, dp, pp, wanders, wimpy = tgt
    if name in R['wanted'] and R['wanted'][name] > time.time() and (kind != 'bare' or A >= 1000):
        return 'skip', 'holds a grudge: he strikes on sight'     # a weak bare-handed one: the same fight
    if wimpy >= 20:
        return 'skip', 'runs at %d %% kee - not to be caught' % wimpy
    if R['bel'] >= c['bel_cap']:
        return 'skip', 'bellicosity %d: no more kills' % R['bel']
    E = st['exp'][0]
    ap, md, pp = powers(sk, E)
    hit = ap / float(ap + dp)                      # his dodge, then his parry against our sword
    if pp > 0:
        hit *= ap / float(ap + pp)
    seen = R['kills'].get(name)
    if seen and seen[0] >= 2:
        fight = seen[1] / seen[0] + 4               # measured: the fights of this run so far
    else:
        fight = kee / float(BLOW) / max(RATE * hit, 0.01) + 4
    # the clock is looked at when the blow kills (killer_reward: task_time >= time()), so the walk
    # back to 朱鸿雪 is not part of it (it was, until 2026-12-05 evening: 2 x travel)
    travel = STEP * steps + 12
    need = travel + fight + 20 + (25 if wanders else 0) + (70 if wimpy else 0)
    if need > limit:
        return 'skip', '%d s needed, %d s allowed' % (need, limit)
    eff = st['kee'][1]
    if kind == 'void':
        return 'kill', 'never strikes'
    D = defence(A, md, pp, bare=(kind == 'bare'))
    taken = 20.5 / 66.0 * fight * (1 - D) * dmg
    if st['kee'][3] < 92:                    # hp prints effective / max kee in percent
        return 'skip', 'wounded (kee %d %%)' % st['kee'][3]
    if dmg * 1.6 > 0.45 * st['kee'][0] or taken > max(15.0, 0.12 * st['kee'][0]) or D < 0.80:
        return 'skip', 'defence %.2f, about %.0f damage expected' % (D, taken)
    return 'kill', 'defence %.2f, about %.0f damage expected' % (D, taken)


def chase(p, name, tid, deadline):
    """The target ran (NPCs with env/wimpy flee at every heartbeat while their kee is at or
    below the mark: std/char.c heart_beat).  He stops once the kee is above it again, and
    then one blow takes him below zero: an opponent who is out cold is hit every heartbeat
    for certain and cannot run (fight: !living(victim)).  So: give him ten heartbeats, then
    look for him where he went - the neighbouring rooms, two steps out - and begin again."""
    time.sleep(10)
    start = p.room()
    if start is None:
        return False
    seen, rooms = [start], []
    for near in p.world.get(start, {}).values():
        if near not in seen and near not in b.HAZARD and near not in R['bad_rooms']:
            seen.append(near)
            rooms.append(near)
    for near in list(rooms):
        for far in p.world.get(near, {}).values():
            if far not in seen and far not in b.HAZARD and far not in R['bad_rooms']:
                seen.append(far)
                rooms.append(far)
    here = re.compile(re.escape(name) + r'\(')
    for room in rooms[:14]:
        if time.time() > deadline - 15 or stopped():
            return False
        if not go_to(p, room):
            R['bad_rooms'].append(room)
            continue
        if here.search(ask(p, 'look', 0.3, 2.0)):
            r = ask(p, 'kill %s' % tid, 0.3, 2.0)
            if '这里没有这个人' not in r and '看清楚' not in r:
                log('quest: %s found again in %s' % (name, room))
                return True
    return False


def steps_back(p, room):
    r = route(p, room, ZHU)
    return len(r) if r else 40


def kill_target(p, sk, st, c, name, deadline, steps):
    """The kill fight with the sword in hand.  'done', 'gone' (not there), 'late' (the clock
    ran out), 'hurt' / 'stuck' (given up: he holds a grudge now), 'lost' (no route).
    `deadline` is the quest's clock (task_time): the blow that kills must land before it - the
    walk back is not on that clock (killer_reward looks at the moment of the kill only)."""
    rooms, tid = QUESTS[name][0], QUESTS[name][1]
    room = nearest(p, rooms)[1]
    if room is None:
        R['bad_rooms'].append(rooms[0][0])
        return 'lost'
    prev = p.room()
    if not go_to(p, room):
        R['bad_rooms'].append(room)
        return 'lost'
    here = re.compile(re.escape(name) + r'\(')       # the listing names a present NPC as 名字(Id)
    # The sword is taken out before he is looked for: on 2026-12-05 four of five quests for 旅客
    # were lost because he walked off in the two and a half seconds the switch of stance took
    # between the look that saw him and the `kill` that found nobody.
    if not T.sword_stance(p, sk, force=True):
        return 'lost'
    T.kee_now(st)
    eff = st['kee'][1]
    was_rushing = p.rushing
    p.rushing = room in b.HAZARD or was_rushing    # 卧龙岗: its bandits "attack" on sight
    t_arrive, t = time.time(), ''

    def catch():
        """`kill` the moment the listing shows him, with nothing in between; the reply, or None
        when he is not in the room just now (the wanderers 旅客, 樵夫 ... come home again)."""
        nonlocal t
        if not here.search(t):
            t = ask(p, 'look', 0.3, 2.0)
        if not here.search(t):
            return None
        t = ''
        return ask(p, 'kill %s' % tid, 0.3, 2.0)

    try:
        r = None
        while r is None and time.time() - t_arrive < 45 and time.time() < deadline - 20:
            r = catch()
            if r is None:
                time.sleep(5)
        if r is None or '这里没有这个人' in r or '看清楚' in r:
            log('quest: %s not to be caught in %s (%r)' % (name, room, t.strip()[:60]))
            return 'gone'

        def seen(text_lines):
            """What a batch of lines means for this fight: 'done', 'hurt', 'runs' or None
            (watch() raises Dead)."""
            w = watch(text_lines)
            if w == 'won':
                return 'done'
            if w == 'down' or w == 'fled':
                log('quest: %s while fighting %s' % (w, name))
                return 'hurt'
            if any(name in x and '落荒而逃' in x for x in text_lines):
                return 'runs'
            return None

        t_fight = t_hp = t_poll = time.time()
        result = None
        while result is None:
            if not p.alive():
                raise ConnectionError('closed')
            if stopped():
                break
            # the lines of the log and the answers of the readings are both scanned: what comes
            # while a command's answer is read is taken out of the log by ask() (2026-12-05
            # 15:06: the woodcutter's "落荒而逃" arrived with the answer of the `quest` poll and
            # was never seen - the fight idled for four minutes)
            what = seen(EV.drain(0.2, 0.5)) or seen(r.split('\n'))
            r = ''
            if what == 'runs':
                log('quest: %s runs - ten heartbeats, then after him' % name)
                if not chase(p, name, tid, deadline):
                    log('quest: %s got away' % name)
                    result = 'gone'
                else:
                    st = hp(p)
                    T.kee_now(st)
                    t_fight = t_poll = time.time()
            elif what:
                result = what
            if result is not None:
                break
            t_now = time.time()
            if t_now - t_hp >= 4:
                t_hp = t_now
                st = hp(p)
                T.kee_now(st)
                if st['kee'][0] < 0.45 * eff:
                    log('quest: kee %d - leaving %s' % (st['kee'][0], name))
                    break
                if st['food'][0] < 1:
                    T.eat_food(p, st)
            if t_now - t_poll >= 30:
                t_poll = t_now                     # the reward may have come without the words
                q = ask(p, 'quest', 0.2, 1.0)
                if '没有任何任务' in q:
                    result = 'done'
                    break
                what = seen(q.split('\n'))
                if what == 'runs':
                    t_poll = t_now - 30             # handled at the top of the next round
                    r = q
                elif what:
                    result = what
                    break
            if t_now > t_fight + 240 or t_now > deadline - 6:
                log('quest: %s not finished in time' % name)
                break
        if result is None:
            if go_to(p, prev):                      # walking out ends the fight (go.c: remove_all_enemy)
                st = hp(p)
                T.kee_now(st)
            R['wanted'][name] = time.time() + 3600
            return 'stuck' if st['kee'][0] >= 0.45 * eff else 'hurt'
        if result == 'done':
            time.sleep(1.0)
            for what in ('coin', 'silver', 'gold'):
                ask(p, 'get %s from corpse' % what, 0.15, 0.8)
            R['bel'] += 1
            k = R['kills'].setdefault(name, [0, 0.0])
            k[0] += 1
            k[1] += time.time() - t_fight
        return result
    finally:
        p.rushing = was_rushing


def wait_out(p, sk, st, c, until):
    """An unexpired quest that is not worth its risk cannot be dropped: its clock is waited
    out where the waiting pays (bouts), with practice when no partner pays any more.  The
    expiry halves the kee (god.c), so the last half minute is spent filling it up instead
    of fighting it down: the loss is then 80 kee, not the bout's worth on top of it."""
    back = 12                            # the walk back to 朱鸿雪 is made by the next cycle
    if SESSION_END:
        until = min(until, SESSION_END)  # the session ends: the quest may expire while we walk off
    calm = until - back - 25             # from here on no bout starts any more
    if calm - time.time() < 25:          # nearly over: just let it expire where we stand
        time.sleep(max(1.0, min(25.0, until + 3 - time.time())))
        return 'time'
    while time.time() < calm and not stopped():
        r = spar(p, sk, st, c, min(calm, time.time() + 900))
        st = hp(p)
        if r in ('stop', 'pot', 'gin'):
            return r
        if r == 'none' and T.practice_open(sk, st):
            practice_burst(p, sk, st, c, None, floor=40, limit=30)
            continue
        if r in ('lost', 'none'):
            time.sleep(45)               # nothing pays here: let the clock run
        st = upkeep(p, st, c, p.room())
    while time.time() < until - back and not stopped():
        if not recover(p, st, c):        # inner strength into kee, for the halving
            time.sleep(6)
        st = hp(p)
        T.kee_now(st)
    return 'time'


def quest_cycle(p, sk, st, c, out):
    """One quest: take it at 朱鸿雪's, do what it is worth, and be back for the next.
    Returns 'done' / 'skipped' / 'failed' / 'pot' / 'stop' / 'none'."""
    if p.room() != ZHU and not go_to(p, ZHU):
        R['bad_rooms'].append(p.room() or '?')
        return 'none'
    st = hp(p)
    T.kee_now(st)
    q = quest_cmd(p)
    if q in ('refused', 'none'):
        R['noanswer'] = R.get('noanswer', 0) + 1
        log('quest: %r (%s) #%d' % (q, p.room(), R['noanswer']))
        if R['noanswer'] >= 5:
            R['noanswer'] = 0
            raise RuntimeError('朱鸿雪 does not answer `quest` five times (%s)' % p.room())
        time.sleep(30)
        return 'none'
    R['noanswer'] = 0
    name, limit, fresh = q
    st = hp(p)                                  # an expired quest halved the kee inside that answer
    T.kee_now(st)
    t_end = time.time() + limit
    steps, room = nearest(p, QUESTS[name][0] if name in QUESTS else ((ZHU, 1),))
    verdict, why = quest_verdict(name, sk, st, c, limit, steps or 99)
    if verdict == 'skip':
        R['quest_skip'] += 1
        log('quest: %s skipped (%s) - %d s' % (name, why, limit))
        save_state()
        r = wait_out(p, sk, st, c, t_end + 3)
        if r in ('stop', 'pot', 'gin'):
            return r
        return 'skipped'
    t_wait = time.time() + 90
    while (st['kee'][3] < 95 or st['kee'][0] < 0.9 * st['kee'][1] or st['gin'][0] < 0.32 * st['gin'][1]) \
            and time.time() < t_wait and not stopped():      # the body flees below 25 % of either
        if not recover(p, st, c):
            time.sleep(8)
        st = hp(p)
        T.kee_now(st)
    log('quest: %s - kill (%s), %d steps, %d s' % (name, why, steps, limit))
    save_state()
    r = kill_target(p, sk, st, c, name, t_end - 3, steps or 0)
    if r == 'done':
        R['quest_done'] += 1
        event('quest', '%s killed (%s; %d done, %d skipped, %d failed; bellicosity %d)' % (
            name, why, R['quest_done'], R['quest_skip'], R['quest_fail'], R['bel']))
        save_state()
        return 'done'
    R['quest_fail'] += 1
    event('quest', '%s not killed: %s' % (name, r))
    save_state()
    st = hp(p)
    T.kee_now(st)
    if r == 'lost':
        return 'failed'
    r = wait_out(p, sk, st, c, t_end + 3)
    return r if r in ('stop', 'pot', 'gin') else 'failed'


# ---- gear and the end of a session -------------------------------------------------------------------

def carried(p):
    """The inventory listing, ANSI-free; refreshes the bookkeeping of the reused modules."""
    t = p.cmd0('i', 2.0)
    p.c.consume()
    t = ANSI.sub('', t)
    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return t


def gear_up(p, c):
    """Everything the loop assumes is carried: the bamboo sword, the dagger, the water bag,
    buns.  A logout drops what we carry (cmds/usr/quit.c), so the first place to look is the
    floor of the room a session starts in - 淳风武馆大厅, where every session also ends."""
    t = ask(p, 'look', 0.3, 2.0)
    for cmd, key in (('get sword', '竹剑'), ('get dagger', '匕首'), ('get wineskin', '酒袋'),
                     ('get dumpling', '包子'), ('get boots', '战靴'), ('get armor', '战盔'),
                     ('get shield', '牛皮盾'),          # the shield since the last logout (patch_shield1)
                     ('get jade', '玉佩')):            # the jade since the last logout (patch_cycle10)
        for _ in range(min(6, t.count(key))):
            ask(p, cmd, 0.15, 0.8)
    have = carried(p)
    for name, cmd in (('战靴', 'wear boots'), ('战盔', 'wear armor'), ('牛皮盾', 'wear shield')):   # the armor lies here since the last logout
        if any(name in l and not l.strip().startswith('□') for l in have.splitlines()):
            ask(p, cmd, 0.3, 1.0)
    dagger = 'Dagger' in have
    skins, swords, dumps = (sum(key in l for l in have.split('\n')) for key in ('Wineskin', 'Bamboo sword', 'Dumpling'))
    if not swords and not tx_boot.fetch_bamboo(p):
        log('gear: no sword to be found')
    need = (0 if dagger else 50) + (0 if skins else 20) + 15 * max(0, c['food_keep'] - dumps)
    fresh = not skins                     # a bag from the shop holds wine: water has to be fetched
    if need > 0 and go_to(p, INN):
        for _ in range(3):
            if tx_boot.coins(p) >= need:
                break
            ask(p, 'get all', 0.4, 2.0)                # the inn keeps coins on its floor
        if not dagger:
            ask(p, 'buy dagger from waiter', 0.3, 1.5)
        if not skins:
            ask(p, 'buy wineskin from waiter', 0.3, 1.5)
        have = carried(p)
        for _ in range(max(0, c['food_keep'] - sum('Dumpling' in l for l in have.split('\n')))):
            if '买下' not in ask(p, 'buy dumpling from waiter', 0.3, 1.5):
                break
    have = carried(p)
    log('gear: %s' % [l for l in have.split('\n') if l.strip() and l.strip() != '>'])
    # what the duel model may count on: the cloth (armor 1) and what is worn of the boots (15),
    # the helmet (30) and the shield (5, patch_shield1) - read here, where the listing is at hand; death
    # sets it back to 1
    R['armor'] = 1 + sum(pts for name, pts in WORN
                         if any(name in l and l.strip().startswith('□') for l in have.splitlines()))
    log('gear: armor %d' % R['armor'])
    R['jade'] = any('玉佩' in l for l in have.splitlines())      # carried or not, read once at the session's start
    # only a new bag holds wine: plain water is fetched before the first drink (the nearest
    # well is 乔阴县's 南门广场, 24 rooms from the hall, 20 from the coffin shop)
    if fresh and 'Wineskin' in have and go_to(p, '南门广场'):
        ask(p, 'fill wineskin', 0.4, 2.0)
    return True


def end_session(p, out):
    """Save and quit in 淳风武馆大厅: a fresh login starts there, so the gear lies at our
    feet next time (gear_up), and the fresh login also brings max_kee and max_gin up to
    the age (CHAR_D->setup_char)."""
    try:
        p.cmd('surrender', 2.0)
        p.c.consume()
        try:
            go_to(p, HALL)
        except Exception as e:
            log('end_session: cannot walk to %s (%r)' % (HALL, e))
        room = p.room()
        try:
            T.sync(p)
        except Exception as e:
            log('end_session: hp unreadable (%r)' % (e,))
        snapshot(p.c, 'R%s' % p.st.get('exp', '?'), '训练暂停（在%s）：经验 %s' % (room, p.st.get('exp', '?')),
                 extra_cmds=('i', 'enable', 'skills'), phase='train')
        if room and room != HALL:
            with open(tx_boot.GEAR_FILE, 'a', encoding='utf-8') as fh:
                fh.write(room + '\n')
        p.cmd('quit', 3.0)
        time.sleep(1.5)
        log('saved and quit (%s)' % room)
    except Exception as e:
        log('end_session: %r' % e)
    p.c.close()


def status(p, note, sk=None):
    try:
        T.status(p, note, sk or skills(p))
    except Exception as e:
        log('status: %r' % e)


# ---- the main loop ------------------------------------------------------------------------------------

SALVAGE = (('sword', 'Bamboo sword'), ('dagger', 'Dagger'), ('wineskin', 'Wineskin'), ('cloth', '布衣'),
            ('boots', '战靴'), ('armor', '战盔'), ('shield', '牛皮盾'),     # the shield since patch_shield1
            ('gold', 'Gold'), ('silver', 'Silver'), ('coin', 'Coin'),
            ('dumpling', '包子'))   # (the id it is got by, what the inventory lists): what has to come back from a corpse


def salvage(p, where, carried_before, out, shield=None):
    """After a death: everything we carried lies in the corpse in the room we fell in (feature/
    damage.c die: CHAR_D->make_corpse puts the whole inventory into the corpse, the corpse into
    the room), and the loop needs it: the sword, the dagger, the water bag, the buns, the money
    the buns and the armor are bought with.  obj/corpse.c: a corpse for two minutes, a skeleton
    for one more, then it is gone.  What it wears comes off only while it is an unrotten corpse
    (feature/equip.c unequip: its owner must be a character) - later it is lost whatever is
    done, which is why this runs before anything else is recorded.  So: back to the room and
    everything taken out of the corpse (of the skeleton when the corpse is gone); what is still
    missing after that is picked up from the floor by name, once, and logged when it is not
    there.  `carried_before` (the listing before the fight) says what has to come back; None:
    everything in SALVAGE.  Then the cloth, the boots, the helmet and the shield (patch_shield1) are put on again and
    R['armor'] read from the listing.  True when all of it is back.  `shield` (patch_shield1): the shield was worn
    when we died - asked for too when the listing before the fight is not known (None: everything we ever carry,
    but not a shield that was never had).
    (patch_death1, 2026-12-10: the character has not died since the migration - run by
    tools/test_death_sim.py and by `--test salvage` only.)"""
    if not where:
        log('salvage: the room of the death is not known - what we carried stays with the corpse')
        return False
    if p.room() != where and not go_to(p, where):
        log('salvage: cannot reach %s (in %s)' % (where, p.room()))
        return False
    need = []
    for _cmd, key in SALVAGE:
        if carried_before is None:                 # the listing before the fight is not known: everything we ever carry
            if _cmd == 'shield' and not shield:    # - the shield only when it was worn (after_death reads the armor
                continue                           #   before it is put back to 1)
        elif key not in carried_before:
            continue
        need.append(key)
    for attempt in range(4):
        r = ask(p, 'get all from corpse', 0.4, 2.0)      # the id "corpse" stays while the corpse rots
        out.extend(['', '> get all from corpse', r.strip()])
        if '你找不到' in r:
            r = ask(p, 'get all from skeleton', 0.4, 2.0)
            out.extend(['', '> get all from skeleton', r.strip()])
        have = carried(p)
        miss = [key for key in need if key not in have]
        if not miss or '还没有完成' not in r or attempt == 3:
            break
        time.sleep(3)                                    # busy ("你上一个动作还没有完成"): nothing was taken, ask again
    if miss:
        # no corpse any more (obj/corpse.c: five minutes), or held fast by a rotten one: the floor by name, once
        for cmd, key in SALVAGE:
            if key in miss:
                r = ask(p, 'get %s' % cmd, 0.3, 1.2)
                out.extend(['', '> get %s' % cmd, r.strip()])
        have = carried(p)
        miss = [key for key in need if key not in have]
        if miss:
            log('salvage: not to be had in %s: %s' % (where, miss))
    for name, cmd in (('布衣', 'wear cloth'), ('战靴', 'wear boots'), ('战盔', 'wear armor'), ('牛皮盾', 'wear shield')):
        if any(name in l and not l.strip().startswith('□') for l in have.splitlines()):
            ask(p, cmd, 0.3, 1.0)
    have = carried(p)
    # the cloth is the 1 the duel model counts, the boots and the helmet the rest (as gear_up reads it)
    R['armor'] = sum(pts for name, pts in (('布衣', 1),) + WORN
                     if any(name in l and l.strip().startswith('□') for l in have.splitlines()))
    left = [key for key in need if key not in have]
    text = 'all of it back' if not left else 'missing %s' % left
    log('salvage: %s in %s; armor %d' % (text, where, R['armor']))
    event('salvage', '%s: %s; armor %d' % (where, text, R['armor']))
    return not left


# (patch_death2, 2026-12-10) the dead's way back.  feature/damage.c die(): a user's ghost is put in 鬼门关.
# 白无常 there brings it back - five messages five seconds apart, then reincarnate() and a move to 城隍庙
# (1 kee, the effective values full) - and his sequence ends whenever he is not in the room: his chat sends him
# out, and only the ghost's walking into his room starts it again.  The 小店 of the dead (d/death/inn1.c) does it
# by a command: `ask <our id> about 回家`.
DEATH_ROOM = '鬼门关'                 # where die() puts a user's ghost (include/login.h DEATH_ROOM, d/death/gate.c)
DEATH_AREA = (('north', '酆都城门'), ('north', '鬼门大道2'), ('west', '小店'))   # the way to the 小店: the step, the room it leads to
GATE = '酆都城门'                     # 黑无常 stands there: the same five messages for a user who stays
TO_GATE = {DEATH_ROOM: ('north',), '鬼门大道2': ('south',), '小店': ('east', 'south')}   # back to 酆都城门
REVIVE_ROOM = '城隍庙'                 # where the dead come back to (include/login.h REVIVE_ROOM)
REVIVE_TRIES = 100                    # the old wait, 3 s each, when neither way brings the ghost back


def ghost_home(p, out):
    """A ghost out of 鬼门关 and back to life in 城隍庙 - by the 小店 of the dead at once (patch_death2).
    Why not 白无常, who was waited for before: he brings a ghost back in 25 s when he is in 鬼门关 and stays,
    but his chat (15 in 100 heartbeats, one of three a random move) sends him out, the sequence stops then and
    does not go on when he returns; in the duel lab three ghosts of six waited as long as the corpse lasts, and
    the helmet and the boots were lost with it.  The way: 鬼门关 -north- 酆都城门 -north- 鬼门大道2 -west- 小店,
    there `ask <our id> about 回家` (d/death/inn1.c: reincarnate(), a move to 城隍庙) - some ten seconds after
    the blow, whatever the two are doing.
    '小店': back that way.  GATE: that way failing, and 黑无常 brought us back (he is in 酆都城门 and does
    the same for a user who stays there; a user cannot go south from it - waited for 60 s at most).  False: the
    body was not in 鬼门关 (nothing sent), or neither worked - after_death() waits as before then."""
    room = p.room()                   # die() moves the ghost there in the heartbeat after the blow
    if room is None:
        time.sleep(2)
        room = p.room()
    if room != DEATH_ROOM:
        return False
    for step, title in DEATH_AREA:
        r = ask(p, step, 0.3, 1.5)
        out.extend(['', '> ' + step, r.strip()])
        room = p.room()
        if room != title:
            log('death: the ghost could not go %s to %s (in %s)' % (step, title, room))
            break
    else:
        cmd = 'ask %s about 回家' % txlib.CID
        r = ask(p, cmd, 0.5, 2.5)
        out.extend(['', '> ' + cmd, r.strip()])
        if p.room() == REVIVE_ROOM:
            log('death: back to life by the 小店')
            return '小店'
        log('death: the 小店 did not send us back: %r' % r.strip()[-80:])
    for step in TO_GATE.get(room, ()):     # 黑无常: his five messages bring a ghost back when he stays
        ask(p, step, 0.3, 1.5)
    if p.room() != GATE:
        log('death: not back to %s either (in %s)' % (GATE, p.room()))
        return False
    for _ in range(20):                # his 25 s, and room for a message that was late
        time.sleep(3)
        if p.room() == REVIVE_ROOM:
            log('death: back to life by 黑无常')
            return GATE
    log('death: 黑无常 is not in %s, or does not stay' % GATE)
    return False


def after_death(p, out):
    """What death leaves: the ghost comes back at once by the 小店 of the dead (ghost_home, patch_death2;
    failing that 黑无常 or 白无常, who take half a minute when they are there and stay), the mappings are
    gone, exp -10 %, each skill a level.  Everything we carried lies in the corpse where we fell: taken
    back first (salvage, patch_death1).  Recorded, then on."""
    R['deaths'] += 1
    # the record of the fight that was on - trusted only where it was made, else the room of the last walk
    where = DIED_IN[0] if DIED_IN[0] and p.cur in (None, DIED_IN[0][0]) else (p.cur, None)
    DIED_IN[0] = None
    event('death', '顾星尘 died in %s' % (where[0],))
    way = ghost_home(p, out)
    if way:
        st = hp(p)                     # back with 1 kee: enough to walk and to take things out of the corpse
    else:
        for _ in range(REVIVE_TRIES):  # neither way: 白无常 where we fell, if he is there and stays (25 s), and
            time.sleep(3)              # one heal_up tick (5 .. 14 s) more - the corpse that wears our helmet
            st = hp(p)                 # and boots is only a character for two minutes
            if st['kee'][0] > 2:
                break
    T.S['stance'] = T.S['sword_mapped'] = T.S['parry_mapped'] = T.S['fist_mapped'] = None
    had_shield = R['armor'] >= SHIELD_ARMOR   # (patch_shield1) before the armor is put back to 1: the shield was worn
    R['armor'] = 1                   # what was worn came off with the corpse: read afresh by salvage
    salvage(p, where[0], where[1], out, shield=had_shield)
    go_to(p, HALL)
    try:
        snapshot(p.c, 'R-death%d' % R['deaths'], '死亡：经验 %s' % st.get('exp', '?'), phase='train')
    except Exception as e:
        log('after_death: snapshot %r' % (e,))
    read_force_map(p)
    save_state()


# ---- the duel: when to go, and what prepares it -----------------------------------------------------

_VERDICT = {}                # what the model says, by the numbers it was computed from


def duel_figure(sk, st, c):
    """The numbers the model reads, as they are now: experience, 剑法, 封山剑法, 招架, 轻功,
    bellicosity (what fight() counts: courage + bellicosity / 50), the effective kee we bring
    (the maximum: a bout is only started whole), our armor (what is worn: R['armor'], at most
    the duel_armor of the configuration), our inner strength."""
    return (st['exp'][0], lv(sk, 'sword'), lv(sk, 'fonxansword'), lv(sk, 'parry'), lv(sk, 'dodge'),
            min(R['bel'], c['bel_cap']), st['kee'][1], min(c['duel_armor'], R.get('armor', c['duel_armor'])), st['force'][1])


def duel_verdict(sk, st, c):
    """tx_duel.verdict for the figures of now: win, dead, first (wins among the decided bouts)
    and window (surrendered) of one bout - computed once for every set of figures."""
    import tx_duel
    fig = duel_figure(sk, st, c)
    key = fig + (c['duel_his_force'],)
    if key not in _VERDICT:
        _VERDICT[key] = tx_duel.verdict(fig[0], fig[1], fig[2], fig[3], dodge=fig[4], bel=fig[5], eff_kee=fig[6],
                                        armor=fig[7], force=fig[8], his_force=c['duel_his_force'])
    return _VERDICT[key]


def duel_model_line(sk, st, c):
    v = duel_verdict(sk, st, c)
    fig = duel_figure(sk, st, c)
    return ('model (tx_duel.py, his inner strength %d): exp %d, 剑法 %d, 封山剑法 %d, 招架 %d, 有效气上限 %d, 内力上限 %d'
            ' -> 胜 %.3f 一场, 死 %.3f 一场, 分出胜负的场次中我方 %.3f' % (
                c['duel_his_force'], fig[0], fig[1], fig[2], fig[3], fig[6], fig[8], v['win'], v['dead'], v['first']))


def duel_ready(st, sk, c):
    """Whether tx_duel.visit is run now: switched on in the configuration (duel_enable) and
    the model of the bout says so.  The gate opens when at least duel_first_min of the
    decided bouts would be ours and at most duel_dead_max of all bouts deadly (tx_duel.py;
    his inner strength as configured, the middle of what he may carry).  A run that has come
    to a standstill - no experience, no skill, no effective kee gained for duel_patience_h
    hours - is let in at duel_first_floor, so that it still comes to an end; anything below
    that is not fought."""
    if not c['duel_enable'] or time.time() < R.get('duel_after', 0) or not T.sword_mode(sk):
        return False
    if st['exp'][0] < c['duel_exp_min']:
        note_progress(duel_figure(sk, st, c))       # the book-keeping goes on, the gate does not open
        return False
    fig = note_progress(duel_figure(sk, st, c))
    v = duel_verdict(sk, st, c)
    if v['first'] >= c['duel_first_min'] and v['dead'] <= c['duel_dead_max']:
        if not R.get('duel_open'):
            R['duel_open'] = time.time()
            event('duel', 'the gate opens: %s' % duel_model_line(sk, st, c))
        return True
    R['duel_open'] = 0
    idle = time.time() - R.get('duel_progress_t', time.time())
    if idle > c['duel_patience_h'] * 3600 and v['first'] >= c['duel_first_floor'] \
            and v['dead'] <= 1.5 * c['duel_dead_max']:
        if not R.get('duel_open'):
            R['duel_open'] = time.time()
            event('duel', 'nothing gained for %.1f h: the gate opens on the floor - %s' % (idle / 3600.0, duel_model_line(sk, st, c)))
        return True
    return False


def note_progress(fig):
    """Remembers when one of the duel's figures last grew (experience, the three skills, the
    effective kee): a standstill is measured from then.  Returns the figures."""
    now_ = list(fig[:4]) + [fig[6]]
    if now_ != R.get('duel_fig'):
        R['duel_fig'] = now_
        best = R.get('duel_best') or [0] * 5
        if any(a > b for a, b in zip(now_, best)):
            R['duel_best'] = [max(a, b) for a, b in zip(now_, best)]
            R['duel_progress_t'] = time.time()
        save_state()
    if not R.get('duel_progress_t'):
        R['duel_progress_t'] = time.time()           # the first look: the clock starts here
    return fig


def exercise_cap(sk):
    """The inner strength's maximum that exercise.c lets the body reach: (raw 基本内功 +
    effective 内功 / 5) x 10, the effective skill being half the base plus the mapped art."""
    return (lv(sk, 'force') + (lv(sk, 'force') // 2 + lv(sk, 'fonxanforce')) // 5) * 10


def exercise_due(st, sk, c):
    """Whether the time goes into the inner strength now rather than into quests and bouts.
    A quarter of the inner strength's maximum is added to the maximum kee (race/human.c), and
    the kee decides whether a blow of his kills (tx_duel.py).  heal_up also gives con/3 plus a
    tenth of the inner strength back a tick, so every point of the maximum is 38 more kee an
    hour.  A point costs 8.1 x (maximum + 1) kee (exercise.c: kee x (20 + 17) / 300 becomes
    strength; the maximum grows when the strength is above twice it).  So the kee is spent on
    it only where it pays: all the time from exercise_exp_min on (where the bouts pay little
    anyway); before that a share of the time (exercise_share: a block, then thrice that of
    bouts) while the maximum is below exercise_early_goal AND the kee, not the clock, limits
    the best partner's bouts (kee_limited); after six hours in which nothing grew at all;
    never while the duel's gate is open or the maximum is at its cap."""
    cap, E = c.get('exercise_goal') or exercise_cap(sk), st['exp'][0]   # exercise_goal: a stage of it before the cap
    if time.time() < R.get('exercise_pause', 0):
        return False                          # no way to the hall, or no sword art: a quarter of an hour (patch_cycle7)
    if st['force'][1] >= cap or duel_ready(st, sk, c):
        return False
    if E >= c['exercise_exp_min']:
        return True
    if st['force'][1] >= c['exercise_early_goal']:
        return False
    if time.time() - R.get('duel_progress_t', time.time()) >= 6 * 3600:
        return True                           # nothing grows any more: at least the kee can
    paying = [pt for pt in PARTNERS if pt['room'] not in R['bad_rooms'] and spar_plan(pt, sk, st, c)[0] > 0]
    if not paying or not kee_limited(max(paying, key=lambda pt: spar_plan(pt, sk, st, c)[0]), sk, st, c):
        return False                          # the clock limits the best partner's bouts: strength would not pay
    since = time.time() - R.get('exercise_end', 0)
    return since >= (1.0 / c['exercise_share'] - 1.0) * c['exercise_minutes'] * 60


def exercise_visit(p, sk, st, c, out):
    """`exercise` in 淳风武馆大厅 - or, while `exercise_bag` is on and a bag pays, beside that bag
    (exercise_bag, patch_cycle10d) - until the inner strength's maximum is what exercise.c
    allows or the block is over.  One exercise turns kee into inner strength (kee x (基本内功
    + con) / 300); whenever the strength is above twice its maximum, the maximum grows by
    one and the strength is set to it (cmds/std/exercise.c).  It needs 70 % sen and gin, a
    mapped inner art and no fight.  Returns the points the maximum gained."""
    if c.get('exercise_bag') and exercise_wanted(sk, st, c):
        v = best_bag(sk, st, c)
        if v is not None:
            return exercise_bag(p, sk, st, c, out, v)
    if p.room() != HALL and not go_to(p, HALL):
        R['exercise_pause'] = time.time() + 900     # not asked for again at once (patch_cycle7, 2026-12-09)
        log('exercise: no way to %s (in %s) - a quarter of an hour' % (HALL, p.room()))
        save_state()
        return 0
    if not T.sword_stance(p, sk, force=True):       # 封山内功 mapped: what exercise asks for
        R['exercise_pause'] = time.time() + 900
        log('exercise: the sword art cannot be readied in %s - a quarter of an hour' % p.room())
        save_state()
        return 0
    t_end = time.time() + c['exercise_minutes'] * 60
    if SESSION_END:
        t_end = min(t_end, SESSION_END - 120)
    t0, f0, gained, n = time.time(), st['force'][1], 0, 0
    while time.time() < t_end and not stopped():
        if not p.alive():
            raise ConnectionError('closed')
        st = hp(p)
        T.kee_now(st)
        study_round(p, sk, st, c)                # the sen is spare while the kee comes back (patch_cycle10)
        if st['force'][1] >= (c.get('exercise_goal') or exercise_cap(sk)):
            break
        st = upkeep(p, st, c, HALL)
        spare = T.kee_now() - max(45, 0.40 * (st['kee'][1] or 1))
        if spare < 60 or st['sen'][2] < 75 or st['gin'][2] < 75:
            time.sleep(8)                             # the kee, sen or gin comes back by itself
            continue
        k = int(min(spare, 250))
        t = ask(p, 'exercise %d' % k, 0.4, 3.0)
        if '坐下来' not in t:                         # only a done exercise begins with 你坐下来运气用功
            log('exercise -> %r' % t.strip()[-80:])
            if '必须先用' in t and not T.map_force(p, sk, T.default_art(sk)):
                break
            time.sleep(5)
            continue
        T.kee_spend(k)
        n += 1
        if '内力增强了' in t:
            gained += 1
        if n % 20 == 1:
            out.extend(['', '> exercise %d' % k, t.strip()])
        if '功力提升' in t:                           # 没有功力提升的迹象: the maximum is at its cap
            break
    st = hp(p)
    T.kee_now(st)
    R['exercise_end'] = time.time()
    save_state()
    event('exercise', '%d exercises in %.1f min: inner strength %d -> %d (cap %d), kee %d/%d, exp %d' % (
        n, (time.time() - t0) / 60.0, f0, st['force'][1], exercise_cap(sk), st['kee'][0], st['kee'][1], st['exp'][0]))
    return gained


def exercise_bag(p, sk, st, c, out, v):
    """One block of the all-the-time exercise beside the bag `v` (patch_cycle10d, 2026-12-10): bag_fight
    with stay - the bouts and their experience between the exercise rounds (patch_cycle10b: wherever the kee is
    spare from exercise_gin of the gin up; the gin is whole here, no lessons take it), the block over at its
    time, when the maximum is where it should be, or when the bag is lost - then the next turn takes the hall's
    round, best_bag leaves a lost bag alone.  Returns the points the maximum gained."""
    t_end = time.time() + c['exercise_minutes'] * 60
    if SESSION_END:
        t_end = min(t_end, SESSION_END - 120)
    t0, f0 = time.time(), st['force'][1]
    ex0, g0 = R.get('shuttle_ex', 0), R.get('shuttle_gained', 0)
    r = bag_fight(p, sk, st, c, out, t_end, v, stay=True)
    st = hp(p)
    T.kee_now(st)
    R['exercise_end'] = time.time()
    save_state()
    event('exercise', '%d exercises in %.1f min beside %s (%s): inner strength %d -> %d (cap %d), kee %d/%d, exp %d' % (
        R.get('shuttle_ex', 0) - ex0, (time.time() - t0) / 60.0, v['name'], r, f0, st['force'][1], exercise_cap(sk),
        st['kee'][0], st['kee'][1], st['exp'][0]))
    return R.get('shuttle_gained', 0) - g0


def duel(p, sk, st, c, out):
    """One visit to the hall.  'win' ends the training (the STOP file says won); a death is
    recorded and followed by hours of training before the next visit."""
    import tx_duel
    r = tx_duel.visit(p, sk, st, c, out)
    if r == 'died':
        R['duel_deaths'] = R.get('duel_deaths', 0) + 1
        R['duel_after'] = time.time() + c['duel_pause_hours'] * 3600
        R['duel_open'] = 0
        R['duel_best'] = []                          # what death left: growing back is progress again
        R['duel_fig'] = []
        R['duel_progress_t'] = time.time()
        save_state()
    elif r == 'notready':
        # no way to the hall, the art cannot be readied, or he is not there: not asked for again at once
        # (patch_cycle7, 2026-12-09) - a quarter of an hour
        R['duel_after'] = time.time() + 15 * 60
        save_state()
    elif r == 'nowin':
        R['duel_after'] = time.time() + 5 * 60      # a visit without a win: five minutes before the next is asked for
        save_state()
    return r


def main():
    global EV, SESSION_END
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    test = None
    args = [a for a in sys.argv[1:]]
    if args and args[0] == '--test':
        test = args[1]
        args = args[2:]
    minutes = float(args[0]) if args else 0
    # (`--test spar` reads a second argument: the id of the partner)
    tx_boot.overrides()
    bot.Player.cmd0 = cmd0                     # the robot check of the game, kept in one place
    T.load_state()
    load_state()
    T.lesson_plan = next_lesson                     # the plan of this file, inside tx_sched's loop
    for k in ('stance', 'sword_mapped', 'parry_mapped', 'fist_mapped', 'force_map'):
        T.S[k] = None                               # a new body: nothing of the stance memory holds
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    EV = Events(p.c)
    out = ['记录 R：训练阶段（任务、比试、学艺、练剑）', '记录时间（本机时钟）：%s' % now(),
           '角色：%s。以下是游戏指令和游戏的回答（节选）。' % CNAME]
    t0 = time.time()
    code = 0
    try:
        p.cmd('set wimpy %d' % cfg()['wimpy'], 2.0)
        log('--- session start (test %s, %.0f min): exp by save %s' % (
            test, minutes, txlib.save_fields().get('combat_exp')))
        gear_up(p, cfg())
        read_force_map(p)
        st = T.sync(p)
        sk = skills(p)
        bel, age, kills = read_score(p)
        log('start: exp %d pot %d kee %d/%d gin %d/%d sword %d F %d parry %d | powers %s | %s, bellicosity %d, %d kills' % (
            st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1], st['gin'][0], st['gin'][1],
            lv(sk, 'sword'), lv(sk, 'fonxansword'), lv(sk, 'parry'), powers(sk, st['exp'][0]), age, bel, kills))
        if test != 'gear':
            try:                                     # what the model says of this, once a session
                log(duel_model_line(sk, st, cfg()))
            except Exception as e:
                log('model: %r' % (e,))
        if test == 'gear':
            return 0
        if test == 'spar':
            # `--test spar 6 butcher`: against the partner with that id (the first one by default)
            pt = next((q for q in PARTNERS if q['id'] == (args[1] if len(args) > 1 else None)), PARTNERS[0])
            spar(p, sk, st, cfg(), time.time() + minutes * 60, pt=pt, until_gin=999)
            return 0
        if test == 'lesson':
            lesson_visit(p, sk, st, cfg(), out)
            return 0
        if test == 'bag':                             # `--test bag 5 [fuyun]`: bare-handed with a bag
            v = next((b for b in BAGS if b['id'] == (args[1] if len(args) > 1 else None)), BAGS[0])
            bag_fight(p, sk, st, cfg(), out, time.time() + minutes * 60, v)
            return 0
        if test == 'shuttle':                        # `--test shuttle 30`: the shuttle for that many minutes (patch_cycle9)
            shuttle(p, sk, st, dict(cfg(), shuttle=True), out, time.time() + minutes * 60)
            return 0
        if test == 'jade':                           # `--test jade 15`: 魏无极, the jade of 青石村, a few studies (patch_cycle10)
            c = dict(cfg(), literate_goal=max(3, cfg().get('literate_goal', 0)), jade=True)
            t_end = time.time() + minutes * 60
            st = hp(p)
            T.kee_now(st)
            literacy_visit(p, sk, st, c, out)
            have_jade(p)
            if not R['jade'] and jade_due(sk, c):
                jade_quest(p, sk, st, c, out)
            n = 0
            while time.time() < t_end and n < 6 and not stopped():
                st = hp(p)
                T.kee_now(st)
                if study_round(p, sk, st, c):
                    n += 1
                else:
                    time.sleep(10)
            log('jade test: %d studies, 基本内功 %d, 读书识字 %d, jade %r (in %s)' % (
                n, lv(sk, 'force'), lv(sk, 'literate'), R.get('jade'), p.room()))
            return 0
        if test == 'prey':                            # `--test prey 8 [小兵]`: the kill fight with that prey, then home
            v = next((q for q in PREY if q['name'] == (args[1] if len(args) > 1 else None)), PREY[0])
            r = prey_fight(p, sk, st, cfg(), out, time.time() + minutes * 60, v)
            log('prey test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'armor':                            # `--test armor 40`: the bandits' gold, 京师, the armor
            r = armor_trip(p, sk, st, cfg(), out, time.time() + minutes * 60)
            log('armor test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'exercise':
            SESSION_END = time.time() + minutes * 60 + 60
            exercise_visit(p, sk, st, cfg(), out)
            return 0
        if test == 'duel':                           # the walk to the hall and back, no bout
            import tx_duel
            r = tx_duel.visit(p, sk, st, cfg(), out, dry=True)
            log('duel test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'salvage':                         # the way back from the dead, without a death
            import tx_duel
            # the dagger is left on the floor of the hall of 水烟阁; from 城隍庙, where the dead come
            # back, salvage() fetches it as it would once no corpse is left (the floor, by name)
            T.bare_stance(p)
            before = None
            if go_to(p, tx_duel.HALL):
                before = carried(p)                   # the listing before the "fight"
                log('salvage test: the dagger left in the hall: %r' % ask(p, 'drop dagger', 0.3, 1.5).strip()[-60:])
            if not go_to(p, '城隍庙'):
                log('salvage test: cannot reach 城隍庙 (in %s)' % p.room())
            r = salvage(p, tx_duel.HALL, before, out)
            if 'Dagger' in (before or '') and 'Dagger' not in carried(p) and go_to(p, tx_duel.HALL):
                ask(p, 'get dagger', 0.3, 1.5)        # the test failed: the dagger must not stay here
            log('salvage test: %r; armor %r; in %s' % (r, R.get('armor'), p.room()))
            go_to(p, HALL)
            log('salvage test: home in %s; gear %s' % (p.room(), [
                l.strip() for l in carried(p).splitlines() if l.strip() and l.strip() != '>']))
            return 0
        if test == 'pot':                           # `--test pot 6`: bare-handed with the old man
            pot_fight(p, sk, st, cfg(), out, time.time() + minutes * 60)
            return 0
        if test == 'vermin':
            R['vermin_t'], R['vermin_empty'] = {}, {}
            vermin_round(p, sk, st, cfg(), out)
            return 0
        if test == 'quest':
            t_end = time.time() + minutes * 60
            while time.time() < t_end and not stopped():
                r = quest_cycle(p, sk, st, cfg(), out)
                log('quest test: %r (%d exp, %d pot)' % (r, st['exp'][0], st['pot'][0]))
                st = T.sync(p)
                sk = skills(p)
            return 0
        c = cfg()
        t_end = t0 + (minutes * 60 if minutes else c['session_hours'] * 3600)   # the argument is minutes
        SESSION_END = t_end
        if R['armor'] < PREY_ARMOR and t_end - time.time() > 1800:
            # The armor is not saved with the character (only money is autoload): when the driver starts
            # over - the machine hung on 2026-12-06 at 13:24 and was up again at 15:02 - everything worn
            # or lying on the floor is gone, and with armor 1 there are no bouts with the prey and the
            # duel model steps back.  So it is bought again here, once a session, with the bandits' gold.
            try:
                r = armor_trip(p, sk, st, c, out, time.time() + 1800)
            except (ConnectionError, Dead):
                raise
            except Exception:                    # a fault of this code: the session goes on without armor
                log('armor trip: %s' % traceback.format_exc().replace('\n', ' | '))
                r = 'lost'
            R['armor'] = 1 + sum(pts for name, pts in WORN if any(
                name in l and l.strip().startswith('□') for l in carried(p).splitlines()))
            log('armor trip at the session start: %r; armor %d; in %s' % (r, R['armor'], p.room()))
            save_state()
            st = T.sync(p)
            sk = skills(p)
        st, sk = shield_at_start(p, sk, st, c, out, t_end)   # the 牛皮盾 once a session (patch_shield1, 2026-12-11)
        while time.time() < t_end and not stopped():
            c = cfg()
            DIED_IN[0] = None               # no fight is on at the top of a turn; one that is taken up records its room anew
            if not p.alive():
                raise ConnectionError('closed')
            st = T.sync(p)
            sk = skills(p)
            st = upkeep(p, st, c, p.room())
            if jade_due(sk, c):                  # the jade of 青石村, before anything else (patch_cycle10)
                jade_quest(p, sk, st, c, out)
                st = T.sync(p)
                sk = skills(p)
                st = upkeep(p, st, c, p.room())
            if duel_ready(st, sk, c) and duel(p, sk, st, c, out) == 'win':
                break
            elif vermin_due(st, sk, c) and st['pot'][0] < 86:
                # the vermin first, then the teacher: a round costs no gin and gives up to 14 of
                # the potential, a lesson visit spends the gin - and the round after a visit met
                # "gin < 50 %" and came back with nothing four times in three quarters of an hour
                # (2026-12-06 00:11 .. 00:27).  With 86 or more unspent the teacher comes first.
                vermin_round(p, sk, st, c, out)
                sk = skills(p)
            elif literacy_due(sk, st, c):         # 读书识字 before the hall's lessons (patch_cycle10)
                literacy_visit(p, sk, st, c, out)
                st = T.sync(p)
            elif lesson_due(st, c, sk):
                lesson_visit(p, sk, st, c, out)
                sk = skills(p)
            elif exercise_due(st, sk, c):
                exercise_visit(p, sk, st, c, out)
                sk = skills(p)
            elif vermin_due(st, sk, c):
                vermin_round(p, sk, st, c, out)
                sk = skills(p)
            else:
                if routine(p, sk, st, c, out) == 'stop':
                    break
            status(p, 'loop', skills(p))
            save_state()
            txlib.save_game(p)
    except Dead:
        try:
            after_death(p, out)
        except Exception as e:
            log('after death: %r' % (e,))
            code = 2
    except Danger as e:
        log('DANGER: %s' % (e,))
        code = 2
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        write_record('R-训练阶段.txt', out)
        end_session(p, out)
    return code


if __name__ == '__main__':
    sys.exit(main())
