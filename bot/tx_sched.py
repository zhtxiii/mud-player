"""tx_sched.py - the long training of 顾星晨 for the bout against 於兰天武 (from 2026-11-27).

No time limit: the character is trained until one three-strike window of the champion is
enough (about 封山剑法 110, see the docstring of tx_duel.py for the arithmetic).  One
priority list decides what to do next; after every block the state the game reports
(`hp`, `skills`) is read again and the most urgent activity runs:

  base    at a teacher's room: lessons (one potential and 11 gin each) whenever potential
          allows, and whenever kee allows `exercise` (inner-strength capacity) or
          `practice` (封山剑法 towards the base skill, for kee instead of potential);
  farm    bare-handed bouts on NPCs that hold a weapon they have no mapped skill for (they
          never strike): every landed blow ends the bout and is +1 potential and +1
          experience (COMBAT_D->do_attack) while their dodge power is above our attack
          power.  Bare hands leave no wound; a weapon would (effective kee grows back by
          one per heal tick, and the NPC refuses bouts below 90 %) - potential is the
          scarce resource, every lesson costs one;
  spar    bouts against bare-handed partners with a weapon in hand: +1 experience for
          every blow of theirs that is turned aside (61 %) while their attack power is
          above our dodge power (experience / 2: no dodge skill is learnt on purpose),
          +1 parry point for every blow parried.  The dagger is only a shield; the sword
          is used when our blows count too and the partner has the kee for a few wounds.

Lesson plan: 基本内功 1, 封山内功 1, 基本拳脚 2, 基本内功 13, 基本剑法 1, then 封山剑法 up to
the cap the experience allows (it is the parry AND the attack), then by cost per unit of value.
The bout against the champion is won in the three heartbeats his power-up keeps busy; how
many windows that takes is computed in tx_duel.py - from about 20,000 experience and 封山剑法 58
on it is a matter of hours of windows, so training and windows are interleaved from there.

The gift stats: a new character has all eight stats at 30 until it has been online for
24 hours; the next FRESH login after that re-rolls them to 10 + random(21) each
(adm/daemons/logind.c enter_world).  So from 22 h 35 m of online time on this program
never sends `quit`: it saves, closes the socket and leaves the body link-dead for the
next process to re-attach (the game's reconnect path), which the supervisor starts at
once.  Run it under run_long.sh, never on its own after that point.

Usage:  python -X utf8 tx_sched.py [minutes]
Settings that may be changed while it runs: logs/xingchen/sched_cfg.json.
Ends with the STOP file or the time limit.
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
import bot3 as B
import tx_boot
import txlib
from tx_boot import ready
from txlib import (ANSI, CNAME, MYLOG, Player2, connect, go_to, hp, log, may_quit, mud_age, now, skills,
                   snapshot, write_record)

STOP_FILE = tx_boot.STOP_FILE
STATE_FILE = os.path.join(MYLOG, 'sched_state.json')
STATUS = os.path.join(MYLOG, 'status.txt')
CFG_FILE = os.path.join(MYLOG, 'sched_cfg.json')
FLAG_FS = os.path.join(MYLOG, 'joined_fengshan.txt')
FLAG_TX = os.path.join(MYLOG, 'joined_tianxie.txt')
HALL_S, STORAGE, HALL_T = '淳风武馆大厅', '兵器储藏室', '水烟阁正厅'   # 柳淳风; the sword; 萧辟尘
FORCE_GATE = 50                                   # 封山剑法 needs this inner-strength capacity
LOST_WORDS = ('佩服', '果然高明', '算我输了')         # what the LOSER of a bout says
ACCEPTED = ('奉陪', '出招吧')
REFUSALS = ('不愿意教你', '没有办法学习', '潜能已经发挥到极限', '必须找别人学', '太客气', '无法领会',
            '内力不够', '必须配合', '必须先找一把剑', '不愿意', '只能教你这些', '能教你的都教了',
            '杀气不够', '内力太弱')
MARKS = os.path.join(MYLOG, 'milestones')
DEFAULT_CFG = dict(max_force_goal=200, f_target=110, sword_target=110, parry_target=14,
                   base=25, spar=25, farm=20, farm_min=0.03, farm_k=2,
                   tianxie=0, bel_goal=0, duel_ap_min=350000, duel_ap_floor=300000, duel_windows=8, duel_minutes=40)
GIVE_KEE, RESUME_KEE = 45, 95             # kee: give the bouts up below, start again above
LESSON_POT = 85                           # potential for one walk to the teacher (unspent stops at 100)
S = dict(bel=0, farm_bouts=0, farm_hits=0, last='spar', power_at=0.0, power_until=0.0, force_map=None)


def cfg():
    c = dict(DEFAULT_CFG)
    try:
        c.update(json.load(open(CFG_FILE, encoding='utf-8')))
    except (OSError, ValueError):
        pass
    return c


# ---- targets of the farm: room title, id, name, dodge power, parry power against an ARMED
# attacker, copies.  None of them has the base skill of the weapon it holds mapped.
FARM = [
    ('石英岩石阶2', 'xuan', '玄真', 1600, 1700, 1),             # broom (staff, unmapped), kee 350
    ('西花园', 'gardener', '园工', 3100, 3100, 1),              # sword, unmapped; kee 500
    ('福林酒楼2', 'youngman', '贵公子', 5100, 5100, 1),          # long sword
    ('禁闭房', 'funlin', '芳绫', 16200, 1000, 1),               # whip
    ('军营入口', 'guard', '小兵', 65200, 69000, 2),              # blades
    ('石板大道', 'monk', '独眼头陀', 81300, 30000, 1),           # blade
    ('小队长营帐', 'leader', '小队长', 89000, 89000, 2),         # swords
    ('乔阴县城北门', 'garrison', '官兵', 114200, 114200, 2),     # long swords
    ('中市场', 'garrison', '官兵', 114200, 114200, 2),
    ('小队长营帐2', 'leader', '老队长', 89000, 89000, 1),
    ('小队长营帐2', 'captain', '大队长', 134200, 134200, 1),
    ('膳房', 'cook', '厨子', 143100, 44100, 1),                 # knives
    ('福林酒楼', 'sergeant', '武官', 264200, 264200, 1),         # long sword
    ('将军营帐', 'adviser', '赫造基', 302600, 301600, 1),        # fan sword
    ('内厅2', 'zauron', '昭蓉', 443000, 100000, 1),              # bamboo sword
    ('内厅3', 'shaowei', '蓝筱薇', 443000, 100000, 1),           # bamboo sword
]
# further sparring partners for the old model (bot3.Partner: room, id, copies, attack power, exp,
# bare damage, attacks per heartbeat, dodge power, parry power, kee)
EXTRA_PARTNERS = [
    ('碎石小径', 'girl', 2, 42666, 1000, 13.5, 0.20, 73000, 1300, 220),      # 彩衣少女 x2, whip mapped (weak)
    ('镇北肉铺', 'butcher', 1, 44166, 2500, 21.5, 0.33, 44166, 44166, 220),  # 郑屠夫, bare hands
    ('张百万家2', 'guard', 5, 343300, 10000, 21.5, 0.62, 453600, 343300, 800),  # 保镖 x5, bare hands
]   # (衙役 x4 in 县府衙门 would be as good as the body-guards, but no route leads there)


def load_state():
    try:
        S.update(json.load(open(STATE_FILE, encoding='utf-8')))
    except (OSError, ValueError):
        pass


def save_state():
    json.dump(S, open(STATE_FILE, 'w', encoding='utf-8'))


def lv(sk, name):
    return sk.get(name, (0, 0))[0]


def cap_raw(E):
    r = 0
    while (r + 1) ** 3 // 10 <= E:
        r += 1
    return r


def family(p):
    t = ANSI.sub('', p.cmd0('hp', 2.5))
    p.c.consume()
    head = t.split('\n')[0]
    for f in ('封山剑派', '天邪派', '振远镖局'):
        if f in head:
            return f
    return head[-30:]


def sync(p):
    """`hp` in this module's form, and the sparring loop's own figures (p.st) brought up to date.
    Raises when the game does not answer `hp` (the connection is gone)."""
    st = hp(p)
    if 'kee' not in st or 'exp' not in st or 'gin' not in st:
        raise ConnectionError('hp not answered: %r' % (st,))
    p.st.update(gin=st['gin'][0], kee=st['kee'][0], eff_kee=st['kee'][1], sen=st['sen'][0],
               water=st['water'][0], pot=st['pot'][0], exp=st['exp'][0])
    return st


def exercise_ok(sk):
    """`exercise` needs a mapped inner art, and `enable force <art>` needs the base skill."""
    return lv(sk, 'force') >= 1 and (lv(sk, 'fonxanforce') >= 1 or lv(sk, 'celestial') >= 1)


def default_art(sk):
    """The inner art to keep mapped: 天邪神功 once it exists, else 封山内功."""
    if os.path.exists(FLAG_TX) and lv(sk, 'celestial') >= 1:
        return 'celestial'
    return 'fonxanforce'


def read_force_map(p):
    """Which inner art is mapped, from the `enable` listing ("基本内功 (force)： 封山内功 …")."""
    t = say(p, 'enable', 0.3, 1.5)
    m = re.search(r'\(force\)：\s*(\S+)', t)        # the listing names the art by its id
    if not m or '无' in m.group(1):
        S['force_map'] = None
    elif 'celestial' in m.group(1) or '天邪神功' in m.group(1):
        S['force_map'] = 'celestial'
    else:
        S['force_map'] = 'fonxanforce'
    save_state()
    return S['force_map']


def map_force(p, sk, art):
    """Map an inner art - only when it is not mapped already: every `enable force`, even
    with the same art, sets the inner strength back to zero (cmds/std/enable.c)."""
    if S.get('force_map') == art:
        return True
    if lv(sk, art) < 1 or lv(sk, 'force') < 1:
        return False
    t = say(p, 'enable force %s' % art, 0.3, 1.5)
    S['force_map'] = art if 'Ok' in t else None
    log('inner art mapped: %s (%s)' % (art, 'Ok' if 'Ok' in t else t.strip()[:40]))
    save_state()
    return 'Ok' in t


def sword_mode(sk):
    return lv(sk, 'fonxansword') >= 1 and lv(sk, 'sword') >= 1


def attack_power(E, sk):
    """COMBAT_D->skill_power(me, <attack skill>, SKILL_USAGE_ATTACK) with sen = max_sen = 100."""
    L = lv(sk, 'sword') // 2 + lv(sk, 'fonxansword') if sword_mode(sk) else lv(sk, 'unarmed') // 2
    return E // 2 if L <= 0 else E + (L ** 3 // 3 // 100) * 100


def best_target(sk, E, c=None):
    """(chance to land a blow, target): only targets whose dodge power is above our attack
    power are worth potential.  A bare-handed attacker faces the doubled parry (do_attack)."""
    c = c or cfg()
    a = attack_power(E, sk)
    best = None
    for t in FARM:
        if t[0] in BAD_ROOMS:
            continue
        dp, pp = t[3], t[4] * (1 if sword_mode(sk) else 2)
        if dp <= a:
            continue
        hit = a / float(a + dp) * a / float(a + pp)
        if best is None or hit > best[0]:
            best = (hit, t)
    return best if best is None or best[0] >= c['farm_min'] else None


def won(text, tname):
    """Did the game declare the character the winner?  The winner says "承让", the loser
    "佩服" - and what the character itself says is shown to it as "你…", not by name."""
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('你') and '承让' in s:
            return True
        if s.startswith(tname) and any(w in s for w in LOST_WORDS):
            return True
    return False


def say(p, cmd, quiet=0.3, max_wait=2.0):
    t = p.cmd(cmd, 2.5)
    p.c.consume()
    t += p.c.drain(quiet=quiet, max_wait=max_wait)
    return ANSI.sub('', t)


def read(p, seconds):
    c = p.c
    end = time.time() + seconds
    t = ''
    while time.time() < end:
        c._pump()
        u = c.unread()
        if u:
            c.consume()
            t += u
        time.sleep(0.01)
    return ANSI.sub('', t)


def route_len(p, a, b_):
    """Steps from a to b_ with the bandit hill 卧龙岗 passable (its bandits never strike)."""
    H = b.HAZARD
    b.HAZARD = H - {'卧龙岗'}
    try:
        r = p.route(a, b_)
        return len(r) if r else None
    finally:
        b.HAZARD = H


def refill(p, back):
    """Walk to the nearest water room, fill the bag, come back."""
    cur = p.room()
    if cur is None:
        return False
    best = None
    for room in b.WATER_ROOMS:
        n = route_len(p, cur, room)
        if n is not None and (best is None or n < best[0]):
            best = (n, room)
    if best is None:
        log('refill: no water room reachable from %s' % cur)
        return False
    if not go_to(p, best[1]):
        return False
    t = say(p, 'fill wineskin', 0.5, 3.0)
    ok = '清水' in t or '装满' in t or '满满的' in t
    if not ok:
        log('fill -> %r' % t.strip()[:60])
    say(p, 'drink wineskin', 0.3, 2.0)
    return go_to(p, back) and ok


def water(p, back):
    """Drink; refill the bag at a water room when it is empty; come back to `back`."""
    r = txlib.drink(p)
    if r == 'none':
        tx_boot.recover(p)
        r = txlib.drink(p)
    if r == 'empty':
        if not refill(p, back):
            raise RuntimeError('cannot refill the water bag')
    return p.room() == back or go_to(p, back)


# ---- the lesson plan -------------------------------------------------------------------------------
def lesson_plan(sk, st, c=None):
    """(skill, goal) of the next lesson, or None.

    Fixed steps first: 基本内功 1 (an art can only be enabled on a known base skill), 封山内功 1,
    基本拳脚 2, 基本内功 13 (4 points of inner strength per exercise instead of 3), 基本剑法 1.
    Then, with the capacity of 50: 封山剑法 up to the cap the experience allows (learn.c: a
    level needs level^3/10 experience) - it is the parry AND the attack - then 基本剑法 up to
    the same cap (half an attack level each, and the attack level is exp + (sword/2 + art)^3/3),
    基本内功 20 (16 % more inner strength per kee exercised), 招架 only when configured (it grows by itself: +1 point per parried blow)."""
    c = c or cfg()
    E = st['exp'][0]
    cap = cap_raw(E)
    F, S_, P = lv(sk, 'fonxansword'), lv(sk, 'sword'), lv(sk, 'parry')
    fo = lv(sk, 'force')
    if fo < 1:
        return 'force', 1
    if lv(sk, 'fonxanforce') < 1:
        return 'fonxanforce', 1
    if lv(sk, 'unarmed') < 2:
        return 'unarmed', 2
    if fo < min(13, cap):
        return 'force', min(13, cap)
    if S_ < 1:
        return 'sword', 1
    if st['force'][1] < FORCE_GATE:
        return ('force', min(20, cap)) if fo < min(20, cap) else None
    # the fists: 柳家拳法 on 基本拳脚 lifts the bare-handed attack power by (unarmed/2 + art)^3/3.
    # 基本拳脚 only to 20 (柳淳风's limit for a betrayer).  Below 13,000 experience the art
    # goes to 10: 芳绫 (dodge power 16,200, parry 1,000) then pays from 11 % to 43 % up to
    # 13,500 experience - a stronger art would end her sooner (柳家拳法 21 at 5,300); from
    # 22,000 on to 40, when 独眼头陀 (81,300) pays 20..27 % during the whole climb.
    fist = None
    art = lv(sk, 'liuh-ken')
    if lv(sk, 'unarmed') < 20 and 20 <= cap:
        fist = ('unarmed', 20)
    elif art < min(40, cap):
        # the fist climb: +3 levels while the current rung still pays (10 %+ and the chunk
        # opens 5 %+ more - 芳绫 0.19 -> 0.41); straight to 40 when the rungs are dry
        # (芳绫 drops at punch 16,200, and the monk 81,300 needs the whole art; 采花妞 and
        # 兵器贩子 refuse bouts: attitude friendly).
        now_ = best_punch(sk, E, c)
        dry = now_ is None or now_[0] < 0.10
        nxt = min(40, cap) if dry else min(art + 3, 40, cap)
        if nxt > art:
            art_sk = dict(sk, **{'unarmed': (max(lv(sk, 'unarmed'), 20), 0, True), 'liuh-ken': (nxt, 0, True)})
            then = best_punch(art_sk, E, c)
            if then and (dry or then[0] >= now_[0] + 0.05):
                fist = ('liuh-ken', nxt)
    if fist:
        return fist
    # the sword base leads the art by five levels: `practice sword` lifts 封山剑法 towards
    # the base for kee only (base/5 + 1 points per 30 kee and 3 force, NO potential and NO
    # experience cap), so the potential pays for the base and the art follows for free.
    # 封山剑法 gets its own lesson only when the practice cannot close the gap (F >= base).
    if S_ < min(cap, c['sword_target']):
        return 'sword', min(cap, c['sword_target'])
    if F < min(cap, c['f_target']) and F >= S_:
        return 'fonxansword', min(cap, c['f_target'])
    if fo < min(20, cap):
        return 'force', min(20, cap)
    if P < min(cap, c['parry_target']):
        return 'parry', min(cap, c['parry_target'])
    return None


def teacher(skill):
    return (HALL_T, 'fighter') if skill in ('celestial',) or (skill == 'force' and os.path.exists(FLAG_TX)) \
        else (HALL_S, 'swordsman')


def sword_carried(p):
    """Is a sword in the inventory (the bamboo sword of 兵器储藏室)?"""
    t = ANSI.sub('', p.cmd0('i', 2.0))
    p.c.consume()
    return '竹剑' in t or 'Bamboo sword' in t


def dagger_carried(p):
    t = ANSI.sub('', p.cmd0('i', 2.0))
    p.c.consume()
    return '匕首' in t or 'Dagger' in t


def ensure_dagger(p):
    """The dagger is the spar shield: unmapped, so its attacks are void.  Buy one at the
    inn (50 coins) when none is carried; False when that is impossible (then the bouts are
    bare-handed, which wounds nobody either)."""
    if dagger_carried(p):
        return True
    room0 = p.room()
    log('no dagger: buying one at the inn')
    if not go_to(p, '饮风客栈'):
        return False
    t = say(p, 'buy dagger from waiter', 0.5, 3.0)
    ok = dagger_carried(p)
    log('buy dagger: %s' % ('ok' if ok else 'failed (%r)' % t.strip()[:60]))
    if room0 and p.room() != room0:
        go_to(p, room0)
    return ok


def ensure_sword(p):
    """Fetch the free bamboo sword from 兵器储藏室 when none is carried; back to the hall."""
    if sword_carried(p):
        return True
    log('no sword carried: fetching one from %s' % STORAGE)
    if not go_to(p, STORAGE):
        log('cannot reach %s' % STORAGE)
        return False
    for _ in range(4):
        t = say(p, 'get sword', 0.5, 2.0)
        if '竹剑' in t or 'Bamboo sword' in t:
            break
    ok = sword_carried(p)
    log('fetch sword: %s' % ('ok' if ok else 'FAILED (%r)' % t.strip()[:80]))
    if p.room() != HALL_S and not go_to(p, HALL_S):
        return ok
    return ok


def do_lessons(p, sk, st, out, deadline):
    """At a teacher's room: lessons while potential, gin and the plan allow.

    A lesson costs 150/teacher int + 150/own int gin (11 with 柳淳风), the first one of a
    skill twice as much (cmds/std/learn.c), and burns ALL the gin that is left when it is
    refused as "太累" - so it is only asked for with enough gin."""
    n = 0
    c = cfg()
    while time.time() < deadline:
        st = hp(p)
        if st['pot'][0] < 1:
            break
        need = lesson_plan(sk, st, c)
        if not need or teacher(need[0])[0] != p.room():
            break
        skill = need[0]
        if st['gin'][0] < (30 if lv(sk, skill) < 1 else 25):
            break
        if skill == 'fonxansword':
            map_force(p, sk, 'fonxanforce')     # "封山剑法必须配合封山派内功才能练"
            if not sword_carried(p) and not ensure_sword(p):
                break                           # no sword: the lessons are refused, fetch it first
            p.cmd('wield sword', 2.0)           # "你必须先找一把剑才能练剑法"
        elif skill == 'liuh-ken':
            p.cmd('unwield sword', 1.5)         # "练柳家拳法必须空手"
            p.cmd('unwield dagger', 1.5)
            S['stance'], S['fist_mapped'] = None, None
        t = say(p, 'learn %s from %s' % (skill, teacher(skill)[1]))
        if '有些心得' in t:
            n += 1
            if n % 10 == 1:
                out.extend(['', '> learn %s from %s' % (skill, teacher(skill)[1]), t.strip()])
            if '进步了' in t:
                sk[skill] = (lv(sk, skill) + 1, 0)
                st = hp(p)                      # a new level may change the plan
        else:
            out.extend(['', '> learn %s from %s' % (skill, teacher(skill)[1]), t.strip()])
            if '请教有关' in t:
                log('lesson %s not taught: %r' % (skill, t.strip()[:80]))
            break                               # refused, too tired, or no lesson offered
    p.c.consume()
    return n


# ---- stances ----------------------------------------------------------------------------------------
def parry_art(p, sk):
    """Parry with the better of the arts we know (the dagger is only a shield)."""
    art = 'fonxansword' if lv(sk, 'fonxansword') >= max(1, lv(sk, 'spring-blade')) else 'spring-blade'
    if lv(sk, 'parry') >= 1 and lv(sk, art) >= 1:
        p.cmd('enable parry %s' % art, 2.0)


def sword_stance(p, sk, force=False):
    """Sword in hand with 封山剑法 on it: the attack for the farm, practice and the duel.
    The game keeps the stance, so the commands are only sent when it changes."""
    if S.get('stance') == 'sword' and not force:
        return True
    if lv(sk, 'fonxansword') < 1 or lv(sk, 'sword') < 1:
        return False
    if S.get('force_map') != 'fonxanforce':
        map_force(p, sk, 'fonxanforce')
    p.cmd('unwield dagger', 1.0)
    p.cmd('wield sword', 1.5)
    if S.get('sword_mapped') != 'fonxansword':
        p.cmd('enable sword fonxansword', 1.5)
        S['sword_mapped'] = 'fonxansword'
    if S.get('parry_mapped') != 'fonxansword':
        parry_art(p, sk)
        S['parry_mapped'] = 'fonxansword'
    p.c.consume()
    S['stance'] = 'sword'
    return True


def bare_stance(p):
    if S.get('stance') == 'bare':
        return
    p.cmd('unwield dagger', 1.0)
    p.cmd('unwield sword', 1.0)
    p.c.consume()
    S['stance'] = 'bare'


def spar_stance(p, sk):
    """Dagger in hand, parry mapped, sword art mapped (it only acts with a sword in hand)."""
    if exercise_ok(sk):
        map_force(p, sk, default_art(sk))
    if lv(sk, 'fonxansword') >= 1 and S.get('sword_mapped') != 'fonxansword':
        p.cmd('enable sword fonxansword', 1.5)
        S['sword_mapped'] = 'fonxansword'
    if S.get('stance') != 'dagger':
        p.cmd('unwield sword', 1.0)
        p.cmd('wield dagger', 1.5)
        S['stance'] = 'dagger'
    parry_art(p, sk)
    S['parry_mapped'] = 'fonxansword' if lv(sk, 'fonxansword') >= max(1, lv(sk, 'spring-blade')) else 'spring-blade'


def parry_level2(p):
    sk = p.skills
    return sk.get('parry', (0, 0))[0] // 2 + max(sk.get('spring-blade', (0, 0))[0], sk.get('fonxansword', (0, 0))[0])


def apply_build2(p):
    """bot2.apply_build for this build (called by the sparring loop at every replan)."""
    spar_stance(p, p.skills)


def no_lessons(p):
    return []                                   # the plan here decides about potential


# ---- kee: exercise and practice -----------------------------------------------------------------------
def one_exercise(p, out, goal, st=None, big=True):
    """`exercise 100` at full kee, else `exercise 30`.  'done', 'refused' (gin/sen/kee too
    low, or the art not mapped) - only a done exercise answers "你坐下来运气用功…"; the
    refusal "你现在精力不够，无法控制内息的流动！" contains the same word 流动."""
    st = st or hp(p)
    n = 100 if big and st['kee'][0] >= 100 else 30
    t = say(p, 'exercise %d' % n, 0.2, 1.5)
    if '坐下来' not in t:                      # only a done exercise begins with "你坐下来运气用功"
        if '必须先用' in t:
            sk = skills(p)
            map_force(p, sk, default_art(sk))
        elif not any(w in t for w in ('不够', '太差')):
            log('exercise -> %r' % t.strip()[:60])
        return 'refused'
    if '内力增强了' in t:
        st = hp(p)
        for mark in (50, 100, 150, 200):
            if st['force'][1] >= mark and not os.path.exists(os.path.join(MARKS, 'force%d' % mark)):
                open(os.path.join(MARKS, 'force%d' % mark), 'w').write(now())
                log('inner-strength capacity %d' % st['force'][1])
                snapshot(p.c, 'F-force%d' % mark, '内力上限达到 %d' % mark, extra_cmds=('enable', 'hp'), phase='train')
    return 'done'


def practice_base(sk):
    """The higher of the two base skills `practice` can draw on for 封山剑法."""
    if lv(sk, 'fonxansword') < 1:
        return 0
    return max(lv(sk, 'sword'), lv(sk, 'parry'))


def practice_open(sk, st):
    """Can `practice` raise 封山剑法 just now?  (It needs the capacity of 50, a sword in
    hand, 封山内功 mapped, 30 kee and 3 force; see cmds/std/practice.c and fonxansword.c.)"""
    return lv(sk, 'sword') >= 1 and lv(sk, 'fonxansword') >= 1 and lv(sk, 'fonxansword') < practice_base(sk) \
        and st['force'][1] >= FORCE_GATE


def one_practice(p, sk, out, st=None):
    """One `practice sword` / `practice parry`: 封山剑法 towards the base skill, for 30 kee
    and 3 force.  'done', 'refused', or None when it cannot apply.  The game prints
    "你的封山剑法进步了！" for every practice that was done; whether that was a level is
    read from `skills` later."""
    if not practice_open(sk, st or hp(p)) or lv(sk, 'force') < 1 or p.room() is None:
        return None
    st = st or hp(p)
    if st['kee'][0] < 30 or st['force'][0] < 3:
        return 'refused'
    if not sword_stance(p, sk):
        return None
    # `practice <base>` raises the art mapped on that base by base/5 + 1 points: the sword
    # carries 封山剑法 anyway, 招架 only once 封山剑法 has outgrown 春风快刀 (else it is the
    # blade art, which asks for a blade: "你必须先找一把刀，才能练刀法")
    if lv(sk, 'parry') >= lv(sk, 'sword') and lv(sk, 'fonxansword') >= max(1, lv(sk, 'spring-blade')):
        base = 'parry'
        if S.get('parry_mapped') != 'fonxansword':
            p.cmd('enable parry fonxansword', 1.5)
            p.c.consume()
            S['parry_mapped'] = 'fonxansword'
    else:
        base = 'sword'
    t = say(p, 'practice %s' % base, 0.2, 1.5)
    if '进步了' in t:
        return 'done'
    if not any(w in t for w in ('不够', '战斗中')):
        log('practice -> %r' % t.strip()[:70])
    return 'refused'


def kee_turn(p, sk, st, out, c, big=True):
    """Spare kee, one action: practice while 封山剑法 is below its base skill (for kee
    instead of potential), otherwise the inner-strength capacity up to its goal.
    'done', 'refused' (wait a little), or None when nothing applies."""
    if not exercise_ok(sk) or st['kee'][0] < 31 or st['sen'][2] < 71 or st['gin'][2] < 71:
        return None
    if S.get('force_map') is None and not map_force(p, sk, default_art(sk)):
        return None
    if practice_open(sk, st):
        r = one_practice(p, sk, out, st)
        if r:
            return r
    if st['force'][1] < c['max_force_goal']:
        return one_exercise(p, out, c['max_force_goal'], st, big)
    return None


def kee_now(st=None):
    """Kee as tracked since the last reading.  heal_up() (feature/damage.c) adds
    con/3 + force/10 every 6..15 heartbeats; con/3 alone is 10 per ~10.5 s, so the track
    counts 0.9 a second and never more than the effective kee - a low guess only skips a
    turn, a high one could take kee below the flee threshold.  A reading passed in resets
    the track."""
    if st is not None:
        S['kee0'], S['kee_t'], S['kee_eff'] = st['kee'][0], time.time(), st['kee'][1]
        return st['kee'][0]
    k = S.get('kee0', 0.0) + 0.9 * (time.time() - S.get('kee_t', time.time()))
    return min(k, float(S.get('kee_eff', k)))


def kee_spend(n):
    S['kee0'], S['kee_t'] = kee_now() - n, time.time()


def kee_burst(p, sk, st, out, c, name, limit):
    """Up to `limit` kee turns between the bouts of the farm, without an `hp` before each:
    the kee is tracked.  Kee is never taken below the flee threshold: the character flees a
    fight automatically at 25 % of its kee (`set wimpy 25`), which would throw it out of
    the room in the middle of the farm.  Returns the number of turns done."""
    floor = 31 if name in HARMLESS else 60        # the few that hit back: keep 40 after the turn
    kee_now(st)
    done = 0
    for _ in range(limit):
        k = kee_now()
        if k - 30 < floor:
            break
        est = dict(st)
        eff = st['kee'][1] or k
        est['kee'] = (int(k), eff, int(k) * 100 // eff, st['kee'][3])
        r = kee_turn(p, sk, est, out, c, big=False)
        if r != 'done':
            break
        kee_spend(30)
        done += 1
    return done


# ---- stage: join 封山剑派 ----------------------------------------------------------------------------
def join_swordsman(p, out):
    """The free bamboo sword, then 柳淳风: `apprentice` (he recruits at once)."""
    if not go_to(p, STORAGE):
        return False
    for _ in range(4):
        t = say(p, 'get sword', 0.5, 2.0)
        if '竹剑' in t:
            break
    t = ANSI.sub('', p.cmd0('i', 2.5))
    p.c.consume()
    if 'Bamboo sword' not in t and '竹剑' not in t:
        log('no bamboo sword in %s: %r' % (STORAGE, t.strip()[:120]))
        return False
    if not go_to(p, HALL_S):
        return False
    snapshot(p.c, 'F0', '改投封山剑派之前', extra_cmds=('i', 'skills', 'hp'), phase='train')
    fam = ''
    for i in range(4):
        out.extend(['', '> apprentice master swordsman', say(p, 'apprentice master swordsman', 0.8, 4.0).strip()])
        time.sleep(1.0)
        fam = family(p)
        if fam == '封山剑派':
            open(FLAG_FS, 'w').write('joined %s\n' % now())
            log('now a disciple of 封山剑派')
            snapshot(p.c, 'F1', '成为封山剑派弟子（背离振远镖局）', extra_cmds=('i', 'skills', 'hp'), phase='train')
            return True
    log('could not join 封山剑派 (hp head: %s)' % fam)
    return False


def join_tianxie(p, out):
    """Second change of sect (天邪派): the power-up of 天邪神功, and 天邪神功 / 基本内功 to 33
    from 萧辟尘 as a non-disciple.  柳淳风 then teaches nothing more above 49 (non-disciple
    rule), so this is done only once 封山剑法 is where it should be."""
    if not go_to(p, HALL_T):
        return False
    snapshot(p.c, 'T0', '改投天邪派之前（封山剑派弟子）', extra_cmds=('i', 'skills', 'hp'), phase='train')
    t = say(p, 'apprentice master fighter', 1.5, 5.0)
    out.extend(['', '> apprentice master fighter', t.strip()])
    if '请安' not in t:
        t = say(p, 'swear 守门规', 1.5, 5.0)
        out.extend(['', '> swear 守门规', t.strip()])
    time.sleep(1.0)
    if family(p) != '天邪派':
        log('could not join 天邪派 (hp head: %s)' % family(p))
        return False
    for _ in range(6):
        t = say(p, 'learn celestial from fighter', 0.5, 2.5)
        out.extend(['', '> learn celestial from fighter', t.strip()])
        if '请教有关' in t:
            break
        if any(w in t for w in REFUSALS):
            return False
        time.sleep(6)
    t = say(p, 'enable', 0.5, 2.0)
    out.extend(['', '> enable', t.strip()])
    read_force_map(p)
    open(FLAG_TX, 'w').write('joined %s\n' % now())
    log('now a disciple of 天邪派 (inner art mapped: %s)' % S.get('force_map'))
    snapshot(p.c, 'T1', '改投天邪派（向萧辟尘立誓），天邪神功可运', extra_cmds=('i', 'skills', 'hp'), phase='train')
    return True


def power_up(p, sk, st):
    """One power-up of 天邪神功 if the moment is right (bellicosity: attacks every heartbeat)."""
    if not os.path.exists(FLAG_TX) or lv(sk, 'celestial') < 1 or S['bel'] >= cfg()['bel_goal']:
        return False
    if st['force'][0] < 100 or time.time() < S['power_until']:
        return False
    if not map_force(p, sk, 'celestial'):         # only force built up with this art mapped counts
        return False
    t = say(p, 'exert powerup', 0.2, 1.5)
    skill = lv(sk, 'force') // 2 + lv(sk, 'celestial')
    if '运起天邪神功' in t:
        S['bel'] += 100 + skill // 2
        S['power_until'] = time.time() + skill + 2
        log('power-up: bellicosity about %d' % S['bel'])
        return True
    if '内力不够' in t:
        time.sleep(2)
    else:
        S['power_until'] = time.time() + 8
    return False


# ---- blocks -----------------------------------------------------------------------------------------
def base_block(p, minutes, out, c):
    """Lessons at a teacher's room, and whatever kee allows besides."""
    t0 = time.time()
    idle0 = None
    exercises = lessons = 0
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if not p.alive():
            raise ConnectionError('closed')
        c = cfg()
        st = hp(p)
        sk = skills(p)
        if st['water'][0] < 60:
            if not water(p, p.room()):
                break
            continue
        busy = False
        n = do_lessons(p, sk, st, out, min(time.time() + 60, t0 + minutes * 60))
        lessons += n
        if n:
            busy = True
            sk = skills(p)                     # the lessons changed the levels
            map_force(p, sk, default_art(sk))
            st = hp(p)                         # and the gin
        r = kee_turn(p, sk, st, out, c)
        if r == 'done':
            busy = True
            exercises += 1
        elif r == 'refused':
            time.sleep(5)                      # gin, sen or kee are coming back
        if busy:
            idle0 = None
        else:
            if power_up(p, sk, st):
                continue
            if idle0 is None:
                idle0 = time.time()
            if time.time() - idle0 > 90:
                break                          # nothing to learn and no kee: the next activity's turn
            time.sleep(4)
    sk = skills(p)
    log('base block in %s: %d kee turns (exercise/practice), %d lessons; %s' % (p.room(), exercises, lessons, hp(p)))
    spar_stance(p, sk)


