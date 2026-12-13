"""tx_train.py - phase 2 for 顾星尘: inner strength, bellicosity and 天邪神掌 for the duel.

Everything is an ordinary game command; what to do next is decided from the state the
game reports (`hp`, `skills`, the save file it writes).  The order follows what the
mudlib's code demands:

  1. `exercise` until the inner-strength capacity (max_force) is 100: the least level
     at which 天邪神掌 can be learnt and `exert powerup` used (30 kee a time);
  2. `exert powerup` until bellicosity is 3000: with that much the character strikes
     every heartbeat instead of one in three (COMBAT_D->fight) - in the duel too.
     A powerup costs 100 force and adds 100 + skill/2 bellicosity (celestial/powerup.c);
  3. 天邪神功 (celestial) to level 20: 天邪神掌 requires it, and each of its levels
     needs bellicosity >= 50 x level (celestial.c valid_learn);
  4. one lesson of 天邪神掌, then `enable unarmed celestrike`; it is raised afterwards
     by `practice unarmed` (30 kee, 5 force a time) up to the level of the base skill;
  5. 基本拳脚 (unarmed) to the level the experience allows (58 at 19500): lessons
     (potential) and the books of the hermit's hut 草堂 (`study`, costs sen only);
  6. potential comes from landing bare-handed blows on NPCs that dodge better than we
     strike and cannot strike back (their weapon skill is not mapped, so their attacks
     are void): +1 experience and +1 potential per blow landed.  A bout with them ends
     with that blow and they accept the next one once their kee is above 90 % again,
     so several of them are used in turn.

Usage:  python -X utf8 tx_train.py [minutes]
Stops on the STOP file, the time limit, when nothing is left to learn at this
experience, or on an unhandled error; then takes a snapshot, saves and quits.
"""
import os
import re
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import txlib
from txlib import (ANSI, CNAME, MYLOG, Player2, connect, go_to, hp, log, now, save_fields, skills,
                   snapshot, write_record)

STOP_FILE = os.path.join(MYLOG, 'STOP')
STATUS = os.path.join(MYLOG, 'status2.txt')
HALL, ZHU, HUT = '水烟阁正厅', '场院前厅', '草堂'
ME = CNAME
EXERCISE_GOAL = 100
BEL_GOAL = 3000
CELESTIAL_MIN = 20
LITERATE_GOAL = 20
LOST_WORDS = ('佩服', '果然高明', '算我输了')          # what the LOSER of a bout says
ACCEPTED = ('奉陪', '出招吧')
# striking targets: room, id (as typed after `fight`), name, dodge power, parry power
# against bare hands, experience - from the NPC sources, powers as COMBAT_D->skill_power
# computes them.  All of them hold a weapon they have no mapped skill for: no attack.
TARGETS = [
    ('镇北肉铺', 'butcher', '郑屠夫', 44166, 88332, 2500, 1),
    ('淳风武馆大门', 'liu', '刘安禄', 61666, 10000, 20000, 1),
    ('石板大道', 'monk', '独眼头陀', 81333, 60000, 60000, 1),
    ('乔阴县城北门', 'guard', '官兵', 114291, 228582, 100000, 4),
    ('东城门', 'guard', '官兵', 114291, 228582, 100000, 2),
    ('乔阴县城南门', 'guard', '官兵', 114291, 228582, 100000, 2),
    ('客房6', 'fuyun', '芙云', 141541, 50000, 50000, 1),
    ('福林酒楼', 'sergeant', '武官', 264291, 528582, 250000, 1),
    ('内厅2', 'zauron', '昭蓉', 443000, 200000, 200000, 1),
    ('内厅3', 'shaowei', '蓝筱薇', 443000, 200000, 200000, 1),
]
WATER_ROOMS = ('南门广场', '傍厅')
TEACHER = {'celestial': (HALL, 'fighter'), 'celestrike': (HALL, 'fighter'), 'force': (HALL, 'fighter'),
           'literate': (HALL, 'fighter'), 'unarmed': (ZHU, 'zhu')}
S = dict(bel=0, bel_at=0.0, powered_until=0.0, hits=0, bouts=0, fails=0, rot=0)


def cap_raw(E):
    """Largest raw level learnable at experience E: level^3 / 10 <= E (cmds/std/learn.c)."""
    r = 0
    while (r + 1) ** 3 // 10 <= E:
        r += 1
    return r


def lv(sk, name):
    return sk.get(name, (0, 0))[0]


