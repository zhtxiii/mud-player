"""bot3.py - third generation of the player bot (pure telnet client, no game changes).

Everything the character does is an ordinary client command; the MUD's own code decides
the outcome.  Navigation, gear recovery, water, learning and evidence code are shared
with bot2.py; this file holds the sparring logic:

  * We always spar armed with parry mapped to spring-blade: every partner attack we
    dodge or parry is worth experience (COMBAT_D->do_attack) and holding a weapon
    doubles our parry power against bare-handed partners.
  * Two weapons, two stances.  Bamboo sword: the weapon daemon's actions are void, so
    we never attack ourselves - pure defence, the partner never needs a rest.
    单刀 with `enable blade spring-blade`: our attacks work; a missed attack draws a
    riposte (more attacks to parry) and every hit on a better-dodging partner is worth
    experience and potential - but a hit ends the bout and the partner rests until its
    kee is back above 90 %.  assess() prices both and picks the better one.
  * The partner is chosen with a closed-form model of do_attack / fight: exp per
    heartbeat = attacks/hb * P(defend) * 0.608, limited by the kee our regeneration can
    replace, for as long as our dodge power (exp/2) is below the partner's attack power.
"""
import csv
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot2 as b
from bot import log, snapshot, Danger, MILESTONES, MILESTONE_TITLES, STOP_FILE, LOG_DIR
from bot2 import Player2, gear_counts, recover_gear, refill_water, drop_dodge

TARGET = 10000
WIN = 0.608               # P(exp for a defended attack): random(gin% + int) > 50, int 30
HIT_EXP = 0.765           # P(exp for a landed hit): random(gin% + int) > 30
REGEN = 1.05              # our kee per heartbeat: con/3 = 10 every 5 + rnd(10) heartbeats
ATTACK_HB = 0.5           # our regular attacks per heartbeat with a working weapon: cor 30 / (3 * cps ~20)
GUARD = 0.8               # P(partner is guarding, i.e. ripostes when our attack misses)
WOUND = 54.0              # our average hit with the blade: weapon 25 + str 30, x1.69 action bonus
POT_VALUE = 4.0           # exp credited to one point of potential while skills are below the cap:
                           # spring-blade is the lever on the parry, and the parry decides how much kee
                           # each point of experience costs once the waiters are the partners
DONE_FILE = os.path.join(LOG_DIR, 'milestones_done.txt')
b.GEAR = b.GEAR + (('blade', 'Blade'),)      # the blade has to be recovered like the rest
HAVE_BLADE = False
# Measured 19:02-19:16 with the blade at spring-blade 28: every hit of ours is a wound for
# the waiter hit (eff_kee -15..-30, growing back 1 per heal tick), so with 8 waiters the
# partners accept a bout only ~3 % of the time (1556 refusals, 53 accepted): 0.065 exp/hb.
# Pure defence with the bamboo sword wounds nobody and runs at the kee budget.
USE_BLADE = False


def power(level, exp):
    """COMBAT_D->skill_power for max_sen = sen = 100 (integer arithmetic)."""
    return exp // 2 if level <= 0 else (((level ** 3) // 3) // 100) * 100 + exp


def cut(base, victim_exp, attacker_exp):
    """Expected damage after `while random(victim_exp) > attacker_exp: dmg -= dmg/3`."""
    total, prob, dmg, df = 0.0, 1.0, float(base), victim_exp
    while df > 0:
        pc = max(0.0, df - 1 - attacker_exp) / df        # P(random(df) > attacker_exp)
        total += prob * (1 - pc) * dmg
        prob *= pc
        dmg -= dmg // 3                                  # LPC integer division
        df //= 2
    return total + prob * dmg


