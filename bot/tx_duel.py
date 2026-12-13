"""tx_duel.py - a visit to the hall of 水烟阁: the bout against 於兰天武 (rewritten 2026-12-05; its arithmetic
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


def clean(s):
    """A line as Events gives it, without the prompt: the driver prints '> ' after a command and the first line
    the game sends after that is glued to it ('> 看起来卧龙岗强盗想杀死你！', '> 你深深地吸了口气…' - the raw logs
    of 12-10).  What a line begins with matters here: who won (X.watch), his power-up line, the counts."""
    while s.startswith('>'):
        s = s[1:].lstrip()
    return s


def counts(text):
    """(our strikes, our strikes after his power-up, his strikes, his power-ups)."""
    mine = mine_w = his = pow = 0
    powered = False
    for s in text:
        s = clean(s)
        if s.startswith('你') and any(w in s for w in MY_BLOWS):
            mine += 1
            mine_w += 1 if powered else 0
        elif s.startswith(HIM) and POWER in s:
            pow += 1
            powered = True
        elif s.startswith(HIM) and any(w in s for w in HIS_BLOWS):
            his += 1
    return mine, mine_w, his, pow


def outcome(w):
    """What X.watch made of the lines of a bout: the outcome of the bout, or None."""
    if w is None:
        return None
    if w in ('down', 'fled', 'won'):
        return 'hit'                                  # knocked out, fled, a kill paid: no win of ours
    return 'win' if w[1] else 'hit'


def powered_up(got):
    """Whether his power-up line is among these lines (cleaned)."""
    return any(POWER in s and HIM in s for s in got)


def one_copy(answer, more):
    """The first lines of a bout's record: its answer, once, then what came after it.  Events has the
    answer's lines too (they came through the socket), so ask()'s text - the answer and then what Events
    gives - held them twice, and the counts of a bout decided in the answer were doubled (every bout of
    the lab, 2026-12-10).  `answer`: the answer as the game gave it (colour codes may be on); `more`: the
    lines Events gave after it.  The copy in `more` is left off, and what stood in Events before the
    answer (the listing of an `i` not yet taken) with it.  Empty lines are left out (Events has one where
    the prompt stood).  The answer not found in `more` as it is: both kept, as before."""
    a = [clean(x) for x in X.ANSI.sub('', answer).split('\n') if clean(x)]
    m = [clean(x) for x in (more.split('\n') if isinstance(more, str) else more) if clean(x)]   # no empty lines
    for i in range(len(m) - len(a) + 1):
        if a and m[i:i + len(a)] == a:
            return a + m[i + len(a):]
    return a + m


def bout(p, lines):
    """One bout: `fight champion`, then everything the game says until it is decided; the
    lines go into `lines` (so that there is a record even when X.watch raises Dead here).
    Returns the outcome: 'win', 'hit' (a blow of his landed: we lost, and perhaps more),
    'window' (his power-up came, three sure strikes, none landed: surrendered), 'refused'
    (he did not take the fight), or 'none' (nothing decided in NONE_AFTER s: surrendered).
    Every line is read, the prompt taken off it first (patch_duel1, E record 十八.qq (14)):
    a bout decided in the first heartbeat after the command was waited out as 'none' until
    now, and a power-up line glued to the prompt was not surrendered after.
    A bout that is lost is answered 2.5 s later, when 你死了 has not come (patch_lab1, E record
    十八.qq (18) e): the game ends a lost bout with the loser's words and says 你死了 one
    heartbeat later when the wound was above the effective kee.  The record holds the
    answer once (one_copy)."""
    def lost(w):
        """A bout we lost (outcome 'hit': 'down', or 'end' with his 承让 / our 佩服): the blow
        may have been mortal - the lab saw
        佩服，佩服！ and 你死了。 a heartbeat apart (2026-12-10 20:18:43).  Reads what follows
        for 2.5 s; raises Dead as watch() does."""
        time.sleep(2.5)
        after = [clean(x) for x in X.EV.drain(0.2, 0.5)]
        lines.extend(after)
        X.watch(after)                              # raises Dead on 你死了
        return w

    t_send = time.time()
    t = p.cmd('fight %s' % HID, 2.5)                # ask() taken apart: the answer, then what Events has
    p.c.consume()                                   # of it - heard to the prompt and 50 ms on; the rest comes
    X.EV.check()                                    # through the loop
    more = X.EV.drain(0.05, 2.0)
    r = X.ANSI.sub('', t) + '\n' + '\n'.join(more)  # what is decided on: ask()'s text, as before
    first = [clean(x) for x in r.split('\n')]
    lines += one_copy(t, more)                      # the record: the answer once
    if not any(x in r for x in X.ACCEPT):
        return 'hit' if any(x in r for x in X.END_WORDS) else 'refused'
    powered = t_send if powered_up(first) else None   # in the answer: it came at the earliest with the command
    w = outcome(X.watch(first))                       # raises Dead on 你死了
    if w is not None:
        return lost(w) if w == 'hit' else w
    t0 = time.time()
    while time.time() - t0 < NONE_AFTER:
        got = [clean(x) for x in X.EV.drain(0.1, LISTEN)]
        lines += got
        if powered is None and powered_up(got):
            powered = X.EV.last                       # when this text came in: his line, or at most LISTEN s after it
        w = outcome(X.watch(got))                     # raises Dead on 你死了
        if w is not None:
            return lost(w) if w == 'hit' else w
        # start_busy(3) is counted down in his next three heartbeats (feature/action.c
        # continue_action), in which he neither attacks nor chats: ours for certain.  In the
        # fourth after the line he is free again - with 50 levels more attack and 75 more
        # damage a blow - so the bout is given up before it, not after (2026-12-05: 4.0 s
        # here left him that heartbeat, a 10 % share of every window).
        if powered is not None and time.time() - powered > WINDOW:
            p.cmd('surrender', 2.0)
            p.c.consume()
            return 'window'
    p.cmd('surrender', 2.0)
    p.c.consume()
    return 'none'


def upkeep_here(p, sk, st, c):
    """Water and food, as tx_run.upkeep does it - but the sword is put away for the way: the
    guards of 水烟阁正门 let nobody in who holds a weapon (d/waterfog/entrance.c), and the
    water is fetched outside.  The figures after it, or None when the hall was not reached again
    or the sword could not be put back in hand."""
    T.bare_stance(p)
    try:
        st = X.upkeep(p, st, c, HALL)
        if p.room() != HALL and not go_to(p, HALL):
            return None
    except Exception as e:
        X.log('duel: upkeep failed (%r); back to the hall bare-handed' % (e,))
        if p.room() != HALL and not go_to(p, HALL):
            return None
    if not T.sword_stance(p, sk):
        return None
    return hp(p)


def wait_whole(p, sk, until, c):
    """Kee, sen and gin full and the wound healed to duel_eff_min percent (hp every 5 s);
    None when the time ran out.  An unconscious body (kee < 0) revives by itself."""
    while time.time() < until and not X.stopped():
        st = hp(p)
        if 'kee' not in st:                           # unconscious: the game refuses every command until we wake
            time.sleep(6)
            continue
        if st['kee'][0] > 0 and st['kee'][3] >= c['duel_eff_min'] and st['kee'][2] >= 97 \
                and st['sen'][2] >= 97 and st['gin'][2] >= 97:
            return st
        if st.get('water') and (st['water'][0] < 60 or (st.get('food') or (999,))[0] < 60):
            st = upkeep_here(p, sk, st, c)
            if st is None:
                return None
        time.sleep(5)
    return None


def pause(p, sk, seconds, c):
    """Let time pass (his power-up, a wound), with water and food kept up."""
    t_end = time.time() + seconds
    while time.time() < t_end and not X.stopped() and p.alive():
        st = hp(p)
        if 'kee' not in st:                           # unconscious (a blow knocked us out): the time passes by itself
            time.sleep(6)
            continue
        if st.get('water') and (st['water'][0] < 60 or st['food'][0] < 60):
            if upkeep_here(p, sk, st, c) is None:
                return False
        time.sleep(min(5.0, max(1.0, t_end - time.time())))
    return True


def keep(out, n, outcome, st, lines):
    """The bout in the evidence: one file per bout, a paragraph in the running record."""
    mine, mine_w, his, pow = counts(lines)
    head = '第 %d 场 %s：结果 %s；我方出招 %d（他运功后 %d），他出招 %d，他运功 %d 次；此前经验 %d，气 %d/%d（有效 %d%%）' % (
        n, now(), outcome, mine, mine_w, his, pow, st['exp'][0], st['kee'][0], st['kee'][1], st['kee'][3])
    os.makedirs(DUEL, exist_ok=True)
    name = os.path.join(DUEL, 'bout_%03d_%s.txt' % (n, time.strftime('%Y%m%d-%H%M%S')))
    with open(name, 'w', encoding='utf-8') as fh:
        fh.write(head + '\n\n' + '\n'.join(lines) + '\n')
    out.extend(['', head, ''] + lines[-40:])
    X.event('duel', 'bout %d: %s (my strikes %d, after his power-up %d; his %d; power-ups %d; exp %d before)'
            % (n, outcome, mine, mine_w, his, pow, st['exp'][0]))


def visit(p, sk, st, c, out, dry=False):
    """'win' / 'died' / 'nowin' / 'notready' / 'stop'."""
    v = X.duel_verdict(sk, st, c)
    fig = X.duel_figure(sk, st, c)
    log('duel: visit - exp %d, sword %d F %d parry %d, kee %d/%d, bellicosity %d, inner strength %d | model (his %d): '
        'win %.3f, dead %.3f, won of the decided %.3f' % (
            fig[0], fig[1], fig[2], fig[3], st['kee'][0], fig[6], fig[5], fig[8], c['duel_his_force'], v['win'], v['dead'], v['first']))
    if X.lv(sk, 'fonxansword') < 1 or X.lv(sk, 'sword') < 1:
        return 'notready'
    p.cmd('set wimpy 0', 2.0)                         # a blow ends the bout anyway: fleeing would only cost the walk
    try:
        if p.room() != HALL:
            T.bare_stance(p)                          # the guards of 水烟阁正门 let nobody in who holds a
            if not go_to(p, HALL):                    # weapon (valid_leave, d/waterfog/entrance.c)
                log('duel: cannot reach %s (in %s)' % (HALL, p.room()))
                return 'notready'
        if not T.sword_stance(p, sk, force=True):     # the sword in hand only inside the hall
            log('duel: the sword art cannot be readied in the hall')
            return 'notready'
        t = X.ask(p, 'look', 0.3, 2.0)
        if HIM not in t:
            log('duel: %s is not in the hall: %r' % (HIM, t.strip()[-100:]))
            return 'notready'
        if dry:
            log('duel: dry run - the hall is reached (%s), he is there; no bout' % p.room())
            return 'nowin'
        n = deaths = 0
        result = 'nowin'
        t_end = time.time() + c['duel_minutes'] * 60
        while time.time() < t_end and not X.stopped():
            st = wait_whole(p, sk, t_end, c)
            if st is None:
                break
            if n == 0:
                X.DIED_IN[0] = (HALL, X.carried(p))      # where a death would leave all we carry (X.after_death)
                snapshot(p.c, 'D%d' % st['exp'][0], '挑战於兰天武之前：经验 %d' % st['exp'][0],
                         extra_cmds=('i', 'enable', 'skills'), phase='duel')
            lines = []
            try:
                outcome = bout(p, lines)
            except X.Dead:
                n += 1
                deaths += 1
                time.sleep(3)
                lines += X.EV.drain(0.5, 3.0)         # what death says
                keep(out, n, 'killed', st, lines)
                write_record('D-阵亡-第%02d场.txt' % n, ['第 %d 场被於兰天武击中，角色死亡。%s' % (n, now()), '',
                                                         '游戏输出见 duel/ 目录。'])
                X.after_death(p, out)
                log('duel: killed in bout %d - back from the dead with exp %d; the visit is over' % (n, hp(p)['exp'][0]))
                return 'died'
            n += 1
            keep(out, n, outcome, st, lines)
            if outcome == 'win':
                result = 'win'
                break
            if outcome == 'window':
                pause(p, sk, POWERED_FOR, c)              # his power-up: no second window in it
            elif outcome == 'refused':
                pause(p, sk, 20, c)
            else:
                time.sleep(2)                         # 'hit' / 'none': a wound is waited for above
        if result == 'win':
            st = hp(p)
            snapshot(p.c, 'D-win', '切磋中一剑命中於兰天武，游戏判定我方获胜：经验 %d' % st['exp'][0],
                     extra_cmds=('i', 'enable', 'skills', 'hp'), phase='duel')
            write_record('D-胜利.txt', ['挑战成功：%s' % now(), '第 %d 场。完整游戏输出见 duel/ 目录与 R-训练阶段.txt。' % n])
            with open(tx_boot.STOP_FILE, 'w', encoding='utf-8') as fh:
                fh.write('won: 於兰天武 beaten in a non-lethal bout on %s (exp %d)\n' % (now(), st['exp'][0]))
            log('duel: WON in bout %d (exp %d) - STOP file written' % (n, st['exp'][0]))
        else:
            log('duel: visit over without a win: %d bouts, %d deaths' % (n, deaths))
        return result if result == 'win' else ('stop' if X.stopped() else result)
    finally:
        p.cmd('set wimpy %d' % c['wimpy'], 2.0)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if len(sys.argv) > 1:
        x = [float(v) for v in sys.argv[1:]]
        while len(x) < 11:
            x.append(0)
        E, S, F, P, dg, bel, ek, ar, fo, hf, n = x
        w, l, d, s = bout_chance(int(E), int(S), int(F), int(P), dodge=int(dg or 10), bel=int(bel),
                                 eff_kee=int(ek or 280), armor=int(ar or 1), force=int(fo or 240),
                                 his_force=int(hf or 3000), n=int(n or 20000))
        print('E=%d sword=%d F=%d parry=%d dodge=%d bel=%d eff_kee=%d armor=%d force=%d his_force=%d: '
              'win %.3f  lost-alive %.3f  dead %.3f  surrendered %.3f | won of the decided %.3f' % (
                  E, S, F, P, int(dg or 10), int(bel), int(ek or 280), int(ar or 1), int(fo or 240),
                  int(hf or 3000), w, l, d, s, w / (w + d) if w + d else 0))
    else:
        print('tx_duel.py is called by tx_run.py (duel_enable in tx_run.DEFAULT_CFG / logs/xingchen/run_cfg.json);\n'
              '`tx_run.py --test duel` walks to the hall without a bout;\n'
              'tx_duel.py E sword F parry [dodge bel eff_kee armor force his_force [n]] prints what the model says.')
