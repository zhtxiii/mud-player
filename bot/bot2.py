"""bot2.py - client-side player for the local ES2 MUD (blade-parry build).

Connects like any telnet client and types ordinary game commands.  It never
touches mudlib code or save files (the only file it copies is the save the
game itself wrote, as evidence).

Rules it follows on purpose:
  * never sends the same command more than 30 times in a row
    (the mudlib's built-in robot check in feature/alias.c);
  * spars non-lethally (`fight`): nobody dies on either side, no wounds;
    if an NPC starts a real fight ("想杀死你") it leaves the room at once.

Strategy (see sim.py): hold a weapon so parry counts double against unarmed
partners, keep the weapon skill at zero so our own hits almost never land
(they would end the bout), and learn parry / spring-blade / dodge up to the
level the mudlib allows for the current combat experience.
"""
import csv
import json
import os
import re
import sys
import time
import traceback
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim
from bot import Player, log, Danger, HP_RE, SKILL_RE, MILESTONES, MILESTONE_TITLES, CID, PW, STOP_FILE, LOG_DIR
from evidence import snapshot

ENGAGE = 0.62                  # only start new bouts while kee is above this fraction
ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
END_WORDS = ('承让', '佩服，佩服', '果然高明')
NL_PROMPT = chr(10) + '> '    # how the MUD's prompt looks after a line of output


def load_world():
    """room title -> {direction: room title}, built from the room sources."""
    g = json.load(open(os.path.join(LOG_DIR, 'world_graph.json'), encoding='utf-8'))
    world = {}
    for path, info in g.items():
        t = ANSI.sub('', info.get('short') or '').strip()
        if not t:
            continue
        ex = world.setdefault(t, {})
        for d, p in (info.get('exits') or {}).items():
            if p in g:
                t2 = ANSI.sub('', g[p].get('short') or '').strip()
                if t2:
                    ex.setdefault(d, t2)
    return world


class Band:
    """Non-lethal sparring with the NPCs of one room."""

    def __init__(self, room, npc, count, max_exp, npc_sim):
        self.room, self.npc, self.count, self.max_exp, self.npc_sim = room, npc, count, max_exp, npc_sim
        self.k = 1                      # simultaneous bouts (set by the simulator)


# Sparring partners, in order of strength.  Powers follow COMBAT_D->skill_power exactly:
# a skill-less NPC has attack, dodge and parry power = combat_exp / 2.
BANDS = [
    Band('福林酒楼2', 'servant', 3, 500,
         sim.NPC('jiading', 250, 250, 250, 500, 15, 0.19, 0.45, 3)),
    Band('内书房2', 'girl', 1, 2000,
         sim.NPC('binyi', 1000, 1300, 1000, 1000, 15, 0.22, 0.6, 1, kee=220)),
    Band('棺材铺', 'waiter', 8, 10 ** 9,
         sim.NPC('huoji', 10000, 15200, 10000, 1000, 22, 0.39, 0.6, 8, kee=1000)),
]
TEACHER = ('镖局', 'guardman')          # 陈剑秋, head of 振远镖局 (spring-blade / parry / dodge)
JOINED_FLAG = os.path.join(LOG_DIR, 'joined_agency.txt')


# Rooms whose NPCs attack players on sight.  Routes avoid them when possible; when one
# cannot be avoided we cross it at full health with both moves sent back-to-back.
HAZARD = set(open(os.path.join(LOG_DIR, 'hazard_rooms.txt'), encoding='utf-8').read().split()) - {'淳风武馆大门'}
HAZARD |= {'沐浴更衣室', '小花池'}     # 欣郁 poisons and throws out male visitors (rose poison)


