#!/usr/bin/env python3
"""exp_routes.py - where experience can come from for 顾星尘二 (the copy), and how fast (2026-12-23).

    python3 -X utf8 tools/exp_routes.py [exp] [--gap N]

What the mudlib allows (a grep of combat_exp over it; nothing is executed there) - experience rises in
exactly three ways:
  * blows in a fight (adm/daemons/combatd.c do_attack): +1 for a blow of ours that lands while OUR attack
    power is below the victim's dodge power (75 %, 精 whole and 悟性 24); +1 for a blow of HIS that we dodge or
    parry while HIS attack power is above our dodge power (59 %); +1 for the victim of a blow whose damage is
    above random(max_kee + kee) - not for a body with 3,000 气;
  * the quest reward (combatd.c, the death of a player's quest target): half to all of exp_bonus;
  * the 修炼傀儡 of d/snow/npc/dummy.c (combat_exp / 500 a heartbeat) - commented out of the school in
    d/snow/school2.c, and a cheat besides.
A kill by itself gives nothing but 杀气 +1.  Power (skill_power) = combat_exp + level ^ 3 / 3 with level =
base / 2 + the art mapped on it; level 0 gives combat_exp / 2.  A blow lands with ap / (ap + dp) if the victim
does not dodge, then ap / (ap + pp) past the parry.  Each heartbeat a fighter attacks with
(胆识 + 杀气 / 50) / (3 × the other's 身法); the first blow that lands ends a `fight`.

Three estimates - models, not measurements (the old man's 750 an hour while fighting is the measured one):
  old man: what 采药老者 pays for the attack powers the copy can choose between;
  fights:  `fight` against a stronger NPC again and again (Monte Carlo, 40,000 bouts each, --gap seconds
           between two bouts);
  quests:  the 17 quests of the 100,000 list with what is known of each target.
"""
import random
import sys

sys.path.insert(0, 'tools')
import bout_sim as SIM                                         # noqa: E402

COR, CPS, INT, BEL = 18, 22, 24, 751
PAY_LAND = 93 / 124.0          # random(精 % + 悟性) > 30 with 精 whole and 悟性 24
PAY_DODGE = 73 / 124.0         # random(精 % + 悟性) > 50


