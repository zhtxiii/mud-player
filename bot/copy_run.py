#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""copy_run.py - the trainer of the copy of 顾星尘: 顾星尘二 (id xingchener), a disciple of 花紫会
since 2026-12-21 04:45 (record H).

    python3 -X utf8 copy_run.py                 # one session (session_hours of the configuration)
    python3 -X utf8 copy_run.py 40              # forty minutes instead
    python3 -X utf8 copy_run.py --test gear
    python3 -X utf8 copy_run.py --test lesson   # one visit of lessons, then home
    python3 -X utf8 copy_run.py --test pot 15   # the old man for that many minutes at most, then home
    python3 -X utf8 copy_run.py --test practice 15
    python3 -X utf8 copy_run.py --test selflearn

The user's words (2026-12-21): “那你复制一个顾星尘的角色，给予一次清除叛师标记的机会，拜入一个高级内功可以practice 的门下，达到正循环，
然后尽可能把游戏内的各门武功学到最高，成为绝世高手。”

What the game allows and what is made of it (E record 十八.qq (18) ak):
 * The loop.  20 内力 give (基本内功 / 2 + 伏蛟功) / 3 + 10 of 气 (`exert recover`) or of 精 (`exert regenerate`),
   and 气 goes back into 内力 by `exercise` at (基本内功 + 根骨) / 300: with both skills at 100 a round of
   20 内力 comes back as 24.6.  The copy's 根骨 is 23 (17 stood here until 2026-12-21 20:03).
 * The engine (engine_practice).  The user, 2026-12-21: “既然正循环了，那些可以practice 的技能应该是瞬间到顶？”
   - right: the loop being closed, what limits `practice` is how fast lines can be sent, not how fast the
   body gets its 气 and 内力 back, and the game works a batch off in milliseconds (tools/copy_engine_probe.py:
   1,000 lines in 36 .. 65 ms, nothing refused).  伏蛟功 is the inner art that can be practised: 30 气 and
   10 内力 for 基本内功 / 5 + 1 points, up to the level of 基本内功.  伏蛟功 98 -> 100 took 645 practices,
   4,800 lines, a tenth of a second of the game (2026-12-21 20:12); the block that waited for heal_up had
   made five practices a minute.  So 伏蛟功 follows 基本内功 by practice and no lesson is spent on it.
 * 基本内功 by `exert` (force_block): every exert that succeeds gives the base inner skill a point in one
   case out of four (cmds/std/exert.c: an art whose own exert files do not exist, as 伏蛟功, falls through
   to /d/force/), with no cap by experience - only learn and selflearn have one.  The engine's storing
   rounds (five `exert recover`, one `exercise`) cost nothing and give 5 / 4 points: a level L takes about
   4.8 x L squared lines.  Taken to force_target (the cap of the experience, or more: copy_cfg.json).
 * Lessons raise a skill, practice does not - a lesson from 陆得财 costs 1 potential and 12 精 (24 for the
   first of a skill) and gives random(24 + 经验 / (1000 + 经验 / 1000)), 92 on an average at 190,772; a
   level L needs L squared points.  精 comes back by 5 a tick of 6 .. 15 s (feature/damage.c heal_up) and
   by `exert regenerate`; 内力 by 基本内功 / 2 a tick.  Lessons are for what cannot be practised.
 * Potential: 采药老者 (tx_run.pot_fight): a landed bare-handed blow is +1 potential while our bare attack
   power is below his dodge power.  About 1,000 an hour while his copy is fresh, a third of that when it is
   worn (2026-12-13, logs/xingchen/long.out); a copy lasts about two hours.  A blow pays only when
   random(精 % + 悟性) > 30 (combatd.c do_attack): the 精 is filled with `exert regenerate` first.  His rooms
   are cleaned up 1,200 s after the last player left them and he is made anew - so after a copy that pays
   badly his rooms are kept clear of us for pot_absence_min minutes (practising 伏蛟功 meanwhile).
 * 灵性 13: feature/skill.c improve_skill divides every gain by the number of skills begun over it.  The copy
   had begun 9, 10 with 伏蛟功; the plan has 14 (柳家拳法 is abandoned for 辣手拳): 读书识字 (begun 2026-12-21
   21:11 for the hermits' books, which cannot be reached: see literate_block) is the 14th, and 偷窃 is begun
   last of all, as the 15th.

The plan, in order (E record 十八.qq (18) ak (13) has the account of the first, (47) of the change of 2026-12-22):
 0. 伏蛟功 serpentforce follows 基本内功 at once by practice (engine_practice): lines only, and no cap by
    the experience - practice.c has none, the base skill is the limit (2026-12-21 21:3x: it had been held at
    the cap of the experience, 125, for nothing);
 1. 基本内功 by exert up to force_target (force_block: free; stopped by the user at 855 on 2026-12-22: two inner
    arts high enough - the inner strength fills the bars of 气); the inner strength's maximum by `exercise` up to
    (基本内功 + 有效内功 / 5) x 10 - time only;
 2. the user's goal since 2026-12-22 03:5x - “之后的目标是快速提高战斗能力：招架，剑法，轻功” and “通过练级后打败他” - a
    bout won against 柳淳风 (bot/copy_duel.py, tools/copy_duel_watch.sh).  The three up to what the experience
    allows (the level reached is one above the highest L with L^3 / 10 <= experience: 126 at 198,105, cap_level;
    `selflearn` gives random(悟性 + level) for 12 精), and since 08:xx, by the user's word of 07:4x, through a
    change of masters:  (a) 陆得财's lessons first (BEFORE: 轻功 to 100, 刀法 and 杖法 to 40, 暗器 to 60), which
    are lost once the copy leaves him;  (b) `apprentice master swordsman` (join_school) - he asks for a 胆识 of
    20 and the game counts 杀气 / 50 into it: 32;  (c) at his (SCHOOL_TEACHES): 倒乱七星步 (one lesson, then
    practice up to 轻功), 封山剑法 to 130 (with 封山内功 mapped: school_visit), 招架 to 100 and 剑法 to 130 -
    a lesson gives 92 .. 112 points for a potential, a self-study 60 .. 75 -;  (d) 招架, 剑法 and 轻功 by
    self-study to the cap, in the user's order, the dodge art practised along (DUEL_READY);
 3. afterwards 刀法 and 杖法 by self-study to the cap - if the old man still pays.
Steps 2 .. 3 need potential, which cannot be stocked (the game keeps the unspent below 100) and which the
old man gives only while experience + bare attack power < POT_AP_MAX.  What is cheap comes first, and when
he stops paying what is left out is what mattered least (next_goal skips the steps that need him).
Nothing of 顾星尘's is touched: its scheduler is not run, its gear stays on the floor of 淳风武馆大厅, and
the copy's own things lie on the floor of 城隍庙 between its sessions (quit drops all but the money).
The inner art is 伏蛟功, except while 封山剑法 is learnt from 柳淳风 (school_visit maps 封山内功 for the while
and 伏蛟功 again): tx_sched.map_force is replaced (tx_run's stance helpers ask for 封山内功).
A 杀气 of 749 against a 评价 of 10: whoever looks at the copy is attacked - by the copy, for dead - unless
its inner strength is above (杀气 + random(杀气)) / 2 (COMBAT_D start_berserk; record H).  Only three guild
masters ever look at a player (陆得财, ronin, assassin: at one who asks to be their apprentice), and the
engine's blocks, which leave the strength at 130 .. 260, run in 城隍庙 only (no_fight), the strength being
topped up before the body goes elsewhere (FORCE_SAFE, top_up).
"""
import copylib as C

C.bind()                        # txlib -> the copy, BEFORE tx_boot / tx_run take their paths from txlib.MYLOG

import json
import os
import re
import subprocess
import sys
import time
import traceback

import bot
import bot2 as b
from mudclient import strip_ansi
import tx_boot
import txlib
import tx_sched as T
import tx_run as X
from txlib import ANSI, HP_RE, MYLOG, Player2, connect, go_to, hp, log, now, skills, write_record

HOME, TEACHER_ROOM, WATER_ROOM, INN, BANK = C.HOME, C.TEACHER_ROOM, C.WATER_ROOM, X.INN, X.BANK
STOP_FILE = tx_boot.STOP_FILE                     # logs/xingchener/STOP
CFG_FILE = os.path.join(MYLOG, 'copy_cfg.json')
STATE_FILE = os.path.join(MYLOG, 'copy_state.json')
DUEL_READY = os.path.join(MYLOG, 'DUEL_READY')       # the three combat skills at the cap of the experience: the
                                                     # bouts against 柳淳风 may begin (tools/copy_duel_watch.sh)
DUEL_LEVEL = 126                                     # and not below this: 126 is the cap at 198k experience
DUEL_FIXED = 128                                     # before the bouts no combat skill is taken beyond this: the cap of the
                                                     # experience on 2026-12-22 17:42 (it rises about a level in nine hours,
                                                     # and from 128 to 131 the three add one chance in a hundred a bout -
                                                     # tools/bout_sim.py: 20.8 % at 128, 21.8 % at 131 - for some 2,800
                                                     # potential, six hours); afterwards the plan follows the cap again
RECORD = 'K-副本训练阶段.txt'
SESSION_END = None
CON = 23                                          # 根骨 of the copy (its save: "con": 23; measured 2026-12-21 20:03: 123 / 300)

K = dict(lesson_pot=40,          # a visit to 陆得财 from this much potential on (the unspent stop at 100)
         lesson_minutes=14,      # how long one visit may last (the rest of it is the wait for 内力)
         pot_stretch_max=10 ** 9,  # until 2026-12-23: 99 - then pot_window forced pot_absence_min away "so that the room
                                  # is reset and he is made anew".  The kill does that now (retire_by_kill), and the gate
                                  # alone cost half an hour every hundred stretches (02:30 .. 03:04 on 12-23: 34 min idle)
         pot_absence_min=34,     # after a copy that pays badly: this long (+1, tx_run.pot_open) before the first look
         renew_gap_min=10,       # ... and so long between two looks while he is still the worn one
         renew_wait_min=15,      # in his room for so long when he is not there (made anew at the room's reset)
         renew_min=11,           # copy_cfg.json retire_by_kill: so long instead - the room's reset is 400 .. 800 s
         worn_rate=600,          # a stretch of five minutes or more that paid less than this an hour: the copy is worn
         pot_pause_min=10,       # after a stretch that found nothing
         block_min=12,           # practice / exercise blocks
         selflearn_pot=30,       # selflearn from this much potential on
         fight_gin=50,           # the old man's bouts need the 精 at least this full (the body flees at 25)
         fight_gin_full=92,      # ... and the 精 is filled to this share before the first bout: the blows pay by it
         fight_kee=75,           # the 气 filled to this share first (practice leaves it low)
         fight_wait=15,          # minutes at most for that
         keep_kee=45,            # practice leaves this share of the 气
         report_h=12,            # a progress notice to the user this often
         warm_stretches=4,       # stretches a copy that has not paid yet is fought before it is let alone
         pot_probe_min=10,       # minutes at most for a stretch with a copy that has paid (a fresh one gives 97 in 6-9)
         engine_batch=600,       # lines of the engine in one write (the game works 1,000 off in 36 .. 65 ms)
         engine_quiet=0.4)       # seconds of silence after which a batch with one prompt missing counts as worked off

# The plan since 2026-12-22 08:xx - the user's order of 03:5x (“之后的目标是快速提高战斗能力：招架，剑法，轻功”, “通过练级后打败他”)
# and their word of 07:4x (“有没有秘籍不用拜师就可以学的高级轻功，没有的话回头你把胆识修改成20，重新拜入柳家，学他的高级轻功算了。”).
# No book of the mudlib teaches an art of 轻功 (the forty books with a `skill`: 招架 50, 剑法 50, 拳脚 80, 轻功 80 in the sealed 草堂 …),
# so the copy changes masters once more, to 柳淳风 (封山剑派, 淳风武馆大厅), for his 倒乱七星步.
#  * BEFORE the change, at 陆得财's (BEFORE): 轻功 by lessons to 100, 刀法 and 杖法 to 40, 暗器 to 60 - a level there is a few
#    hundred points, and they are lost for good afterwards: with the mark of a betrayal 陆得财, who has no recognize_apprentice,
#    teaches one who is no more his nothing at all (cmds/std/learn.c).  刀法 and 杖法 at 40 can be self-studied on (selflearn.c:
#    from level 40); 洞察 perception and 偷窃 stealing are dropped - 洞察 is of no use in this game's code (combatd.c fight():
#    against a ghost only), 偷窃 would be the 15th skill, from which every gain is halved (feature/skill.c improve_skill);
#  * the change of masters (join_school): 柳淳风 asks for a 胆识 of 20 (attempt_apprentice) and the game counts 杀气 / 50 into
#    it: 18 + 749 / 50 = 32 - the copy is taken as it is.  The edit of 胆识 the user allowed for a refusal is made only then;
#  * at 柳淳风's (SCHOOL_TEACHES): 倒乱七星步 chaos-steps, begun with ONE lesson and then practised up to the level of 轻功
#    (the engine, at home: 30 气 and 3 内力 a practice for 轻功 / 5 + 1 points - with it mapped the dodge level is 轻功 / 2 +
#    the art, 189 against 63 at 轻功 126: tools/bout_sim.py), 封山剑法 by lessons to 130 (learnt only with 封山内功 mapped and a
#    sword in hand: daemon/skill/fonxansword.c valid_learn), 招架 by lessons to 100 and 剑法 to 130 - a lesson gives about 95
#    points for a potential, a self-study 60 .. 75 -;
#  * then by self-study to what the experience allows, in the user's order: 招架, 剑法, 轻功 (SELFLEARN_FIRST, SELFLEARN), the
#    dodge art practised along; 刀法 and 杖法 on to the cap last (AFTER_SELFLEARN).
# The second change of masters costs 评价 0 and 叛师 +1 (cmds/std/apprentice.c: recruit_apprentice only sets the family - no skill
# is halved, whatever the help text says); with the mark a master teaches a skill only up to his own level less 20 (std/char/master.c
# prevent_learn): hence 130, 100, 130 and 80.  14 skills begun (灵性 13): no gain is divided.
STEPS = 'chaos-steps'                                   # 倒乱七星步: 柳淳风's art of 轻功 (daemon/skill/chaos-steps.c)
BLADE_ART = 'spring-blade'                            # 春风快刀: the art of 刀法 the copy began with (13, from 顾星尘's save);
                                                     # practised with a blade in hand (daemon/skill/spring-blade.c: 40 气, no 内力)
BEFORE = [('dodge', 100), ('blade', 40), ('staff', 40), ('throwing', 60)]   # 陆得财's lessons, before the change of masters
SCHOOL_TEACHES = [(STEPS, 1), ('fonxansword', 130), ('parry', 100), ('sword', 130)]   # 柳淳风's: his level less 20
SELFLEARN_FIRST = ['parry', 'sword']                  # by self-study once lessons are had, up to what the experience allows: the
                                                       # two that decide a bout with 封山剑法 (tools/bout_sim.py) - the user's order
SELFLEARN = ['dodge']                                  # after the lessons to 100 (a lesson gives more points than a self-study)
PRACTISED = ('spicyclaw', STEPS)                       # arts begun with one lesson, then practised by the engine
AFTER_SELFLEARN = ['staff', 'blade']                   # 刀法 and 杖法 on to the cap, after the three above
LATE_LESSONS = [('spicyclaw', 1), ('staff', 90), ('blade', 70), ('throwing', 60)]   # the plan until 08:xx (kept for --test runs)
LATE_SELFLEARN = ['staff', 'blade']
LAST = ('unarmed', 80)                                 # 基本拳脚 by lessons (陆得财): until 08:xx; each of its levels raises
                                                       # the bare attack power, which ends the old man as a source
LEFTOVER = [('stealing', 40), ('perception', 80)]      # dropped on 2026-12-22 (see above); kept for what was recorded of them
HALL = '淳风武馆大厅'                                    # d/snow/schoolhall.c: 柳淳风's room, and a valid startroom - never a
                                                       # `save` there (cmds/usr/save.c): the next login would begin in it
SCHOOL_GATE = '淳风武馆大门'                               # crossed on the way there (the 门房 threatens nobody unasked)
MASTER1 = dict(name='陆得财', id=C.TEACHER, room=C.TEACHER_ROOM, allow=())
MASTER2 = dict(name='柳淳风', id='master swordsman', room=HALL, allow=(SCHOOL_GATE,))
SCHOOL = '书院'                                          # 魏无极's school (d/snow/school.c)
STORAGE, SECRET = '兵器储藏室', '地下密室2'                # 淳风武馆's store-room (d/snow/weapon_storage.c) and the room below it
NAMES = {'force': '基本内功', 'serpentforce': '伏蛟功', 'dodge': '轻功', 'perception': '洞察', 'staff': '基本杖法', 'blade': '基本刀法',
         'throwing': '暗器', 'stealing': '偷窃', 'spicyclaw': '辣手拳', 'sword': '基本剑法', 'parry': '招架', 'unarmed': '基本拳脚',
         STEPS: '倒乱七星步', 'fonxansword': '封山剑法', 'fonxanforce': '封山内功', 'literate': '读书识字', 'liuh-ken': '柳家拳法'}
LESSON_WAIT = 300     # seconds between two looks for a master who was away: his room must be left without a
                       # player that long before it is reset and he is made anew in it
FORCE_SAFE = 2000     # the inner strength never below this outside 城隍庙: with 杀气 749 against 评价 0..10, whoever looks at
                      # the copy is attacked for dead unless its strength is above (杀气 + random(杀气)) / 2 (combatd.c
                      # start_berserk; only three guild masters ever look at a player: 陆得财, ronin, assassin)

S = dict(lessons=0, practices=0, selflearn=0, stretches=0, absence_t=0.0, pause_t=0.0, progress_t=0.0,
         done=[], loop_t=0.0, deaths=0, barks=[], capped={}, refused=[])
EMPTY = {}             # per process (= per session): arts whose engine block found nothing to send, and how often


def cfg():
    c = X.cfg()
    c.update(dict(pot_gap_min=0, pot_minutes=20, pot_spent_min=K['pot_absence_min'] + 1))
    try:
        c.update(json.load(open(CFG_FILE, encoding='utf-8')))
    except (OSError, ValueError):
        pass
    return c


def load():
    try:
        S.update(json.load(open(STATE_FILE, encoding='utf-8')))
    except (OSError, ValueError):
        pass


def save():
    json.dump(S, open(STATE_FILE, 'w', encoding='utf-8'), ensure_ascii=False)
    X.save_state()
    T.save_state()


def bark(title, body, ring=False):
    """An important notice to the user (their wish, 2026-12-13): bot/tools/bark.sh.  Once a title."""
    if title in S['barks']:
        return
    S['barks'].append(title)
    save()
    try:
        r = subprocess.run(['bash', os.path.join(C.HERE, 'tools', 'bark.sh'), title, body] + (['ring'] if ring else []),
                           timeout=90, capture_output=True, text=True)
        X.event('bark', '%s%s -> %s' % (title, ' (ring)' if ring else '', ' '.join((r.stdout or '').split())[:80]))   # {"code":200,...}
    except (OSError, subprocess.SubprocessError) as e:
        log('bark: %r' % (e,))


def burst(p, lines, chunk=40, quiet=0.4):
    """Lines sent in as few writes as possible (40 lines a write): the game works a batch off within
    milliseconds (tools/copy_probe.py).  The answer."""
    if not lines:
        return ''
    p.c.consume()
    t = []
    for i in range(0, len(lines), chunk):
        p.c.sock.sendall(('\n'.join(lines[i:i + chunk]) + '\n').encode('utf-8'))
        p.c.drain(quiet=quiet, max_wait=8)
        t.append(p.c.unread())
        p.c.consume()
    return '\n'.join(t)


# ---- the inner art -------------------------------------------------------------------------------------

def art_now():
    """The inner art that is mapped (T.S['force_map']); 伏蛟功, the copy's own, when none is.  The figures that
    depend on the art (recover, regenerate, the strength's maximum, the loop) follow it: since 2026-12-22 封山内功
    is mapped while 封山剑法 is learnt from 柳淳风 (school_visit)."""
    return T.S.get('force_map') or C.ART


def map_art(p, sk, art):
    """`enable force <art>` when another art is mapped: every `enable force`, even with the same art, sets the
    inner strength back to zero (cmds/std/enable.c), so it is done for a change only."""
    if T.S.get('force_map') == art:
        return True
    if X.lv(sk, art) < 1 or X.lv(sk, 'force') < 1:
        return False
    t = T.say(p, 'enable force ' + art, 0.3, 1.5)
    T.S['force_map'] = art if 'Ok' in t else None
    T.save_state()
    return 'Ok' in t


def map_force(p, sk, art=None):
    """What the reused code asks for is ignored (tx_run's stance helpers ask for 封山内功): the copy's inner art
    is 伏蛟功 - only copy_run's own school blocks map another one (map_art)."""
    return map_art(p, sk, C.ART)


T.map_force = map_force


def read_force_map(p):
    """Which inner art is mapped, from the `enable` listing (基本内功 (force) ： serpentforce …): its id, or None."""
    t = X.ask(p, 'enable', 0.3, 1.5)
    m = re.search(r'\(force\)\s*[：:]\s*(\S+)', t)
    T.S['force_map'] = m.group(1) if m and m.group(1) not in ('无', 'none') else None
    T.save_state()
    return T.S['force_map']


def force_cap(sk):
    """The inner strength's maximum that exercise.c lets the body reach: (基本内功 + 有效内功 / 5) x 10 - 11,110
    with 伏蛟功 mapped at 855 / 855, 9,480 with 封山内功 (40)."""
    return (X.lv(sk, 'force') + (X.lv(sk, 'force') // 2 + X.lv(sk, art_now())) // 5) * 10


# ---- the plan ------------------------------------------------------------------------------------------

def begun(sk):
    """How many skills the copy has begun: what improve_skill's penalty counts (feature/skill.c).
    春风快刀 spring-blade (13 levels, never improved) is not among them."""
    return len(sk) - (1 if 'spring-blade' in sk else 0)


def cap_level(st):
    """The level learn.c and selflearn.c let a skill reach at this experience: they refuse a gain at level L
    when L^3 / 10 (whole numbers) is above 经验, so the level reached is one above the highest L that passes
    - 126 at 198,105 (gains are allowed at 125; at 126 nothing more), 127 from 200,038, 137 from 251,546.
    (Until 2026-12-22 this was T.cap_raw, two lower: the highest L that passes less one.)"""
    E, L = st['exp'][0], 0
    while (L + 1) ** 3 // 10 <= E:
        L += 1
    return L + 1


def open_to(command, skill, cap):
    """Whether lessons (`learn`) or self-study (`selflearn`) in `skill` may be begun: not refused for another
    reason than the experience (S['refused']: somebody has to read the game's words first), and the experience
    has grown since the game last said it does not allow the level (S['capped']).  Until 2026-12-22 a skill
    that had reached the cap of the experience was put into S['done'] for good, so it would never have
    followed the cap as the experience grew."""
    return (command + ':' + skill) not in S.get('refused', []) and cap > S.get('capped', {}).get(skill, 0)


def source_alive(sk, st):
    """Whether 采药老者 can still be a source (tx_run.pot_open): a blow of ours pays only while our bare
    attack power with the experience is below his - about 260,000 (tx_run.POT_AP_MAX)."""
    return st['exp'][0] + X.bare_ap(sk) < X.POT_AP_MAX


def goal_cap(st):
    """The level the plan takes the three combat skills (and 封山剑法) to: the cap of the experience - except
    before the bouts, when no further than DUEL_FIXED (the bouts are the user's goal; the rest follows after them)."""
    cap = cap_level(st)
    return min(cap, DUEL_FIXED) if not os.path.exists(DUEL_READY) else cap


def by_lessons(sk, skill, cap, gcap):
    """Whether `skill` is still to be had by lessons - about 95 points for a potential against 60 .. 75 by
    self-study: then it is not self-studied."""
    return any(s == skill and open_to('lesson', s, cap) and X.lv(sk, s) < min(l, gcap) for s, l in SCHOOL_TEACHES)


def next_goal(sk, st):
    """(kind, skill, level to reach): the first step of the plan that is not done - or None.  What needs
    potential comes while the old man pays, the cheap before the dear; then what costs time only."""
    cap = cap_level(st)
    # 基本内功 first (lessons): 内力 comes back by 基本内功 / 2 a tick and every 20 of it are 精 for lessons,
    # so the base skill is what makes the lessons fast.  伏蛟功 follows it at once by `practice`: the loop
    # being closed, a practice costs lines only (engine_practice; the user's remark of 2026-12-21) and the
    # art rises only up to the base skill - so no lesson is spent on it any more
    F, a = X.lv(sk, 'force'), X.lv(sk, C.ART)
    if a < F:                                     # practice has no cap by the experience (cmds/std/practice.c,
        return 'practice', C.ART, F               # feature/skill.c improve_skill): the base skill is the limit
    claw, fist = X.lv(sk, 'spicyclaw'), X.lv(sk, 'unarmed')
    if 0 < claw < min(fist, cap) and not EMPTY.get('spicyclaw'):   # begun (one lesson): the art follows 基本拳脚 by practice,
        return 'practice', 'spicyclaw', min(fist, cap)             # lines only (EMPTY: this session's engine found nothing to send)
    steps, dodge = X.lv(sk, STEPS), X.lv(sk, 'dodge')
    if 0 < steps < min(dodge, cap) and not EMPTY.get(STEPS):      # 倒乱七星步 the same: it follows 轻功 by practice, lines only
        return 'practice', STEPS, min(dodge, cap)
    if F < force_target(st):
        return 'force', 'force', force_target(st)   # by exert: the engine, lines only (force_block)
    if st['force'][1] < force_cap(sk):
        return 'exercise', 'force', force_cap(sk)    # the inner strength's maximum up to what the level allows: seconds
    if not S.get('joined'):
        # 陆得财's lessons first - they need the old man - and the change of masters at once afterwards: nothing
        # else is begun in 花紫会 (a self-study of 招架 or 剑法 would cost for one potential what a lesson of
        # 柳淳风 gives for one and a half)
        if source_alive(sk, st):
            if F < min(100, cap) and open_to('lesson', 'force', cap):
                return 'lesson', 'force', min(100, cap)
            for skill, level in BEFORE:
                if open_to('lesson', skill, cap) and X.lv(sk, skill) < min(level, cap):
                    return 'lesson', skill, min(level, cap)
        return 'join', None, 0                   # costs no potential
    gcap = goal_cap(st)
    if source_alive(sk, st):
        for skill, level in SCHOOL_TEACHES:
            if open_to('lesson', skill, cap) and X.lv(sk, skill) < min(level, gcap):
                return 'lesson', skill, min(level, gcap)
        for skill in SELFLEARN_FIRST + SELFLEARN:
            if (open_to('self', skill, cap) and X.lv(sk, skill) >= 40 and X.lv(sk, skill) < gcap
                    and not by_lessons(sk, skill, cap, gcap)):
                return 'selflearn', skill, gcap
        for skill in AFTER_SELFLEARN:
            if open_to('self', skill, cap) and X.lv(sk, skill) >= 40 and X.lv(sk, skill) < cap:
                return 'selflearn', skill, cap
    if st['force'][1] < force_cap(sk):
        return 'exercise', 'force', force_cap(sk)    # the inner strength's maximum (when the levels above moved it)
    return None


def duel_ready(sk, st):
    """Whether the copy is trained for the bouts against 柳淳风 (the user's goal of 2026-12-22: “通过练级后打败他”):
    招架, 剑法 and 轻功 at what the experience allows (the order the user gave), and at least DUEL_LEVEL, with
    倒乱七星步 practised up to 轻功.  tools/bout_sim.py: 17 % a bout at 126 against 11 % untrained, 22 % at 137,
    26 % with the dodge art at 137."""
    cap = min(cap_level(st), DUEL_FIXED)
    return (all(X.lv(sk, s) >= DUEL_LEVEL and X.lv(sk, s) >= cap for s in ('parry', 'sword', 'dodge'))
            and X.lv(sk, STEPS) >= X.lv(sk, 'dodge'))


def loop_ratio(sk):
    """内力 -> 气 -> 内力: what a round gives back for 20 (1.0 is the closed loop)."""
    return ((X.lv(sk, 'force') // 2 + X.lv(sk, art_now())) // 3 + 10) * (X.lv(sk, 'force') + con_at(X.lv(sk, 'force'))) / 6000.0


def con_at(level):
    """The body's 根骨 when 基本内功 is at `level`: at every level that ends in 9 the game adds two while the
    根骨 is below a quarter of the level (daemon/skill/force.c skill_improved) - 23 was measured at 100."""
    return CON + 2 * sum(1 for l in range(101, level + 1) if l % 10 == 9)


def force_target(st):
    """The level 基本内功 is taken to by exert (force_block): what the experience allows at least, or
    copy_cfg.json's force_target if that is higher.  exert has no cap by experience - only learn and
    selflearn have - so the figure is a choice: a level L costs about 4.8 x L squared lines.  force_stuck
    (S): a whole block brought no level - the target is then what is reached."""
    t = max(cap_level(st), int(cfg().get('force_target') or 0))
    return min(t, S['force_stuck']) if S.get('force_stuck') else t


def keep_save(p, tag):
    """The game's save of the moment, as evidence: evidence/於兰天武/copy/save-<tag>-<time>.o (no password in it).
    Not saved anew in 淳风武馆大厅, a valid startroom: there the file as it is is copied."""
    import shutil
    if p.room() != HALL:
        X.txlib.save_game(p)
    os.makedirs(C.EVCOPY, exist_ok=True)
    dst = os.path.join(C.EVCOPY, 'save-%s-%s.o' % (tag, time.strftime('%Y%m%d-%H%M%S')))
    try:
        shutil.copy(txlib.SAVE, dst)
        return dst
    except OSError as e:
        log('keep_save: %r' % (e,))
        return None


def check_milestones(p, sk, st):
    if not S['loop_t'] and loop_ratio(sk) >= 1.0:
        S['loop_t'] = time.time()
        keep_save(p, 'loop')
        X.event('milestone', 'the loop closes: 基本内功 %d, 伏蛟功 %d - a round of 20 内力 comes back as %.1f' % (
            X.lv(sk, 'force'), X.lv(sk, C.ART), 20 * loop_ratio(sk)))
        bark('副本：正循环达成', '顾星尘二 基本内功 %d、伏蛟功 %d：20 内力转一圈回来 %.1f；内力上限 %d' % (
            X.lv(sk, 'force'), X.lv(sk, C.ART), 20 * loop_ratio(sk), force_cap(sk)))
    for skill, level in BEFORE + SCHOOL_TEACHES + [('force', 100), (C.ART, 100)] + LATE_LESSONS + [LAST] + LEFTOVER:
        if 'lesson:' + skill not in S['done'] and X.lv(sk, skill) >= level:
            S['done'].append('lesson:' + skill)
            keep_save(p, skill)
            X.event('milestone', '%s at %d' % (skill, X.lv(sk, skill)))
            if skill in PRACTISED:
                continue                         # begun only: it follows its base skill by practice, level by level
            by = '（练习练到，没花潜能）' if skill == C.ART else ''
            bark('副本：%s 到 %d' % (NAMES.get(skill, skill), X.lv(sk, skill)), '顾星尘二 %s %d%s；经验 %d；一共学了 %d 课' % (
                NAMES.get(skill, skill), X.lv(sk, skill), by, st['exp'][0], S['lessons']))
    for skill in SELFLEARN_FIRST + SELFLEARN + LATE_SELFLEARN + [LAST[0]]:
        # told of at every cap of the experience the skill reaches (126, then 127, then 137 ...: S['self_at'];
        # until 2026-12-22 it was told of once, at the first)
        cap, told = cap_level(st), S.setdefault('self_at', {}).get(skill, 0)
        if told < cap and X.lv(sk, skill) >= cap:
            S['self_at'][skill] = cap
            save()
            if 'self:' + skill not in S['done']:
                S['done'].append('self:' + skill)
            keep_save(p, skill)
            X.event('milestone', '%s at %d (the cap of the experience)' % (skill, X.lv(sk, skill)))
            bark('副本：%s 到 %d' % (NAMES.get(skill, skill), X.lv(sk, skill)), '顾星尘二 %s %d（经验允许的最高等级）；经验 %d' % (
                NAMES.get(skill, skill), X.lv(sk, skill), st['exp'][0]))
    if S.get('force_at', 0) < force_target(st) and X.lv(sk, 'force') >= force_target(st):
        S['force_at'] = X.lv(sk, 'force')        # again when the target is raised (the experience, copy_cfg.json)
        save()                                   # the state first: a notice that fails must not make every
        keep_save(p, 'force')                    # session end at its first report (2026-12-21 21:24 .. 21:26)
        X.event('milestone', 'force at %d by exert (target %d); 根骨 %d' % (
            X.lv(sk, 'force'), force_target(st), con_at(X.lv(sk, 'force'))))
        bark('副本：基本内功 到 %d' % X.lv(sk, 'force'), '顾星尘二 基本内功 %d（运功练到，没花潜能）；伏蛟功 %d；内力 %d/%d；经验 %d' % (
            X.lv(sk, 'force'), X.lv(sk, C.ART), st['force'][0], st['force'][1], st['exp'][0]))
    mark = X.lv(sk, C.ART) // 500 * 500           # the art follows 基本内功 by practice, with no cap by the
    if mark > S.get('art_at', 0):                 # experience: told of at every five hundred (until 2026-12-21
                                                  # 22:44 it was every hundred: with the target at 1000 that would
                                                  # have been seven notices in one night)
        S['art_at'] = mark
        save()
        keep_save(p, 'serpentforce')
        X.event('milestone', '%s practised to %d (基本内功 %d)' % (C.ART, X.lv(sk, C.ART), X.lv(sk, 'force')))
        bark('副本：伏蛟功练到 %d' % mark, '顾星尘二 伏蛟功 %d（练习跟上基本内功 %d，没花潜能）；内力 %d/%d；经验 %d' % (
            X.lv(sk, C.ART), X.lv(sk, 'force'), st['force'][0], st['force'][1], st['exp'][0]))
    if S.get('force_done', 0) < force_cap(sk) and st['force'][1] >= force_cap(sk) and X.lv(sk, C.ART) >= X.lv(sk, 'force'):
        S['force_done'] = st['force'][1]         # the maximum reached: again when a higher level allows more
        save()
        keep_save(p, 'maxforce')
        X.event('milestone', 'the inner strength maximum at %d' % st['force'][1])
        bark('副本：内力上限到 %d' % st['force'][1], '顾星尘二 内力上限 %d（基本内功 %d、%s 所允许的最高值）；经验 %d' % (
            st['force'][1], X.lv(sk, 'force'), NAMES[art_now()], st['exp'][0]))
    steps = X.lv(sk, STEPS)
    if steps >= 1 and not S.get('steps_at'):
        # told of once: from its first level on the art follows 轻功 by practice, level by level (next_goal)
        S['steps_at'] = steps
        save()
        keep_save(p, STEPS)
        X.event('milestone', '%s practised to %d (轻功 %d)' % (STEPS, steps, X.lv(sk, 'dodge')))
        bark('副本：%s 到 %d' % (NAMES[STEPS], steps), '顾星尘二 %s %d（柳淳风门下：一课入门，其余靠练习跟上轻功 %d，没花潜能）；经验 %d' % (
            NAMES[STEPS], steps, X.lv(sk, 'dodge'), st['exp'][0]))
    save()


# ---- at the start of a session -----------------------------------------------------------------------

def gear(p, c):
    """What a session leaves on the floor of 城隍庙 (quit drops everything but the money) is taken back
    there - water bags and whatever else lies there of ours, pile by pile - and a water bag is bought
    when there is none.  Only this room: nothing of 顾星尘's (it lies in 淳风武馆大厅) is touched."""
    if p.room() != HOME and not go_to(p, HOME):
        log('gear: no way to %s (in %s)' % (HOME, p.room()))
    t = X.ask(p, 'look', 0.3, 2.0)
    for cmd, key in (('get wineskin', '酒袋'), ('get boots', '战靴'), ('get armor', '战盔'), ('get shield', '牛皮盾'),
                     ('get sword', '竹剑'), ('get blade', '鬼头刀')):
        for _ in range(min(3, t.count(key))):
            X.ask(p, cmd, 0.2, 1.0)
    for cmd in ('get coin', 'get silver'):
        for _ in range(8):
            if '捡起' not in X.ask(p, cmd, 0.2, 1.0):
                break
    have = X.carried(p)
    for name, cmd in (('战靴', 'wear boots'), ('战盔', 'wear armor'), ('牛皮盾', 'wear shield')):
        if any(name in l and not l.strip().startswith('□') for l in have.splitlines()):
            X.ask(p, cmd, 0.3, 1.0)
    have = X.carried(p)
    if 'Wineskin' not in have and go_to(p, WATER_ROOM):
        # Sent off by the game while practising there (2026-12-22 03:36 .. 03:39: more than thirty equal
        # lines in a row), the copy dropped its water bags on that floor: they are taken back before a new
        # one is bought.
        t = X.ask(p, 'look', 0.3, 2.0)
        for _ in range(min(2, t.count('酒袋'))):
            X.ask(p, 'get wineskin', 0.2, 1.0)
        log('gear: %d water bag(s) lying in %s' % (t.count('酒袋'), WATER_ROOM))
        if p.room() != HOME:
            go_to(p, HOME)
        have = X.carried(p)
    if 'Wineskin' not in have and go_to(p, INN):
        X.ask(p, 'buy wineskin from waiter', 0.3, 1.5)
        have = X.carried(p)
    log('gear: %s' % [l.strip() for l in have.split('\n') if l.strip() and l.strip() != '>'])
    if '竹剑' not in have and S.get('gear_tries', 0) < 3:
        # the school's 竹剑, not fetched yet (2026-12-22): three sessions may try, then it is told of
        S['gear_tries'] = S.get('gear_tries', 0) + 1
        save()
        if fetch_gear(p):
            S['gear_tries'] = 0
            X.event('milestone', 'the sword of the school is carried')
            bark('副本：取到竹剑', '顾星尘二 从淳风武馆的兵器储藏室取到了竹剑（经验 %d）。' % hp(p).get('exp', (0,))[0])
        elif S['gear_tries'] >= 3:
            bark('副本：取不到竹剑', '顾星尘二 三次去淳风武馆的兵器储藏室都没取到竹剑，不再试。看 bot/logs/xingchener/long.out。')
        have = X.carried(p)
    change(p)                                   # at the start, with the bank a few rooms from home
    if p.room() != HOME:
        go_to(p, HOME)                          # the session's first save is to be made where it starts
    return 'Wineskin' in have


def recover_gear(p):
    """The things the copy left in 地下密室2 (2026-12-22 04:28: the first fetch_gear went down there for the
    牛皮盾 and found no way back; see fetch_gear).  From 兵器储藏室 the floor is opened by three pushes, and
    the way down, the taking and the way up go in one write, for the floor closes after ten seconds.
    The way up exists only when the room below was loaded before the floor opened (d/snow/weapon_storage.c
    check_trigger: find_object()) - that is so exactly when the things still lie there: the game destroys
    a room nobody is in, with all that is in it (feature/clean_up.c), and then there is nothing to take.
    Should the way up be missing all the same, the copy quits where it stands: its start room is still
    城隍庙, for a save changes it only in a room with valid_startroom (cmds/usr/save.c).
    What is carried at the end is logged; true when the 竹剑 is among it."""
    if not go_to(p, STORAGE, allow=(SCHOOL_GATE,)):
        log('recover_gear: no way to %s (in %s)' % (STORAGE, p.room()))
        return False
    t = burst(p, ['push wall'] * 3 + ['down', 'get shield', 'get sword', 'get wineskin', 'get wineskin', 'get cloth', 'up'], chunk=10)
    log('recover_gear: %s' % ' | '.join(l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>')[:900])
    if p.room() == SECRET:
        for _ in range(20):                      # the floor stays open for ten seconds
            if re.search(r'▲\s*\S+', X.ask(p, 'up', 0.2, 0.5)):
                break
    have = X.carried(p)
    ok = '竹剑' in have
    log('recover_gear: carrying %s (in %s)' % ([l.strip() for l in have.splitlines() if l.strip() and l.strip() != '>'], p.room()))
    if p.room() != HOME and p.room() != SECRET:
        go_to(p, HOME, allow=(SCHOOL_GATE,))
    return ok


def fetch_gear(p):
    """The school's 竹剑, free for the taking in 兵器储藏室 (2026-12-22; the copy had no weapon: its attack with
    bare hands is level 22, 伏蛟功 and 剑法 91 notwithstanding).  The gate of the school is crossed: its 门房
    threatens nobody unasked (d/snow/npc/guard.c); the yard's trainer fights members only.  The hall, where
    顾星尘's things lie, is not entered.  The inner strength is looked at first: below the 杀气 (749) whoever
    looks at the copy may set it upon the looker (combatd.c start_berserk).  True when the sword is carried.

    Not the 牛皮盾 from the room below: the first version of this (04:28 on 12-22) went down for it, and the
    copy was shut in - the way up exists only for a room that was loaded before the floor opened (escape_room).
    顾星尘 never took that one either: its shield was bought at 京师武器店 for 340 wen (tx_run.SHIELD).
    The sword is carried, not wielded: the old man pays only while the copy's bare attack power is below
    his dodge power, and every session starts with a stance that is bare."""
    if X.stopped():
        return False
    f = hp(p).get('force')
    if not f or f[0] < 749:
        log('fetch_gear: inner strength %r, the walk through the school put off' % (f,))
        return False
    ok = False
    if go_to(p, STORAGE, allow=(SCHOOL_GATE,)):
        if '竹剑' in X.ask(p, 'look', 0.3, 2.0):
            t = X.ask(p, 'get sword', 0.3, 1.5)
            log('fetch_gear: get sword -> %s' % t.strip()[-80:].replace('\n', ' '))
        have = X.carried(p)
        ok = '竹剑' in have
        log('fetch_gear: carrying %s (in %s)' % ([l.strip() for l in have.splitlines() if l.strip() and l.strip() != '>'], p.room()))
    else:
        log('fetch_gear: no way to %s (in %s)' % (STORAGE, p.room()))
    if p.room() != HOME:
        go_to(p, HOME, allow=(SCHOOL_GATE,))    # the way back leads through the gate as well
    return ok


def change(p, want=900):
    """Coins for the buns at 安记钱庄 (乔阴县: `convert` is the room's own action, std/room/bank.c; one silver
    is a hundred coins).  A bun costs 15 coins and the body eats about six in an hour, so at the start of a
    session up to 900 are had and in the middle of one, when fewer than 45 are left, up to 600.  Never more
    than 999: X.money reads no 千.  False when the walk or the exchange did not work."""
    m = X.money(p)
    need = want - m['coin']
    n = min(m['silver'], -(-need // 100))
    if need <= 0 or n < 1:
        return need <= 0
    if not go_to(p, BANK):
        log('change: no way to %s (in %s)' % (BANK, p.room()))
        return False
    t = X.ask(p, 'convert %d silver to coin' % n, 0.4, 2.0)
    ok = '换成' in t
    log('change: %d silver -> coin: %s' % (n, 'ok' if ok else t.strip()[-60:]))
    return ok


def abandon_ken(p, out):
    """柳家拳法 out of the skills begun (the plan needs the room): once."""
    if X.lv(skills(p), 'liuh-ken') >= 1:
        t = X.ask(p, 'abandon liuh-ken', 0.4, 2.0)
        out.extend(['', '> abandon liuh-ken', t.strip()])
        log('abandon liuh-ken -> %s' % t.strip()[-60:])


# ---- 柳淳风: the change of masters, and lessons at his ----------------------------------------------------

def refill(p, sk, st, want):
    """The inner strength up to `want` by the engine's storing rounds (`exert recover` while the 气 has room
    for it, then the 气 into 内力 by `exercise`: a round of 20 comes back as far more).  The engine's blocks
    leave the strength at 130 .. 260 (N_LOW, N_HIGH), which is right only in 城隍庙 (no_fight).  The figures
    afterwards.  Raises nothing: what could not be had is seen by the caller in the figures."""
    for _ in range(60):
        if not st.get('force') or st['force'][0] >= want or X.stopped():
            break
        F = X.lv(sk, 'force')
        lines = engine_plan(st['kee'][0], st['force'][0], st['kee'][1], st['force'][1], (F // 2 + X.lv(sk, art_now())) // 3 + 10,
                            F + con_at(F), 300, 200, False, fit_for_exercise(st))[0]
        if not lines:
            if not fit_for_exercise(st) and st['force'][0] >= 20:
                fit_for_engine(p, st, 'refill')   # 精 or 神 low: healed from the strength there is
            else:
                time.sleep(6)                   # no 气 to spare, or nothing to heal with: a tick of heal_up
            st = hp(p)
            continue
        t, complete, _ = engine_send(p, lines)
        fresh = read_hp(t)
        if 'kee' in fresh and 'force' in fresh:
            st = dict(st, **fresh)
        if not complete:
            break
    return hp(p)


def top_up(p, sk, st, want=FORCE_SAFE * 4):
    """The strength back up after an engine's block: home first when the body is elsewhere (the strength is
    low only there where nobody can be set upon).  False when home was not reached."""
    if not st.get('force') or st['force'][0] >= want or st['force'][1] < FORCE_SAFE:
        return True
    if p.room() != HOME and not go_to(p, HOME):
        return False
    st = fit_for_engine(p, st, 'top up')
    if st is not None:
        refill(p, sk, st, want)
    return True


def go_back(p):
    """Out of the school, home: the hall is a valid startroom, and nothing of this trainer may leave the copy
    there (a `save` would make the next login begin in it).  The 竹剑 is put away.  False when home was not reached."""
    X.ask(p, 'unwield sword', 0.3, 1.0)
    if p.room() == HOME:
        return True
    ok = go_to(p, HOME, allow=(SCHOOL_GATE,))
    if not ok:
        log('go_back: %s not reached (in %s)' % (HOME, p.room()))
    return ok


def joined(p):
    """Whether 柳淳风 is the copy's master (`score`: 你的师父是柳淳风)."""
    return '你的师父是柳淳风' in X.ask(p, 'score', 0.4, 2.0)


def join_school(p, sk, st, c, out):
    """The change of masters (the user, 2026-12-22 07:4x): `apprentice master swordsman` in 淳风武馆大厅.
    柳淳风 takes a pupil with a 胆识 and a 身法 of 20 at least (daemon/class/swordsman/master.c
    attempt_apprentice), and the game counts 杀气 / 50 into the 胆识: the copy has 18 and 749, so 32 - and
    answers at once with `recruit`.  The game then writes 评价 0 and 叛师 +1 (cmds/std/apprentice.c: one who
    has a master changes families), and recruits: nothing else of the copy changes (feature/apprentice.c).
    From home, with water, food and the strength up (the hall is not a no_fight room).  Returns 'joined',
    'join refused' (he would not have the copy: its 胆识 - the one case in which the user allowed the save to
    be edited), 'unfit', 'lost'."""
    if p.room() != HOME and not go_to(p, HOME):
        return 'lost'
    st = X.upkeep(p, st, c, HOME)
    if joined(p):
        return 'joined'
    if not top_up(p, sk, st):
        return 'lost'
    if hp(p)['force'][0] < FORCE_SAFE:
        return 'unfit'
    if not go_to(p, HALL, allow=MASTER2['allow']):
        return 'lost'
    r = 'lost'
    try:
        if MASTER2['name'] not in X.ask(p, 'look', 0.3, 2.0):
            log('join: %s is not in the hall' % MASTER2['name'])
        else:
            t = X.ask(p, 'apprentice ' + MASTER2['id'], 0.5, 3.0)
            out.extend(['', '> apprentice %s' % MASTER2['id'], t.strip()])
            r = 'joined' if ('恭喜您成为' in t or joined(p)) else ('join refused' if '资质似乎不宜' in t else 'lost')
            log('join: %s - %s' % (r, t.strip()[-200:].replace('\n', ' / ')))
            X.event('join', '%s: %s' % (r, t.strip()[-300:].replace('\n', ' / ')))
    finally:
        if not go_back(p):
            r = 'lost'
    return r


def fonxan_pending(sk):
    return X.lv(sk, 'fonxansword') < 130 and 'lesson:fonxansword' not in S.get('refused', [])


def school_visit(p, sk, st, c, out, skill, cap, minutes):
    """One visit to 柳淳风 for lessons: from home, with water, food and the strength up, and back home at the
    end whatever happened (go_back).  封山剑法 is learnt with 封山内功 mapped and a sword in hand
    (daemon/skill/fonxansword.c valid_learn): the art is mapped at home for the while - every `enable force`
    sets the strength back to zero (cmds/std/enable.c), so it is filled anew: the strength's maximum to what
    封山内功 allows (9,480), refill - and 伏蛟功 is mapped again when 封山剑法 is done.  What study_block
    answers, or 'lost' / 'unfit'."""
    if p.room() != HOME and not go_to(p, HOME):
        return 'lost'
    st = X.upkeep(p, st, c, HOME)
    if skill == 'fonxansword' and T.S.get('force_map') != 'fonxanforce' and not map_art(p, sk, 'fonxanforce'):
        return 'lost'
    st = hp(p)
    if st['force'][1] < force_cap(sk):
        exercise_block(p, sk, st, c, out, K['block_min'])
        st = hp(p)
    if not top_up(p, sk, st):
        return 'lost'
    if hp(p)['force'][0] < FORCE_SAFE:
        return 'unfit'
    r = 'lost'
    try:
        if not go_to(p, HALL, allow=MASTER2['allow']):
            log('school: %s not reached' % HALL)
        elif MASTER2['name'] not in X.ask(p, 'look', 0.3, 2.0):
            log('school: %s is not in the hall' % MASTER2['name'])
        else:
            if skill == 'fonxansword':
                X.ask(p, 'wield sword', 0.3, 1.5)     # learnt with a sword in hand
            r = study_block(p, sk, st, c, out, skill, cap, 'learn', HALL, minutes, MASTER2)
    finally:
        back = go_back(p)
        if skill == 'fonxansword' and not fonxan_pending(skills(p)) and T.S.get('force_map') == 'fonxanforce':
            map_art(p, sk, C.ART)                     # 伏蛟功 again (at home): the strength starts over - top_up follows
    return r if back else 'lost'


# ---- lessons and self-study ------------------------------------------------------------------------------

def heal_gin(sk):
    """精 from one `exert regenerate`: 20 内力 for (基本内功 / 2 + the inner art mapped) / 3 + 10 (d/force/regenerate.c):
    434 with 伏蛟功 at 855, 166 with 封山内功 at 40."""
    return (X.lv(sk, 'force') // 2 + X.lv(sk, art_now())) // 3 + 10


def lesson_lines(sk, st, skill, command, teacher=C.TEACHER):
    """`learn` (or `selflearn`) lines with `exert regenerate` between them, as many as the 精, the 内力 and
    the potential allow: a lesson takes 12 精 (24 for the first of a skill: learn.c; selflearn 300 / 悟性).
    Never more than 24 identical lines in a row (feature/alias.c: the 31st makes the game quit us)."""
    g, f, eff, pot = st['gin'][0], st['force'][0], st['gin'][1], st['pot'][0]
    cost = (24 if X.lv(sk, skill) == 0 else 12) if command == 'learn' else 300 // 24
    if skill in PRACTISED and X.lv(sk, skill) == 0 and command == 'learn':
        return ['learn %s from %s' % (skill, teacher)]   # begun with ONE lesson: its levels come by practice
    lines, run = [], 0
    while len(lines) < 150 and pot > 0:
        if g > cost:
            if run >= 24:
                lines.append('hp')
                run = 0
            lines.append('%s %s%s' % (command, skill, ' from ' + teacher if command == 'learn' else ''))
            run += 1
            g -= cost
            pot -= 1
            cost = 12 if command == 'learn' else 300 // 24
        elif f >= 20:
            lines.append('exert regenerate')
            f -= 20
            g = min(g + heal_gin(sk), eff)
            run = 0
        else:
            break
    return lines


REFUSED = ('不愿意教你', '太客气', '怎麽敢当', '没有办法学习', '必须找别人学', '极限', '不是十分信任', '都教了', '只能教你这些')


def study_block(p, sk, st, c, out, skill, cap, command, where, minutes, who=None):
    """The potential into `skill` by `learn` (at 陆得财's or at 柳淳风's) or `selflearn` (at 南门广场): a batch
    of lines, then the wait for 精 or 内力 to come back while potential is left.  Returns 'done' (the level is
    reached), 'pot' (nothing unspent left), 'time', 'stop', 'lost' (the place or the master was not there),
    'refused', 'upkeep' (at 柳淳风's: little water or food left - the visit ends, the things are had at home)."""
    who = who or MASTER1
    if p.room() != where and not go_to(p, where, allow=who['allow']):
        return 'lost'
    if command == 'learn' and who['name'] not in T.say(p, 'look', 0.3, 1.5):
        # the look's own answer only: X.ask adds what is left in the event buffer, and on 2026-12-22 08:18
        # that held the listing of 山脚小路, where 陆得财 was seen wandering - so he was taken for present
        log('lessons: %s is not in %s' % (who['name'], where))
        return 'lost'
    t_end = time.time() + minutes * 60
    if SESSION_END:
        t_end = min(t_end, SESSION_END - 150)
    pot0, n0, result, t, refused = st['pot'][0], (S['lessons'] if command == 'learn' else S['selflearn']), 'time', '', ''
    empty, last = 0, [0.0]                     # batches in a row that taught nothing; when upkeep last ran
    while time.time() < t_end and not X.stopped():
        if who is MASTER2:
            # no walks from the hall: the way back is through the school's gate, which tx_run's walks do not
            # take - so what is carried is what there is (two bags of water, buns), and with little of either
            # left the visit ends
            st = hp(p)
            if st.get('water') and st['water'][0] < 60:
                txlib.drink(p)
                st = hp(p)
            if st.get('food') and st['food'][0] < 30:
                X.ask(p, 'eat dumpling', 0.2, 1.0)
                st = hp(p)
            if (st.get('water') and st['water'][0] < 20) or (st.get('food') and st['food'][0] < 10):
                result = 'upkeep'
                break
        else:
            st = upkeep(p, hp(p), c, last)
        sk = skills(p)
        if X.lv(sk, skill) >= cap:
            result = 'done'
            break
        if st['pot'][0] < 1:
            result = 'pot'
            break
        lines = lesson_lines(sk, st, skill, command, who['id'])
        if not any(l.startswith(command) for l in lines):
            time.sleep(9)                       # 精 and 内力 both spent: they come back by themselves
            continue
        t = burst(p, lines)
        n = t.count('有些心得')
        if n:
            S['progress_t'] = time.time()
        if '向谁求教' in t:
            # the master left between the look and the batch (陆得财 wanders: chat_msg random_move, 30 % a
            # heartbeat - 2026-12-22 08:18): not a refusal of the skill, only nobody to teach
            result = 'lost'
            break
        if command == 'learn':
            S['lessons'] += n
        else:
            S['selflearn'] += n
        bad = [w for w in REFUSED if w in t]
        empty = empty + 1 if n == 0 else 0
        if bad or ('无法领会' in t and n == 0) or empty >= 2:
            # a refusal, or the experience does not allow the level (learn.c: 无法领会; selflearn.c: 一无所获),
            # or twice nothing taught: not asked for again until somebody has read the game's words
            refused = t.strip()[-300:]
            break
    st = hp(p)
    sk = skills(p)
    got = (S['lessons'] if command == 'learn' else S['selflearn']) - n0
    if out is not None:
        out.extend(['', '【%s：%s %s，目标 %d；潜能 %d → %d，精 %d，内力 %d/%d】' % (
            where, command, skill, cap, pot0, st['pot'][0], st['gin'][0], st['force'][0], st['force'][1]),
            t.strip()[-500:]])
    X.event(command, '%s -> %d: %d lessons for %d potential, 精 %d, 内力 %d/%d, exp %d (%s%s)' % (
        skill, X.lv(sk, skill), got, pot0 - st['pot'][0], st['gin'][0], st['force'][0], st['force'][1],
        st['exp'][0], result, ('; refused: ' + refused.replace('\n', ' / ')[:200]) if refused else ''))
    if refused:
        key = ('lesson:' if command == 'learn' else 'self:') + skill
        if n == 0 and ('无法领会' in t or '一无所获' in t):
            # the experience does not allow the level (learn.c, selflearn.c): asked for again once it has grown
            S.setdefault('capped', {})[skill] = cap_level(st)
        else:
            # refused for another reason, or twice nothing taught: not asked for again until somebody has read
            # the game's words
            if key not in S.setdefault('refused', []):
                S['refused'].append(key)
            S['done'].append(key)
        log('%s %s refused: %s' % (command, skill, refused.replace('\n', ' / ')[:300]))
        result = 'refused'
    save()
    return result


# ---- practice -------------------------------------------------------------------------------------------

# ---- the engine ----------------------------------------------------------------------------------------

N_LOW, N_HIGH = 130, 260        # the inner strength is kept between the two while the engine runs (its maximum: 350)


MAX_RUN = 10        # equal lines in a row at most: the game sends a player off after 31 (feature/alias.c process_input)


def engine_plan(k, n, kmax, nmax, gain, num, den, count, spend, fit=True, cost=(30, 10), line='practice force'):
    """At most `count` lines for a body with 气 k (of kmax) and 内力 n; the figures they leave; and whether
    it is spending (kept between the calls).  What every line does is what the game's code does:
    `practice force` 30 气 and 10 内力 (daemon/skill/serpentforce.c), `practice unarmed` with 辣手拳 mapped
    25 气 and 3 内力 (spicyclaw.c), `exert recover` 20 内力 for `gain` 气 cut off at the full bar
    (d/force/recover.c), `exercise t` t 气 for t x num / den of 内力 (cmds/std/exercise.c).
    Two phases by the 内力.  Storing: `exert recover` while the 气 has room for a whole heal, then the 气
    goes into 内力 by one `exercise` - a round of 20 内力 comes back as more, the loop (gain x num / den > 20).
    Spending, from N_HIGH down to N_LOW: `practice force` while there is 气 for it, a recover when there is not.
    What is below N_LOW is never spent, so a late tick of heal_up cannot leave the body empty.
    Never more than MAX_RUN equal lines in a row: the game counts them and sends a player off after 31
    (feature/alias.c), so an `hp` - it prints the figures and changes nothing - is put in whenever a run would
    grow longer.  Until 2026-12-22 03:36 this was left to the lines alternating by themselves; with the 气
    grown past 960 the first run of practices was longer than 31, and the game sent the copy off four times
    (侮天鬼王: "你是机器人!!!"), each time dropping its water bag and coat on the floor of 南门广场."""
    lines, run, last = [], 0, None

    def put(x):
        nonlocal run, last
        if x == last:
            run += 1
            if run > MAX_RUN:
                lines.append('hp')
                run = 1
        else:
            run = 1
        last = x
        lines.append(x)

    while len(lines) < count:
        spend = n >= N_HIGH or (spend and n > N_LOW)
        if spend:
            if k >= cost[0] and n >= cost[1]:
                put(line)
                k, n = k - cost[0], n - cost[1]
                continue
            if n - 20 > N_LOW:
                put('exert recover')
                k, n = min(k + gain, kmax), n - 20
                continue
        if n >= 20 and k + gain <= kmax:
            put('exert recover')
            k, n = k + gain, n - 20
            continue
        if fit and k >= 10:
            take = min(k - 7, int((2 * nmax - 20 - n) * den / num))      # above twice the maximum exercise.c throws the rest away
            if take >= 10:
                put('exercise %d' % take)
                k, n = k - take, n + take * num // den
                continue
        break
    return lines, k, n, spend


PROMPT = re.compile(r'(?:\n|[\ue000-\uf8ff]n)> ')   # the game's prompt.  The message of exercise.c by which the game
# says that the strength's maximum is at its limit is cut in two inside the mudlib (a line break within the
# string, and "\\n" without its backslash), so the prompt after it follows an n: 2026-12-21 20:45 and 20:48.


def engine_send(p, lines, limit=60.0):
    """The lines and one `hp`, in a single write.  (The answer; whether every prompt came back; how long the
    game took.)  The game prints a prompt after every line, so the answer is complete when they have all
    come back - and it is taken as complete when the game has been silent for a moment with at most one
    prompt missing.  Only the text that arrived since the last look is searched: with the whole answer
    searched again and again the client, not the game, was the slow one (2026-12-21 21:05: python at
    100 % of a core, the game at 8 %).  The lines themselves do not go through the event buffer.  What has
    been read is let go of after every batch (drop_text): the client's one growing string was the slower part.
    Raises when the connection is gone."""
    p.c.consume()
    need, seen, end, quiet, off, tail = len(lines) + 1, 0, time.time() + limit, 0.0, len(p.c.text), ''
    t0 = time.time()
    try:
        p.c.sock.sendall(('\n'.join(lines + ['hp']) + '\n').encode('utf-8'))
    except OSError:
        raise ConnectionError('send failed')
    while True:
        n = len(p.c.text)
        if n > off:
            u = tail + strip_ansi(p.c.text[off:n])      # the tail of what was counted: a prompt may be cut in two
            c = sum(1 for m in PROMPT.finditer(u) if m.end() > len(tail))
            off, tail = n, u[-4:]
            if c:
                seen, quiet = seen + c, 0.0
        if seen >= need or p.c.closed or time.time() >= end:
            break
        if not p.c._pump():
            time.sleep(0.001)
            quiet += 0.003                # _pump waited for the socket before it came back empty
            if seen >= need - 1 and quiet >= K['engine_quiet']:
                break
    t = p.c.unread()
    p.c.consume()
    X.EV.check()
    X.EV.take()
    p.scan(t)
    drop_text(p)
    if p.c.closed:
        raise ConnectionError('closed')
    return t, seen >= need - 1, time.time() - t0


def drop_text(p):
    """What the client has received so far is let go of.  MudClient keeps the whole text of the session in one
    string and appends to it (mudclient.py), which is cheap while it is small: with the engine's millions of
    lines it was not (2026-12-21 21:17 .. 21:24: 4,032,000 lines took 450 s of the game's time, python at 100 %
    of a core and the game at 9 %, slower every minute; tools/client_bench.py replays it: 0.3 MB a second once
    16 MB had gathered).  Everything pumped has been read by now - the answer, the event buffer, scan - and
    Events keeps a place in the same text (seen), so that is put back to the start with it."""
    p.c.text, p.c.pos = '', 0
    if X.EV.c is p.c:
        X.EV.seen = 0


def read_hp(t):
    """The figures of an `hp` block that is already in `t` (txlib.hp's reading, without the command)."""
    st = {}
    for key, rx in HP_RE.items():
        ms = rx.findall(t)
        if ms:
            m = ms[-1]
            vals = tuple(int(x) for x in (m if isinstance(m, tuple) else (m,)))
            if key in ('gin', 'kee', 'sen'):
                st[key] = (vals[0], vals[1], vals[0] * 100 // vals[1] if vals[1] else 0, vals[2])
            else:
                st[key] = vals
    return st


def engine_practice(p, sk, st, c, out, art=None):
    """An art by `practice` up to the level of its base skill, as fast as the game takes the lines: 伏蛟功
    up to 基本内功 (30 气 and 10 内力 for 基本内功 / 5 + 1 points, where there is water), or 辣手拳 up to
    基本拳脚 (25 气 and 3 内力 for 基本拳脚 / 5 + 1 points, bare-handed; the art is mapped for the block
    only - mapped it raises the bare attack power, and the old man pays only to the weaker attacker).
    The user's remark of 2026-12-21: “既然正循环了，那些可以practice 的技能应该是瞬间到顶？” - right:
    once a round of 内力 comes back with more than it set out with, what limits practice is no longer how
    fast the body recovers but how fast commands can be sent, and the game works a batch of lines off in
    milliseconds (tools/copy_engine_probe.py: 1,000 lines in 36 .. 65 ms, nothing refused).  A level L
    needs L squared points: 伏蛟功 98 -> 100 was 645 practices, a tenth of a second of the game; the block
    that waited for heal_up (the 内力 left full) had made five practices a minute.
    Returns 'done', 'time' (the safety limit), 'unfit' (精 or 神 too low for `exercise` and no 内力 to heal
    them), 'empty' (nothing left to run on), 'lost'."""
    art = art or C.ART
    if art == STEPS:
        # 倒乱七星步 needs no water (chaos-steps.c practice_skill: 30 气 and 3 内力) and is mapped on 轻功 for
        # good - that is what it is for: with it mapped the dodge level is 轻功 / 2 + the art.  Practised at home,
        # the one room where the engine's low inner strength is harmless (no_fight)
        if p.room() != HOME and not go_to(p, HOME):
            return 'lost'
        if 'Ok' not in X.ask(p, 'enable dodge ' + art, 0.3, 1.5):
            log('engine: %s cannot be mapped on dodge' % art)
            return 'lost'
    elif art == BLADE_ART:
        # 春风快刀 is practised with a blade in hand (spring-blade.c practice_skill: 40 气, no 内力, no water): at home,
        # with the 鬼头刀 of a bandit of 卧龙岗 (tools/copy_blade.py), put away afterwards - the old man pays only to
        # bare hands, and the copy fences with the 竹剑
        if p.room() != HOME and not go_to(p, HOME):
            return 'lost'
        if 'Ok' not in X.ask(p, 'enable blade ' + art, 0.3, 1.5):
            log('engine: %s cannot be mapped on blade' % art)
            return 'lost'
        X.ask(p, 'wield blade', 0.3, 1.5)
    elif p.room() != WATER_ROOM and not go_to(p, WATER_ROOM):
        return 'lost'                           # 伏蛟功 is practised where there is water (serpentforce.c)
    if art == 'spicyclaw':
        T.bare_stance(p)                        # bare hands: spicyclaw.c valid_learn
        if 'Ok' not in X.ask(p, 'enable unarmed ' + art, 0.3, 1.5):
            log('engine: %s cannot be mapped on unarmed' % art)
            return 'lost'
    elif art not in (STEPS, BLADE_ART) and not T.map_force(p, sk):
        return 'lost'
    try:
        return engine_run(p, sk, st, art, c)
    finally:
        if art == 'spicyclaw':
            X.ask(p, 'enable unarmed none', 0.3, 1.5)   # never mapped outside the block
        if art == BLADE_ART:
            X.ask(p, 'unwield blade', 0.3, 1.5)


def engine_run(p, sk, st, art, target=None):
    """The loop of engine_practice for one art: batches planned line by line (engine_plan), sent in one
    write (engine_send), then the figures taken from the game anew."""
    base = {'spicyclaw': 'unarmed', STEPS: 'dodge', BLADE_ART: 'blade'}.get(art, 'force')   # what the art follows
    cost = {  # what one practice takes (the art's practice_skill)
        'spicyclaw': (25, 3), STEPS: (30, 3), BLADE_ART: (40, 0)}.get(art, (30, 10))
    points = X.lv(sk, base) // 5 + 1            # what one practice gives (cmds/std/practice.c)
    st = fit_for_engine(p, st, 'practice')
    if st is None:
        return 'unfit'
    log_off(p)
    try:
        return engine_batches(p, sk, st, art, base, cost, points, 'practice ' + base, target)
    finally:
        log_on(p)


def engine_batches(p, sk, st, art, base, cost, points, line, target=None):
    F = X.lv(sk, 'force')
    t_start, n0, sent, busy, ups_all, waited = time.time(), S['practices'], 0, 0.0, 0, 0
    result, spend = 'done', st['force'][0] >= N_HIGH
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    num, den = F + con_at(F), 300
    limit = X.lv(sk, base) if base == 'force' else min(X.lv(sk, base), cap_level(st))   # what the game allows
    if isinstance(target, int):                   # and what the plan asks for (a test passes other things here)
        limit = min(limit, target)
    a = X.lv(sk, art)
    while a < limit and not X.stopped():
        need = sum(l * l for l in range(a + 1, limit + 1)) - sk[art][1]
        if need <= 0:
            # The points in hand are more than the next level asks: practice gives points but no level while the art
            # is at its base skill's level (cmds/std/practice.c: the soft flag), so they pile up - 2026-12-22 09:19 ..
            # 11:45 辣手拳 46 held 4,360 points against 47 squared when 基本拳脚 rose to 47, the count came out
            # negative, no line was sent, and the trainer marked time for two hours and a half.  One small batch:
            # the game raises the level at the first practice
            count = 60
        else:
            count = min(K['engine_batch'], need // points * 12 + 60)
        gain = (F // 2 + X.lv(sk, art_now())) // 3 + 10   # the heal of one recover: by 基本内功 and the inner art mapped
        lines, km, nm, spend = engine_plan(k, n, kmax, nmax, gain, num, den, count, spend, fit_for_exercise(st), cost, line)
        if not lines:
            if waited >= 60:
                result = 'empty'
                break
            time.sleep(6)                       # a tick of heal_up (5 .. 14 s) brings 气 and 内力
            waited += 6
            st = hp(p)
            k, n = st['kee'][0], st['force'][0]
            continue
        waited = 0
        t, complete, took = engine_send(p, lines)
        fresh = read_hp(t)
        if 'kee' not in fresh or 'force' not in fresh:
            st = hp(p)
            fresh = st
        busy += took
        sent += len(lines)
        ups = t.count('「' + art + '」进步了')
        S['practices'] += t.count(art + '进步了！') - ups
        ups_all += ups
        a += ups
        st = dict(st, **fresh)
        k, n = fresh['kee'][0], fresh['force'][0]
        if time.time() - t_start > K['block_min'] * 60 or not complete:
            result = 'time' if complete else 'lost'
            break
    if ups_all:
        S['progress_t'] = time.time()
    st = hp(p)
    sk = skills(p)
    X.event('practice', '%s -> %d: %d practices in %.1f s of game time (%d lines), %d levels; 内力 %d/%d, '
                        '气 %d/%d, exp %d (%s)' % (art, X.lv(sk, art), S['practices'] - n0, busy, sent, ups_all,
                                                     st['force'][0], st['force'][1], st['kee'][0], st['kee'][1],
                                                     st['exp'][0], result))
    save()
    return result


# ---- the old, slow practice (封山剑法: it needs a sword) ------------------------------------------------

def practice_block(p, sk, st, c, out, minutes, art=None, until_gin=0):
    """伏蛟功 by `practice` at 南门广场 (water): 30 气 and 10 内力 for 基本内功 / 5 + 1 points, up to the level
    of 基本内功 (cmds/std/practice.c, daemon/skill/serpentforce.c).  With art='fonxansword': 封山剑法 with
    封山内功 mapped, 30 气 and 3 内力 for 基本剑法 / 5 + 1 points, up to 基本剑法.  The 气 that is spare goes
    into 内力 by `exercise` when there is none: the body's income is what heal_up gives, 5 + 内力 / 10 of 气
    and 基本内功 / 2 of 内力 a tick - about 8 practices of 伏蛟功 a minute at 基本内功 27.
    With until_gin (a share of the 精): over as soon as the 精 has come back that far.
    Returns 'done', 'gin', 'time', 'stop', 'lost'."""
    if art is None or art in PRACTISED:            # 伏蛟功, 辣手拳 and 倒乱七星步: the engine (the loop is closed)
        return engine_practice(p, sk, st, c, out, art)
    if p.room() != WATER_ROOM and not go_to(p, WATER_ROOM):
        return 'lost'
    art = art or C.ART
    if art == 'fonxansword':
        t = T.say(p, 'enable force fonxanforce', 0.3, 1.5)     # 封山剑法 asks for 封山内功: the strength starts over
        T.S['force_map'] = 'fonxanforce' if 'Ok' in t else None
    elif not T.map_force(p, sk):
        return 'lost'
    limit = X.lv(sk, 'force') if art == C.ART else X.lv(sk, 'sword')
    each = 10 if art == C.ART else 3
    t_end = time.time() + minutes * 60
    if SESSION_END:
        t_end = min(t_end, SESSION_END - 150)
    n0, ex0, result, last = S['practices'], 0, 'time', [0.0]
    try:
        while time.time() < t_end and not X.stopped():
            st = upkeep(p, hp(p), c, last)
            sk = skills(p)
            if X.lv(sk, art) >= limit:
                result = 'done'
                break
            if until_gin and st['gin'][2] >= until_gin * 100:
                result = 'gin'
                break
            kee, force = st['kee'][0], st['force'][0]
            n = min((kee - max(50, K['keep_kee'] * st['kee'][1] // 100)) // 30, force // each, 20)
            if n >= 1:
                t = burst(p, ['practice %s' % ('force' if art == C.ART else 'sword')] * n)
                S['practices'] += t.count('进步了')
                S['progress_t'] = time.time()
            elif kee >= 120 and force < st['force'][1] and fit_for_exercise(st):
                t = burst(p, ['exercise %d' % min(kee - 60, 205)])
                ex0 += '你坐下来' in t
            else:
                time.sleep(8)
    finally:
        if art == 'fonxansword':
            T.S['force_map'] = None
            T.map_force(p, skills(p))
    st = hp(p)
    sk = skills(p)
    X.event('practice', '%s -> %d: %d practices, %d exercises; 内力 %d/%d, 气 %d/%d, exp %d (%s)' % (
        art, X.lv(sk, art), S['practices'] - n0, ex0, st['force'][0], st['force'][1], st['kee'][0], st['kee'][1],
        st['exp'][0], result))
    save()
    return result


def upkeep(p, st, c, last):
    """Water and food inside the long blocks (tx_run.upkeep runs between the blocks only): on 2026-12-21
    08:28 the body went through a whole practice of twelve minutes with the water at zero, and without water
    nothing grows back (heal_up).  Every fifty seconds; the state is read anew then."""
    if time.time() - last[0] >= 50:
        st = X.upkeep(p, st, c, p.room())
        last[0] = time.time()
    return st


def fit_for_exercise(st):
    """exercise.c refuses with 精 or 神 under 70 % of their bars ("精力不够" / "精神状况太差")."""
    return st['gin'][2] >= 70 and st['sen'][2] >= 70


# ---- the engine's raw log -------------------------------------------------------------------------------
# The session's raw log (every line the game sends) is not written while the engine runs a long block: its
# lines are a hundred thousand equal answers, and a level of 基本内功 at 300 costs forty million of them.
# What the block did is in the event log (lines, levels, seconds of the game).

def log_off(p):
    if os.environ.get('COPY_ENGINE_LOG'):        # a test: keep the raw log (2026-12-21 20:5x)
        return
    if p.c.log:
        p.c.log.flush()
        p.c.log.close()
        p.c.log = None


def log_on(p):
    if os.environ.get('COPY_ENGINE_LOG'):
        return
    if not p.c.log:
        p.c.log = open(p.session_log, 'a', encoding='utf-8')
        p.c.log.write('\n[%s: the engine ran meanwhile; its lines are not logged here]\n' % now())


def fit_for_engine(p, st, what):
    """精 and 神 at 72 % at least for `exercise` (exercise.c refuses below 70): by `exert regenerate` and
    `exert refresh` while there is 内力.  The figures afterwards; None when it did not work."""
    for bar, cmd in (('gin', 'exert regenerate'), ('sen', 'exert refresh')):
        for _ in range(30):
            if st[bar][2] >= 72 or st['force'][0] < 20:
                break
            X.ask(p, cmd, 0.2, 1.0)
            st = hp(p)
    if not fit_for_exercise(st):
        X.event(what, 'not fit for the engine: 精 %d%% 神 %d%%, 内力 %d/%d' % (
            st['gin'][2], st['sen'][2], st['force'][0], st['force'][1]))
        return None
    return st


def force_block(p, sk, st, c, out):
    """基本内功 by `exert`, with the engine's storing rounds.  Every exert that succeeds gives the base
    inner skill one point in one case out of four (cmds/std/exert.c: an art whose own exert files do not
    exist falls through to /d/force/, as 伏蛟功 does - daemon/class/beggar/serpentforce/ is not there), and
    improve_skill has no cap by experience: only learn and selflearn have.  A round (five `exert recover`,
    one `exercise`) costs nothing and gains 内力 - the loop - so it gives 5 / 4 points: a level L takes about
    4.8 x L squared lines.  基本内功 100 -> 104 came with the 192,623 lines of the exercise test of
    2026-12-21 20:32.  The strength's maximum grows on the way (exercise.c); con_at: the 根骨 grows too.
    Up to force_target(st).  Returns 'done', 'time' (twenty minutes), 'unfit', 'empty', 'lost'."""
    t_start, sent, busy, waited = time.time(), 0, 0.0, 0
    target = force_target(st)
    st = fit_for_engine(p, st, 'force')
    if st is None:
        return 'unfit'
    F0, a = X.lv(sk, 'force'), X.lv(sk, art_now())
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    ups, result, touched = 0, 'done', False
    log_off(p)
    try:
        while F0 + ups < target and not X.stopped():
            F = F0 + ups
            gain, num, den = (F // 2 + a) // 3 + 10, F + con_at(F), 300
            top = (F + (F // 2 + a) // 5) * 10            # exercise.c's cap of the maximum at this level
            lines, km, nm, nm_max = [], k, n, nmax
            while len(lines) < K['engine_batch']:
                if nm >= 20 and km + gain <= kmax:
                    lines.append('exert recover')
                    km, nm = km + gain, nm - 20
                elif km >= 10:
                    lines.append('exercise %d' % (km - 7))
                    km, nm = 7, nm + (km - 7) * num // den
                    if nm > 2 * nm_max:                    # above twice the maximum the game sets it back
                        if nm_max < top:
                            nm_max += 1
                        nm = nm_max
                else:
                    break
            if not lines:
                if waited >= 60:
                    result = 'empty'
                    break
                time.sleep(6)                       # a tick of heal_up brings 气 and 内力
                waited += 6
                st = hp(p)
                k, n = st['kee'][0], st['force'][0]
                continue
            waited, touched = 0, True
            t, complete, took = engine_send(p, lines)
            fresh = read_hp(t)
            if 'kee' in fresh and 'force' in fresh:
                st = dict(st, **fresh)
                k, n, nmax = fresh['kee'][0], fresh['force'][0], fresh['force'][1]
            busy += took
            sent += len(lines)
            ups += t.count('「force」进步了')
            if ups:
                S['progress_t'] = time.time()
            if not complete or time.time() - t_start > 20 * 60:
                result = 'time' if complete else 'lost'
                break
    finally:
        log_on(p)
    st = hp(p)
    sk = skills(p)
    X.event('force', '基本内功 %d -> %d by exert: %d lines in %.1f s of game time, %d levels; 内力 %d/%d, 气 %d/%d (%s)' % (
        F0, X.lv(sk, 'force'), sent, busy, ups, st['force'][0], st['force'][1], st['kee'][0], st['kee'][1], result))
    if result == 'time' and not ups and target > X.lv(sk, 'force'):
        # a whole block of twenty minutes without one level (never seen: at 300 a level is 18 s, at 1000 90 s):
        # the game does not go on here.  The target is let down to what is reached (force_target), or every
        # turn would run another such block, and the user is told.
        S['force_stuck'] = X.lv(sk, 'force')
        X.event('milestone', 'force stops at %d: %d lines in a whole block and not one level (target %d)' % (
            S['force_stuck'], sent, target))
        bark('副本：基本内功停在 %d' % S['force_stuck'], '顾星尘二 基本内功 %d：运功整整一块（%d 行）没有再涨一级，目标 %d 到不了；'
             '训练按现在的等级接着走，要查一查游戏为什么不再涨。经验 %d' % (S['force_stuck'], sent, target, st['exp'][0]))
    save()
    return result if touched or X.lv(sk, 'force') >= target else 'empty'


def exercise_block(p, sk, st, c, out, minutes):
    """The inner strength's maximum by `exercise`: it grows by one whenever the strength is above twice it
    (cmds/std/exercise.c).  By the engine - the storing rounds of the loop without the spending: 20 内力
    are more 气 by `exert recover` than they cost in the 内力 the 气 gives back by `exercise`, and the
    exercise that carries the strength over twice the maximum makes the maximum grow (the game then sets
    the strength back to the new maximum).  With 基本内功 and 伏蛟功 at 100 a round gains 20 (5 recovers,
    one exercise): from 350 to 1,300 took 192,623 lines, 4.2 s of the game (2026-12-21 20:32), where the
    block that waited for heal_up grew it by one in several minutes.  On the way every exert trains
    基本内功 a little (force_block).  Returns 'exercise N', 'unfit', 'lost'."""
    top0 = st['force'][1]
    st = fit_for_engine(p, st, 'exercise')
    if st is None:
        return 'unfit'
    F, a = X.lv(sk, 'force'), X.lv(sk, art_now())
    log_off(p)
    try:
        grown, sent, busy, result = exercise_batches(p, st, F, a, force_cap(sk))
    finally:
        log_on(p)
    st = hp(p)
    if st['force'][1] > top0:
        S['progress_t'] = time.time()
    X.event('exercise', '内力 %d/%d (was %d/%d): the maximum grew %d in %.1f s of game time (%d lines); '
                        '气 %d/%d%s' % (st['force'][0], st['force'][1], st['force'][0], top0, grown, busy, sent,
                                        st['kee'][0], st['kee'][1], result))
    save()
    return 'lost' if 'did not come' in result else 'exercise %d' % grown


def exercise_batches(p, st, F, a, cap):
    """exercise_block's loop, with the raw log off: (how much the maximum grew, lines, seconds of the game,
    a note).  The figures are taken from the game anew after every batch."""
    t_start, sent, busy, grown, waited, result = time.time(), 0, 0.0, 0, 0, ''
    num, den = F + con_at(F), 300
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    while nmax < cap and not X.stopped():
        gain, lines, km, nm, nm_max = (F // 2 + a) // 3 + 10, [], k, n, nmax
        while len(lines) < K['engine_batch'] and nm_max < cap:
            if nm >= 20 and km + gain <= kmax:
                lines.append('exert recover')
                km, nm = km + gain, nm - 20
            elif km >= 10:
                lines.append('exercise %d' % (km - 7))
                km, nm = 7, nm + (km - 7) * num // den
                if nm > 2 * nm_max:
                    nm_max += 1
                    nm = nm_max
            else:
                break
        if not lines:
            if waited >= 60:
                result = ' (nothing left to run on)'
                break
            time.sleep(6)                       # a tick of heal_up brings 气 and 内力
            waited += 6
            st = hp(p)
            k, n = st['kee'][0], st['force'][0]
            continue
        waited = 0
        t, complete, took = engine_send(p, lines)
        fresh = read_hp(t)
        if 'kee' in fresh and 'force' in fresh:
            k, n, nmax = fresh['kee'][0], fresh['force'][0], fresh['force'][1]
        busy += took
        sent += len(lines)
        grown += t.count('内力增强了')
        if '瓶颈' in t:
            result = ' (the game speaks of a limit)'
            break
        if not complete or time.time() - t_start > 20 * 60:
            result = '' if complete else ' (the answer did not come)'
            break
    return grown, sent, busy, result


# ---- reading ------------------------------------------------------------------------------------------

def literate_block(p, sk, st, c, out):
    """读书识字 begun with one lesson - done on 2026-12-21 21:11:55 for the hermits' books, which then proved
    unreachable (below).  魏无极 at 书院 teaches it to whoever gave him five silver (d/snow/npc/teacher.c
    accept_object sets marks/魏无极; recognize_apprentice lets learn.c by); a lesson is 1 potential and some
    精 (learn.c).  It is the plan's 14th begun skill (灵性 13): 偷窃 is left for the very end.  Not on the
    plan's way any more (next_goal does not ask for it); kept for what it recorded.
    Returns 'done', 'pot', 'lost'."""
    if X.lv(sk, 'literate') >= 1:
        return 'done'
    if st['pot'][0] < 1:
        return 'pot'
    if p.room() != SCHOOL and not go_to(p, SCHOOL):
        return 'lost'
    if '魏无极' not in X.ask(p, 'look', 0.3, 1.5):
        log('literate: 魏无极 is not in %s' % SCHOOL)
        return 'lost'
    if not T.S.get('teacher_paid'):
        t = X.ask(p, 'give 5 silver to teacher', 0.4, 2.0)
        if '从今天起' not in t:
            log('literate: the teacher did not take the silver: %s' % t.strip()[-90:])
            return 'lost'
        T.S['teacher_paid'] = True
        T.save_state()
    t = X.ask(p, 'learn literate from teacher', 0.4, 2.0)
    sk = skills(p)
    X.event('literate', '%s (%s)' % ('begun with one lesson of 魏无极, five silver' if X.lv(sk, 'literate') >= 1
                                     else 'NOT begun', t.strip()[-100:].replace('\n', ' ')))
    if X.lv(sk, 'literate') >= 1:
        S['lessons'] += 1
    return 'done' if X.lv(sk, 'literate') >= 1 else 'lost'


# The hermits' books cannot be had (2026-12-21 21:13).  d/choyin/club.c (草堂) has 拳谱 and 轻功 books for
# `study` (free: 神 only), but the hall is sealed: its own gate is written on its WEST exit (towards 庭院),
# so the gate at 竹林 (westdown of 青石峪) has no door to open on the far side - "open door" is answered
# "这个方向没有门" - and 庭院 has no other entrance.  The mudlib is not touched.  读书识字 was begun for
# those books (literate_block) and stays as the 14th skill; 偷窃 is the 15th, at the very end.


# ---- the old man ----------------------------------------------------------------------------------------

def pot_window(sk, st, c):
    """Whether a stretch with the old man is on now: tx_run.pot_open, and the copy's rhythm - not while
    a pause is on (a look found the worn copy still there), and at most pot_stretch_max stretches."""
    t = time.time()
    if t < S['pause_t']:
        return False
    if S['stretches'] >= K['pot_stretch_max']:
        if t - S['absence_t'] >= K['pot_absence_min'] * 60:
            S['stretches'] = 0
            save()
        else:
            return False
    return X.pot_open(sk, st, c)


def old_man_state(p):
    """'old' (the copy that has been fought: accept_fight changed its name to 山药蛋(yam)), 'new' (made
    anew: the name it is created with, 在桐柏山中采药的 老者) or None (not in the room) - from the listing."""
    t = ANSI.sub('', X.ask(p, 'look', 0.3, 2.0))
    if '山药蛋(yam)' in t:
        return 'old'
    return 'new' if '采药的' in t else None


def wait_fresh(p, seconds):
    """In his room until the old man is there (the room's reset makes him anew or brings him home)."""
    t_end = time.time() + seconds
    while time.time() < t_end and not X.stopped():
        state = old_man_state(p)
        if state:
            return state
        time.sleep(12)
    return None


def retire_old_man(p):
    """With copy_cfg.json retire_by_kill (on since 2026-12-21 08:45: the user's word was “可以kill，这是游戏，
    请按常理判断”): the copy that pays too badly is sent away the game's own way.  `kill` makes his kill_ob (d/choyin/npc/oldman.c)
    play a scene in words only - to the player "你死了", the 鬼门关, "阳寿未尽 ... 你走吧" - and destruct him;
    nothing is done to the player (no die(), and 杀气 is added only when a victim dies, combatd.c).  His
    room's next reset makes him anew.  Returns 'gone', 'new' (he was another one already), 'absent' or 'failed'.
    `kill` also puts his id into OUR kill list (feature/attack.c kill_ob; nosave, cleared only by our own death or
    a new login): with it there, a later `fight` would wound him and no bout would end (combatd.c 373 and 432) -
    so a session that killed him ends at once and the next login starts clean (main: 'retired')."""
    room = X.POT_PARTNER['room']
    if p.room() != room and not go_to(p, room):
        return 'failed'
    state = old_man_state(p)
    if state is None:
        return 'absent'
    if state == 'new':
        return 'new'
    was, p.rushing = p.rushing, True
    try:
        X.ask(p, 'kill %s' % X.POT_PARTNER['id'], 0.5, 3.0)
        X.EV.drain(0.5, 3.0)            # the scene's "你死了。" is words: it must not reach tx_run.watch (Dead)
    finally:
        p.rushing = was
    p.alert = None
    result = 'gone' if old_man_state(p) is None else 'failed'
    log('retire: kill %s -> %s' % (X.POT_PARTNER['id'], result))
    return result


def farm(p, sk, st, c, out):
    """One stretch with 采药老者 (tx_run.pot_fight): bare-handed bouts, +1 potential a blow of ours that lands.
    Begun only with the 气 at fight_kee and the 精 at fight_gin_full of their bars (both filled from the
    inner strength first).  Returns what pot_fight says, 'not fit', 'fled', 'worn', 'not fresh' (the copy
    that was worn is still there: not fought, looked for again later) or 'retired'."""
    # A copy wears out as it is fought (its reset turns the potential our blows give it into attack, dodge
    # and damage alike: 07:04 17 of his blows landed, 07:15 12, 07:27 24, 07:39 52, 07:50 88) and is made
    # anew only after the room was a long while without a player - 25 minutes were not enough on 2026-12-21
    # 07:50 -> 08:15 (the listing still had 山药蛋(yam), and he landed 16 of 20 at once), 62 minutes were on
    # 12-12 and 12-13 (logs/xingchen/long.out).  So after a stretch that showed the copy worn the room is
    # looked into first, and he is not fought again before he is another one.
    away = (time.time() - S.get('absence_t', 0.0)) / 60.0
    state = old_man_state(p) if (p.room() == X.POT_PARTNER['room'] or go_to(p, X.POT_PARTNER['room'])) else None
    if S.get('worn'):
        if state is None:
            state = wait_fresh(p, K['renew_wait_min'] * 60)    # not at home: made anew or called back by a reset
        if state == 'old' and c.get('retire_by_kill') and retire_old_man(p) == 'gone':
            X.R['pot_spent_t'] = time.time() - (c['pot_spent_min'] - K['renew_min']) * 60
            S['retired'] = S.get('retired', 0) + 1
            X.event('pot', 'after %.0f minutes away the old man was still the copy that was worn: sent away by '
                             'kill, looked for in %d minutes' % (away, K['renew_min']))
            X.save_state()
            return 'retired'
        if state != 'new':
            S['pause_t'] = time.time() + K['renew_gap_min'] * 60
            X.event('pot', 'after %.0f minutes away the old man is %s - looked again in %d minutes' % (
                away, 'still the copy that was worn' if state == 'old' else 'not at home', K['renew_gap_min']))
            return 'not fresh'
        S['worn'] = False
        S['copy_paid'], S['unpaid'] = 0, 0
        X.event('pot', 'the old man is made anew after %.0f minutes away' % away)
    elif state == 'new' and (S.get('copy_paid', 0) or S.get('unpaid', 0)):
        X.event('pot', 'the old man was made anew meanwhile (%.0f min since the last stretch)' % away)
        S['copy_paid'], S['unpaid'] = 0, 0
    S['copy_fresh'] = state == 'new' or S.get('copy_fresh', False)
    # only a copy made anew may have to grow past us first (warming); it stays "the new one" until another
    # one is seen, for accept_fight renames a copy the moment it is first fought

    # The body flees when its 气, 精 or 神 is at a quarter or less (std/char.c heart_beat: env/wimpy), and a
    # landed blow pays only when random(精 % + 悟性) > 30 (combatd.c do_attack): 76 in 100 with the 精 whole,
    # 58 with half of it.  The lessons leave the 精 low and practice leaves the 气 low (05:01 and 05:41: one
    # blow, fled, the old man taken for "spent" - both my fault).  So before the first bout the 气 goes up
    # by `exert recover` and the 精 by `exert regenerate` - the strength is of no use in these bouts, and a
    # cast is three times as quick as the healing of heal_up (5 a tick); the strength comes back by
    # 基本内功 / 2 a tick.  Up to fight_wait minutes.
    t_end, last = time.time() + K['fight_wait'], [0.0]
    while time.time() < t_end and not X.stopped():
        st = upkeep(p, hp(p), c, last)
        kee, eff, g, f, each = st['kee'][0], st['kee'][1], st['gin'][0], st['force'][0], heal_gin(sk)
        need_kee = K['fight_kee'] * eff // 100 + each - kee        # one cast more than enough: a cast at a full
        need_gin = K['fight_gin_full'] * st['gin'][1] // 100 + each - g   # bar costs nothing (regenerate.c)
        if need_kee <= each and need_gin <= each:
            break
        if f >= 20 and need_kee > each:
            burst(p, ['exert recover'] * min(max(1, -(-need_kee // each)), f // 20, 12), quiet=0.3)
        elif f >= 20 and need_gin > each:
            burst(p, ['exert regenerate'] * min(max(1, -(-need_gin // each)), f // 20, 12), quiet=0.3)
        else:
            time.sleep(9)
    st = hp(p)
    if st['kee'][2] < 45 or st['gin'][2] < K['fight_gin'] - 20:     # a quarter is the line of flight: not fought
        log('farm: 气 %d %%, 精 %d %% - not fighting' % (st['kee'][2], st['gin'][2]))
        return 'not fit'
    pot0, t0 = st['pot'][0], time.time()
    limit = c['pot_minutes']
    if S.get('copy_paid', 0) >= 100:
        limit = min(limit, K['pot_probe_min'])   # this copy has paid: a stretch that is still on after so many
    if SESSION_END:                              # minutes pays too badly - no twenty minutes spent on finding out
        limit = min(limit, (SESSION_END - 150 - time.time()) / 60.0)
    r = X.pot_fight(p, sk, st, c, out, time.time() + limit * 60)
    st = hp(p)
    mins, gain = (time.time() - t0) / 60.0, max(0, st['pot'][0] - pot0)
    rate = gain / max(mins, 0.1) * 60
    if gain >= 20:
        S['copy_paid'] = S.get('copy_paid', 0) + gain
        S['unpaid'] = 0
        S['progress_t'] = time.time()
    if r == 'time' and mins >= 5 and rate < K['worn_rate']:
        if S.get('copy_fresh') and S.get('copy_paid', 0) < 30 and S.get('unpaid', 0) < K['warm_stretches']:
            # this copy has not paid yet and our bare attack power may be above the dodge power of a fresh one
            # (204.7k; it grows by our blows that hit hard and turns them into dodge at its reset, every
            # 400 .. 800 s: E record aa): fought on - it begins to pay after a few minutes
            S['unpaid'] = S.get('unpaid', 0) + 1
            r = 'warming'
            if S['unpaid'] == 1:
                X.event('pot', 'a copy that has not paid yet (exp %d): fought on' % st['exp'][0])
        else:
            r = 'worn'
    if r in ('worn', 'spent', 'fled'):
        # the copy is worn (it pays badly, or it lands more blows than we do although our bars were full:
        # 08:15:59 on 2026-12-21, 16 of 20 in 0.8 min).  It is left alone until it is another one (looked for
        # pot_absence_min minutes later) - or, with the user's leave (copy_cfg.json retire_by_kill), sent
        # away at once and looked for renew_min minutes later.
        r = 'worn'
        S['worn'] = True
        X.R['pot_spent_t'] = time.time()
        if c.get('retire_by_kill') and retire_old_man(p) == 'gone':
            X.R['pot_spent_t'] = time.time() - (c['pot_spent_min'] - K['renew_min']) * 60
            S['retired'] = S.get('retired', 0) + 1
            r = 'retired'
        X.event('pot', 'the copy is worn: %d an hour in %.1f min - %s' % (
            rate, mins, 'sent away by kill, looked for in %d min' % K['renew_min'] if r == 'retired'
            else 'left alone, looked for in %d min' % c['pot_spent_min']))
        X.save_state()
    S['stretches'] += 1
    S['absence_t'] = time.time()
    if r == 'lost':
        S['pause_t'] = time.time() + K['pot_pause_min'] * 60
    save()
    return r


# ---- the end of a session -----------------------------------------------------------------------------

def end_session(p, out):
    """Home to 城隍庙 (no_fight), `save` there - it makes the room the one the next login starts in - and quit:
    what is carried except the money is dropped there and taken back by gear() next time."""
    try:
        p.cmd('surrender', 2.0)
        p.c.consume()
        try:
            if p.room() != HOME:
                go_to(p, HOME, allow=(SCHOOL_GATE,))   # from the school the way is through its gate
        except Exception as e:
            log('end_session: cannot walk to %s (%r)' % (HOME, e))
        room = p.room()
        if room != HALL:
            X.txlib.save_game(p)                # never in the hall: a valid startroom (the next login would begin there)
        p.cmd('quit', 3.0)
        time.sleep(1.5)
        log('saved and quit (%s)' % room)
        out.append('存盘退出：%s  %s' % (room, now()))
    except Exception as e:
        log('end_session: %r' % (e,))
    p.c.close()


def turn(p, sk, st, c, out):
    """One block of the plan.  What is done is decided here, anew for every block."""
    goal = next_goal(sk, st)
    if goal is None:
        return 'plan done'                     # never 'stop': that is what tx_run answers when the STOP file came
    kind, skill, cap = goal
    pot = st['pot'][0]
    m = X.money(p)
    if m['coin'] < 45 and m['silver'] >= 1:         # three buns at most: without food nothing grows back
        change(p, 600)
        st = T.sync(p)
    st = hp(p)
    if p.room() == HOME and st.get('force') and st['force'][0] < FORCE_SAFE <= st['force'][1]:
        # at home with the strength low - e.g. the inner art was mapped anew at the start of the session: it
        # starts over from zero (cmds/std/enable.c)
        top_up(p, sk, st)
        st = T.sync(p)
    if kind == 'join':
        return join_school(p, sk, st, c, out)
    if kind == 'practice':
        r = practice_block(p, sk, st, c, out, K['block_min'], None if skill == C.ART else skill)
        if r == 'empty' and skill:
            # the engine found nothing to send although a level is wanted.  On 2026-12-22 09:19 .. 11:45 that went on
            # for two hours and a half (a negative count, engine_batches): so twice, and this practice is left alone
            # for the rest of the session - the plan goes on; a new session tries again
            EMPTY[skill] = EMPTY.get(skill, 0) + 1
            X.event('practice', '%s: nothing to send (%d) - %s' % (skill, EMPTY[skill], 'left alone for this session' if EMPTY[skill] >= 2 else 'once more'))
        if not top_up(p, sk, hp(p)):
            return 'lost'                       # the strength low, and not in 城隍庙: out of there at once
        return r
    if kind == 'force':
        return force_block(p, sk, st, c, out)
    if kind == 'literate' and pot >= 1:          # a lesson: one potential - without it, on to the old man below
        return literate_block(p, sk, st, c, out)
    if kind == 'exercise':
        return exercise_block(p, sk, st, c, out, K['block_min'])
    if kind == 'lesson' and S.get('joined'):
        # at 柳淳风's: a visit from home; the first lesson of a practised art (倒乱七星步) is one for one potential
        if pot >= (1 if skill in PRACTISED and X.lv(sk, skill) == 0 else K['lesson_pot']):
            r = school_visit(p, sk, st, c, out, skill, cap, K['lesson_minutes'])
            if r not in ('lost', 'empty'):
                return r
    else:
        command, where = ('learn', TEACHER_ROOM) if kind == 'lesson' else ('selflearn', WATER_ROOM)
        need = K['lesson_pot'] if kind == 'lesson' else K['selflearn_pot']
        if kind == 'lesson' and pot >= need:
            left = S.get('lesson_wait', 0.0) - time.time()
            if left > 0:
                # he was away at the last look: his street is left alone a while, so that it is reset and he is
                # made anew there (11:46 .. 11:49 on 2026-12-22: looked in every fifteen seconds - with the
                # potential at its hundred the old man sends us back at once - and he could not come back)
                time.sleep(min(left, LESSON_WAIT))
        if pot >= need or (pot >= 1 and p.room() == where):
            r = study_block(p, sk, st, c, out, skill, cap, command, where, K['lesson_minutes'])
            if r not in ('lost', 'empty'):
                return r
            if r == 'lost' and kind == 'lesson':
                S['lesson_wait'] = time.time() + LESSON_WAIT
                save()
            # the master is away (陆得财 wanders: 2026-12-22 08:18 he was at 山脚小路) or twice nothing was
            # taught: asked for again after the wait - the old man is fought meanwhile
    if pot_window(sk, st, c):
        # the body flees when its 精 is at a quarter or less (std/char.c heart_beat: env/wimpy) - the lessons
        # leave it there (the test of 05:01: one blow, fled, and the old man taken for "spent").
        if SESSION_END and time.time() > SESSION_END - 150 - 6 * 60:
            time.sleep(30)                      # too late for a stretch: the next session starts one afresh
            return 'late'
        return farm(p, sk, st, c, out)          # fills the 精 first (the lessons leave it low)
    # nothing pays for the moment: the absence after the old man, or he is spent
    if st['force'][1] < force_cap(sk):
        return exercise_block(p, sk, st, c, out, K['block_min'])
    time.sleep(30)
    return 'idle'


def status(p, note, sk):
    """The status file (tx_sched.status) with 轻功 and 倒乱七星步 on its line of figures too - what the summary
    document reads (report-20261222-copy/build/facts.py)."""
    X.status(p, note, sk)
    try:
        with open(X.STATUS, encoding='utf-8') as fh:
            t = fh.read().rstrip('\n')
        with open(X.STATUS, 'w', encoding='utf-8') as fh:
            fh.write(t + ' dodge=%d steps=%d\n' % (X.lv(sk, 'dodge'), X.lv(sk, STEPS)))
    except (OSError, ValueError) as e:
        log('status: %r' % (e,))


def report(p, sk, st, r, force=False):
    """A progress notice to the user's telephone every report_h hours (a plain Bark, no ringing)."""
    S['report_t'] = time.time()
    save()
    done = [m_ for m_ in S['done'] if m_.startswith(('lesson:', 'self:'))]
    bark('副本进度 ' + time.strftime('%m-%d %H:%M'), '顾星尘二 在 %s（%s）。基本内功 %d，伏蛟功 %d，轻功 %d，剑法 %d / 封山剑法 %d，招架 %d，'
         '拳脚 %d / 辣手拳 %d，倒乱七星步 %d；内力 %d/%d；经验 %d；潜能 %d；一圈 %.2f。已学 %d 课、练 %d 次、自学 %d 课；老者 %d 轮。已完成：%s' % (
             p.room(), r, X.lv(sk, 'force'), X.lv(sk, C.ART), X.lv(sk, 'dodge'), X.lv(sk, 'sword'), X.lv(sk, 'fonxansword'),
             X.lv(sk, 'parry'), X.lv(sk, 'unarmed'), X.lv(sk, 'spicyclaw'), X.lv(sk, STEPS), st['force'][1], force_cap(sk), st['exp'][0], st['pot'][0], loop_ratio(sk), S['lessons'],
             S['practices'], S['selflearn'], S['stretches'], '、'.join(m_.split(':', 1)[1] for m_ in done) or '无'))


def main():
    global SESSION_END
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    test = None
    args = list(sys.argv[1:])
    if args and args[0] == '--test':
        test, args = args[1], args[2:]
    minutes = float(args[0]) if args and args[0].replace('.', '', 1).isdigit() else 0
    tx_boot.overrides()
    bot.Player.cmd0 = X.cmd0
    b.GEAR_ROOMS = (HOME,)                 # where the copy's things lie: tx_boot.recover looks there and nowhere else
    T.load_state()
    X.load_state()
    load()
    for k in ('stance', 'sword_mapped', 'parry_mapped', 'fist_mapped'):
        T.S[k] = None
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out = ['记录 K：顾星尘二（副本）的训练', '记录时间（本机时钟）：' + now(),
           '角色：顾星尘二（花紫会第五代弟子）。以下是游戏指令和游戏的回答（节选）。']
    c = cfg()
    t0 = time.time()
    code = 0
    try:
        p.cmd('look', 2.5)
        p.cmd('set wimpy %d' % c['wimpy'], 2.0)
        if p.room() == SECRET and test != 'recover':
            # The body was left inside the secret room (2026-12-22 04:28 .. 04:33: it was taken for shut in - in
            # vain: a save changes the start room only in a room with valid_startroom, cmds/usr/save.c, so
            # 城隍庙 remained the start room and the next login began there).  What is carried is dropped
            # there by the quit; `--test recover` fetches it (recover_gear).  The session ends here: the
            # next login is in 城隍庙.
            log('in %s: quitting here to log in anew in %s' % (SECRET, HOME))
            return 0
        if test == 'recover':
            recover_gear(p)
            return 0
        gear(p, c)
        read_force_map(p)
        abandon_ken(p, out)
        T.map_force(p, skills(p))
        st = T.sync(p)
        sk = skills(p)
        if not S['progress_t']:
            S['progress_t'] = time.time()
        log('start: in %s | exp %d pot %d kee %d/%d gin %d force %d/%d food %d water %d | 伏蛟功 %d 基本内功 %d '
            '轻功 %d 剑法 %d 招架 %d %s %d | inner art mapped: %s | begun %d skills, loop %.2f | lessons %d, practices %d, selflearn %d, '
            'stretches %d | %s' % (
                p.room(), st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1], st['gin'][0], st['force'][0],
                st['force'][1], st['food'][0], st['water'][0], X.lv(sk, C.ART), X.lv(sk, 'force'), X.lv(sk, 'dodge'),
                X.lv(sk, 'sword'), X.lv(sk, 'parry'), STEPS, X.lv(sk, STEPS), T.S.get('force_map'), begun(sk), loop_ratio(sk), S['lessons'], S['practices'],
                S['selflearn'], S['stretches'], "柳淳风's since %s" % time.strftime('%m-%d %H:%M', time.localtime(S['joined'])) if S.get('joined') else "陆得财's"))
        X.txlib.save_game(p) if p.room() == HOME else None
        check_milestones(p, sk, st)
        if test == 'gear':
            return 0
        if test in ('lesson', 'selflearn'):
            g = next_goal(sk, st)
            if g and g[0] == 'lesson' and S.get('joined') and test == 'lesson':
                r = school_visit(p, sk, st, c, out, g[1], g[2], 30)
            else:
                command, where = ('learn', TEACHER_ROOM) if test == 'lesson' else ('selflearn', WATER_ROOM)
                r = study_block(p, sk, st, c, out, skill_from(test, sk, st), cap_for(test, sk, st), command, where, 30)
            log('%s test: %r (in %s)' % (test, r, p.room()))
            return 0
        if test == 'join':
            # the change of masters (irrevocable: 叛师 +1): `--test join` does it there and then
            r = join_school(p, sk, st, c, out)
            if r == 'joined':
                S['joined'] = time.time()
                save()
            log('join test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'steps':
            # 倒乱七星步: one lesson at 柳淳风's, then the engine up to the level of 轻功 (at home)
            r = school_visit(p, sk, st, c, out, STEPS, 1, 5) if X.lv(sk, STEPS) < 1 else 'begun'
            sk = skills(p)
            r2 = engine_practice(p, sk, T.sync(p), c, out, STEPS) if X.lv(sk, STEPS) >= 1 else 'not begun'
            top_up(p, sk, hp(p))
            log('steps test: %r, %r (in %s)' % (r, r2, p.room()))
            return 0
        if test == 'pot':
            r = farm(p, sk, st, c, out)
            log('pot test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'warm':
            # the old man with 辣手拳 mapped on unarmed (for the test only): our bare attack power is then far
            # above the dodge power of a fresh copy ((22 + 45)^3 / 3 = 100,000, with the experience 298k against
            # 204.7k), so nothing pays until the copy has grown past us - what comes by itself once the
            # experience passes about 201,200 (expected for 2026-12-22).  Does farm()'s "warming" branch hold,
            # and does the copy begin to pay?  `minutes` is the number of stretches (one or two).
            S['copy_paid'], S['unpaid'] = 0, 0
            save()
            try:
                t = X.ask(p, 'enable unarmed spicyclaw', 0.3, 1.5)
                log('warm test: enable unarmed spicyclaw -> %s' % t.strip()[-70:].replace('\n', ' '))
                for _ in range(int(minutes) if minutes >= 1 else 1):
                    r = farm(p, sk, st, c, out)
                    log('warm test: %r (in %s)' % (r, p.room()))
                    if r != 'warming':
                        break
                    st = T.sync(p)
            finally:
                X.ask(p, 'enable unarmed none', 0.3, 1.5)
            return 0
        if test == 'practice':
            r = practice_block(p, sk, st, c, out, minutes or 10)
            log('practice test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'exercise':
            r = exercise_block(p, sk, st, c, out, 20)
            log('exercise test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'force':
            r = force_block(p, sk, st, c, out)
            log('force test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'literate':
            r = literate_block(p, sk, st, c, out)
            log('literate test: %r (in %s)' % (r, p.room()))
            return 0
        if test == 'claw':
            # 辣手拳 begun with one lesson, then the engine up to the level of 基本拳脚
            r = study_block(p, sk, st, c, out, 'spicyclaw', 1, 'learn', TEACHER_ROOM, 5)
            sk = skills(p)
            r2 = engine_practice(p, sk, T.sync(p), c, out, 'spicyclaw') if X.lv(sk, 'spicyclaw') >= 1 else 'not begun'
            log('claw test: %r, %r (in %s)' % (r, r2, p.room()))
            return 0
        SESSION_END = X.SESSION_END = t0 + (minutes * 60 if minutes else c['session_hours'] * 3600)
        while time.time() < SESSION_END and not X.stopped():
            c = cfg()
            if not p.alive():
                raise ConnectionError('closed')
            st = T.sync(p)
            sk = skills(p)
            st = X.upkeep(p, st, c, p.room())
            r = turn(p, sk, st, c, out)
            if r == 'retired':
                # the old man was sent away by kill: our kill list holds his id until a new login (retire_old_man)
                X.event('session', 'ended after the kill: a fresh login clears our kill list')
                break
            if r == 'plan done':
                # 06:41:46: this was compared with 'stop', which tx_run.pot_fight also answers when a stop is
                # asked through the STOP file (systemctl stop): a restart in a stretch with the old man then
                # wrote "hold: the plan is learnt" and sent a Bark that the plan was all learnt - both wrong
                X.event('plan', 'nothing left to learn')
                bark('副本：计划全部学完', '顾星尘二 的各项技能都到了计划的目标。经验 %d。' % st['exp'][0])
                with open(STOP_FILE, 'w', encoding='utf-8') as fh:
                    fh.write('hold: the plan is learnt\n')
                break
            if r == 'joined':
                # the change of masters is done (join_school): told of once, the save kept as evidence (at home)
                S['joined'] = S.get('joined') or time.time()
                save()
                keep_save(p, 'joined')
                bark('副本：改投封山剑派', '顾星尘二 已拜柳淳风为师（评价清零，叛师标记 1，柳淳风每门只教到他本人等级减 20）。'
                     '接着学倒乱七星步，再上招架和剑法的课。经验 %d' % st['exp'][0])
            if r == 'join refused':
                # 柳淳风 would not have the copy: its 胆识 as the game counts it.  The one edit of the save the user
                # allowed for this case (2026-12-22 07:4x: “回头你把胆识修改成20”) is made by hand, the training
                # stopped; the game's words are in long.out (event "join")
                bark('副本：柳淳风不肯收徒', '顾星尘二 在淳风武馆大厅拜柳淳风为师被拒（游戏原话见 bot/logs/xingchener/long.out 的 join 一行）。'
                     '训练停住，等人处理。', ring=True)
                with open(STOP_FILE, 'w', encoding='utf-8') as fh:
                    fh.write('hold: 柳淳风 refused the copy\n')
                break
            if r in ('lost', 'unfit', 'empty'):    # the master was not there, the room was not reached, the body
                time.sleep(30)                     # had nothing to run the engine on: not again at once
            if time.time() - S.get('report_t', 0.0) >= K['report_h'] * 3600:
                report(p, sk, st, r)
            st = T.sync(p)
            sk = skills(p)
            check_milestones(p, sk, st)
            if duel_ready(sk, st) and not os.path.exists(DUEL_READY):
                # said once: the bouts are made by tools/copy_duel_watch.sh, which stops the training for them
                with open(DUEL_READY, 'w', encoding='utf-8') as fh:
                    fh.write('%s  exp %d  招架 %d  剑法 %d  轻功 %d  倒乱七星步 %d  (cap %d)\n' % (
                        now(), st['exp'][0], X.lv(sk, 'parry'), X.lv(sk, 'sword'), X.lv(sk, 'dodge'), X.lv(sk, STEPS), cap_level(st)))
                X.event('milestone', 'trained for the bouts: parry %d, sword %d, dodge %d, %s %d (cap %d), exp %d' % (
                    X.lv(sk, 'parry'), X.lv(sk, 'sword'), X.lv(sk, 'dodge'), STEPS, X.lv(sk, STEPS), cap_level(st), st['exp'][0]))
                bark('副本：练级完成，去比试了', '顾星尘二 招架 %d、剑法 %d、轻功 %d（经验 %d 允许的最高等级），倒乱七星步 %d。接着去和柳淳风比试 20 场。' % (
                    X.lv(sk, 'parry'), X.lv(sk, 'sword'), X.lv(sk, 'dodge'), st['exp'][0], X.lv(sk, STEPS)))
            status(p, 'copy %s' % r, skills(p))
            if p.room() != HALL:                   # never a save in the hall: a valid startroom (go_back brings it home)
                X.txlib.save_game(p)
            if time.time() - S['progress_t'] > 3 * 3600:
                X.event('stuck', 'nothing gained for three hours (last block %s, in %s)' % (r, p.room()))
                bark('副本：三小时没有进展', '顾星尘二 在 %s，上一步 %s；潜能 %d。需要人看一眼。' % (p.room(), r, st['pot'][0]),
                     ring=True)
                S['progress_t'] = time.time()
                with open(STOP_FILE, 'w', encoding='utf-8') as fh:
                    fh.write('hold: nothing gained for three hours\n')
                break
    except X.Dead:
        S['deaths'] += 1
        save()
        X.event('death', 'the copy died (in %s)' % (p.room(),))
        bark('副本：死了', '顾星尘二 死了（%s）。经验 -10%%，各项技能 -1 级。' % p.room(), ring=True)
        try:
            X.ghost_home(p, out)
        except Exception as e:
            log('after death: %r' % (e,))
        with open(STOP_FILE, 'w', encoding='utf-8') as fh:
            fh.write('hold: the copy died\n')
        code = 2
    except (ConnectionError, X.Danger) as e:
        log('LOST: %r' % (e,))
        code = 3
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        write_record(RECORD, out)
        if code != 3:
            end_session(p, out)
    return code


def skill_from(test, sk, st):
    g = next_goal(sk, st)
    if g and g[0] == ('lesson' if test == 'lesson' else 'selflearn'):
        return g[1]
    return 'serpentforce' if test == 'lesson' else 'sword'


def cap_for(test, sk, st):
    g = next_goal(sk, st)
    if g and g[0] == ('lesson' if test == 'lesson' else 'selflearn'):
        return g[2]
    return X.lv(sk, 'serpentforce' if test == 'lesson' else 'sword') + 3      # a short test: three levels


if __name__ == '__main__':
    sys.exit(main())