class Player2(Player):
    def __init__(self):
        super().__init__()
        self.world = load_world()
        self.active = []               # NPC indices currently sparring with us (oldest first)
        self.fight_ends = 0            # bout endings seen since the last spar cycle
        self.rot = 0
        self.bad_edges = set()
        self.cur = None                # title of the room we are in
        self.danger_seen = 0           # "想杀死你" lines seen outside hazard rooms (stale)

    # ---- navigation over the whole world map ----
    def route(self, src, dst, avoid=True):
        prev = {src: None}
        dq = deque([src])
        while dq:
            cur = dq.popleft()
            if cur == dst:
                break
            for d, nxt in self.world.get(cur, {}).items():
                if nxt in prev or (cur, d) in self.bad_edges:
                    continue
                if avoid and nxt != dst and nxt in HAZARD:
                    continue
                prev[nxt] = (cur, d)
                dq.append(nxt)
        if dst not in prev:
            return None if avoid else []
        steps, cur = [], dst
        while prev[cur]:
            parent, d = prev[cur]
            steps.append((d, cur))
            cur = parent
        return steps[::-1]

    def send_now(self, line):
        self.c.consume()
        self.c.send(line)

    def read_reply(self, timeout=3.0, settle=0.03):
        c = self.c
        end = time.time() + timeout
        while time.time() < end:
            u = c.unread()
            if NL_PROMPT in u or u.startswith('> ') or c.closed:
                break
            c._pump()
            time.sleep(0.003)
        t = c.drain(quiet=settle, max_wait=0.25)
        t = c.unread()
        self.scan(t)
        return t

    def go(self, direction, fast=True):
        if self.c is None or self.c.closed:
            raise ConnectionError('not connected')
        self.scan(self.c.unread())
        self.send_now(direction)
        t = self.read_reply()
        if '先把' in t and '打开' in t:
            self.cmd('open %s' % direction, 2.0)
            return self.go(direction, fast)
        ti = self.title_of(t)
        if ti:
            self.cur, self.last_dir = ti, direction
        return t

    def healthy(self):
        st = self.st
        return st['kee'] >= 95 and st['eff_kee'] >= 95 and st['gin'] >= 40

    def wait_healthy(self, max_wait=900):
        t0 = time.time()
        while not self.healthy() and time.time() - t0 < max_wait:
            self.hp()
            if self.st['water'] < 60:
                self.cmd('drink wineskin', 2.0)
            if not self.healthy():
                time.sleep(2)
        return self.healthy()

    def walk(self, steps):
        """Execute a route; a hazard room is crossed with both moves sent back-to-back."""
        j = 0
        while j < len(steps):
            d, expect = steps[j]
            if expect in HAZARD and j + 1 < len(steps):
                if not self.healthy() and not self.wait_healthy():
                    return False
                log('crossing hazard room %s (full speed)' % expect)
                self.rushing = True               # kill-on-sight messages are expected here: no Danger
                self.scan(self.c.unread())
                self.send_now(d)
                time.sleep(0.004)
                self.send_now(steps[j + 1][0])
                t = self.read_reply(settle=0.0)
                self.rushing = False
                ti = self.title_of(t)
                if ti is None or ti == expect:
                    log('dash through %s ended in %r (%r)' % (expect, ti, t.strip()[:80]))
                    if ti is None:
                        return False
                    self.cur = ti
                    j += 1                       # we are (still) in the hazard room: leave now
                    continue
                if ti != steps[j + 1][1]:
                    self.bad_edges.add((self.cur, d))
                    self.cur = ti
                    return False
                self.cur = ti
                j += 2
                continue
            t = self.go(d)
            ti = self.title_of(t)
            if ti is None:
                log('walk: no room after %s (%r)' % (d, t.strip()[:80]))
                if '先把' in t:
                    self.cmd('open door', 2.0)
                    continue
                return False
            if ti != expect:
                log('walk: %s from %s led to %s (expected %s)' % (d, self.cur, ti, expect))
                self.bad_edges.add((self.cur, d))
                return False
            j += 1
        return True

    @staticmethod
    def title_of(t):
        m = re.search(r'▲\s*(\S+)', t)
        return m.group(1) if m else None

    def navigate(self, target, tries=4):
        """Walk to the room titled `target`, verifying every step."""
        for _ in range(tries):
            cur = self.room()
            self.cur = cur
            if cur == target:
                return True
            steps = self.route(cur, target)
            if not steps:
                steps = self.route(cur, target, avoid=False)
            if steps is None:
                log('navigate: no route from %r to %r' % (cur, target))
                return False
            if self.walk(steps):
                self.cur = target
                return True
            time.sleep(1)
        return self.room() == target

    def scan(self, t):
        if ('想杀死你' in t or '看招！' in t) and not self.rushing:
            if self.cur in HAZARD:
                raise Danger('an NPC attacked to kill')
            self.danger_seen += 1          # stale: it refers to a room we already left
        if '侮天鬼王' in t:
            self.alert = 'ROBOT-CHECK: kicked by 侮天鬼王'
        if '你死了' in t:
            self.alert = 'DIED'
        if '眼前一黑' in t:
            self.alert = 'UNCONSCIOUS'
        for w in END_WORDS:
            self.fight_ends += t.count(w)

    # ---- sparring bookkeeping ----
    def note(self, i, t):
        if '加油' in t or '奉陪' in t or '出招吧' in t:
            if i not in self.active:
                self.active.append(i)
        elif '并不想' in t or '无法战斗' in t or '这里没有这个人' in t or '你想攻击谁' in t:
            if i in self.active:
                self.active.remove(i)


