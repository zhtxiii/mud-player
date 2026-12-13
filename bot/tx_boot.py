"""tx_boot.py - phase 1 for 顾星尘: experience through the proven sparring loop.

The sparring loop is the one of bot3.py (the program that took 云无心 to 10000 on
2026-11-25): non-lethal `fight` with bare-handed partners while holding a weapon whose
own attack is void, parry mapped to spring-blade, lessons from 陈剑秋 whenever
potential and gin allow.  This file only changes the identity, the files written and
the opening steps (coins, a dagger, the water bag).

Usage:  python -X utf8 tx_boot.py [minutes] [exp target]
Stops on: STOP file, time limit, exp target, or an unhandled error.  Then it walks to
镖局, takes a snapshot, saves and quits.
"""
import csv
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
import txlib
from txlib import ANSI, CID, PW, CNAME, MYLOG, Player2, connect, snapshot
from bot import log, Danger
from bot2 import gear_counts, refill_water, drop_dodge
from bot3 import (parry_level, sb_level, describe, choose_partner, go_partner, spar_cycle, manage,
                  learn_targets, learn_skills, replan, apply_build)

STOP_FILE = os.path.join(MYLOG, 'STOP')
JOINED = os.path.join(MYLOG, 'joined_agency.txt')
GEAR_FILE = os.path.join(MYLOG, 'gear_rooms.txt')     # rooms where a logout left our gear
GEAR_ROOMS = ('福林酒楼2', '镖局', '饮风客栈')
WATER_FAILS = [0]
SAVE_EVERY = 600                                       # seconds between two saves by the game itself


def handle_water(p):
    """Drink; walk to a water room when the bag is empty.  A refill that fails three
    times in a row ends the run (an endless retry once cost half an hour of online time)."""
    r = txlib.drink(p)
    if r == 'none':
        log('no water bag carried - recovering the gear')
        recover(p)
        r = txlib.drink(p)
    if r == 'empty':
        p.active = []
        if refill_water(p):
            WATER_FAILS[0] = 0
            txlib.drink(p)
        else:
            WATER_FAILS[0] += 1
            if WATER_FAILS[0] >= 3:
                raise RuntimeError('cannot refill the water bag (in %s, water %d)' % (p.room(), p.st['water']))
    else:
        WATER_FAILS[0] = 0
    if p.pt is not None and p.room() != p.pt.room:
        p.navigate(p.pt.room)


def recover(p, rooms=()):
    """Pick the water bag (and the bun) back up: the game drops what we carry on
    every logout, so they lie on the floor of the room we last quit in."""
    for room in (p.room(),) + tuple(b.GEAR_ROOMS) + tuple(rooms):
        if room != p.room() and not p.navigate(room):
            continue
        t = p.cmd0('look', 2.0)
        for cmd, key in (('get wineskin', 'Wineskin'), ('get dumpling', 'Dumpling'), ('get dagger', 'Dagger'),
                         ('get sword', 'Bamboo sword')):
            for _ in range(min(3, t.count(key))):
                p.cmd(cmd, 2.0)
        if gear_counts(p)[0] >= 1:
            return True
    return False


def navigate(self, target, tries=4):
    """Every walk of the reused code goes through txlib.go_to (step by step, checked).
    The two-move dash of bot2.walk misreads the room when both replies arrive together."""
    return txlib.go_to(self, target)


# After leaving 振远镖局, 陈剑秋 teaches a non-disciple only while
#   my level < his level - 20 x betrayals   and   his level <= 3 x my level
# (std/char/master.c prevent_learn), i.e. spring-blade up to 40 and parry up to 33.
BETRAY_LIMIT = {'spring-blade': 40, 'parry': 33}
REFUSALS = ('不愿意教你', '没有办法学习', '潜能已经发挥到极限', '必须找别人学', '太客气', '无法领会', '嫡传', '粗浅')


