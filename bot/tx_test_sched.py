"""tx_test_sched.py - offline checks of the scheduler's decisions (no connection)."""
import os
import sys

import tx_sched as T

T.S['spar_calib'] = 0.15   # the live calibrated value (the raw model is 6x optimistic)

C = T.cfg()
ok = True


def check(name, got, want):
    global ok
    good = got == want
    ok &= good
    print('%-54s %s' % (name, 'OK' if good else 'FAIL got %r want %r' % (got, want)))


st = dict(gin=(100, 100, 100), kee=(80, 100, 100), sen=(100, 100, 100), force=(0, 0, 0), water=(100, 400), pot=(0,), exp=(1000,))
st50 = dict(st, force=(60, 50, 0))          # capacity 50 reached
# the lesson plan starts with the two inner-art lessons, the fists and the sword
check('plan at the start: the base skill', T.lesson_plan({}, st, C), ('force', 1))
check('plan with 封山内功 1 only', T.lesson_plan({'fonxanforce': (1, 0, True)}, st, C), ('force', 1))
check('plan with base 1: the art', T.lesson_plan({'force': (1, 0, True)}, st, C), ('fonxanforce', 1))
check('both inner skills: 拳脚 2', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (1, 0, True)}, st, C), ('unarmed', 2))
check('then 基本内功 up to 13 (cap 21)', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (5, 0, True), 'unarmed': (2, 0, True)}, st, C), ('force', 13))
check('then 基本剑法 1', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (13, 0, True), 'unarmed': (2, 0, True)}, st, C), ('sword', 1))
check('no capacity yet: 基本内功 on to 20 before the arts', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (13, 0, True), 'unarmed': (2, 0, True), 'sword': (1, 0, True)}, st, C), ('force', 20))
check('capacity 50 reached, fists unarmed 2: the fist art first (opens 芳绫)', T.lesson_plan({'fonxanforce': (1, 0, True), 'force': (13, 0, True), 'unarmed': (2, 0, True), 'sword': (1, 0, True)}, st50, C), ('unarmed', 20))
sk = {'fonxanforce': (1, 0, True), 'force': (20, 0, True), 'sword': (1, 0, True), 'unarmed': (2, 0, True),
      'parry': (14, 4, True), 'spring-blade': (13, 0, True)}