class Partner:
    """The NPCs of one room we spar with (non-lethal `fight`)."""

    def __init__(self, room, npc, count, ap, exp, dmg, q, dp, pp, kee=250):
        self.room, self.npc, self.count = room, npc, count
        self.ap, self.exp, self.dmg, self.q = ap, exp, dmg, q   # attack power, exp, bare damage, attacks/hb
        self.dp, self.pp, self.kee = dp, pp, kee                # dodge / parry power (our attacks), max_kee
        self.armed = False                                       # only bare-handed partners are listed (they attack)
        # A hit of ours is a WOUND for the partner as long as we hold a weapon, also in a
        # non-lethal bout (COMBAT_D->do_attack), and eff_kee grows back by 1 per heal tick.
        # The partner refuses new bouts while eff_kee < 90 % of max_kee, so every hit costs
        # the excess over the 10 % margin in ticks - minutes for a small partner.
        n = int(0.1 * kee // WOUND) + 1
        self.rest = 9.5 * max(0.0, (n * WOUND - 0.1 * kee) / n)  # heartbeats of refusal per hit of ours
        self.fail = 0                                            # set when the room cannot be reached


# Powers follow COMBAT_D->skill_power: (effective level^3/3, multiples of 100) + combat_exp.
# Only partners whose attacks really happen are listed: bare-handed ones (the human race's
# default actions) and those with a mapped weapon skill.  An NPC holding a weapon it has
# no mapped skill for never attacks at all (the weapon daemon's actions are void) - e.g.
# 芳绫 and 贵公子 -, so sparring them gives nothing.
PARTNERS = [
    Partner('福林酒楼2', 'servant', 3, 500, 500, 17.3, 0.19, 500, 500, kee=220),       # 家丁 x3
    Partner('内书房2', 'girl', 1, 1000, 1000, 15.0, 0.22, 1300, 1000, kee=232),        # 婢女
    Partner('后厅', 'yuan', 1, 6600, 5000, 35.0, 0.22, 6600, 6600, kee=255),          # 圆春 (柔虹指)
    Partner('内书房2', 'shi', 1, 14000, 5000, 35.0, 0.22, 10200, 14000, kee=255),     # 惜春 (柔虹指)
    Partner('棺材铺', 'waiter', 8, 10000, 1000, 22.5, 0.39, 15200, 10000, kee=1000),  # 伙计 x8
    # beyond 卧龙岗 (its bandits hold weapons they have no mapped skill for, so their attacks
    # are void; the bot dashes through the room).  玄真 and 老道士 of the same temple wield
    # broom / whip without a mapped skill and therefore never attack - not listed.
    Partner('天井2', 'shyuan', 1, 1300, 1000, 19.0, 0.22, 1300, 1300, kee=350),       # 玄和 (灵心观)
    Partner('后院书房', 'zauyi', 1, 5100, 4000, 15.0, 0.22, 5100, 5100, kee=272),    # 昭仪 (bare-handed)
]
b.WATER_ROOMS = b.WATER_ROOMS + ('傍厅',)      # 晚月庄 reception hall: free water, 7 rooms from 内书房2


def parry_level(p):
    """effective parry level = parry/2 + mapped spring-blade (F_SKILL::query_skill)."""
    sk = p.skills
    return sk.get('parry', (0, 0))[0] // 2 + sk.get('spring-blade', (0, 0))[0]


def sb_level(p):
    return p.skills.get('spring-blade', (0, 0))[0]


def assess(pt, E, lp, sb):
    """Model of sparring with `pt` at exp E, parry level lp and spring-blade level sb.

    Both stances and every number of simultaneous bouts are priced; a bout only runs
    while the partner accepts it, i.e. while its kee is above 90 %, so a stance in which
    we hit the partner loses time whenever our hits have used up its margin.
    """
    D = E // 2
    PP = power(lp, E) * 2
    if pt.armed:
        PP //= 2                              # the double parry applies to bare-handed attackers only
    dmg = cut(pt.dmg, E, pt.exp)
    pd = D / float(D + pt.ap)
    pp_ = PP / float(PP + pt.ap)
    def_n = pd + (1 - pd) * pp_
    k_n = pt.q * (1 - def_n) * dmg            # kee per heartbeat and copy, pure defence
    e_n = pt.q * def_n * WIN                  # exp per heartbeat and copy, pure defence
    out = dict(rate=0.0, pot=0.0, attack=False, val=0.0, k=1, def_n=def_n, dmg=dmg, ok=D < pt.ap,
               hit=0.0, u=1.0)
    out['thr1'] = max(0.40, min(0.80, 0.30 + 1.3 * dmg / 100 + 0.05))      # kee needed to start a bout
    if not out['ok']:
        return out                            # no experience any more: dodge power >= attack power
    pot_value = 0.25 if sb >= b.sim.cap_raw(E) else POT_VALUE
    stances = [dict(attack=False)]
    if HAVE_BLADE and USE_BLADE:
        # --- the blade: our own attacks work (see module docstring) ---
        apu = E + power(sb, 0)                # skill_power("blade") = combat_exp + mapped spring-blade
        hit = apu / float(apu + pt.dp) * apu / float(apu + pt.pp)
        stances.append(dict(attack=True, hit=hit,
                            a=ATTACK_HB + pt.q * def_n * 0.5,     # our regular attacks + our ripostes
                            rip=ATTACK_HB * (1 - hit) * GUARD,     # partner ripostes on our misses
                            outskill=apu < pt.dp))                 # hits worth potential
    best = None
    for s in stances:
        top = 1 if (s['attack'] and def_n < 0.75) else (3 if def_n >= 0.85 else 2)
        for k in range(1, min(pt.count, top) + 1):            # several bouts only with a solid defence;
            att = k * pt.q + s.get('rip', 0.0)                    # incoming attacks per heartbeat
            keep = att * (1 - def_n) * dmg
            taken = att * (1 - def_n) * min(1.0, dmg / 190.0)     # hits teach when rnd(max_kee + kee) < damage
            expp = att * def_n * WIN + s.get('a', 0.0) * s.get('hit', 0.0) * HIT_EXP + taken
            pot = taken + (s.get('a', 0.0) * s.get('hit', 0.0) * k if s.get('outskill') else 0.0)
            u = min(1.0, REGEN / keep) if keep > 0 else 1.0
            if s['attack']:
                T = k / (s['a'] * s['hit'])                      # heartbeats until one of the k copies is hit
                u = min(u, T / (T + pt.rest))
            if u < 0.15:                                          # a burst we could not survive (ends in a wimpy flight)
                continue
            val = u * (expp + pot_value * pot)
            if best is None or val > best[0]:
                best = (val, k, s, u * expp, u * pot, u)
    val, k, s, rate, pot, u = best
    out.update(val=val, k=k, rate=rate, pot=pot, attack=s['attack'], hit=s.get('hit', 0.0), u=u)
    if s['attack']:
        out['thr1'] = min(0.85, out['thr1'] + 0.10)            # ripostes make the bursts harder
    return out


def describe(pt, pl, E, lp, sb):
    return ('%s(%s x%d) exp=%d lp=%d sb=%d: rate~%.3f/hb pot~%.3f %s k=%d def=%.2f dmg=%.1f thr=%.2f' % (
        pt.room, pt.npc, pt.count, E, lp, sb, pl['rate'], pl['pot'], 'BLADE' if pl['attack'] else 'sword',
        pl['k'], pl['def_n'], pl['dmg'], pl['thr1']))


# kee (fraction of eff_kee) needed to start the 1st, 2nd and 3rd simultaneous bout.  Two
# waiters can land four blows within two heartbeats; below ~55 % that is only a wimpy
# flight, below ~35 % it is a blackout (measured once at 19:49 with a 70 % bar).
BOUT_KEE = (0.0, 0.80, 0.90)
# With bouts running, give them up (`surrender`) below this fraction of eff_kee.  The MUD's
# own wimpy flight is checked only at 25 % and fails when the shop door is shut, while
# three waiters can take 40 kee in a couple of heartbeats.
GIVE_UP = 0.50
BLADE_PERIOD = 100         # seconds: one window in BLADE_EVERY carries the blade
# 22:38: with spring-blade 30 three of our attacks in ten land, so even one window in three
# left the waiters refusing four times out of five (2357 refusals, 536 accepted) for a
# yield of 25 potential an hour - far too little to let spring-blade catch up with the cap.
# The parry now grows by itself (one point per parried blow), so the blade stays in the pack.
BLADE_EVERY = 10 ** 9


def both_plans(pt, E, lp, sb):
    """(plan with the bamboo sword, plan with the blade).  The parry is the same with
    either weapon - spring-blade is mapped for parry in both cases - only the attack
    differs: void with the bamboo sword, real with the blade."""
    global USE_BLADE
    USE_BLADE = False
    ps = assess(pt, E, lp, sb)
    USE_BLADE = HAVE_BLADE
    pb = assess(pt, E, lp, sb)
    USE_BLADE = False
    return ps, pb


def blade_window(p, now=None):
    """True while the blade should be carried.

    Every hit of ours wounds the waiter hit (see USE_BLADE); the eight of them grow back
    8 eff_kee per heal tick, which pays for roughly one hit per 26 heartbeats.  One blade
    window of BLADE_PERIOD seconds in every BLADE_EVERY keeps our hits at about half that
    budget while spring-blade is below the level the experience allows (raw^3 / 10 <= exp);
    the rest of the time the bamboo sword spares the partners.  The potential from those
    hits lets spring-blade follow the cap, and each of its levels is a level of parry.
    """
    pb = getattr(p, 'plan_blade', None)
    if not HAVE_BLADE or not pb or not pb['attack']:
        return False
    if sb_level(p) >= b.sim.cap_raw(p.st['exp']):
        return False
    return (int((now or time.time()) // BLADE_PERIOD) % BLADE_EVERY) == 0


def replan(p):
    """Assess both stances for the current partner and select the one for right now."""
    ps, pb = both_plans(p.pt, p.st['exp'], parry_level(p), sb_level(p))
    p.plan_sword, p.plan_blade = ps, pb
    p.plan = pb if blade_window(p) else ps
    p.blade_now = p.plan is pb
    return p.plan


def apply_build(p):
    """Weapon and skill mapping for the planned stance."""
    pl = getattr(p, 'plan', None)
    if pl and pl.get('attack') and HAVE_BLADE:
        p.cmd('unwield sword', 2.0)
        p.cmd('wield blade', 2.0)
        p.cmd('enable parry spring-blade', 2.0)
        p.cmd('enable blade spring-blade', 2.0)
    else:
        p.cmd('unwield blade', 2.0)
        p.cmd('wield sword', 2.0)
        if p.skills.get('spring-blade', (0, 0))[0] >= 1:
            p.cmd('enable parry spring-blade', 2.0)


b.apply_build = apply_build                   # bot2.learn() re-equips through this


def choose_partner(p):
    """Best partner by the model, with hysteresis so that we do not ping-pong between rooms."""
    E, lp, sb = p.st['exp'], parry_level(p), sb_level(p)
    vals = {pt: (assess(pt, E, lp, sb)['val'] if not pt.fail else 0.0) for pt in PARTNERS}
    best = max(vals, key=lambda x: vals[x])
    cur = getattr(p, 'pt', None)
    if cur is not None and vals.get(cur) and vals[best] < vals[cur] * 1.25:
        best = cur
    return best, vals


def go_partner(p, pt):
    """Move to the partner's room; remember rooms we cannot reach."""
    log('moving to %s' % describe(pt, assess(pt, p.st['exp'], parry_level(p), sb_level(p)),
                                  p.st['exp'], parry_level(p), sb_level(p)))
    p.active = []
    if p.navigate(pt.room):
        p.pt = pt
        p.band = pt                          # bot2 helpers use p.band.room
        return True
    pt.fail = 1
    log('cannot reach %s -> trying another partner' % pt.room)
    return False


def gin_ok(st):
    """Spar only with enough gin: the exp chance of a defended attack is
    rnd(gin% + int) > 50.  Right after a lesson gin is low while kee is full - then the
    regeneration is wasted anyway, so a lower gin is accepted as long as kee is full."""
    return st['gin'] >= 45 or (st['gin'] >= 35 and st['kee'] >= 0.9 * max(st['eff_kee'], 1))


def spar_cycle(p):
    """One round: keep the planned number of bouts going."""
    pt = p.pt
    st = p.st
    frac0 = st['kee'] / max(st['eff_kee'], 1)
    if p.active and frac0 < GIVE_UP:                 # see GIVE_UP: end the bouts before the
        p.cmd('surrender', 2.0)                     # next burst of blows can knock us out
        p.active = []
        p.fight_ends = 0
    want = blade_window(p)                           # the blade window opens / closes
    if want != getattr(p, 'blade_now', False):
        p.plan = p.plan_blade if want else p.plan_sword
        p.blade_now = want
        apply_build(p)
    pl = p.plan
    while p.fight_ends > 0:                        # bouts that ended since the last cycle
        p.fight_ends -= 1
        if p.active:
            p.active.pop(0)
    idx = list(range(1, pt.count + 1))
    rot = p.rot % len(idx)
    p.rot += 1
    order = idx[rot:] + idx[:rot]
    checks = 0
    for i in order:
        if i in p.active:
            if checks < 2:                         # re-confirm a couple of ongoing bouts per cycle
                checks += 1
                p.note(i, p.cmd('fight %s %d' % (pt.npc, i)))
            continue
        j = len(p.active) + 1
        frac = st['kee'] / max(st['eff_kee'], 1)
        if (j <= pl['k'] and frac >= max(pl['thr1'], BOUT_KEE[min(j - 1, 2)])
                and gin_ok(st) and st['sen'] >= 45):
            t = p.cmd('fight %s %d' % (pt.npc, i))
            p.note(i, t)
            if '这里没有这个人' in t or '你想攻击谁' in t:
                break
            if '并不想' in t:                      # resting after one of our hits: never repeat a command
                p.hp()
    frac = st['kee'] / max(st['eff_kee'], 1)
    if not p.active and not (frac >= pl['thr1'] and gin_ok(st) and st['sen'] >= 45):
        time.sleep(0.6)
    else:
        time.sleep(0.05)


def learn_targets(p):
    """(skill, raw level) still to raise, most valuable first: the blade base skill (one
    point of potential makes our attacks work), then spring-blade and parry up to the
    level the mudlib allows at this experience (raw^3 / 10 <= exp)."""
    cap = b.sim.cap_raw(p.st['exp'])
    sk = p.skills
    tg = []
    if HAVE_BLADE and USE_BLADE and sk.get('blade', (0, 0))[0] < 1:
        tg.append(('blade', 1))
    for name in ('spring-blade', 'parry'):
        if sk.get(name, (0, 0))[0] < cap:
            tg.append((name, cap))
    return tg


def learn_skills(p):
    """Walk to 陈剑秋 and spend potential on whatever learn_targets() names first."""
    back = p.pt.room
    if not p.navigate(b.TEACHER[0]):
        return False
    done = 0
    for _ in range(600):
        st = p.hp()
        if st['pot'] < 1 or st['gin'] < 12:
            break                                   # out of potential / gin: never sit and wait
        tg = learn_targets(p)
        if not tg:
            break
        skill = tg[0][0]
        t = p.cmd('learn %s from %s' % (skill, b.TEACHER[1]), 3.0)
        if any(w in t for w in ('不愿意教你', '没有办法学习', '潜能已经发挥到极限', '必须找别人学', '太客气', '无法领会')):
            log('learn %s refused: %r' % (skill, t.strip()[:90]))
            break
        if '请教有关' in t:
            done += 1
            if '进步了' in t:
                p.skills[skill] = (p.skills.get(skill, (0, 0))[0] + 1, 0)
    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))
    replan(p)
    apply_build(p)
    return p.navigate(back)


def manage(p, force_learn=False):
    """Housekeeping every 15 cycles: skills, build, partner, learning."""
    st = p.hp()
    p.read_skills()
    drop_dodge(p)
    E, lp, sb = st['exp'], parry_level(p), sb_level(p)
    pl = replan(p)
    apply_build(p)
    best, vals = choose_partner(p)
    log('plan ' + describe(p.pt, pl, E, lp, sb) + '  [' + ' '.join('%s:%.3f' % (x.room, v) for x, v in vals.items())
        + '] skills=%s pot=%d gin=%d' % (p.skills, st['pot'], st['gin']))
    if best is not p.pt:
        if go_partner(p, best):
            E, lp, sb = st['exp'], parry_level(p), sb_level(p)
            replan(p)
            apply_build(p)
            snapshot(p.c, 'T%d' % E, '转场：经验 %d，改到%s练招架' % (E, p.pt.room), extra_cmds=('i', 'enable'))
    tg = learn_targets(p)
    # Lessons are taken while kee is too low to spar anyway (we would only sit and wait for
    # it), so the trip costs no fighting time - only the gin, which is what limits the lessons.
    low = st['kee'] < 0.75 * max(st['eff_kee'], 1)
    due = force_learn or st['pot'] >= 97 or (tg and st['pot'] >= 9 and st['gin'] >= 95 and (low or st['pot'] >= 60)) \
        or (tg and tg[0][0] == 'blade' and st['pot'] >= 1)
    if due:
        log('learning (pot=%d gin=%d)' % (st['pot'], st['gin']))
        learn_skills(p)
        st = p.hp()
        p.read_skills()
        replan(p)
        apply_build(p)


def milestones_done():
    try:
        return set(int(x) for x in open(DONE_FILE, encoding='utf-8').read().split())
    except OSError:
        return set()


def main():
    global HAVE_BLADE
    os.makedirs(LOG_DIR, exist_ok=True)
    t_limit = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    p = Player2()
    p.pt, p.plan = None, None
    if not p.connect():
        return
    p.cmd('set wimpy 25', 2.0)                    # safety net: auto-flee below 25% kee/gin/sen
    p.hp()
    p.read_skills()
    own = gear_counts(p)
    if not (own[0] >= 1 and own[1] >= 1 and own[3] >= 1):
        log('gear missing %s -> recovering' % (own,))
        recover_gear(p)
    HAVE_BLADE = gear_counts(p)[3] >= 1
    if not os.path.exists(b.JOINED_FLAG) and not b.join_agency(p):
        log('could not join the agency; aborting')
        return
    best, _ = choose_partner(p)
    p.pt, p.band = best, best
    if not p.navigate(best.room):
        log('cannot reach the first partner room %s' % best.room)
        return
    E, lp, sb = p.st['exp'], parry_level(p), sb_level(p)
    p.plan = replan(p)
    apply_build(p)
    log('starting: ' + describe(p.pt, p.plan, E, lp, sb) + ' blade=%s skills=%s' % (HAVE_BLADE, p.skills))
    tg = learn_targets(p)
    if tg and (p.st['pot'] >= 40 or (tg[0][0] == 'blade' and p.st['pot'] >= 1)):
        learn_skills(p)
        p.hp()
        p.read_skills()
        replan(p)
        apply_build(p)
    stats = open(os.path.join(LOG_DIR, 'stats.csv'), 'a', encoding='utf-8', newline='')
    wr = csv.writer(stats)
    if stats.tell() == 0:
        wr.writerow(['time', 'exp', 'pot', 'kee', 'eff_kee', 'gin', 'water'])
    done = milestones_done()
    cycle = 0
    t0 = time.time()
    exp0 = p.st['exp']
    last_report = time.time()
    while (not os.path.exists(STOP_FILE) and not (t_limit and time.time() - t0 > t_limit)
           and p.st['exp'] < TARGET):
        try:
            if not p.alive():
                raise ConnectionError('closed')
            if p.alert in ('DIED', 'GHOST', 'UNCONSCIOUS'):
                log('ALERT %s - pausing' % p.alert)
                a = p.alert
                p.alert = None
                for _ in range(30):                  # a blackout lasts 30-100 s, messages are
                    time.sleep(5)                   # blocked meanwhile (room reads as None)
                    if a != 'UNCONSCIOUS' or p.room() is not None:
                        break
                p.hp()
                p.active = []
                if a == 'GHOST' or p.alert == 'GHOST':
                    continue
            st = p.hp() if cycle % 3 == 0 else p.st
            for ms in MILESTONES:
                if st['exp'] >= ms and ms not in done:
                    done.add(ms)
                    log('MILESTONE exp>=%d %s' % (ms, st))
                    snapshot(p.c, 'M%d' % ms, MILESTONE_TITLES.get(ms, '经验达到 %d' % ms))
                    open(DONE_FILE, 'a', encoding='utf-8').write('%d\n' % ms)
                    st = p.hp()
            if cycle % 15 == 0:
                wr.writerow([time.strftime('%H:%M:%S'), st['exp'], st['pot'], st['kee'], st['eff_kee'],
                             st['gin'], st['water']])
                stats.flush()
                manage(p)
                st = p.st
            if st['water'] < 60:
                t = p.cmd('drink wineskin', 2.0)
                if '什么' in t:                    # no container carried -> verb unknown
                    log('drink -> %r: no liquid container, recovering gear' % t.strip()[:30])
                    recover_gear(p)
                    if not p.navigate(p.pt.room):
                        raise RuntimeError('cannot reach %s' % p.pt.room)
                    t = p.cmd('drink wineskin', 2.0)
                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                    p.active = []
                    refill_water(p)
                st = p.hp()
            if cycle % 12 == 6 and p.room() != p.pt.room:     # fled or drifted: go back
                log('not in %s (%s) -> walking back' % (p.pt.room, p.room()))
                p.active = []
                p.navigate(p.pt.room)
                continue
            spar_cycle(p)
            cycle += 1
            if time.time() - last_report >= 300:
                last_report = time.time()
                st = p.hp()
                pl = p.plan
                log('progress exp=%d (%.3f/s) kee=%d/%d pot=%d water=%d skills=%s active=%s plan=%s cycle=%d' % (
                    st['exp'], (st['exp'] - exp0) / (time.time() - t0), st['kee'], st['eff_kee'],
                    st['pot'], st['water'], p.skills, p.active,
                    '%s %s k=%d rate=%.3f pot=%.3f' % (p.pt.room, 'BLADE' if pl['attack'] else 'sword',
                                                       pl['k'], pl['rate'], pl['pot']), cycle))
        except Danger as e:
            log('DANGER: %s -> leaving the room' % e)
            p.active = []
            p.flee()
            time.sleep(5)
        except (ConnectionError, OSError) as e:
            log('connection lost (%s); reconnecting' % e)
            time.sleep(5)
            p.active = []
            p.connect()
    log('loop finished: %s' % p.hp())
    try:
        snapshot(p.c, 'S%d' % p.st['exp'], '阶段结束：经验 %d' % p.st['exp'])
    except Exception as e:
        log('snapshot failed: %s' % e)
    stats.close()
    p.c.close()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    try:
        main()
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        raise