def learn_targets2(p):
    cap = b.sim.cap_raw(p.st['exp'])
    sk = p.skills
    tg = []
    for name in ('spring-blade', 'parry'):
        lim = min(cap, BETRAY_LIMIT[name]) if EX['on'] else cap
        if sk.get(name, (0, 0))[0] < lim:
            tg.append((name, lim))
    return tg


def learn_skills2(p):
    """bot3.learn_skills with the limits above and with 陈剑秋's refusals as a stop."""
    back = p.pt.room
    if not p.navigate(b.TEACHER[0]):
        return False
    done = 0
    for _ in range(600):
        st = p.hp()
        if st['pot'] < 1 or st['gin'] < 12:
            break
        tg = learn_targets2(p)
        if not tg:
            break
        skill = tg[0][0]
        t = p.cmd('learn %s from %s' % (skill, b.TEACHER[1]), 3.0)
        if any(w in t for w in REFUSALS):
            log('learn %s refused: %r' % (skill, t.strip()[:90]))
            break
        if '请教有关' in t:
            done += 1
            if '进步了' in t:
                p.skills[skill] = (p.skills.get(skill, (0, 0))[0] + 1, 0)
    log('learned x%d; skills=%s pot=%d' % (done, p.skills, p.st['pot']))
    replan(p)
    apply_build(p)
    return p.navigate(back)


def spare_potential(p, st):
    """Once the agency's arts are at their limit, potential goes to 识字 and 基本拳脚
    (the base of the unarmed attack for the duel) through tx_train's lesson logic."""
    try:
        import tx_train
        return tx_train.lessons(p, p.skills, st, [])
    except Exception as e:
        log('spare_potential: %r' % e)
        return False


# ---- inner strength (打坐) in the gaps between bouts ------------------------------------------------
# 天邪神掌 can only be learnt with an inner-strength capacity (max_force) of 100, and
# every point of experience afterwards is worth more with force in reserve (heal_up adds
# force/10 to the kee regenerated per tick).  Raising the capacity takes about 5000
# exercise points = 30000 kee, so it is done whenever kee is spare: against the single
# weak partners of the first hours almost no kee is lost to blows.
EX = dict(on=False, max_force=0, force=0, last=0.0)
EXERCISE_GOAL = 100
JOINED_TX = os.path.join(MYLOG, 'joined_tianxie.txt')


def force_refresh(p):
    st = txlib.hp(p)
    if 'force' in st:
        EX['force'], EX['max_force'] = st['force'][0], st['force'][1]
        # heal_up() adds force/10 to the con/3 = 10 kee regenerated per tick of ~10 heartbeats
        B.REGEN = (10 + EX['force'] / 10.0) / 10.0
    return st


def train_force(p, st):
    """One `exercise 30` if the moment is right.  True: start a new cycle."""
    if not EX['on'] or EX['max_force'] >= EXERCISE_GOAL:
        return False
    if time.time() - EX['last'] < 30 or st['kee'] < 70 or st['sen'] < 75 or st['gin'] < 75:
        return False
    if p.pt is not None and p.pt.count > 1 and st['kee'] < 0.97 * max(st['eff_kee'], 1):
        return False                           # the waiters use the whole breath budget
    if p.active:
        p.cmd('surrender', 2.0)
        p.active = []
        p.fight_ends = 0
    t = p.cmd('exercise 30', 2.5)
    EX['last'] = time.time()
    if '内力增强了' in t or '瓶颈' in t:
        force_refresh(p)
        log('exercise: max_force %d, force %d' % (EX['max_force'], EX['force']))
    return True