def attack_prob(cor, bel, cps_other):
    return min(1.0, (cor + bel // 50) / (3.0 * cps_other))          # the game's whole numbers


def power(exp, level):
    return exp // 2 if not level else SIM.cube(level) + exp       # combatd.c: level 0 gives half the experience, nothing more


def step(me, vic, p, rnd):
    """combatd.c fight() for one heartbeat and one fighter: who won by it ('me', 'vic') or None; how many
    blows of `vic` it dodged or parried, and whether his attack power is above our dodge power is the caller's."""
    if vic.busy:
        me.guard = False
        return ('me', 0) if SIM.lands(me, vic, rnd) else (None, 0)
    if rnd.random() < p:
        me.guard = False
        if SIM.lands(me, vic, rnd):
            return 'me', 0
        if vic.guard:                           # the riposte at once
            vic.guard = False
            if SIM.lands(vic, me, rnd):
                return 'vic', 0
            return None, 1
    elif not me.guard:
        me.guard = True
    return None, 0


def one_bout(rnd, us, him, pu, ph, seal=0.0):
    """(experience, potential, blows of his we dodged or parried, we won, heartbeats) of one `fight` begun by us."""
    exp = pot = dodged = 0.0
    for hb in range(1, 401):
        if seal and rnd.random() < seal:        # 柳淳风's 「封」字诀: busy nine heartbeats, he strikes every one
            return exp, pot, dodged, False, hb
        w, _ = step(us, him, pu, rnd)           # ours first: we began the bout
        if w == 'me':
            if power(us.exp, us.atk) < power(him.exp, him.dodge):
                exp += PAY_LAND
                pot += PAY_LAND
            return exp, pot, dodged, True, hb
        if w == 'vic':
            return exp, pot, dodged, False, hb
        pays = power(him.exp, him.atk) > power(us.exp, us.dodge)
        w, d = step(him, us, ph, rnd)
        dodged += d
        if pays:
            exp += PAY_DODGE * d
        if w == 'vic':
            return exp, pot, dodged, False, hb
    return exp, pot, dodged, False, hb


#                 name, experience, 胆识, 身法, (attack level, dodge level, parry level), armed, his blow's damage, seal
PARTNERS = [
    ('柳淳风', 1_000_000, 30, 27, (225, 140, 248), True, 58, 0.6),
    ('骆云舟', 1_000_000, 30, 30, (200, 220, 190), True, 101, 0.0),
    ('於兰天武', 1_000_000, 30, 30, (200, 170, 180), True, 88, 0.0),
    ('陆得财', 1_000_000, 30, 30, (140, 50, 30), False, 30, 0.0),
    ('带刀侍卫', 1_000_000, 28, 18, (210, 180, 40), True, 82, 0.0),
    ('程不平', 5_000_000, 25, 20, (150, 200, 150), False, 16, 0.0),
    ('安惜迩', 200_000, 30, 30, (100, 150, 50), True, 47, 0.0),
]


def fights(exp, sk, gap):
    sword, F, parry, dodge, art = sk
    print('\n== `fight` against a stronger NPC, bout after bout: %d seconds between two bouts; model, 40,000 bouts each ==' % gap)
    print('%-6s %-4s %7s %7s %7s %8s %8s %8s  %s' % (
        '对手', '拿法', '每场经验', '胜成', '场/时', '经验/时', '潜能/时', '气损/时', '每场他被我闪开或招架的刀数'))
    rnd = random.Random(20261223)
    for name, e, cor, cps, (a, d, p), armed, dmg, seal in PARTNERS:
        for stance in ('剑', '空手'):
            us = SIM.copy(exp, sword, F, parry, dodge, art)
            if stance == '空手':
                us = SIM.Fighter('copy', exp, COR, CPS, BEL, atk=25, parry=25, dodge=dodge // 2 + art, armed=False, unarmed=25)
            him = SIM.Fighter(name, e, cor, cps, atk=a, dodge=d, parry=p, armed=armed)
            pu, ph = attack_prob(COR, BEL, cps), attack_prob(cor, 0, CPS)
            n, E, P, D, K, secs, won = 40000, 0.0, 0.0, 0.0, 0.0, 0.0, 0
            for _ in range(n):
                us.reset()
                him.reset()
                e1, p1, d1, w1, h1 = one_bout(rnd, us, him, pu, ph, seal)
                E, P, D, K, won, secs = E + e1, P + p1, D + d1, K + dmg, won + w1, secs + h1 + gap
            bouts_h = 3600.0 * n / secs
            print('%-6s %-4s %7.2f %6.0f%% %7.0f %8.0f %8.0f %8.0f  %.2f' % (
                name, stance, E / n, 100.0 * won / n, bouts_h, E / n * bouts_h, P / n * bouts_h, K / n * bouts_h, D / n))


def old_man(exp, sword=116, blade=50):
    """采药老者: a fresh one's dodge power is 204,958 (dodge 150 → level 75 + apply 10: 85 ^ 3 / 3); our heavy
    blows give him potential, a third of it becomes dodge, attack and damage at each of his resets."""
    pu = attack_prob(COR, BEL, 18)
    print('\n== 采药老者 at experience %d: while fighting, pay a second = %.2f attacks x ap / (ap + his dodge power) x 0.75 ==' % (exp, pu))
    print('%-38s %10s %10s %10s %10s %10s' % ('our attack (level → power)', 'power', '新的 205k', '300k', '600k', '950k'))
    for label, level in (('a weapon whose skill we lack (level 0)', 0), ('空手，拳脚 50 不配功夫 (25)', 25),
                         ('竹剑，剑法 %d 不配功夫 (%d)' % (sword, sword // 2), sword // 2),
                         ('鬼头刀，刀法 %d + 春风快刀 50 (%d)' % (blade, blade // 2 + 50), blade // 2 + 50),
                         ('竹剑 + 封山剑法 128 (%d)' % (sword // 2 + 128), sword // 2 + 128)):
        ap = power(exp, level)
        row = ['%d' % (3600 * pu * (ap / (ap + dp)) * 0.75) if ap < dp else '不付' for dp in (204_958, 300_000, 600_000, 950_000)]
        print('%-38s %10d %10s %10s %10s %10s' % (label, ap, *row))


#              name, exp_bonus, the limit in seconds, steps from 朱鸿雪 one way (None: no way known), done?
QUESTS = [
    ('李信', 60, 300, None, False), ('严廷殷', 100, 500, None, False), ('赫造基', 50, 200, None, False), ('狼狗', 80, 300, None, False),
    ('常老大', 100, 500, None, False), ('蓝雨梅', 40, 50, 15, True), ('蓝筱薇', 40, 100, 24, True), ('土匪首领', 60, 400, 21, True),
    ('疯老头子', 70, 400, 21, True), ('守城官兵', 30, 100, 15, False), ('莫欣芳', 30, 500, 22, True), ('邢千慧', 20, 500, 24, True),
    ('芙云', 30, 100, 19, False), ('梦玉楼', 20, 100, 20, True), ('安惜迩', 30, 300, 14, False), ('武官', 40, 300, 22, True),
    ('县城官兵', 40, 300, 4, False),
]


def quests(steps_per_s=1.2):
    """One that is done: there, the kill (25 s), back.  One that is not: the limit waited out, and the 气 halved."""
    print('\n== 朱鸿雪’s quests (u/cloud/npc/god.c, the 100,000 list): 17 kills drawn uniformly; reward = half to all of the bonus ==')
    for name, bonus, limit, steps, ok in QUESTS:
        print('%-6s 奖励 %3d  时限 %3d 秒  %-10s %s' % (name, bonus, limit, ('单程 %2d 步' % steps) if steps else '路程未知',
                                                       '可做' if ok else '不做'))
    done = [q for q in QUESTS if q[4]]
    not_done = [q for q in QUESTS if not q[4]]
    t_done = sum(2.0 * q[3] / steps_per_s + 25 for q in done) / len(done)
    t_wait = sum(q[2] for q in not_done) / len(not_done)
    per = 0.75 * sum(q[1] for q in done) / len(QUESTS)
    per_quest = (len(done) * t_done + len(not_done) * t_wait) / float(len(QUESTS))
    print('做 %d 个、等 %d 个过期：平均每张任务 %.1f 经验、%.0f 秒 → 约 %.0f 经验/时（潜能约 %.0f/时；每过期一个气减半）' % (
        len(done), len(not_done), per, per_quest, 3600.0 * per / per_quest, 3600.0 * 0.75 * 18 * len(done) / len(QUESTS) / per_quest))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    a = sys.argv[1:]
    exp = int(a[0]) if a and a[0].isdigit() else 209_315
    gap = int(a[a.index('--gap') + 1]) if '--gap' in a else 3
    old_man(exp)
    fights(exp, (116, 128, 100, 100, 100), gap)
    quests()


if __name__ == '__main__':
    main()