def spar_cycle(p, band):
    st = p.st
    while p.fight_ends > 0:                       # bouts that ended since last cycle
        p.fight_ends -= 1
        if p.active:
            p.active.pop(0)
    idx = list(range(1, band.count + 1))
    rot = p.rot % len(idx)
    p.rot += 1
    order = idx[rot:] + idx[:rot]

    def may():
        return (len(p.active) < band.k and st['kee'] * 100 >= sim.engage_frac(band.k) * 100 * st['eff_kee']
                and st['gin'] >= 45 and st['sen'] >= 45)

    checks = 0
    for i in order:
        if i in p.active:
            if checks < 2:                        # re-confirm a couple of ongoing bouts per cycle
                checks += 1
                p.note(i, band.npc and p.cmd('fight %s %d' % (band.npc, i)))
            continue
        if not may():
            continue
        t = p.cmd('fight %s %d' % (band.npc, i))
        p.note(i, t)
        if '这里没有这个人' in t or '你想攻击谁' in t:
            break
    if not p.active and not may():
        time.sleep(0.6)
    else:
        time.sleep(0.05)


def levels(p):
    """raw levels: (unarmed, liuh-ken, parry, spring-blade)"""
    sk = p.skills
    return (sk.get('unarmed', (0, 0))[0], sk.get('liuh-ken', (0, 0))[0],
            sk.get('parry', (0, 0))[0], sk.get('spring-blade', (0, 0))[0])


BLADE_RE = re.compile(r'[(]Blade[)]')


def has_blade(p):
    t = p.cmd0('i', 2.0)
    p.has_blade = bool(BLADE_RE.search(t))
    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return p.has_blade


# Everything we own beyond the clothes: (id for `get`, text in room / inventory listings)
GEAR = (('wineskin', 'Wineskin'), ('sword', 'Bamboo sword'), ('dumpling', 'Dumpling'))
GEAR_ROOMS = ('福林酒楼2',)       # rooms where our gear was last seen on the floor
FILL_FLAG = os.path.join(LOG_DIR, 'skins_filled.txt')   # skins once filled with plain water


def gear_counts(p):
    """(wineskins, swords, dumplings) currently carried; refreshes p.inventory."""
    t = p.cmd0('i', 2.0)
    p.inventory = [l.strip() for l in t.splitlines() if l.strip() and l.strip() != '>']
    return tuple(sum(key in l for l in p.inventory) for _, key in GEAR)


def recover_gear(p, rooms=()):
    """Pick our gear back up from the floor.

    Called after every reconnect on which something is missing: search the room we
    stand in, then GEAR_ROOMS (and any extra rooms given).  Returns True once at
    least one wineskin and a sword are carried again.
    """
    for room in (p.room(),) + tuple(GEAR_ROOMS) + tuple(rooms):
        if room != p.room() and not p.navigate(room):
            continue
        t = p.cmd0('look', 2.0)
        carried = {key: sum(key in l for l in p.inventory) for _, key in GEAR}
        for cmd, key in GEAR:
            for j in range(max(0, t.count(key) - carried[key])):
                p.cmd('get %s' % cmd, 2.0)
        skins, swords, dumps = gear_counts(p)
        log('gear: %d wineskin, %d sword, %d dumpling after searching %s' % (skins, swords, dumps, room))
        if skins and swords:
            return True
    return False