def assess6(pt, E, lp, sb):
    """bot3.assess with more simultaneous bouts allowed once almost every blow is parried
    (the old run never needed more than three; from ~8000 exp the waiters' blows, cut
    down by the experience rule, leave room for six)."""
    D = E // 2
    PP = B.power(lp, E) * 2
    if pt.armed:
        PP //= 2
    dmg = B.cut(pt.dmg, E, pt.exp)
    pd = D / float(D + pt.ap)
    pp_ = PP / float(PP + pt.ap)
    def_n = pd + (1 - pd) * pp_
    out = dict(rate=0.0, pot=0.0, attack=False, val=0.0, k=1, def_n=def_n, dmg=dmg, ok=D < pt.ap)
    out['thr1'] = max(0.40, min(0.80, 0.30 + 1.3 * dmg / 100 + 0.05))
    if not out['ok']:
        return out
    top = 8 if def_n >= 0.92 else (6 if def_n >= 0.88 else (4 if def_n >= 0.84 else (3 if def_n >= 0.78 else 2)))
    best = None
    for k in range(1, min(pt.count, top) + 1):
        att = k * pt.q
        keep = att * (1 - def_n) * dmg
        taken = att * (1 - def_n) * min(1.0, dmg / 190.0)
        expp = att * def_n * B.WIN + taken
        pot = taken
        u = min(1.0, B.REGEN / keep) if keep > 0 else 1.0
        if u < 0.15:
            continue
        val = u * (expp + B.POT_VALUE * pot)
        if best is None or val > best[0]:
            best = (val, k, u * expp, u * pot, u)
    if best is None:
        return out
    val, k, rate, pot, u = best
    out.update(val=val, k=k, rate=rate, pot=pot, u=u)
    return out


def overrides():
    """Point the reused modules at this character."""
    bot.CID, bot.PW = CID, PW
    B.LOG_DIR = MYLOG
    B.MILESTONES = []
    B.STOP_FILE = STOP_FILE
    B.snapshot = snapshot
    b.snapshot = snapshot
    b.JOINED_FLAG = JOINED
    b.GEAR_ROOMS = GEAR_ROOMS
    try:                                      # rooms where an earlier logout left our gear
        extra = [l.strip() for l in open(GEAR_FILE, encoding='utf-8') if l.strip()]
    except OSError:
        extra = []
    b.GEAR_ROOMS = tuple(dict.fromkeys(GEAR_ROOMS + tuple(extra)))
    Player2.navigate = navigate
    B.assess = assess6
    B.learn_targets = learn_targets2
    B.learn_skills = learn_skills2
    EX['on'] = os.path.exists(JOINED_TX)


def has_weapon(p):
    return any(k in l for l in p.inventory for k in ('匕首', 'Dagger', 'Bamboo sword', '竹剑', 'Blade', '单刀', '剑'))


def equip(p):
    """Make sure a weapon is wielded (the parry only works with one in hand)."""
    t = p.cmd0('i', 2.0)
    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    if not has_weapon(p):
        return False
    t = p.cmd('wield dagger', 2.0)
    if '没有这样东西' in t or '什么' in t:
        p.cmd('wield sword', 2.0)
    if p.skills.get('spring-blade', (0, 0))[0] >= 1:
        p.cmd('enable parry spring-blade', 2.0)
    return True


CN_DIGIT = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}


def coins(p):
    """The coins carried, read from the inventory line '…文钱(Coin)'."""
    t = p.cmd0('i', 2.0)
    p.c.consume()
    m = re.search(r'([一二三四五六七八九十百零两]+)文钱', ANSI.sub('', t))
    if not m:
        return 0
    s = m.group(1).replace('两', '二')
    total, cur = 0, 0
    for ch in s:
        if ch == '十':
            total += (cur or 1) * 10
            cur = 0
        elif ch == '百':
            total += (cur or 1) * 100
            cur = 0
        elif ch == '零':
            continue                     # 一百零三: a spacer, the next digit continues the number
        else:
            cur = CN_DIGIT[ch]
    return total + cur