def attack_power(E, sk):
    """COMBAT_D->skill_power("unarmed") for sen = max_sen = 100."""
    L = lv(sk, 'unarmed') // 2 + lv(sk, 'celestrike')
    return E if L <= 0 else E + (L ** 3 // 3 // 100) * 100


def best_target(a):
    """(chance to land a blow, target): the best target that still dodges better than
    we strike - only then is a blow of ours worth experience and potential."""
    best = None
    for t in TARGETS:
        dp, pp = t[3], t[4]
        if dp <= a:
            continue
        hit = a / float(a + dp) * a / float(a + pp)
        if best is None or hit > best[0]:
            best = (hit, t)
    return best


def won(text, tname):
    """Did the game declare the character the winner?  The winner says "承让", the
    loser says "佩服" - the same words are printed whoever wins, so the speaker decides."""
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith(ME) and '承让' in s:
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
    """Text the game sends during the next `seconds` (drained)."""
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
    return t


def fill_water(p):
    for room in WATER_ROOMS:
        if go_to(p, room):
            say(p, 'fill wineskin', 0.5, 3.0)
            say(p, 'drink wineskin', 0.5, 3.0)
            return True
    return False


def refresh_bel(p):
    """No command of this build shows bellicosity: read it from the save the game
    writes (`save`) about every ten minutes."""
    if time.time() - S['bel_at'] < 600:
        return
    p.cmd0('save', 2.0)
    p.c.consume()
    time.sleep(1.0)
    f = save_fields()
    if 'bellicosity' in f:
        S['bel'], S['bel_at'] = f['bellicosity'], time.time()


def learn_need(sk, E):
    """(skill, goal) of the most valuable lesson that is open now, or None."""
    cap = cap_raw(E)
    c = lv(sk, 'celestial')
    if c < CELESTIAL_MIN and S['bel'] >= 50 * (c + 1):
        return 'celestial', CELESTIAL_MIN
    if lv(sk, 'literate') < 10:
        return 'literate', 10
    if c >= CELESTIAL_MIN and lv(sk, 'celestrike') < 1:
        return 'celestrike', 1
    if lv(sk, 'unarmed') < cap:
        return 'unarmed', cap
    if c < cap and S['bel'] >= 50 * (c + 1):
        return 'celestial', cap
    if lv(sk, 'force') < cap:
        return 'force', cap
    if lv(sk, 'literate') < LITERATE_GOAL:
        return 'literate', LITERATE_GOAL
    return None


def lessons(p, sk, st, out):
    """Walk to the teacher of the open lesson and spend potential there."""
    need = learn_need(sk, st['exp'][0])
    if not need:
        return False
    skill = need[0]
    room, who = TEACHER[skill]
    if skill == 'unarmed' and p.room() == HALL:
        room, who = HALL, 'fighter'               # 萧辟尘 teaches it as well: no walk then
    if not go_to(p, room):
        log('lessons: cannot reach %s' % room)
        return False
    if skill == 'celestrike':
        p.cmd('unwield dagger', 2.0)              # "练天邪神掌必须空手"
    n = 0
    for i in range(300):
        st = hp(p)
        if st['pot'][0] < 1 or st['gin'][0] < 12:
            break
        sk = skills(p)
        need = learn_need(sk, st['exp'][0])
        if not need or need[0] != skill:
            break
        t = say(p, 'learn %s from %s' % (skill, who))
        if '请教有关' in t:
            n += 1
            if n % 10 == 1:
                out.extend(['', '> learn %s from %s' % (skill, who), t.strip()])
        if any(w in t for w in ('不愿意教你', '没有办法学习', '潜能已经发挥到极限', '必须找别人学', '太客气',
                                 '杀气不够', '无法领会', '内力太弱')):
            out.extend(['', '> learn %s from %s' % (skill, who), t.strip()])
            break
        if '太累' in t:
            time.sleep(8)
    sk = skills(p)
    log('lessons: %s x%d -> level %d (pot %d)' % (skill, n, lv(sk, skill), hp(p)['pot'][0]))
    if skill == 'celestrike' and lv(sk, 'celestrike') >= 1:
        p.cmd('enable unarmed celestrike', 2.0)
    return True


def hit_farm(p, st, sk):
    """One bout against a harmless target.  'win', 'refused' or 'missed'."""
    a = attack_power(st['exp'][0], sk)
    b = best_target(a)
    if b is None:
        return 'none'
    chance, t = b
    room, tid, name, dp, pp, exp, copies = t
    if p.room() != room and not go_to(p, room):
        log('hit farm: cannot reach %s' % room)
        return 'none'
    S['rot'] += 1
    cmd = 'fight %s %d' % (tid, (S['rot'] - 1) % copies + 1)
    c = p.c
    c.consume()
    c.send(cmd)
    text = read(p, 2.0)
    if not any(w in text for w in ACCEPTED):
        return 'refused'
    end = time.time() + 45
    while time.time() < end and not won(text, name):
        text += read(p, 1.0)
    S['bouts'] += 1
    if won(text, name):
        S['hits'] += 1
        return 'win'
    c.send('surrender')
    read(p, 1.0)
    return 'missed'


def study(p, pages=4):
    """A few pages of the hermit's books in 草堂 (they cannot be taken out of the hut)."""
    if p.room() != HUT and not go_to(p, HUT):
        return 0
    n = 0
    for _ in range(pages + 2):
        t = say(p, 'study book', 0.2, 1.5)
        if '研读' in t:
            n += 1
        elif any(w in t for w in ('读什', '没有这样东西', '什么？')):
            say(p, 'scratch books', 0.5, 3.0)
        else:
            break                                  # too tired, or the book is too shallow now
        if n >= pages:
            break
    return n


def status(p, note=''):
    try:
        st = hp(p)
        sk = skills(p)
        with open(STATUS, 'w', encoding='utf-8') as fh:
            fh.write('%s %s\nexp=%d pot=%d kee=%d/%d sen=%d%% gin=%d%% force=%d/%d bel~%d '
                     'unarmed=%d celestrike=%d celestial=%d force=%d literate=%d attack_power=%d '
                     'bouts=%d hits=%d room=%s\n' % (
                         time.strftime('%H:%M:%S'), note, st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1],
                         st['sen'][2], st['gin'][2], st['force'][0], st['force'][1], S['bel'],
                         lv(sk, 'unarmed'), lv(sk, 'celestrike'), lv(sk, 'celestial'), lv(sk, 'force'),
                         lv(sk, 'literate'), attack_power(st['exp'][0], sk), S['bouts'], S['hits'], p.room()))
    except Exception as e:
        log('status: %r' % e)