# A real blade is pointless in this mudlib: holding any standard weapon makes our
# attacks void (the weapon daemon returns no action), so the free bamboo sword is all
# we need for the double parry.  The blade-quest hook below therefore never fires.
BLADE_AT = 10 ** 9
TARGET = 10000                # stop once combat experience reaches this
# rooms with free water (feature/liquid.c: `fill <container>` needs resource/water)
WATER_ROOMS = ('南门广场',)       # NOT 小花池: its only approach is male-only 沐浴更衣室 (poison)
MAP_LK_AT = 1300              # exp from which liuh-ken is enabled as unarmed attack
LA_TOP = 33                   # unarmed level with the best hit / potential rate in the coffin shop


def learn_targets(E, u, k, pr, sb):
    """Raw skill levels to aim for: spring-blade and parry, each up to the level
    the mudlib allows at this combat experience (raw^3 / 10 <= exp).

    spring-blade comes first: it counts fully for the (doubled) armed parry and is
    cheap at low levels.  liuh-ken / unarmed cannot be raised here (陈剑秋 does not
    teach them), so the unarmed stance always runs with liuh-ken switched off, which
    keeps the bare attack power at combat_exp - low enough to 'out-skill' the
    latemoon maid and turn landed hits into potential while exp < 1200.
    """
    cap = sim.cap_raw(E)
    return {'spring-blade': cap, 'parry': cap}


