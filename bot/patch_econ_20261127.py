# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 evening): the economy re-thought from the source.

  * experience is +1 per combat event and nothing else pays: the bulk comes from turning
    aside the blows of bare-handed partners (no wounds on us), potential only from our own
    landed blows (77 %), and every lesson costs one potential;
  * a weapon wound closes at one point of effective kee per heal tick and an NPC refuses
    bouts below 90 % - so hits for potential are made BARE-HANDED (no wound);
  * `practice` with the wrong base ("练刀法") and kee work inside the farm block removed.

Run once from bot/; asserts every anchor."""
import io
import re

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    assert old in s, old[:80]
    s = s.replace(old, new, count)


def span(start, end, new):
    """Replace from `start` up to (not including) `end`."""
    global s
    a = s.index(start)
    b_ = s.index(end, a)
    s = s[:a] + new + s[b_:]


# ---- docstring --------------------------------------------------------------------------------------
a = s.index('  base    at a teacher\'s room')
b_ = s.index('The gift stats: a new character')
s = s[:a] + r'''  base    at a teacher's room: lessons (one potential and 11 gin each) whenever potential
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

''' + s[b_:]

# ---- settings ---------------------------------------------------------------------------------------
rep("""DEFAULT_CFG = dict(max_force_goal=200, f_target=110, sword_target=80, parry_target=70,
                   base=25, spar=30, farm=15, farm_min=0.03, farm_k=2,
                   tianxie=0, bel_goal=0)""", """DEFAULT_CFG = dict(max_force_goal=200, f_target=110, sword_target=80, parry_target=70,
                   base=25, spar=25, farm=20, farm_min=0.03, farm_k=2,
                   tianxie=0, bel_goal=0)
GIVE_KEE, RESUME_KEE = 45, 95             # kee: give the bouts up below, start again above""")

# ---- targets ----------------------------------------------------------------------------------------
a = s.index('FARM = [')
b_ = s.index(']\n', a) + 2
s = s[:a] + r'''FARM = [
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
    ('客房6', 'fuyun', '芙云', 141500, 25000, 1),               # sword
    ('膳房', 'cook', '厨子', 143100, 44100, 1),                 # knives
    ('福林酒楼', 'sergeant', '武官', 264200, 264200, 1),         # long sword
    ('将军营帐', 'adviser', '赫造基', 302600, 301600, 1),        # fan sword
    ('内厅2', 'zauron', '昭蓉', 443000, 100000, 1),              # bamboo sword
    ('内厅3', 'shaowei', '蓝筱薇', 443000, 100000, 1),           # bamboo sword
]
''' + s[b_:]

# ---- practice: the base decides which art is practised and how many points it gives ---------------
rep(r"""    base = 'sword' if lv(sk, 'sword') >= lv(sk, 'parry') else 'parry'
    t = say(p, 'practice %s' % base, 0.2, 1.5)""", r"""    # `practice <base>` raises the art mapped on that base by base/5 + 1 points: the sword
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
    t = say(p, 'practice %s' % base, 0.2, 1.5)""")

# ---- the farm block: bare hands, nothing that uses kee ----------------------------------------------
span('def farm_block(p, minutes, out, c):', '\n\nHARMLESS = tuple(', r'''def farm_block(p, minutes, out, c):
    """Bare-handed bouts on an NPC that holds a weapon it has no mapped skill for: it never
    strikes back, every landed blow of ours ends the bout and is +1 experience and +1
    potential (77 %) as long as its dodge power is above our attack power.  Bare hands
    leave no wound; the kee damage is back within a heal tick, so a refusal ("并不想跟你
    较量" below 90 % kee) is answered again a few seconds later."""
    sk = skills(p)
    st = hp(p)
    b_ = best_punch(sk, st['exp'][0], c)
    if b_ is None:
        return 'no target'
    chance, t = b_
    room, tid, name, copies = t[0], t[1], t[2], t[5]
    if p.room() != room and not go_to(p, room):
        BAD_ROOMS.add(room)
        log('farm: cannot reach %s' % room)
        return 'unreachable'
    fist_stance(p, sk)
    t0 = time.time()
    hits = bouts = strikes = refused = 0
    buf = ''
    last_win = last_hp = time.time()
    rest, missing, fighting, down = {}, set(), False, False
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if not p.alive():
            raise ConnectionError('closed')
        text = read(p, 1.0)
        for line in text.split('\n'):
            l = line.strip()
            if my_strike(l):
                strikes += 1
            elif '眼前一黑' in l or '慌里慌张' in l:
                down = True
                buf = ''
        if not fighting and not down:
            now_ = time.time()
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
                    missing.add(i)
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
    log('farm block in %s vs %s (chance %.2f): %d hits in %d strikes, %d refused, %.0f min; %s' % (
        room, name, chance, hits, strikes, refused, (time.time() - t0) / 60, st))
    return 'ok'
''')