def mark(name):
    return os.path.join(MYLOG, 'milestone_' + name)


def leaving(p):
    try:
        p.cmd('surrender', 2.0)
        if go_to(p, HALL):
            sk = skills(p)
            snapshot(p.c, 'T%d' % hp(p)['exp'][0], '第二阶段暂停：' + ' '.join(
                '%s=%d' % (k, v[0]) for k, v in sorted(sk.items())), extra_cmds=('enable', 'i'), phase='train')
            p.cmd('quit', 3.0)
            time.sleep(1.5)
    except Exception as e:
        log('leaving: %r' % e)
    finally:
        p.c.close()


def step(p, st, sk, out, last):
    """One action, the most valuable one that is possible now.  Returns its name."""
    E = st['exp'][0]
    need = learn_need(sk, E)
    pot = st['pot'][0]
    # (a) lessons: when the stored potential nears its cap of 100, or when the open
    #     lesson opens a new stage (the inner art, the palm art, reading)
    if need and (pot >= 90 or (pot >= 25 and need[0] in ('celestial', 'celestrike', 'literate')
                               and lv(sk, need[0]) + 4 >= need[1])):
        if lessons(p, sk, st, out):
            return 'lessons'
    # (b) inner strength
    if st['force'][1] < EXERCISE_GOAL and st['kee'][0] >= 40 and st['sen'][2] >= 75 and st['gin'][2] >= 75:
        t = say(p, 'exercise 30', 0.2, 1.5)
        if '内力增强了' in t or '瓶颈' in t:
            st2 = hp(p)
            if st2['force'][1] >= EXERCISE_GOAL and not os.path.exists(mark('force')):
                open(mark('force'), 'w').write(now())
                log('inner-strength capacity %d' % st2['force'][1])
                snapshot(p.c, 'T-force', '内力上限达到 100（可以学天邪神掌、可以运功）', extra_cmds=('enable',), phase='train')
        return 'exercise'
    # (c) bellicosity
    if st['force'][1] >= EXERCISE_GOAL and st['force'][0] >= 100 and S['bel'] < BEL_GOAL \
            and time.time() > S['powered_until']:
        skill = lv(sk, 'force') // 2 + lv(sk, 'celestial')
        t = say(p, 'exert powerup', 0.2, 1.5)
        if '运起天邪神功' in t:
            S['bel'] += 100 + skill // 2
            S['powered_until'] = time.time() + skill + 2     # "你已经在运功中了" until it runs out
            if S['bel'] >= BEL_GOAL and not os.path.exists(mark('bel')):
                open(mark('bel'), 'w').write(now())
                snapshot(p.c, 'T-bel', '杀气达到 %d（此后每拍都能出手）' % S['bel'], extra_cmds=('enable',), phase='train')
            return 'powerup'
        if '内力不够' in t:
            time.sleep(4)
        else:
            S['powered_until'] = time.time() + 8
        return 'powerup-wait'
    # (d) the palm art follows the base skill by practice
    if 1 <= lv(sk, 'celestrike') < lv(sk, 'unarmed') and st['kee'][0] >= 45 and st['force'][0] >= 12:
        say(p, 'practice unarmed', 0.2, 1.5)
        return 'practice'
    # (e) strike a harmless target; while it rests, read a page
    r = hit_farm(p, st, sk)
    if r == 'win':
        return 'hit'
    if r == 'refused' and last == 'refused':            # the copies of this room are resting
        S['rot'] += 99                                   # move on to another copy / room
    if r in ('refused', 'none', 'missed') and lv(sk, 'literate') >= 1 and st['sen'][0] >= 70 \
            and lv(sk, 'unarmed') < 80:
        n = study(p, pages=4 if r != 'missed' else 2)
        return 'study' if n else 'study-fail'
    if r != 'win':
        time.sleep(6)
    return r


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    os.makedirs(MYLOG, exist_ok=True)
    out = ['记录 T：第二阶段（内力、杀气、天邪神功、天邪神掌、基本拳脚）', '记录时间（本机时钟）：%s' % now(),
           '角色：%s。以下是游戏指令和游戏的回答（节选）。' % ME]
    p = Player2()
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    p.c.consume()
    code = 0
    t0 = time.time()
    try:
        head = ANSI.sub('', p.cmd0('hp', 2.0)).split('\n')[0]
        p.c.consume()
        st = hp(p)
        sk = skills(p)
        log('phase 2 start: %s %s' % (st, sk))
        if '天邪派' not in head:
            log('not a disciple of 天邪派 - tx_boot.py has to join first')
            code = 2
            return code
        p.cmd('set wimpy 25', 2.0)
        p.cmd('unwield dagger', 2.0)                     # bare hands: the attack skill is unarmed
        # a death clears every skill mapping (skill_death_penalty): set them again
        if lv(sk, 'celestial') >= 1 and lv(sk, 'force') >= 1:
            p.cmd('enable force celestial', 2.0)
        if lv(sk, 'celestrike') >= 1:
            p.cmd('enable unarmed celestrike', 2.0)
        if lv(sk, 'spring-blade') >= 1 and lv(sk, 'parry') >= 1:
            p.cmd('enable parry spring-blade', 2.0)
        refresh_bel(p)
        if S['bel'] >= BEL_GOAL and not os.path.exists(mark('bel')):
            open(mark('bel'), 'w').write(now())
        cycle, last = 0, ''
        while not os.path.exists(STOP_FILE) and not (minutes and time.time() - t0 > minutes * 60):
            cycle += 1
            st = hp(p)
            if cycle % 5 == 1:
                sk = skills(p)
            refresh_bel(p)
            if st['water'][0] < 60:
                t = say(p, 'drink wineskin', 0.3, 2.0)
                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西', '什么')):
                    fill_water(p)
                st = hp(p)
            last = step(p, st, sk, out, last)
            if cycle % 15 == 0:
                st = hp(p)
                sk = skills(p)
                log('phase 2: exp=%d pot=%d kee=%d/%d force=%d/%d bel~%d unarmed=%d celestrike=%d celestial=%d '
                    'attack_power=%d bouts=%d hits=%d last=%s room=%s' % (
                        st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1], st['force'][0], st['force'][1], S['bel'],
                        lv(sk, 'unarmed'), lv(sk, 'celestrike'), lv(sk, 'celestial'), attack_power(st['exp'][0], sk),
                        S['bouts'], S['hits'], last, p.room()))
                status(p, last)
            if lv(sk, 'celestrike') >= 1 and not os.path.exists(mark('celestrike')):
                p.cmd('enable unarmed celestrike', 2.0)
                open(mark('celestrike'), 'w').write(now())
                snapshot(p.c, 'T-celestrike', '学会天邪神掌，并设为拳脚技能', extra_cmds=('enable',), phase='train')
            if learn_need(sk, st['exp'][0]) is None and st['force'][1] >= EXERCISE_GOAL and S['bel'] >= BEL_GOAL \
                    and lv(sk, 'celestrike') >= lv(sk, 'unarmed'):
                log('phase 2 finished: nothing left to learn at experience %d' % st['exp'][0])
                snapshot(p.c, 'T-done', '第二阶段完成：经验 %d 下的可学技能都到了上限' % st['exp'][0],
                          extra_cmds=('enable', 'i', 'skills'), phase='train')
                break
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        write_record('T-第二阶段.txt', out)
        leaving(p)
    return code


if __name__ == '__main__':
    sys.exit(main())