def opening(p):
    """Get the gear together at the inn: as many of the coins on its floor as the
    purchases cost (the inn keeps ninety-nine there and the room puts them back on its
    resets), then from the innkeeper - each only if missing - a dagger, a water bag and
    two buns (food is needed later, when the inner strength regenerates after a power-up)."""
    if p.room() != '饮风客栈':
        if not p.navigate('饮风客栈'):
            log('opening: cannot reach 饮风客栈 (in %s)' % p.room())
            return False
    need = (0 if has_weapon(p) else 50) + (0 if gear_counts(p)[0] >= 1 else 20) + 30
    for i in range(150):
        if coins(p) >= need:
            break
        t = p.cmd('get coin', 1.5)              # one coin per command, until we have enough
        if '捡起' not in t and '拿起' not in t and 'get' not in t:
            break
    buys = []
    if not has_weapon(p):
        buys.append('buy dagger from waiter')
    if gear_counts(p)[0] < 1:
        buys.append('buy wineskin from waiter')
    buys += ['buy dumpling from waiter'] * 2
    for cmd in buys:
        t = p.cmd(cmd, 3.0)
        ok = '买下' in t
        log('%s -> %s' % (cmd, 'bought' if ok else ANSI.sub('', t).strip().replace('\n', ' ')[:40]))
        if not ok:
            break
    t = p.cmd0('i', 2.5)
    p.c.consume()
    log('inventory after shopping: %s' % [l.strip() for l in ANSI.sub('', t).splitlines() if l.strip() and l.strip() != '>'])
    return equip(p)


def fetch_bamboo(p):
    """The free bamboo sword of 兵器储藏室 (淳风武馆): the weapon costs 50 coins at the inn and
    the character can be broke after a restart - the sword is a weapon too (and `wield sword`
    works for it), so try it before spending anything.  The storage room resets it."""
    if has_weapon(p):
        return True
    import txlib
    if not txlib.go_to(p, '兵器储藏室'):
        log('fetch_bamboo: cannot reach 兵器储藏室 (in %s)' % p.room())
        return False
    for _ in range(3):
        p.cmd('get sword', 2.0)
    ok = has_weapon(p)
    log('fetch_bamboo: %s' % ('ok' if ok else 'no sword there'))
    return ok