# ---- start_bout / spar_block / new helpers -----------------------------------------------------------
span('def start_bout(p, tid, k):', '\n\n\ndef status(p, note, sk=None):', r'''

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
    ('棺材铺', 'waiter', '伙计', 8, 10000, 15200, 22.5, 0.39, 1000),     # unarmed 60, parry 60, dodge 70, str 30
    ('后院书房', 'zauyi', '昭仪', 1, 5100, 5100, 15.0, 0.22, 272),
    ('天井2', 'shyuan', '玄和', 1, 1300, 1300, 19.0, 0.22, 350),
    ('镇北肉铺', 'butcher', '郑屠夫', 1, 44166, 44100, 21.5, 0.33, 220),   # unarmed 100 (not mapped), str 29
    ('张百万家2', 'guard', '保镖', 5, 343300, 453600, 21.5, 0.62, 800),
]
FIST_BLOWS = ('挥拳攻击', '一抓', '狠狠地踢了一脚', '捶去', '用力挥出一拳',
              '古松挂月', '傲雪冬梅', '孤崖听涛', '荒山虎吟')
SWORD_BLOWS = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')


def parry_power(E, sk):
    """Our parry power with a weapon in hand (COMBAT_D->skill_power for "parry")."""
    L = lv(sk, 'parry') // 2 + max(lv(sk, 'fonxansword'), lv(sk, 'spring-blade'))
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
    if E // 2 >= ap:
        return None
    pp = parry_power(E, sk)
    pd_ = (E // 2) / float(E // 2 + ap)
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
    sword = sword_mode(sk) and attack_power(E, sk) < dp and kee >= 900
    return dict(D=D, k=k, rate=k * q * 3600 * D * 0.61 * up, per_copy=per_copy, uptime=up, sword=sword)


def best_brawl(sk, st, c=None):
    """(model, partner) with the best expected experience an hour, or None."""
    best = None
    for pt in PARTNERS:
        if pt[0] in BAD_ROOMS:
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
    if m['sword']:
        sword_stance(p, sk)
    else:
        shield_stance(p, sk)
    k, D = m['k'], m['D']
    t0 = time.time()
    hits = losses = refused = strikes = 0
    active, rest, missing, down = [], {}, set(), False
    wound = [0.0] * (copies + 2)
    last_hp = time.time()
    kee_now(st)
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
                    if m['sword']:
                        wound[j] += 27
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
                refused += 1
                wound[i] = max(wound[i], 0.1 * kee_p)
                rest[i] = now_ + 12
            elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                missing.add(i)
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
    save_state()
    log('brawl block in %s vs %s x%d (D %.2f, k %d, %s): %d hits, %d blows taken, %d refused, '
        '%d strikes in %.0f min; %s' % (room, name, copies, D, k, 'sword' if m['sword'] else 'dagger',
                                        hits, losses, refused, strikes, (time.time() - t0) / 60, st))
    return 'ok'
''')

# ---- the choice -------------------------------------------------------------------------------------
span('def choose(p, st, sk, last_act, c):', '\n\n\ndef end_session(p, out):', r'''def choose(p, st, sk, last_act, c):
    """The next activity.

    base    lessons whenever potential (from 60, so that the walk to the teacher pays) and
            gin allow - or when nothing else is worth the time;
    farm    bare-handed bouts for potential: the scarce resource, every lesson costs one;
    spar    bouts against partners for experience: the share of the time is 30..75 % by how
            good the best bare-handed target is just now, less while the partners' blows
            cost more kee than the inner strength brings back (D below 0.6)."""
    lesson = lesson_plan(sk, st, c)
    punch = best_punch(sk, st['exp'][0], c)
    brawl = best_brawl(sk, st, c)
    pot = st['pot'][0]
    if (lesson and pot >= 60 and st['gin'][0] >= 40) or pot >= 97 or (punch is None and brawl is None):
        return 'base', lesson, (punch, brawl)
    if brawl is None:
        return 'farm', lesson, (punch, brawl)
    if punch is None:
        return 'spar', lesson, (punch, brawl)
    p_ = punch[0]
    share = 0.75 if p_ >= 0.25 else 0.6 if p_ >= 0.15 else 0.45 if p_ >= 0.08 else 0.3
    if brawl[0]['D'] < 0.6:
        share = min(1.0, share + 0.3)
    tf, ts = S.get('t_farm', 0.0), S.get('t_spar', 0.0)
    act = 'farm' if tf + ts < 1e-6 and share >= 0.5 else ('farm' if tf / (tf + ts + 1e-9) < share else 'spar')
    return act, lesson, (punch, brawl)


def eat_food(p, st):
    """Inner strength only grows back with food in the belly (feature/damage.c heal_up)."""
    if st.get('food') and st['food'][0] < 1:
        t = say(p, 'eat dumpling', 0.3, 2.0)
        if '什么' in t or '没有这样' in t:
            return False
        return True
    return False''')

# ---- main: dispatch and time shares -----------------------------------------------------------------
rep(r"""            act, lesson, farm = choose(p, st, sk, act, c)
            log('>> %s  (exp %d pot %d kee %d force %d/%d sword %d F %d parry %d base_force %d cel %d '
                'attack %d | lesson %s | farm %s)' % (
                act, st['exp'][0], st['pot'][0], st['kee'][0], st['force'][0], st['force'][1], lv(sk, 'sword'),
                lv(sk, 'fonxansword'), lv(sk, 'parry'), lv(sk, 'force'), lv(sk, 'celestial'),
                attack_power(st['exp'][0], sk), lesson,
                '%s %.2f' % (farm[1][2], farm[0]) if farm else None))
            if act == 'base':
                room = teacher(lesson[0])[0] if lesson and st['pot'][0] >= 1 else p.room()
                if p.room() != room:
                    go_to(p, room)
                base_block(p, c['base'], out, c)
            elif act == 'farm':
                r = farm_block(p, c['farm'], out, c)
                if r != 'ok':
                    act = 'farm-failed'
            else:
                spar_block(p, c['spar'], 10 ** 9, c)
            S['last'] = act""", r"""            eat_food(p, st)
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
                base_block(p, c['base'], out, c)
                if st['pot'][0] >= 1 and p.room() == room:
                    S['t_farm'] = S['t_spar'] = 0.0     # potential was spent: the shares start over
            elif act == 'farm':
                if farm_block(p, c['farm'], out, c) != 'ok':
                    act = 'farm-failed'
            else:
                brawl_block(p, c['spar'], brawl[1], out, c)
            S['t_' + act[:4]] = S.get('t_' + act[:4], 0.0) + time.time() - t_act
            S['last'] = act""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