def farm_block(p, minutes, out, c):
    """Bare-handed bouts on an NPC that holds a weapon it has no mapped skill for: it never
    strikes back, every landed blow of ours ends the bout and is +1 experience and +1
    potential (77 %) as long as its dodge power is above our attack power.  Bare hands
    leave no wound; the kee damage is back within a heal tick, so a refusal ("并不想跟你
    较量" below 90 % kee) is answered again a few seconds later."""
    sk = skills(p)
    st = hp(p)
    b_ = best_punch(sk, st['exp'][0], c)
    w_ = best_target(sk, st['exp'][0], c)          # the sword lands on the big rungs (官兵, 武官...)
    if b_ is None and w_ is None:
        return 'no target'
    if b_ is None or (w_ is not None and w_[0] > b_[0]):
        chance, t, mode = w_[0], w_[1], 'sword'
    else:
        chance, t, mode = b_[0], b_[1], 'fist'
    room, tid, name, copies = t[0], t[1], t[2], t[5]
    if p.room() != room and not go_to(p, room):
        BAD_ROOMS.add(room)
        log('farm: cannot reach %s' % room)
        return 'unreachable'
    if mode == 'sword':
        sword_stance(p, sk)
    else:
        fist_stance(p, sk)
    t0 = time.time()
    hits = bouts = strikes = refused = 0
    buf = ''
    last_win = last_hp = time.time()
    rest, missing, missing_t, fighting, down = {}, set(), {}, False, False
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if not p.alive():
            raise ConnectionError('closed')
        text = read(p, 1.0)
        for line in text.split('\n'):
            l = line.strip()
            if my_strike(l) or (mode == 'sword' and l.startswith('你') and any(w in l for w in SWORD_BLOWS)):
                strikes += 1
            elif '眼前一黑' in l or '慌里慌张' in l:
                down = True
                buf = ''
        if not fighting and not down:
            now_ = time.time()
            for k in [k for k, t in missing_t.items() if now_ > t]:
                missing.discard(k)
                missing_t.pop(k, None)
            free = [i for i in range(1, copies + 1) if i not in missing and rest.get(i, 0) <= now_]
            if free:
                i = free[bouts % len(free)]
                r = start_bout(p, tid, i, copies)
                strikes += sum(1 for l in r.split('\n') if my_strike(l.strip()))
                if any(w in r for w in ACCEPTED) or '加油' in r:
                    fighting = True
                elif '并不想' in r:
                    refused += 1
                    rest[i] = now_ + 6          # below 90 % kee: back within one or two heal ticks
                elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                    missing.add(i)              # a busy moment reads like a missing NPC: retry
                    missing_t[i] = now_ + 60    # after a minute, not for the rest of the block
                else:
                    rest[i] = now_ + 15
            buf += r
        buf += text
        if won(buf, name):
            hits += 1
            bouts += 1
            last_win = time.time()
            buf = ''
            fighting = False
        if len(buf) > 4000:
            buf = buf[-2000:]
        now_ = time.time()
        if now_ - last_hp > 30:
            last_hp = now_
            st = hp(p)
            if down or p.room() != room:
                log('farm: knocked out or fled in %s: kee %s, in %s' % (room, st['kee'], p.room()))
                down, fighting, buf = False, False, ''
                active_stop(p)
                if st['kee'][0] < RESUME_KEE:
                    time.sleep(10)
                    continue
                if not go_to(p, room):
                    break
            if st['water'][0] < 60 and not water(p, room):
                break
            if st['pot'][0] >= 97:
                log('farm: the unspent potential is at its cap of 100 - off to the lessons')
                break
        if fighting and now_ - last_win > 240:
            active_stop(p)                     # nothing lands: a fresh start
            fighting, buf = False, ''
            last_win = time.time()
        if not fighting:
            time.sleep(0.5)
    active_stop(p)
    S['farm_bouts'] += bouts
    S['farm_hits'] += hits
    save_state()
    st = hp(p)
    mins = (time.time() - t0) / 60
    S.setdefault('strike_rate', {})[name] = round(strikes / max(0.5, mins))
    log('farm block in %s vs %s (chance %.2f): %d hits in %d strikes (%d/min), %d refused, %.0f min; %s' % (
        room, name, chance, hits, strikes, strikes / max(0.5, mins), refused, mins, st))
    return 'ok'