def ready(p):
    """Gear and the agency: everything the loop assumes (water is fetched by the loop)."""
    gear_counts(p)
    if not has_weapon(p) or gear_counts(p)[0] < 1:
        recover(p)                             # the game drops what we carry on every logout
    if not has_weapon(p):
        fetch_bamboo(p)                        # free weapon first: the inn's dagger costs 50
    if not has_weapon(p) or gear_counts(p)[0] < 1:
        if not opening(p):
            return False
    if gear_counts(p)[0] < 1:
        log('no water bag carried after recovery')
        return False
    equip(p)
    if not os.path.exists(JOINED):
        if not b.join_agency(p):
            return False
        open(JOINED, 'w').write('joined %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    return True


TRAINEES = B.Partner('淳风武馆教练场', 'trainee', 6, 50, 100, 22.0, 0.33, 50, 50, kee=100)   # 武馆弟子 x6
SERVANTS = B.PARTNERS[0]                                                                   # 家丁 x3


def early(p, minutes, target, end_exp=300):
    """The first few hundred experience.

    bot3's model has no viable plan below ~300 exp, so the bouts are kept simple
    here.  The defence is the same for every partner at this stage (a parry level
    below 31 adds nothing), so what matters is the partner's attack power: against
    the 武馆弟子 (attack power 50) a few levels of spring-blade already stop most
    blows, against the 家丁 (500) the same parry stops nothing.  So: trainees while
    they still teach (dodge power = exp/2 must stay below 50, i.e. exp < 100), then
    the 家丁.  Lessons in 镖局 whenever potential and gin allow."""
    pl = dict(k=1, thr1=0.80, attack=False, rate=0.0, pot=0.0)
    p.plan = p.plan_sword = p.plan_blade = pl
    p.blade_now = False
    t0 = time.time()
    exp0 = p.st['exp']
    last_report = time.time()
    cycle = 0
    last_save = time.time()
    while (not os.path.exists(STOP_FILE) and not (minutes and time.time() - t0 > minutes * 60)
           and p.st['exp'] < min(target, end_exp)):
        try:
            if not p.alive():
                raise ConnectionError('closed')
            if p.alert in ('DIED', 'GHOST', 'UNCONSCIOUS'):
                log('ALERT %s - pausing' % p.alert)
                a = p.alert
                p.alert = None
                for _ in range(30):
                    time.sleep(5)
                    if a != 'UNCONSCIOUS' or p.room() is not None:
                        break
                p.hp()
                p.active = []
                if a == 'GHOST' or p.alert == 'GHOST':
                    break
            want = TRAINEES if p.st['exp'] < 100 else SERVANTS
            if p.pt is not want:
                log('early: moving to %s (exp %d)' % (want.room, p.st['exp']))
                p.active = []
                if not p.navigate(want.room):
                    raise RuntimeError('cannot reach %s' % want.room)
                p.pt = p.band = want
            st = p.hp() if cycle % 3 == 0 else p.st
            if cycle % 15 == 0:
                p.read_skills()
                drop_dodge(p)
                if EX['on']:
                    force_refresh(p)                   # also keeps the regen estimate current
                E, lp = st['exp'], parry_level(p)
                pt = p.pt
                D, PP, ap = E // 2, B.power(lp, E) * 2, pt.ap
                pd = D / float(D + ap)
                pp_ = PP / float(PP + ap)
                def_n = pd + (1 - pd) * pp_
                keep = pt.q * (1 - def_n) * pt.dmg                 # kee per heartbeat and bout
                pl['k'] = max(1, min(pt.count, int(0.8 / keep)))    # about 0.8 kee per heartbeat of blows
                pl['thr1'] = max(0.60, min(0.85, 0.55 + 0.30 * (1 - def_n)))
                log('early exp=%d %s lp=%d def=%.2f k=%d pot=%d gin=%d kee=%d/%d' % (
                    E, pt.room, lp, def_n, pl['k'], st['pot'], st['gin'], st['kee'], st['eff_kee']))
                if (st['pot'] >= 9 and st['gin'] >= 90 and learn_targets2(p)
                        and st['kee'] >= 0.80 * max(st['eff_kee'], 1)):
                    learn_skills2(p)
                    st = p.hp()
                    p.read_skills()
            if st['water'] < 60:
                handle_water(p)
                st = p.hp()
            if time.time() - last_save > SAVE_EVERY:
                last_save = time.time()
                txlib.save_game(p)
            if cycle % 12 == 6 and p.room() != p.pt.room:
                log('not in %s (%s) -> walking back' % (p.pt.room, p.room()))
                p.active = []
                p.navigate(p.pt.room)
                continue
            if train_force(p, st):
                continue
            spar_cycle(p)
            cycle += 1
            if time.time() - last_report >= 60:
                last_report = time.time()
                st = p.hp()
                with open(os.path.join(MYLOG, 'status.txt'), 'w', encoding='utf-8') as fh:
                    fh.write('%s phase1-early exp=%d rate=%.3f/s kee=%d/%d pot=%d water=%d skills=%s room=%s\n' % (
                        time.strftime('%H:%M:%S'), st['exp'], (st['exp'] - exp0) / max(1.0, time.time() - t0),
                        st['kee'], st['eff_kee'], st['pot'], st['water'], p.skills, p.pt.room))
            if time.time() - last_report >= 300:
                last_report = time.time()
                st = p.hp()
                log('early progress exp=%d (%.3f/s) kee=%d/%d pot=%d water=%d skills=%s' % (
                    st['exp'], (st['exp'] - exp0) / max(1.0, time.time() - t0), st['kee'], st['eff_kee'],
                    st['pot'], st['water'], p.skills))
        except Danger as e:
            log('DANGER: %s -> leaving the room' % e)
            p.active = []
            p.flee()
            time.sleep(5)
        except (ConnectionError, OSError) as e:
            log('connection lost (%s); reconnecting' % e)
            time.sleep(5)
            p.active = []
            p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
            p.connect()
            ready(p)
            if not p.navigate(p.pt.room):
                raise RuntimeError('cannot reach %s after reconnect' % p.pt.room)
    return p.st['exp'] >= min(target, end_exp)


def loop(p, minutes, target):
    """bot3.main()'s loop, without the milestone logic."""
    t0 = time.time()
    exp0 = p.st['exp']
    last_report = time.time()
    cycle = 0
    stats = open(os.path.join(MYLOG, 'stats.csv'), 'a', encoding='utf-8', newline='')
    wr = csv.writer(stats)
    if stats.tell() == 0:
        wr.writerow(['time', 'exp', 'pot', 'kee', 'eff_kee', 'gin', 'water', 'spring-blade', 'parry',
                     'max_force', 'force'])
    last_save = time.time()
    while (not os.path.exists(STOP_FILE) and not (minutes and time.time() - t0 > minutes * 60)
           and p.st['exp'] < target):
        try:
            if not p.alive():
                raise ConnectionError('closed')
            if p.alert in ('DIED', 'GHOST', 'UNCONSCIOUS'):
                log('ALERT %s - pausing' % p.alert)
                a = p.alert
                p.alert = None
                for _ in range(30):
                    time.sleep(5)
                    if a != 'UNCONSCIOUS' or p.room() is not None:
                        break
                p.hp()
                p.active = []
                if a == 'GHOST' or p.alert == 'GHOST':
                    break
            st = p.hp() if cycle % 3 == 0 else p.st
            if cycle % 15 == 0:
                sk = p.skills
                if EX['on']:
                    force_refresh(p)
                wr.writerow([time.strftime('%H:%M:%S'), st['exp'], st['pot'], st['kee'], st['eff_kee'],
                             st['gin'], st['water'], sk.get('spring-blade', (0, 0))[0], sk.get('parry', (0, 0))[0],
                             EX['max_force'], EX['force']])
                stats.flush()
                manage(p)
                st = p.st
                # (spare potential is left untouched: tx_sched.py decides where it goes)
                if False and EX['on'] and st['pot'] >= 60 and not learn_targets2(p):
                    p.read_skills()
                    spare_potential(p, st)
                    st = p.hp()
                    p.read_skills()
            if st['water'] < 60:
                handle_water(p)
                st = p.hp()
            if time.time() - last_save > SAVE_EVERY:
                last_save = time.time()
                txlib.save_game(p)
            if cycle % 12 == 6 and p.room() != p.pt.room:
                log('not in %s (%s) -> walking back' % (p.pt.room, p.room()))
                p.active = []
                p.navigate(p.pt.room)
                continue
            if train_force(p, st):
                continue
            spar_cycle(p)
            cycle += 1
            if time.time() - last_report >= 300:
                last_report = time.time()
                st = p.hp()
                pl = p.plan
                with open(os.path.join(MYLOG, 'status.txt'), 'w', encoding='utf-8') as fh:
                    fh.write('%s exp=%d rate=%.3f/s kee=%d/%d pot=%d water=%d skills=%s plan=%s k=%d\n' % (
                        time.strftime('%H:%M:%S'), st['exp'], (st['exp'] - exp0) / max(1.0, time.time() - t0),
                        st['kee'], st['eff_kee'], st['pot'], st['water'], p.skills,
                        '%s %s' % (p.pt.room, 'BLADE' if pl['attack'] else 'sword'), pl['k']))
                log('progress exp=%d (%.3f/s) kee=%d/%d pot=%d water=%d skills=%s active=%s plan=%s cycle=%d' % (
                    st['exp'], (st['exp'] - exp0) / max(1.0, time.time() - t0), st['kee'], st['eff_kee'],
                    st['pot'], st['water'], p.skills, p.active,
                    '%s %s k=%d rate=%.3f' % (p.pt.room, 'BLADE' if pl['attack'] else 'sword', pl['k'], pl['rate']),
                    cycle))
        except Danger as e:
            log('DANGER: %s -> leaving the room' % e)
            p.active = []
            p.flee()
            time.sleep(5)
        except (ConnectionError, OSError) as e:
            log('connection lost (%s); reconnecting' % e)
            time.sleep(5)
            p.active = []
            p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
            p.connect()
            ready(p)
            if not p.navigate(p.pt.room):
                raise RuntimeError('cannot reach %s after reconnect' % p.pt.room)
    stats.close()
    return p.st['exp'] >= target


def leaving(p):
    """End a run cleanly: stop fighting, walk to 镖局 if possible, a snapshot, save, quit.
    The game drops what we carry on every logout, so a logout anywhere else is written
    down for `recover`.  The save and the quit are sent wherever we are: a body that is
    left to the link-dead timeout is never saved on this mudlib (see the bug record)."""
    try:
        p.active = []
        p.cmd('surrender', 2.0)
        room = p.room()
        if room != '镖局' and not p.navigate('镖局'):
            room = p.room()
            if room:
                log('leaving: cannot reach 镖局, leaving in %s (the gear stays there)' % room)
                with open(GEAR_FILE, 'a', encoding='utf-8') as fh:
                    fh.write(room + '\n')
        snapshot(p.c, 'S%d' % p.st['exp'], '第一阶段暂停：经验 %d' % p.st['exp'], extra_cmds=('i', 'enable'))
    except Exception as e:
        log('leaving: %r' % e)
    try:
        p.cmd('save', 2.5)
        p.cmd('quit', 3.0)
        time.sleep(1.5)
    except Exception as e:
        log('leaving (quit): %r' % e)
    p.c.close()


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    overrides()
    os.makedirs(MYLOG, exist_ok=True)
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    target = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    code = 0
    try:
        code = run(p, minutes, target)
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    leaving(p)                                  # whatever happened: leave the world properly
    return code


def start_loop(p, minutes, target):
    """bot3's partner choice and the loop proper, until the exp target, the time
    limit or the STOP file.  Returns False when no partner can be planned."""
    try:
        best, _ = choose_partner(p)
    except TypeError:
        log('no viable plan at exp %d' % p.st['exp'])
        return False
    p.pt, p.band = best, best
    if (p.room() != best.room or p.plan is None) and not p.navigate(best.room):
        log('cannot reach the partner room %s' % best.room)
        return False
    p.plan = replan(p)
    apply_build(p)
    log('starting: ' + describe(p.pt, p.plan, p.st['exp'], parry_level(p), sb_level(p)) + ' skills=%s' % p.skills)
    tg = learn_targets2(p)
    if tg and p.st['pot'] >= 20:
        learn_skills2(p)
        p.hp()
        p.read_skills()
        replan(p)
        apply_build(p)
    done = loop(p, minutes, target)
    log('loop finished (%s): %s' % ('target reached' if done else 'paused', p.hp()))
    return True


def run(p, minutes, target):
    from tx_join import convert
    from txlib import write_record
    log('phase 1 start: %s' % p.hp())
    p.cmd('set wimpy 25', 2.0)
    p.read_skills()
    if not ready(p):
        log('could not get ready')
        return 1
    if EX['on']:
        force_refresh(p)
    if p.st['exp'] < 300:
        early(p, minutes, target, end_exp=300)    # picks its own partners: 武馆弟子, then 家丁
    if p.st['exp'] < 1000 and p.st['exp'] < target and not os.path.exists(STOP_FILE):
        if not start_loop(p, minutes, 1000):
            return 1
    if (not EX['on']) and p.st['exp'] >= 1000 and p.st['exp'] < target and not os.path.exists(STOP_FILE):
        # 天邪派 from here on: its inner strength lets the character build up force
        # while sparring, which 天邪神掌 needs before it can be learnt
        out = ['记录 C：改投天邪派（萧辟尘）', '记录时间（本机时钟）：%s' % time.strftime('%Y-%m-%d %H:%M:%S'),
               '角色：%s（%s）。以下是游戏指令和游戏的回答。' % (CNAME, CID)]
        ok = convert(p, out)
        write_record('C-改投天邪派.txt', out)
        if ok:
            open(JOINED_TX, 'w').write('joined %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
            EX['on'] = True
            force_refresh(p)
            log('now a disciple of 天邪派; inner strength mapped, max_force %d' % EX['max_force'])
        else:
            log('could not join 天邪派 (see the record); going on without inner strength')
    if p.st['exp'] < target and not os.path.exists(STOP_FILE):
        if not start_loop(p, minutes, target):
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