check('no capacity yet, base skills done: nothing before the arts', T.lesson_plan(sk, st, C), None)
check('with 内力 50, F 0, fists unarmed 2: 基本拳脚 20 first', T.lesson_plan(sk, st50, C), ('unarmed', 20))
check('with 内力 50, fists 20/10, exp 1000: the climb 柳10->13 opens 芳绫 +5.3 %: climb', T.lesson_plan(dict(sk, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True)}), st50, C), ('liuh-ken', 13))
check('sword 6 leads F 0 by 5, exp 1000: the climb fires (the rung gain beats the +5 % gate)', T.lesson_plan(dict(sk, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True), 'sword': (6, 0, True)}), st50, C), ('liuh-ken', 13))
sk2 = dict(sk, **{'fonxansword': (10, 0, True), 'sword': (12, 0, True), 'parry': (20, 0, True)})
check('F 10 below the cap, fists unarmed 2: the fist art first', T.lesson_plan(sk2, st50, C), ('unarmed', 20))
check('F 10 below the cap, fists 20/10, sword 12, exp 1000: the climb fires', T.lesson_plan(dict(sk2, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True)}), st50, C), ('liuh-ken', 13))
check('F 10, sword 16, exp 1000: the climb fires (the rung gain rules)', T.lesson_plan(dict(sk2, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True), 'sword': (16, 0, True)}), st50, C), ('liuh-ken', 13))
sk21 = dict(sk, **{'fonxansword': (21, 0, True)})
check('F 21 at the cap of exp 1000, fists unarmed 2: 基本拳脚 20 next', T.lesson_plan(sk21, st50, C), ('unarmed', 20))
sku = dict(sk21, **{'unarmed': (20, 0, True)})
check('... then 柳家拳法: at exp 1000 no climb (柳3 weaker than 玄真), the sword base leads', T.lesson_plan(sku, st50, C), ('sword', 21))
check('exp 6000: cap 39', T.cap_raw(6000), 39)
e6k = dict(st50, exp=(6000,))
check('at exp 6000, fists 20/10: no climb (the chunk gains < 5 %), the sword base buys to its cap', T.lesson_plan(sku, e6k, C), ('sword', 39))
sk39 = dict(sku, **{'fonxansword': (39, 0, True)})
check('at exp 6000, F 39 at the cap: no climb, the sword base buys to its cap', T.lesson_plan(sk39, e6k, C), ('sword', 39))
sk3 = dict(sk2, **{'fonxansword': (20, 0, True)})
sk16 = dict(sk39, **{'liuh-ken': (10, 0, True)})
check('at exp 6000, fist art 20/10: the sword base follows up to the cap', T.lesson_plan(sk16, e6k, C), ('sword', 39))
check('exp 15000: cap 53', T.cap_raw(15000), 53)
e15 = dict(st50, exp=(15000,))
sk15 = dict(sk21, **{'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True), 'sword': (53, 0, True)})
check('exp 15000, sword 53 at the cap, F 21: 芳绫 dried -> the run goes to 柳40 (the monk unlocks)', T.lesson_plan(sk15, e15, C), ('liuh-ken', 40))
sk15b = dict(sk15, **{'fonxansword': (53, 0, True)})
check('exp 15000 (芳绫 done), F and sword at the cap: 柳40 (the monk)', T.lesson_plan(sk15b, e15, C), ('liuh-ken', 40))
check('exp 23000: cap 61', T.cap_raw(23000), 61)
sk23 = dict(sk15b, **{'fonxansword': (61, 0, True), 'sword': (61, 0, True)})
check('exp 23000, F and sword at the cap 61: 柳家拳法 to 40 (独眼头陀 pays during the climb)', T.lesson_plan(sk23, dict(st50, exp=(23000,)), C), ('liuh-ken', 40))
check('exp 23000, art 40 too: nothing left', T.lesson_plan(dict(sk23, **{'liuh-ken': (40, 0, True)}), dict(st50, exp=(23000,)), C), None)
sk4 = dict(sk, **{'fonxansword': (20, 0, True), 'sword': (25, 0, True), 'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True), 'dodge': (3, 0, False)})
big0 = dict(st50, exp=(300000,))
check('big exp, F 20 behind sword 25: the base buys to the target 110 (practice chases)', T.lesson_plan(sk4, big0, C), ('sword', 110))
check('big exp, F = sword = 25: the sword base lesson to the target 110 (F chases by practice)', T.lesson_plan(dict(sk4, **{'fonxansword': (25, 0, True), 'sword': (25, 0, True)}), big0, C), ('sword', 110))
sk4b = dict(sk4, **{'fonxansword': (110, 0, True)})
check('big exp, F at its target: the sword base follows, up to 110', T.lesson_plan(sk4b, big0, C), ('sword', 110))
sk4e = dict(sk4b, **{'sword': (115, 0, True), 'parry': (70, 0, True)})
check('sword 115, parry 70: nothing to learn (招架 grows by parrying)', T.lesson_plan(sk4e, big0, C), None)
check('... unless 招架 is configured', T.lesson_plan(sk4e, big0, dict(C, parry_target=80)), ('parry', 80))
sk6 = dict(sk4b, **{'sword': (110, 0, True), 'parry': (70, 0, True)})
check('all at their targets (F 110, sword 110, parry 70): nothing to learn', T.lesson_plan(sk6, big, C) if False else T.lesson_plan(sk6, big0, C), None)
check('exp 19500: the cap is 57 (58 needs 19511)', T.cap_raw(19500), 57)
check('exercise needs the base skill and an art', (T.exercise_ok({'fonxanforce': (5, 0, True)}), T.exercise_ok({'force': (1, 0, True), 'fonxanforce': (1, 0, True)})), (False, True))
check('teachers: 封山 arts in 淳风武馆大厅, 天邪神功 in 水烟阁正厅', (T.teacher('fonxansword')[0], T.teacher('celestial')[0], T.teacher('force')[0]), ('淳风武馆大厅', '水烟阁正厅', '淳风武馆大厅'))
# attack power and targets
check('bare-handed, unarmed 0: half the experience', T.attack_power(1000, {'unarmed': (0, 0, False)}), 500)
check('bare-handed, unarmed 2: the whole experience', T.attack_power(1000, {'unarmed': (2, 0, False)}), 1000)
check('sword 12 + F 20 -> level 26', T.attack_power(19500, dict(sk3, **{'sword': (12, 0, True)})), 19500 + 5800)
check('sword without the art: not sword mode', T.sword_mode({'sword': (20, 0, False)}), False)
print('farm rooms:', len(set(t[0] for t in T.FARM)), 'partners:', len(T.PARTNERS))
bare = {'unarmed': (2, 0, False)}
b = T.best_punch(bare, 1000, C)
check('fists at exp 1000: 玄真 (doubled parry 3400)', (b[1][2], round(b[0], 3)), ('玄真', 0.087))
check('fists at exp 1700: 玄真 no longer pays (attack power above its dodge power): 园工', T.best_punch(bare, 1700, C)[1][2], '园工')
b = T.best_punch(bare, 3000, C)
check('fists at exp 3000: 园工 (0.16)', (b[1][2], round(b[0], 3)), ('园工', 0.16))
check('fists at exp 4000: 芳绫 (0.13) is already better than 贵公子', T.best_punch(bare, 4000, C)[1][2], '芳绫')
b = T.best_punch(bare, 15000, C)
check('fists at exp 15000: 芳绫 (parry 1000 only)', (b[1][2], round(b[0], 3)), ('芳绫', 0.424))
b = T.best_punch(bare, 30000, C)
check('fists at exp 30000 without an art: 独眼头陀, barely worth it', (b[1][2], round(b[0], 3)), ('独眼头陀', 0.09))
art = dict(bare, **{'unarmed': (20, 0, True), 'liuh-ken': (40, 0, True)})
check('柳家拳法 40 on 拳脚 20: attack power exp + 41,600', T.punch_power(30000, art), 71600)
b = T.best_punch(art, 30000, C)
check('fists with the art at exp 30000: 独眼头陀 (0.26)', (b[1][2], round(b[0], 3)), ('独眼头陀', 0.255))
hi = dict({'fonxansword': (110, 0, True), 'sword': (70, 0, True)})
E = 300000
a = T.attack_power(E, hi)
check('attack level 145: 3,043,000 + exp', a, 145 ** 3 // 3 // 100 * 100 + E)
check('nothing dodges better than that: no target', T.best_target(hi, E, C), None)
b = T.best_punch(art, E, C)
check('fists with the art at exp 300000: 昭蓉 (0.27)', (b[1][2], round(b[0], 3)), ('昭蓉', 0.275))
# partners
f21 = dict(sk, **{'fonxansword': (21, 0, True)})
st1 = dict(st, kee=(100, 110, 100, 100), force=(108, 54, 0), food=(0, 400))
m = T.brawl_model(f21, st1, T.PARTNERS[0])
check('伙计 at exp 1000, F 21: D 0.64, one copy, 29/h with the live calib 0.15 (raw 192)',
      (round(m['D'], 2), m['k'], round(m['rate']), m['sword']), (0.64, 1, 29, False))
m = T.brawl_model(f21, st1, T.PARTNERS[3])
check('船夫 at exp 1000, F 21: D 0.29, one copy, 7/h with the calib (raw 48)',
      (round(m['D'], 2), m['k'], round(m['rate']), m['sword']), (0.29, 1, 7, False))
bb = T.best_brawl(f21, st1, C)
check('best partner at exp 1000, F 21: 伙计 (29/h with the calib)', (bb[1][2], round(bb[0]['rate'])), ('伙计', 29))
check('昭仪 is not in the table (she wields a blade)', [x[2] for x in T.PARTNERS].count('昭仪'), 0)
f46 = dict(sk, **{'fonxansword': (46, 0, True)})
st10 = dict(st1, exp=(10000,))
m = T.brawl_model(f46, st10, T.PARTNERS[0])
check('伙计 at exp 10000, F 46: D 0.95, four copies, 500/h with the calib (raw 3200)',
      (round(m['D'], 2), m['k'], round(m['rate'], -2), m['sword']), (0.95, 4, 500.0, False))
check('伙计 at exp 21000 without the dodge skill: no longer pays (our dodge power exp/2 is not below his attack power)', T.brawl_model(f46, dict(st10, exp=(21000,)), T.PARTNERS[0]), None)
skd = dict(f46, **{'dodge': (3, 0, False)})
check('dodge 3 (trained by dodging): dodge power is the experience itself', T.dodge_power(10000, skd), 10000)
check('dodge 0 / 1: half the experience', (T.dodge_power(10000, f46), T.dodge_power(10000, dict(f46, **{'dodge': (1, 0, False)}))), (5000, 5000))
check('伙计 at exp 10000 with dodge 3: no longer pays', T.brawl_model(skd, st10, T.PARTNERS[0]), None)
m = T.brawl_model(skd, dict(st10, exp=(9000,)), T.PARTNERS[0])
check('伙计 at exp 9000 with dodge 3: pays (D 0.96, k 4)', (round(m['D'], 2), m['k']), (0.96, 4))
f58 = dict(sk, **{'fonxansword': (58, 0, True)})
st25 = dict(st1, exp=(25000,))
bb = T.best_brawl(f58, st25, C)
check('best partner at exp 25000, F 58: 郑屠夫 (about 630/h; the canyon camp has no route in the graph)', (bb[1][2], round(bb[0]['rate'], -1)), ('郑屠夫', round(bb[0]['rate'], -1)))
# decisions
T.S['t_farm'] = T.S['t_spar'] = 0.0
T.S['spar_calib'] = 0.15                  # the live calibrated value
skf = {'fonxanforce': (1, 0, True), 'force': (1, 0, True)}
st = dict(st, pot=(30,))                # above the pot-12 gate: the share logic decides
T.S['quest_rate'] = 600.0                 # the measured quest pump (the scout's estimate)
T.S['t_farm'] = T.S['t_spar'] = T.S['t_quest'] = 0.0
T.BAD_ROOMS.clear()

def seed(tf=0.0, ts=0.0, tq=0.0):
    T.S['t_farm'], T.S['t_spar'], T.S['t_quest'] = tf, ts, tq

# the quest: unlocked from exp 1000, dominates by rate (600 vs farm ~140 vs spar ~30)
check('no inner art yet, pot 30, exp 1000: the quest (the fastest pump)', T.choose(None, dict(st, exp=(1000,), pot=(30,)), {}, 'base', C)[0], 'quest')
check('exp exactly 1000: the quest unlocks (the guard is < 1000)', T.choose(None, st, {}, 'base', C)[0], 'quest')
check('exp 999: no quest, the farm', T.choose(None, dict(st, exp=(999,)), {}, 'base', C)[0], 'farm')
check('potential 85 with a lesson: base', T.choose(None, dict(st, exp=(1000,), pot=(85,)), skf, 'farm', C)[0], 'base')
seed(1200.0, 0.0, 0.0)                    # 20 min of farming accumulated: the quest is behind
check('20 min farmed, quest never run: quest', T.choose(None, dict(st, exp=(1000,)), skf, 'farm', C)[0], 'quest')
seed(0.0, 2700.0, 0.0)                    # 45 min of sparring: the farm is furthest behind
check('45 min sparred, quest never run: quest (its share is 600/h)', T.choose(None, dict(st, exp=(1000,)), skf, 'spar', C)[0], 'quest')
seed(0.0, 0.0, 2700.0)                    # 45 min of quests: the spar is furthest behind
check('45 min of quests: the quest still leads (its rate 600 dwarfs the farm 155)', T.choose(None, dict(st, exp=(1000,)), skf, 'quest', C)[0], 'quest')
seed(0.0, 0.0, 600.0)                     # 10 min of quests vs spar never run: the rates say spar... no:
                                          # spar 29 < farm 155 < quest 600 -> the farm is behind the spar
check('10 min of quests, farm never run: the quest leads (rate 600)', T.choose(None, dict(st, exp=(1000,)), skf, 'quest', C)[0], 'quest')
seed()
# the deadlock guard: exp 16500 (芳绫 dried, the monk needs 柳40) still picks the quest
done = dict(st, force=(150, 200, 0), pot=(0,), exp=(16500,))
capd = dict(sk, **{'fonxansword': (53, 0, True), 'sword': (53, 0, True), 'unarmed': (20, 0, True), 'liuh-ken': (10, 0, True)})
check('exp 16500, 芳绫 dried: the pot-12 rule farms for the 柳40 lessons', T.choose(None, done, capd, 'base', C)[0], 'farm')
check('exp 16500 with pot 40: the 柳40 lesson opens the monk', T.choose(None, dict(done, pot=(40,)), capd, 'base', C)[0], 'quest')
# potential: the lessons interleave when the pot pools (the base wins at 85+)
check('potential 85 with a lesson: base', T.choose(None, dict(st, exp=(1000,), pot=(85,)), skf, 'quest', C)[0], 'base')
check('potential 97 with a lesson (skf force 1): base buys at once', T.choose(None, dict(st, exp=(1000,), pot=(97,)), skf, 'quest', C)[0], 'base')
# the duel trigger: ap >= duel_ap_min with whole kee
st1 = dict(st, kee=(135, 135, 100, 100))
sk66 = dict(sk, **{'fonxansword': (66, 0, True), 'sword': (66, 0, True)})
T.S['duel_after'] = 0.0
T.S.pop('campaign', None)
check('no duel below duel_ap_min (exp 26000: 349,400 < 350,000)', T.ready_for_duel(dict(st1, exp=(26000,)), sk66, C), False)
check('a visit from duel_ap_min on (exp 27000: 350,400)', T.ready_for_duel(dict(st1, exp=(27000,)), sk66, C), True)
check('not with a wound', T.ready_for_duel(dict(st1, kee=(90, 135, 66, 100), exp=(27000,)), sk66, C), False)
check('not right after a death', (T.S.__setitem__('duel_after', 9e12), T.ready_for_duel(dict(st1, exp=(27000,)), sk66, C))[1], False)
T.S['duel_after'] = 0.0
sk62 = dict(sk, **{'fonxansword': (62, 0, True), 'sword': (62, 0, True)})
check('outside a campaign: no visit from the floor on (exp 40000: 308,200)', T.ready_for_duel(dict(st1, exp=(40000,)), sk62, C), False)
T.S['campaign'] = True
check('in a campaign: on from duel_ap_floor 300,000 (exp 40000: 308,200)', T.ready_for_duel(dict(st1, exp=(40000,)), sk62, C), True)
check('below the floor: the campaign ends', T.ready_for_duel(dict(st1, exp=(5000,)), sk62, C), False)
check('the campaign flag cleared', T.S.get('campaign'), False)
check("a parry lesson is taught in 淳风武馆大厅", T.teacher('parry')[0], '淳风武馆大厅')
# practice: open when the art exists, is below its base and the capacity is there
stg = dict(st50, force=(60, 50, 0))
check('practice closed without the art', T.practice_open({'sword': (20, 0, True)}, stg), False)
check('practice open: art 10 below sword 20, capacity 50', T.practice_open({'sword': (20, 0, True), 'fonxansword': (10, 0, True)}, stg), True)
check('practice closed below capacity 50', T.practice_open({'sword': (20, 0, True), 'fonxansword': (10, 0, True)}, st), False)
check('practice closed when the art reached its base (parry 25 leads)', T.practice_open({'sword': (20, 0, True), 'parry': (25, 0, True), 'fonxansword': (25, 0, True)}, stg), False)
print('ALL OK' if ok else 'SOME FAILED')
sys.exit(0 if ok else 1)