HARMLESS = tuple(t[2] for t in FARM if t[2] != '彩衣少女')




def my_strike(line):
    """One attack line of ours (bare hands, 柳家拳法 or 封山剑法)."""
    return line.startswith('你') and any(w in line for w in FIST_BLOWS + SWORD_BLOWS)


def active_stop(p):
    """End every bout we are in (`surrender`: the game drops all enemies on both sides)."""
    p.cmd('surrender', 2.0)
    p.c.consume()


def start_bout(p, tid, k, copies=1):
    """`fight <id> <n>` and its answer (the acceptance, "加油" when already fighting, or the
    refusal).  With a single copy the short form alternates with the numbered one: the game
    kicks a player after 31 identical inputs in a row (feature/alias.c)."""
    n = S['bouts'] = S.get('bouts', 0) + 1
    forms = ['fight %s %d' % (tid, k)] if copies > 1 else ['fight %s' % tid, 'fight %s %d' % (tid, k)]
    t = p.cmd(forms[n % len(forms)], 2.0)
    p.c.consume()
    return ANSI.sub('', t) + read(p, 0.6)


# ---- partners: bare-handed attackers (their blows leave no wound) -----------------------------------
# room, id, name, copies, attack power, dodge power, bare damage, attacks per heartbeat, max kee
PARTNERS = [
    # verified from the sources: no wield() in the file, so their blows leave no wound.  昭仪
    # (后院书房) looked bare-handed in the old bot's table but wields a 柳玉刀: never again.
    ('棺材铺', 'waiter', '伙计', 8, 10000, 15200, 22.5, 0.39, 1000),     # unarmed 60, parry 60, dodge 70, str 30, cor 35
    ('天井2', 'shyuan', '玄和', 1, 1300, 1300, 19.0, 0.08, 350),        # cor low: 0.08 attacks a heartbeat (measured)
    ('镇北肉铺', 'butcher', '郑屠夫', 1, 44166, 44100, 21.5, 0.33, 220),   # unarmed 100 (not mapped), str 29
    ('江北渡口', 'boater', '船夫', 1, 43100, 43100, 20.0, 0.22, 220),    # unarmed 100 (not mapped), str 27
    ('张百万家2', 'guard', '保镖', 5, 343300, 453600, 21.5, 0.62, 800),   # unarmed 200 (not mapped), str 29, cor 56
]
FIST_BLOWS = ('挥拳攻击', '一抓', '狠狠地踢了一脚', '捶去', '用力挥出一拳',
              '古松挂月', '傲雪冬梅', '孤崖听涛', '荒山虎吟')