def make_plan(p, band, lam=None):
    """Simulator verdict: stance, number of bouts and skill targets at this exp.

    stance 'U' (unarmed): attacks work (exp + potential per landed hit), parry x1.
    stance 'A' (armed with the bamboo sword): parry x2 against unarmed partners,
    but no attacks at all.
    value = exp per heartbeat + lam * potential per heartbeat.
    """
    E = p.st['exp']
    if lam is None:
        lam = 0.0                 # potential only trickles in from hits taken (the sim over-rates it 5x)
    u, k, pr, sb = levels(p)
    lp = pr // 2 + sb
    cands = []
    for map_lk in (False,):
        la = u // 2 + (k if map_lk else 0)
        best = None
        for kk in range(1, band.npc_sim.count + 1):
            e, kl, busy = sim.simulate(E, la, la, 1, 0, band.npc_sim, kk, hbs=1500)
            v = e + lam * sim.LAST_POT[0]
            if best is None or v > best[0]:
                best = (v, e, sim.LAST_POT[0], kk)
        val, e, pot, kk = best
        cands.append(dict(mode='U', map_lk=map_lk, val=val, rate=e, pot=pot, k=kk, la=la, lp=lp))
    if lp >= 1:
        best = None
        for kk in range(1, band.npc_sim.count + 1):
            e, kl, busy = sim.simulate(E, 0, lp, 2, 0, band.npc_sim, kk, hbs=1500, no_attack=True)
            v = e + lam * sim.LAST_POT[0]
            if best is None or v > best[0]:
                best = (v, e, sim.LAST_POT[0], kk)
        val, e, pot, kk = best
        cands.append(dict(mode='A', val=val, rate=e, pot=pot, k=kk, la=u // 2 + k, lp=lp))
    cands.sort(key=lambda c: -c['val'])
    pl = cands[0]
    pl['others'] = ' '.join('%s%s:%.3f+%.3f' % (c['mode'], '+lk' if c.get('map_lk') else '', c['rate'], c['pot'])
                            for c in cands)
    pl['raw'] = learn_targets(E, u, k, pr, sb)
    return pl


def apply_build(p):
    """Equip / map skills for the planned stance."""
    pl = getattr(p, 'plan', None)
    if pl and pl['mode'] == 'A' and pl['lp'] >= 1:
        p.cmd('wield sword', 2.0)
        if p.skills.get('spring-blade', (0, 0))[0] >= 1:
            p.cmd('enable parry spring-blade', 2.0)
    else:
        p.cmd('unwield sword', 2.0)
        p.cmd('enable unarmed none', 2.0)


def refill_water(p):
    """Walk to the nearest free water room and fill the wineskin(s)."""
    back = p.band.room
    p.active = []
    best = None
    for room in WATER_ROOMS:
        r = p.route(back, room)
        if r and (best is None or len(r) < len(best[1])):
            best = (room, r)
    if not best:
        log('water: no route to a water room from %s' % back)
        return False
    if not p.navigate(best[0]):
        return False
    # `fill` is defined by the container itself and always takes the first wineskin in
    # the inventory, so the second one is filled after putting the first on the floor.
    for cmd in ('fill wineskin', 'drop wineskin', 'fill wineskin', 'get wineskin'):
        t = p.cmd(cmd, 2.0)
        log('water: %s -> %r' % (cmd, t.strip()[-60:]))
    p.cmd('drink wineskin', 2.0)
    ok = p.navigate(back)
    log('water: refilled at %s, back in %s: %s' % (best[0], p.room(), p.hp()))
    return ok


def get_blade(p):
    """Earn the 500 coins for a real blade the ordinary way: defeat 汤掌柜 (exp 1000,
    carries 15 silver) in the inn and buy 单刀 from the weapon dealer."""
    if getattr(p, 'has_blade', False):
        return True
    log('quest: getting a blade (defeat 汤掌柜 for his silver, then buy from 兵器贩子)')
    for attempt in range(6):
        if not p.wait_healthy():
            return False
        if not p.navigate('福林酒楼'):
            return False
        p.cmd('kill tang', 3.0)
        t0 = time.time()
        while time.time() - t0 < 400:
            st = p.hp()
            lt = p.cmd0('look', 2.0)
            if '尸体' in lt:
                break
            if st['kee'] * 100 < 45 * st['eff_kee']:       # too rough: leave and come back
                log('quest: kee low (%d), retreating' % st['kee'])
                p.go('up')
                time.sleep(20)
                break
            time.sleep(1.0)
        else:
            log('quest: fight timed out')
            p.go('up')
            return False
        for cmd in ('get silver from corpse', 'get all from corpse', 'get silver'):
            p.cmd(cmd, 2.0)
        if not p.navigate('兵器屋'):
            return False
        p.cmd('buy blade from weaponor', 3.0)
        if has_blade(p):
            log('quest: blade bought; inventory: %s' % p.inventory)
            snapshot(p.c, 'B1', '购得单刀（春风快意刀可用于刀法与招架）', extra_cmds=('i', 'enable'))
            return True
        log('quest: could not buy the blade; inventory: %s' % p.inventory)
        return False
    return False


def learn(p, targets):
    """Go to the teacher and raise skills to the given raw levels ({skill: raw})."""
    back = p.band.room
    if not p.navigate(TEACHER[0]):
        return False
    targets = dict(targets)
    done = 0
    for _ in range(1500):
        st = p.hp()
        cur = p.skills
        if st['pot'] < 1 or st['gin'] < 12:
            break                                # out of potential / gin: never sit and wait
        todo = next_skill(p, targets)
        if not todo:
            break
        t = p.cmd('learn %s from %s' % (todo, TEACHER[1]), 3.0)
        if any(w in t for w in ('不愿意教你', '没有办法学习', '潜能已经发挥到极限', '必须找别人学', '太客气')):
            log('learn %s refused: %r' % (todo, t.strip()[:90]))
            targets[todo] = 0
            continue
        if '请教有关' in t:
            done += 1
            if '进步了' in t:
                p.skills[todo] = (p.skills.get(todo, (0, 0))[0] + 1, 0)
    log('learned x%d; skills=%s %s' % (done, p.read_skills(), p.st))
    apply_build(p)
    return p.navigate(back)


def next_skill(p, targets):
    """Which skill to raise next: spring-blade, then parry."""
    cur = p.skills
    for sk in ('spring-blade', 'parry'):
        if cur.get(sk, (0, 0))[0] < targets.get(sk, 0):
            return sk
    return None


def pick_band(p, compare=False):
    """The best sparring room for our current exp and skills (simulator's verdict)."""
    E = p.st['exp']
    cands = [b for b in BANDS if E < b.max_exp] or [BANDS[-1]]
    if not compare or len(cands) == 1:
        return cands[0] if not compare or p.band not in cands else p.band
    best, best_rate = p.band, -1.0
    for b in cands:
        try:
            r = make_plan(p, b)['val']
        except Exception as e:                  # keep going with the other candidates
            log('plan for %s failed: %s' % (b.room, e))
            continue
        log('candidate %-8s rate~%.3f/hb' % (b.room, r))
        if r > best_rate:
            best, best_rate = b, r
    return best


def join_agency(p):
    """Become a disciple of 振远镖局 (ordinary in-game apprenticeship)."""
    if not p.navigate(TEACHER[0]):
        return False
    t = p.cmd('apprentice %s' % TEACHER[1], 4.0)
    ok = '振远镖局' in t or '请安' in t
    log('apprentice -> %s (%r)' % ('ok' if ok else 'FAILED', t.strip()[-120:]))
    if ok and not os.path.exists(JOINED_FLAG):
        snapshot(p.c, 'J1', '拜入振远镖局（学春风快意刀作招架）', extra_cmds=('enable',))
        open(JOINED_FLAG, 'w').write('joined %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    return ok


def drop_dodge(p):
    """Every successful dodge lets the mudlib improve a 'dodge' skill by itself, but a
    dodge skill of level >= 1 doubles our dodge power (exp instead of exp/2), which
    voids 'dodge power < partner attack power' against the partners we need.  So the
    skill is dropped again as soon as it shows up (an ordinary `abandon` command)."""
    if p.skills.get('dodge', (0, 0))[0] >= 1 or 'dodge' in p.skills:
        p.cmd('abandon dodge', 2.0)
        p.read_skills()
        return True
    return False


def manage(p, force_learn=False):
    st = p.hp()
    band = p.band
    p.read_skills()
    drop_dodge(p)
    pl = make_plan(p, band)
    p.plan = pl
    band.k = min(pl['k'], band.count)
    apply_build(p)
    desc = '%s%s rate~%.3f pot~%.3f la=%d lp=%d k=%d [%s]' % (
        pl['mode'], '+lk' if pl.get('map_lk') else '', pl['rate'], pl['pot'], pl['la'], pl['lp'], band.k, pl['others'])
    need = {sk: w for sk, w in pl['raw'].items() if p.skills.get(sk, (0, 0))[0] < w}
    if not need:
        log('plan exp=%d: %s (skills ok)' % (st['exp'], desc))
        return
    # Learning is limited by gin (11 per lesson, ~1 per second back) and by potential
    # (1 per landed hit, at most 100 stored), so lessons are taken in batches whenever
    # both are available.  Never sit idle waiting for either.
    due = (force_learn or st['pot'] >= 97 or (st['pot'] >= 12 and st['gin'] >= 86))
    if due:
        log('plan exp=%d: %s -> learning %s' % (st['exp'], desc, need))
        learn(p, pl['raw'])
        p.hp()
    else:
        log('plan exp=%d: %s (learning later: %s, pot=%d gin=%d)' % (st['exp'], desc, need, st['pot'], st['gin']))


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    t_limit = float(sys.argv[1]) if len(sys.argv) > 1 else 0
    p = Player2()
    if not p.connect():
        return
    p.cmd('set wimpy 25', 2.0)                    # safety net: auto-flee below 25% kee/gin/sen
    p.hp()
    p.read_skills()
    if not os.path.exists(JOINED_FLAG) and not join_agency(p):
        log('could not join the agency; aborting')
        return
    band = pick_band(p)
    p.band = band
    has_blade(p)
    log('inventory: %s (blade=%s)' % (p.inventory, p.has_blade))
    if not all(x >= 1 for x in gear_counts(p)[:2]):
        log('gear missing -> recovering')
        recover_gear(p)
    if 'dodge' in p.skills:                 # see make_plan: dodge must stay at level 0
        log('abandon dodge -> %r' % p.cmd('abandon dodge', 2.0).strip()[-40:])
        p.read_skills()
    apply_build(p)
    # learn first if there is something to learn, then walk to the sparring room
    if p.st['pot'] >= 12 and p.navigate(TEACHER[0]):
        manage(p, force_learn=True)
    apply_build(p)
    if not p.navigate(band.room):
        return
    log('starting: band %s (%s x%d) exp=%d skills=%s' % (band.room, band.npc, band.count, p.st['exp'], p.skills))
    if not os.path.exists(FILL_FLAG) and gear_counts(p)[0]:   # new skins hold wine: fill with water
        refill_water(p)
        open(FILL_FLAG, 'w').write(time.strftime('%Y-%m-%d %H:%M:%S'))
    stats = open(os.path.join(LOG_DIR, 'stats.csv'), 'a', encoding='utf-8', newline='')
    wr = csv.writer(stats)
    if stats.tell() == 0:
        wr.writerow(['time', 'exp', 'pot', 'kee', 'eff_kee', 'gin', 'water'])
    done = set()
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
                time.sleep(30)
                a = p.alert
                p.alert = None
                p.hp()
                if a == 'GHOST' or p.alert == 'GHOST':
                    continue
            st = p.hp() if cycle % 3 == 0 else p.st
            for ms in MILESTONES:
                if st['exp'] >= ms and ms not in done:
                    done.add(ms)
                    log('MILESTONE exp>=%d %s' % (ms, st))
                    snapshot(p.c, 'M%d' % ms, MILESTONE_TITLES.get(ms, '经验达到 %d' % ms))
                    st = p.hp()
            if cycle % 15 == 0:
                wr.writerow([time.strftime('%H:%M:%S'), st['exp'], st['pot'], st['kee'], st['eff_kee'], st['gin'], st['water']])
                stats.flush()
                if st['exp'] >= BLADE_AT and not getattr(p, 'has_blade', False):
                    p.active = []
                    if get_blade(p):
                        p.read_skills()
                        if not p.navigate(band.room):
                            raise RuntimeError('cannot reach %s' % band.room)
                manage(p)
                st = p.st
                if st['exp'] >= band.max_exp or cycle % 600 == 0:   # (re)pick the sparring room
                    nb = pick_band(p, compare=True)
                    if nb is not band and make_plan(p, nb)['val'] > make_plan(p, band)['val'] * 1.2:
                        band = nb
                    else:
                        band = p.band
                if band is not p.band:
                    p.band = band
                    p.active = []
                    log('switching to band %s (%s x%d)' % (band.room, band.npc, band.count))
                    if not p.navigate(band.room):
                        raise RuntimeError('cannot reach %s' % band.room)
                    manage(p, force_learn=True)
                    st = p.st
            if st['water'] < 60:
                t = p.cmd('drink wineskin', 2.0)
                if '什么' in t:                    # no container carried -> verb unknown
                    log('drink -> %r: no liquid container, recovering gear' % t.strip()[:30])
                    recover_gear(p)
                    if not p.navigate(band.room):
                        raise RuntimeError('cannot reach %s' % band.room)
                    t = p.cmd('drink wineskin', 2.0)
                if any(w in t for w in ('一滴也不剩', '空的', '没有这样东西')):
                    p.active = []
                    refill_water(p)
                st = p.hp()
            if cycle % 12 == 6 and p.room() != band.room:     # fled or drifted: go back
                log('not in %s (%s) -> walking back' % (band.room, p.room()))
                p.active = []
                p.navigate(band.room)
                continue
            spar_cycle(p, band)
            cycle += 1
            if time.time() - last_report >= 300:
                last_report = time.time()
                st = p.hp()
                log('progress exp=%d (%.3f/s) kee=%d/%d pot=%d water=%d skills=%s k=%d active=%s plan=%s cycle=%d' % (
                    st['exp'], (st['exp'] - exp0) / (time.time() - t0), st['kee'], st['eff_kee'],
                    st['pot'], st['water'], p.skills, band.k, p.active,
                    '%s%s la=%d lp=%d %.3f' % (pl['mode'], '+lk' if pl.get('map_lk') else '', pl['la'], pl['lp'], pl['rate']) if (pl := getattr(p, 'plan', None)) else None, cycle))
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