SWORD_BLOWS = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')


def parry_power(E, sk):
    """Our parry power with a weapon in hand (COMBAT_D->skill_power for "parry")."""
    L = lv(sk, 'parry') // 2 + max(lv(sk, 'fonxansword'), lv(sk, 'spring-blade'))
    return E + (L ** 3 // 3 // 100) * 100


def dodge_power(E, sk):
    """Our dodge power.  Without the skill it is experience / 2 - but every blow we dodge
    for experience also adds a point to `dodge` (do_attack), and from level 2 on the power
    is experience + (dodge/2)^3/3: a partner then pays only while the experience is below
    his attack power (伙计 to 10,000, 小兵 / 郑屠夫 to 42,600)."""
    d = lv(sk, 'dodge')
    L = d // 2
    if L <= 0:
        return E // 2
    return E + (L ** 3 // 3 // 100) * 100


def punch_power(E, sk):
    """Bare-handed attack power: exp + (基本拳脚/2 + 柳家拳法)^3/3."""
    L = lv(sk, 'unarmed') // 2 + lv(sk, 'liuh-ken')
    return E + (L ** 3 // 3 // 100) * 100


def fist_stance(p, sk):
    """Empty hands, 柳家拳法 on 拳脚 once it is known."""
    if S.get('stance') != 'fist':
        p.cmd('unwield dagger', 1.0)
        p.cmd('unwield sword', 1.0)
        p.c.consume()
        S['stance'] = 'fist'
    if lv(sk, 'liuh-ken') >= 1 and S.get('fist_mapped') != 'liuh-ken':
        t = p.cmd('enable unarmed liuh-ken', 2.0)
        p.c.consume()
        S['fist_mapped'] = 'liuh-ken' if 'Ok' in t else None
        if 'Ok' not in t:
            log('enable unarmed liuh-ken -> %r' % t.strip()[:60])


def shield_stance(p, sk):
    """Dagger in hand only to parry with (its own attack is void: no art is mapped on it)."""
    if S.get('stance') != 'dagger':
        p.cmd('unwield sword', 1.0)
        p.cmd('wield dagger', 1.5)
        p.c.consume()
        S['stance'] = 'dagger'
    parry_art(p, sk)
    S['parry_mapped'] = 'fonxansword' if lv(sk, 'fonxansword') >= max(1, lv(sk, 'spring-blade')) else 'spring-blade'


def best_punch(sk, E, c=None):
    """(chance to land a blow, target) for bare-handed bouts: only targets whose dodge power
    is above our attack power are worth anything; a bare-handed attacker faces the doubled
    parry of an armed target (COMBAT_D->do_attack)."""
    c = c or cfg()
    a = punch_power(E, sk)
    best = None
    for t in FARM:
        if t[0] in BAD_ROOMS:
            continue
        dp, pp = t[3], t[4] * 2
        if dp <= a:
            continue
        hit = a / float(a + dp) * a / float(a + pp)
        if best is None or hit > best[0]:
            best = (hit, t)
    return best if best is None or best[0] >= c['farm_min'] else None


def brawl_model(sk, st, pt):
    """What bouts against the copies of one partner are worth just now, or None.

    D        share of his blows we turn aside (the dodge roll first - our dodge power is
             experience / 2 - then the doubled parry: he is bare-handed, we hold a weapon);
    k        copies to face at once: enough that their blows use up the kee the inner
             strength brings back (con/3 + force/10 per heal tick), at most four (the game's
             MAX_OPPONENT) - and never more than the room holds;
    rate     experience an hour: +1 for every blow deflected (61 %) while his attack power is
             above our dodge power, times the share of the time the kee allows;
    sword    our own blows count too (attack power below his dodge power) and he has the kee
             for a few wounds: the sword, else the dagger."""
    room, tid, name, copies, ap, dp, dmg, q, kee = pt
    E = st['exp'][0]
    md = dodge_power(E, sk)                        # ours (dp is his dodge power)
    if md >= ap:
        return None
    pp = parry_power(E, sk)
    pd_ = md / float(md + ap)
    D = pd_ + (1 - pd_) * (2 * pp) / float(2 * pp + ap)
    regen = (10 + min(st['force'][1], 60) / 10.0) / 10.5 * 3600
    per_copy = q * 3600 * (1 - D) * dmg
    k = copies if per_copy <= 0 else int(1.25 * regen / per_copy)
    k = max(1, min(k, copies, 4))
    if per_copy * k > 1.25 * regen:
        # more blows land than kee grows back: fight from 100 to GIVE_KEE, then get it back
        up = (100.0 - GIVE_KEE) * regen / ((100.0 - RESUME_KEE + 45.0) * regen + (RESUME_KEE - GIVE_KEE) * per_copy * k)
    else:
        up = 1.0
    # 2026-11-28: our weapon never attacks in a spar.  A sword hit wounds the partner
    # (eff_kee grows back one point per 10.5 s tick) and an NPC refuses bouts below 90 %
    # kee: measured live, a sword hit on the 伙计 costs about five minutes of refusals -
    # 11 bouts and 9 experience in 25 minutes.  With the dagger (no mapped art -> the
    # weapon daemon finds no action -> the attack is void) or bare hands the bouts flow.
    raw = k * q * 3600 * D * 0.61 * up
    calib = S.get('spar_calib', 1.0)
    return dict(D=D, k=k, rate=raw * calib, raw=raw, per_copy=per_copy, uptime=up, sword=False)


def best_brawl(sk, st, c=None):
    """(model, partner) with the best expected experience an hour, or None."""
    best = None
    for pt in PARTNERS:
        if pt[0] in BAD_ROOMS or pt[2] in armed:
            continue
        m = brawl_model(sk, st, pt)
        if m and (best is None or m['rate'] > best[0]['rate']):
            best = (m, pt)
    return best


def spar_block(p, minutes, brawl, out, c):
    return brawl_block(p, minutes, brawl[1], out, c)


def brawl_block(p, minutes, pt, out, c):
    """Bouts against copies of a bare-handed partner, a weapon in hand to parry with.

    Every blow of his that we turn aside is +1 experience (61 %) while his attack power is
    above our dodge power; every blow of ours that lands ends that bout (+1 experience and
    +1 potential when our attack power is below his dodge power).  The kee is tracked
    between two `hp`: below GIVE_KEE the bouts are given up (`surrender` ends them all at
    once) and nothing starts before RESUME_KEE - the game's own flight at 25 % would throw
    the character out of the room.  A copy our sword has hit is left alone until its wounds
    have closed (effective kee grows back by one per heal tick; it refuses bouts below 90 %)."""
    room, tid, name, copies, ap, dp, dmg, q, kee_p = pt
    sk = skills(p)
    st = hp(p)
    m = brawl_model(sk, st, pt)
    if m is None:
        return 'no partner'
    if p.room() != room and not go_to(p, room):
        BAD_ROOMS.add(room)
        log('brawl: cannot reach %s' % room)
        return 'unreachable'
    if not dagger_carried(p) and not ensure_dagger(p):
        fist_stance(p, sk)                         # broke and no dagger: bare hands, same idea
    else:
        shield_stance(p, sk)
    k, D = m['k'], m['D']
    t0 = time.time()
    st0 = dict(st)
    hits = losses = refused = strikes = 0
    active, rest, missing, missing_t, down = [], {}, set(), {}, False
    wound = [0.0] * (copies + 2)
    last_hp = time.time()
    kee_now(st)
    eff0 = st['kee'][1]
    log('brawl in %s vs %s x%d: D %.2f, k %d, about %.0f/h, %s; %s' % (
        room, name, copies, D, k, m['rate'], 'sword' if m['sword'] else 'dagger', st))
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if not p.alive():
            raise ConnectionError('closed')
        text = read(p, 1.0)
        # (1) what the game said
        for line in text.split('\n'):
            l = line.strip()
            if not l:
                continue
            if '承让' in l or '佩服，佩服' in l or '果然高明' in l:
                j = active.pop(0) if active else 0
                if ('承让' in l) == l.startswith('你'):      # the winner says 承让
                    hits += 1
                    wound[j] += 15          # my dagger hit wounds the partner: 15 eff_kee
                else:
                    losses += 1
                    kee_spend(dmg)
            elif my_strike(l):
                strikes += 1
            elif '眼前一黑' in l or '慌里慌张' in l:
                down = True
        # (2) the kee: give the bouts up in time
        kee = kee_now()
        if active and kee < GIVE_KEE:
            active_stop(p)
            active = []
            kee = kee_now()
        # (3) keep k bouts going
        while not down and len(active) < k and kee >= RESUME_KEE \
                and kee >= GIVE_KEE + 24 * (len(active) + 1) * (1.5 - D):
            now_ = time.time()
            for k in [k for k, t in missing_t.items() if now_ > t]:
                missing.discard(k)
                missing_t.pop(k, None)
            free = [i for i in range(1, copies + 1) if i not in missing and i not in active
                    and rest.get(i, 0) <= now_ and wound[i] <= 0.08 * kee_p]
            if not free:
                break
            i = free[S.get('bouts', 0) % len(free)]
            r = start_bout(p, tid, i, copies)
            strikes += sum(1 for l in r.split('\n') if my_strike(l.strip()))
            if any(w in r for w in ACCEPTED) or '加油' in r:
                active.append(i)
            elif '并不想' in r:
                refused += 1                # his kee is under 90 %: healing, not a wound of ours
                rest[i] = now_ + 30         # probe again in half a minute
            elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                missing.add(i)                  # same as above: a minute, not the whole block
                missing_t[i] = now_ + 60
            else:
                rest[i] = now_ + 10
            kee = kee_now()
        # (4) wounds close; a reading now and then; water; potential
        now_ = time.time()
        if now_ - last_hp > 20:
            dt = now_ - last_hp
            for i in range(len(wound)):
                wound[i] = max(0.0, wound[i] - dt / 10.5)
            last_hp = now_
            st = hp(p)
            kee = kee_now(st)
            if st['kee'][1] < eff0 - 8:
                # a bare-handed partner cannot wound: this one holds a weapon - leave, for good
                log('brawl: %s WOUNDS us (effective kee %d, was %d): armed, never again' % (name, st['kee'][1], eff0))
                BAD_ROOMS.add(room)
                armed.add(name)
                active_stop(p)
                break
            if down or p.room() != room:
                log('brawl: knocked out or fled in %s: kee %s, in %s' % (room, st['kee'], p.room()))
                down = False
                active = []
                active_stop(p)
                if st['kee'][0] < RESUME_KEE:
                    time.sleep(10)
                    continue
                if not go_to(p, room):
                    break
            if st['water'][0] < 60 and not water(p, room):
                break
            if st['pot'][0] >= 97:
                log('brawl: the unspent potential is at its cap of 100 - off to the lessons')
                break
        if not active:
            time.sleep(1.5)
    active_stop(p)
    st = hp(p)
    S['brawl_hits'] = S.get('brawl_hits', 0) + hits
    S['brawl_losses'] = S.get('brawl_losses', 0) + losses
    # recalibrate: what the hour actually brought vs what the model promised (the model's
    # deflection share is systematically optimistic while the parry levels are still low)
    gain = st['exp'][0] - st0['exp'][0]
    mins = max(2.0, (time.time() - t0) / 60.0)
    if m.get('raw'):
        ratio = (gain * 60.0 / mins) / m['raw']
        if 0.001 <= ratio <= 10:
            S['spar_calib'] = round(0.5 * S.get('spar_calib', 1.0) + 0.5 * ratio, 4)
            log('spar calibration: measured %.0f/h vs model %.0f/h -> calib %.3f' % (
                gain * 60.0 / mins, m['raw'], S['spar_calib']))
    save_state()
    log('brawl block in %s vs %s x%d (D %.2f, k %d, %s): %d hits, %d blows taken, %d refused, '
        '%d strikes in %.0f min; %s' % (room, name, copies, D, k, 'sword' if m['sword'] else 'dagger',
                                        hits, losses, refused, strikes, (time.time() - t0) / 60, st))
    return 'ok'



def status(p, note, sk=None):
    try:
        st = hp(p)
        sk = sk or skills(p)
        a = attack_power(st['exp'][0], sk)
        with open(STATUS, 'w', encoding='utf-8') as fh:
            fh.write('%s %s\nexp=%d pot=%d kee=%d/%d gin=%d%% water=%d force=%d/%d sword=%d F=%d parry=%d '
                     'base_force=%d celestial=%d attack_level=%d attack_power=%d cap=%d farm=%d/%d '
                     'online=%.1fh room=%s\n' % (
                         time.strftime('%H:%M:%S'), note, st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1],
                         st['gin'][2], st['water'][0], st['force'][0], st['force'][1], lv(sk, 'sword'),
                         lv(sk, 'fonxansword'), lv(sk, 'parry'), lv(sk, 'force'), lv(sk, 'celestial'),
                         lv(sk, 'sword') // 2 + lv(sk, 'fonxansword'), a, cap_raw(st['exp'][0]),
                         S['farm_hits'], S['farm_bouts'], mud_age() / 3600.0, p.room()))
    except Exception as e:
        log('status: %r' % e)


BAD_ROOMS = set()
armed = set()
ZHU = '场院前厅'                                # 朱鸿雪, u/cloud/god2.c: the quest giver
QUEST_TARGETS = {
    '旅客': ('饮风客栈', 'traveller', 'bare', 0),
    '蝴蝶': ('翠绿的小草坪', 'butterfly', 'bare', 0),
    '野狗': ('黄土小径2', 'dog', 'bare', 0),
    '魏无极': ('书院', 'teacher', 'bare', 0),
    '书生': ('曲桥5', 'scholar', 'bare', 10),
    '收破烂的': ('雪亭镇街道', 'scavenger', 'bare', 10),
    '李师师': ('怡红院二楼', 'girl', 'bare', 10),
    '农夫': ('雪亭镇街道4', 'farmer', 'bare', 20),
    '卖包子的': ('福林大街5', 'seller', 'bare', 30),
    '卖糖葫芦的': ('南门广场', 'chapman', 'bare', 30),
    '卖饼大叔': ('福林大街', 'vendor', 'bare', 30),
    '乞丐': ('斋院', 'beggar', 'bare', 100),
    '仆役': ('柴房', 'servant', 'bare', 100),
    '武馆弟子': ('淳风武馆教练场', 'trainee', 'bare', 100),
    '疯狗': ('青石官道', 'dog', 'bare', 100),
    '家丁': ('福林酒楼2', 'servant', 'bare', 500),
    '进香客': ('石英岩石阶3', 'guest', 'bare', 600),
    '杜宽': ('雪亭驿', 'officer', 'bare', 800),
    '岩蛭': ('岩洞', 'leech', 'bare', 1000),
    '柳绘心': ('书房', 'liuh', 'bare', 1000),
    '药僧': ('流云轩', 'bonze', 'bare', 1800),
    '知客僧': ('山烟寺前广场', 'bonze', 'bare', 2000),
    '肥岩蛭': ('岩洞2', 'leech', 'bare', 3000),
    '飞贼': ('张家花园', 'thief', 'bare', 3000),
    '大岩蛭': ('岩穴', 'leech', 'bare', 4000),
    '跛僧人': ('庭园', 'bonze', 'bare', 4000),
    '圆春': ('后厅', 'yuan', 'bare', 5000),
    '巨岩蛭': ('岩穴', 'leech', 'bare', 10000),
    '狼狗': ('松树林3', 'dog', 'bare', 10000),
    '鸨母': ('怡红院', 'mother', 'risky', 10),
    '船夫': ('江北渡口', 'boater', 'risky', 1500),
    '郑屠夫': ('镇北肉铺', 'butcher', 'risky', 2500),
    '李火狮': ('淳风武馆教练场', 'trainer', 'risky', 3000),
    '惜春': ('内书房2', 'shi-chung', 'risky', 5000),
    '化缘和尚': ('斋院', 'monk', 'risky', 10000),
    '疯老头子': ('林间小路', 'man', 'risky', 40000),
    '老兵': ('小兵营帐2', 'guard', 'risky', 40000),
    '安惜迩': ('安记钱庄', 'annihir', 'risky', 200000),
    '莫欣芳': ('翠湘阁', 'shinfun', 'risky', 200000),
    '邢千慧': ('缀芳阁', 'huei', 'risky', 250000),
    '李信': ('副将营帐', 'general', 'risky', 400000),
    '严廷殷': ('将军营帐', 'master', 'risky', 900000),
    '樵夫': ('桑邻药铺', 'woodcutter', 'safe', 140),
    '扫地僧': ('塔林', 'bonze', 'safe', 200),
    '王铁匠': ('打铁铺子', 'wang', 'safe', 400),
    '宝官': ('赌场2', 'judge', 'safe', 500),
    '弈者': ('香茗坊二楼', 'player', 'safe', 500),
    '茶工': ('茶场', 'worker', 'safe', 500),
    '裁缝': ('布庄', 'tailor', 'safe', 500),
    '彩衣少女': ('碎石小径', 'girl', 'safe', 1000),
    '杂货贩': ('杂货铺', 'seller', 'safe', 1000),
    '玄真': ('石英岩石阶2', 'xuan', 'safe', 1500),
    '芳绫': ('禁闭房', 'funlin', 'safe', 2000),
    '贵公子': ('福林酒楼2', 'youngman', 'safe', 2500),
    '昭仪': ('后院书房', 'zauyi', 'safe', 4000),
    '土匪爪牙': ('山路转角', 'bandit', 'safe', 6000),
    '卧龙岗强盗': ('卧龙岗', 'gangster', 'safe', 10000),
    '趟子手': ('镖局', 'bfighter', 'safe', 10000),
    '僵尸侍者': ('灵心观大殿', 'trainer', 'safe', 14000),
    '土匪首领': ('山路转角', 'bandit', 'safe', 14000),
    '兵器贩子': ('兵器屋', 'weaponor', 'safe', 20000),
    '刘安禄': ('淳风武馆大门', 'liu', 'safe', 20000),
    '僵尸护法': ('灵心观大殿', 'tfighter', 'safe', 50000),
    '后备兵': ('兵器库', 'guard', 'safe', 50000),
    '小兵': ('军营入口', 'guard', 'safe', 60000),
    '独眼头陀': ('石板大道', 'monk', 'safe', 60000),
    '蓝雨梅': ('傍厅', 'yu-may', 'safe', 60000),
    '梦玉楼': ('上等厢房', 'yulou', 'safe', 70000),
    '小队长': ('小队长营帐', 'leader', 'safe', 80000),
    '老队长': ('小队长营帐2', 'leader', 'safe', 80000),
    '县城官兵': ('乔阴县城北门', 'garrison', 'safe', 100000),
    '守城官兵': ('东城门', 'guard', 'safe', 100000),
    '大队长': ('小队长营帐2', 'captain', 'safe', 120000),
    '蓝筱薇': ('内厅3', 'shao-wei', 'safe', 200000),
    '武官': ('福林酒楼', 'sergeant', 'safe', 250000),
    '常老大': ('老松寨', 'boss', 'safe', 260000),
    '赫造基': ('将军营帐', 'adviser', 'safe', 300000),
}
QUEST_CN = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
            '十': 10, '两': 2}


def idle_turns(p, seconds, sk, st):
    """Fill dead time (the quest expiry waits) with practice/exercise turns: the F
    points and the inner-strength capacity grow instead of the clock just running."""
    end = time.time() + seconds
    while time.time() < end and not os.path.exists(STOP_FILE):
        st = hp(p)
        if st['kee'][0] < 40:
            time.sleep(10)
            continue
        r = kee_turn(p, sk, st, None, cfg())
        if r != 'done':
            time.sleep(6)


def exert_recover(p, st):
    """`exert recover`: 20 inner strength -> kee + force/3 + 10 (d/force/recover.c).
    The instant refill for the kill fights; False when the pool is too small."""
    if st['force'][0] < 20:
        return False
    t = say(p, 'exert recover', 0.5, 3.0)
    return '流动' in t or '真气' in t


def quest_block(p, minutes, out, c):
    """The quest chain: quest -> kill the drawn target -> the reward settles on the kill ->
    back for the next one.  The rewards: exp_bonus/2 + random(exp_bonus/2) exp and pot the
    same way (combatd.c:698-699, cap 100), +1 bellicosity per kill.  An unhandled or
    missing target is re-rolled at once (the expired-quest revisit costs kee/2 - trivial).
    The kill is a REAL fight: bare fists (no wounds either side), wimpy 25 % as the exit."""
    import re as _re
    sk = skills(p)
    st = hp(p)
    t0 = time.time()
    done = skipped = failed = 0
    exp0 = st['exp'][0]
    # the recovery gate: no kill fights while wounded, dry or exhausted - the quests cost
    # kee/2 on every re-roll and the fights hurt; wait here until whole
    while (st['kee'][3] < 90 or st['water'][0] < 40 or st['kee'][0] < 90)             and time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if st['water'][0] < 40:
            water(p, p.room())
        if st['kee'][0] < 90 and not exert_recover(p, st):
            idle_turns(p, 30, sk, st)           # the pool is empty: practice instead
        st = hp(p)
    fist_stance(p, sk)                          # bare fists: no wounds either side
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if not p.alive():
            raise ConnectionError('closed')
        if p.room() != ZHU:
            if not go_to(p, ZHU):
                log('quest: cannot reach %s' % ZHU)
                break
        t = say(p, 'quest', 0.6, 4.0)
        if '还不快滚' in t:
            log('quest: refused (exp too low?!)')
            break
        m = _re.search(r'(?:替我杀了|任务是杀)『(.+?)』', t)
        if not m:
            skipped += 1
            time.sleep(8)                       # neither an assignment nor a status: wait, ask again
            continue
        name = m.group(1)
        tgt = QUEST_TARGETS.get(name)
        if tgt is None or tgt[0] in BAD_ROOMS or tgt[2] == 'risky' or st['kee'][0] < 90:
            # the carried quest cannot be dropped: wait out the expiry (the reply shows the
            # remaining time), then ask again - the expired revisit costs kee/2, and a re-roll
            # at low kee would spiral (the kee halves every cycle)
            wait = 210
            mm = _re.search(r'你还有(.+?)去完成', t)
            if mm:
                txt = mm.group(1)
                wait = 0
                mm2 = _re.search(r'([一二两三四五六七八九十百]+)分', txt)
                if mm2:
                    txt2 = mm2.group(1)
                    if '十' in txt2:
                        parts = txt2.split('十')
                        wait += 10 * (QUEST_CN.get(parts[0], 1) if parts[0] else 1) + (QUEST_CN.get(parts[1], 0) if len(parts) > 1 and parts[1] else 0)
                    else:
                        wait += QUEST_CN.get(txt2, 0)
                    wait *= 60
                mm3 = _re.search(r'([一二两三四五六七八九十百]+)秒', txt)
                if mm3:
                    wait += QUEST_CN.get(mm3.group(1), 0)
            log('quest: %s not in the table - waiting %d s for the expiry' % (name, wait))
            idle_turns(p, min(wait + 10, 700), sk, st)
            st = hp(p)
            continue
        room, tid, cls, texp = tgt
        if cls == 'risky' or (cls == 'bare' and texp > 2 * st['exp'][0] + 2000):
            log('quest: %s too dangerous (%s exp %d vs mine %d) - skip' % (name, cls, texp, st['exp'][0]))
            _m2 = _re.search(r'你还有(.+?)去完成', t)
            wait = 210
            if _m2:
                txt = _m2.group(1)
                wait = 0
                _m3 = _re.search(r'([一二两三四五六七八九十百]+)分', txt)
                if _m3:
                    _t2 = _m3.group(1)
                    if '十' in _t2:
                        parts = _t2.split('十')
                        wait += 10 * (QUEST_CN.get(parts[0], 1) if parts[0] else 1) + (QUEST_CN.get(parts[1], 0) if len(parts) > 1 and parts[1] else 0)
                    else:
                        wait += QUEST_CN.get(_t2, 0)
                    wait *= 60
                _m4 = _re.search(r'([一二两三四五六七八九十百]+)秒', txt)
                if _m4:
                    wait += QUEST_CN.get(_m4.group(1), 0)
            time.sleep(min(wait + 10, 700))
            continue
        if st['kee'][0] < 90:                        # the pool refill: 20 force -> +30 kee
            exert_recover(p, st)
            st = hp(p)
        if st['kee'][0] < 90 or st['kee'][3] < 90:   # a full bar AND no wounds: the kill fights hurt
            idle_turns(p, 40, sk, st)                # the wounds close at 1 per 10.5 s: practice meanwhile
            st = hp(p)
            time.sleep(20)                      # the kill fight needs a full bar: the regen wait
            st = hp(p)
            if st['kee'][0] < 90:
                time.sleep(30)
                st = hp(p)
        if p.room() != room and not go_to(p, room):
            BAD_ROOMS.add(room)
            log('quest: cannot reach %s (%s) - re-roll' % (name, room))
            st = hp(p)
            say(p, 'quest', 0.6, 4.0)
            continue
        # the kill fight: bare fists, every punch lands on the weak, the reward on death
        r = say(p, 'kill %s' % tid, 0.5, 3.0)
        tkill = time.time()
        dead = '恭喜' in r or '你被奖励了' in r
        while not dead and time.time() - tkill < 75 and time.time() < t0 + minutes * 60:
            text = read(p, 1.0)
            if '恭喜' in text or '你被奖励了' in text:
                dead = True
            if '眼前一黑' in text or '慌里慌张' in text:
                break                           # fled/knocked out: the quest is lost, re-roll
            st = hp(p)
            if st['kee'][0] < 30:
                break                           # too hurt: give up this one
            if st['water'][0] < 40 and not water(p, room):
                break
            say(p, 'kill %s' % tid, 0.3, 2.0)   # re-issue while the fight is on
        if dead:
            done += 1
        else:
            failed += 1
            st = hp(p)
            active_stop(p)
            if st['kee'][0] < 90:
                time.sleep(45)                  # a failed quest + a drained bar: heal before re-rolling
        st = hp(p)
        if st['pot'][0] >= 97:
            log('quest: pot at the cap - off to the lessons')
            break
        if st['kee'][0] < 40:
            time.sleep(15)                      # heal up before the next cycle
        eat_food(p, st)
    st = hp(p)
    gain = st['exp'][0] - exp0
    mins = max(2.0, (time.time() - t0) / 60.0)
    S['quest_rate'] = round(gain * 60.0 / mins, 1)
    log('quest block: %d done, %d skipped, %d failed, %+d exp in %.0f min (%.0f/h)' % (
        done, skipped, failed, gain, mins, gain * 60.0 / mins))
    save_state()
    return 'ok'


                                   # partners that turned out to hold a weapon
WIN_FILE = os.path.join(MYLOG, 'WIN')


def ready_for_duel(st, sk, c):
    """A visit to the hall pays from duel_ap_min on: below it his blows (death: -10 % experience)
    cost more than the windows bring (see the docstring of tx_duel.py)."""
    ap = attack_power(st['exp'][0], sk)
    if S.get('campaign') and ap < c['duel_ap_floor']:
        S['campaign'] = False                       # a death too many: back to the training
    enough = ap >= c['duel_ap_min'] or (bool(S.get('campaign')) and ap >= c['duel_ap_floor'])
    return (c['duel_ap_min'] > 0 and sword_mode(sk) and enough
            and st['kee'][2] >= 95 and time.time() >= S.get('duel_after', 0.0))


def duel_visit(p, st, sk, c, out):
    """One visit (tx_duel.visit) on this connection.  'win' / 'died' / other."""
    import tx_duel
    log('>> duel  (exp %d, attack power %d, F %d, sword %d, parry %d)' % (
        st['exp'][0], attack_power(st['exp'][0], sk), lv(sk, 'fonxansword'), lv(sk, 'sword'), lv(sk, 'parry')))
    t0 = time.time()
    r = tx_duel.visit(p, c['duel_windows'], c['duel_minutes'])
    out.extend(['', '---- 挑战来访：%s -> %s（%.0f 分钟）----' % (now(), r, (time.time() - t0) / 60)])
    # death clears the mappings; the visit wielded the sword: nothing of the stance memory holds
    S['stance'] = S['sword_mapped'] = S['parry_mapped'] = S['fist_mapped'] = S['force_map'] = None
    S['duels'] = S.get('duels', 0) + 1
    if r == 'win':
        open(WIN_FILE, 'w').write('won %s\n' % now())
        open(STOP_FILE, 'w').write('won %s\n' % now())
    elif r == 'died':
        try:
            read_force_map(p)
        except Exception as e:
            log('after the death: enable listing unreadable (%r)' % (e,))
        S['duel_after'] = time.time() + 120
        S['campaign'] = True                         # on with the visits while the power lasts
    else:
        S['duel_after'] = time.time() + 1800          # not ready, or no window left: train first
    save_state()
    return r


def spar_viable(p, sk, st):
    """Does the old model see a sparring partner worth the time?"""
    try:
        best, vals = B.choose_partner(p)
    except Exception:
        return False
    return best is not None and vals.get(best, 0.0) > 0


def choose(p, st, sk, last_act, c):
    """The next activity.

    base    lessons whenever potential (from 85, so that the walk to the teacher pays;
            unspent potential stops at 100) and
            gin allow - or when nothing else is worth the time;
    farm    bare-handed bouts for potential: the scarce resource, every lesson costs one;
    spar    bouts against partners for experience: the share of the time is 30..75 % by how
            good the best bare-handed target is just now, less while the partners' blows
            cost more kee than the inner strength brings back (D below 0.6)."""
    lesson = lesson_plan(sk, st, c)
    punch = best_punch(sk, st['exp'][0], c)
    brawl = best_brawl(sk, st, c)
    pot = st['pot'][0]
    if (lesson and pot >= LESSON_POT and st['gin'][0] >= 40) or (lesson and pot >= 97) or (punch is None and brawl is None):
        return 'base', lesson, (punch, brawl)
    if brawl is None:
        return 'farm', lesson, (punch, brawl)
    if punch is None:
        return 'spar', lesson, (punch, brawl)         # no harmless target pays: the partners only
    if pot < 12 and lesson:
        return 'farm', lesson, (punch, brawl)       # nothing to learn with: potential first
    # the share follows the measured rates: the farm gives a hit chance per strike
    # (strike_rate is measured per target in the farm block), the spar rate is calibrated
    # after every spar block; the spar keeps a floor of 15 % for the parry points
    srate = S.get('strike_rate', {}).get(punch[1][2]) if punch else None
    farm_rate = (srate or 15.0) * 60 * punch[0] if punch else 0.0
    spar_rate = brawl[0]['rate'] if brawl else 0.0
    quest_rate = S.get('quest_rate', 600.0)     # measured per block; the formats are verified
    tf, ts, tq = S.get('t_farm', 0.0), S.get('t_spar', 0.0), S.get('t_quest', 0.0)
    total_t = tf + ts + tq
    rates = {'farm': farm_rate, 'spar': spar_rate, 'quest': quest_rate}
    acts = sorted(rates, key=lambda k: -rates[k])
    # the act whose accumulated share is furthest behind its measured rate goes next
    if total_t < 1e-6:
        act = acts[0]
    else:
        # an act served beyond its rate-justified share is capped: it stops winning the
        # share until the others catch up (the historical drift guard)
        def behind_score(k):
            justified = rates[k] / max(1e-9, sum(rates.values())) * total_t
            served = tf if k == 'farm' else ts if k == 'spar' else tq
            return rates[k] - max(0.0, served - justified)
        behind = max(acts, key=behind_score)
        act = {'farm': 'farm', 'spar': 'spar', 'quest': 'quest'}[behind]
    if act == 'farm' and punch is None:
        act = 'spar' if spar_rate > 0 else 'base'
    if act == 'spar' and brawl is None:
        act = 'farm' if farm_rate > 0 else 'base'
    if act == 'quest' and st['exp'][0] < 1000:
        act = 'farm' if farm_rate > 0 else 'base'
    return act, lesson, (punch, brawl)


def eat_food(p, st):
    """Inner strength only grows back with food in the belly (feature/damage.c heal_up)."""
    if st.get('food') and st['food'][0] < 1:
        t = say(p, 'eat dumpling', 0.3, 2.0)
        if '什么' in t or '没有这样' in t:
            return False
        return True
    return False


def end_session(p, out):
    """Save and either quit (a fresh login is still harmless) or only close the socket."""
    try:
        p.cmd('surrender', 2.0)
        room = p.room()
        try:
            sync(p)
        except Exception as e:
            log('end_session: hp unreadable (%r)' % (e,))
        snapshot(p.c, 'F%s' % p.st.get('exp', '?'), '训练暂停（在%s）：经验 %s' % (room, p.st.get('exp', '?')),
                 extra_cmds=('i', 'enable', 'skills'), phase='train')
        if may_quit():
            if room and room not in ('镖局', '饮风客栈'):
                with open(tx_boot.GEAR_FILE, 'a', encoding='utf-8') as fh:
                    fh.write(room + '\n')
            p.cmd('quit', 3.0)
            time.sleep(1.5)
            log('saved and quit (%s)' % room)
        else:
            log('saved; NOT quitting (online %.2f h: a fresh login would re-roll the gift stats) - reconnect!'
                % (mud_age() / 3600.0))
    except Exception as e:
        log('end_session: %r' % e)
    p.c.close()


def safe_idle(p):
    """After an error: stay connected and harmless until the STOP file comes."""
    cmds = ['hp', 'skills', 'i']
    i = 0
    log('SAFE IDLE until the STOP file (the body stays online)')
    while not os.path.exists(STOP_FILE):
        try:
            p.cmd0(cmds[i % len(cmds)], 2.0)
            p.c.consume()
        except Exception:
            return False
        i += 1
        time.sleep(25)
    return True


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tx_boot.overrides()
    load_state()
    os.makedirs(MARKS, exist_ok=True)
    tx_boot.B.learn_targets = no_lessons             # the plan here decides about potential
    tx_boot.learn_targets2 = no_lessons
    B.learn_targets = no_lessons
    B.learn_skills = lambda p: False
    tx_boot.learn_skills2 = lambda p: False
    B.parry_level = parry_level2
    tx_boot.parry_level = parry_level2
    B.apply_build = apply_build2
    tx_boot.apply_build = apply_build2
    tx_boot.refill_water = lambda p: refill(p, p.pt.room if getattr(p, 'pt', None) else p.room())
    for room, pid, n, ap, exp, dmg, q, dp, pp, kee in EXTRA_PARTNERS:
        if not any(x.room == room for x in B.PARTNERS):
            B.PARTNERS.append(B.Partner(room, pid, n, ap, exp, dmg, q, dp, pp, kee=kee))
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    out = ['记录 F：训练阶段（打坐、学艺、练剑、陪练、刷潜能）', '记录时间（本机时钟）：%s' % now(),
           '角色：%s。以下是游戏指令和游戏的回答（节选）。' % CNAME]
    t0 = time.time()
    code = 0
    try:
        p.cmd('set wimpy 25', 2.0)
        if not ready(p):
            log('could not get ready')
            code = 1
            return code
        read_force_map(p)
        S['stance'], S['sword_mapped'], S['parry_mapped'] = None, None, None   # a new body or reconnect
        if not os.path.exists(FLAG_FS) or family(p) not in ('封山剑派', '天邪派'):
            if not join_swordsman(p, out):
                code = 2
                return code
        act = S.get('last', 'spar')
        crashes = 0
        while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
            c = cfg()
            if not p.alive():
                raise ConnectionError('closed')
            st = sync(p)
            sk = skills(p)
            tx_boot.EX['on'] = exercise_ok(sk)          # the sparring loop's own exercise in the gaps
            if tx_boot.EX['on']:
                st = tx_boot.force_refresh(p)
                tx_boot.EXERCISE_GOAL = c['max_force_goal']
            if c['tianxie'] and not os.path.exists(FLAG_TX) and lv(sk, 'fonxansword') >= c['tianxie']:
                if not join_tianxie(p, out):
                    code = 2
                    return code
                st, sk = sync(p), skills(p)
            eat_food(p, st)
            if ready_for_duel(st, sk, c):
                r = duel_visit(p, st, sk, c, out)
                if r == 'win':
                    log('THE CHAMPION IS BEATEN - nothing more to do')
                    code = 0
                    return code
                continue
            act, lesson, (punch, brawl) = choose(p, st, sk, act, c)
            log('>> %s  (exp %d pot %d kee %d force %d/%d sword %d F %d parry %d base_force %d cel %d '
                'attack %d punch %d | lesson %s | fist %s | brawl %s)' % (
                act, st['exp'][0], st['pot'][0], st['kee'][0], st['force'][0], st['force'][1], lv(sk, 'sword'),
                lv(sk, 'fonxansword'), lv(sk, 'parry'), lv(sk, 'force'), lv(sk, 'celestial'),
                attack_power(st['exp'][0], sk), punch_power(st['exp'][0], sk), lesson,
                '%s %.2f' % (punch[1][2], punch[0]) if punch else None,
                '%s x%d D %.2f k %d %.0f/h %s' % (brawl[1][2], brawl[1][3], brawl[0]['D'], brawl[0]['k'],
                                                  brawl[0]['rate'], 'sword' if brawl[0]['sword'] else 'dagger')
                if brawl else None))
            t_act = time.time()
            if act == 'base':
                room = teacher(lesson[0])[0] if lesson and st['pot'][0] >= 1 else p.room()
                if p.room() != room:
                    go_to(p, room)
                if lesson and lesson[0] == 'fonxansword' and not sword_carried(p):
                    ensure_sword(p)             # "你必须先找一把剑才能练剑法" would stall the block
                base_block(p, c['base'], out, c)
                if st['pot'][0] >= 1 and p.room() == room:
                    S['t_farm'] = S['t_spar'] = 0.0     # potential was spent: the shares start over
            elif act == 'quest':
                if quest_block(p, c['farm'], out, c) != 'ok':
                    act = 'quest-failed'
            else:
                brawl_block(p, c['spar'], brawl[1], out, c)
            S['t_' + act[:4]] = S.get('t_' + act[:4], 0.0) + time.time() - t_act
            # decay all accumulators: the recent blocks dominate the share balance, the
            # historical drift (hours of farm time vs a changed rate mix) fades away
            for _k in ('t_farm', 't_spar', 't_quest', 't_base'):
                S[_k] = S.get(_k, 0.0) * 0.85
            S['last'] = act
            save_state()
            status(p, act, skills(p))
            txlib.save_game(p)
            crashes = 0
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        write_record('F-训练阶段.txt', out)
        if code and not may_quit():
            # never leave a body that must not be logged in afresh: stay online until told otherwise
            try:
                txlib.save_game(p)
            except Exception:
                pass
            safe_idle(p)
        else:
            end_session(p, out)
    return code


if __name__ == '__main__':
    sys.exit(main())
