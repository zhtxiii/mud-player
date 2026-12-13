"""bot.py - a client-side player for the local ES2 MUD.

It connects like any telnet client and types ordinary game commands
(fight / learn / drink / hp / save ...).  It never touches mudlib code or
save files: the only file it copies is the save the game itself wrote, as
evidence.

Rules it follows on purpose:
  * never sends the same command more than 30 times in a row
    (the mudlib's built-in robot check in feature/alias.c);
  * spars non-lethally (`fight`), so nobody dies on either side and we take
    no wounds; if an NPC starts a real fight ("想杀死你") it leaves at once.
"""
import csv
import os
import re
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from login import enter, LoginError
from secret import secret
from evidence import snapshot
import sim

BOT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BOT_DIR, 'logs')
CID, PW = 'yunwuxin', secret('yunwuxin')          # the password: bot/secrets.json (not published)
STOP_FILE = os.path.join(BOT_DIR, 'STOP')
ENGAGE = 0.72                  # only (re)start sparring while kee is above this fraction

HP_RE = {
    'gin': re.compile(r'精：\s*(\d+)/\s*(\d+)'),
    'kee': re.compile(r'气：\s*(\d+)/\s*(\d+)'),
    'sen': re.compile(r'神：\s*(\d+)/\s*(\d+)'),
    'water': re.compile(r'饮水：\s*(\d+)/\s*(\d+)'),
    'pot': re.compile(r'潜能：\s*(\d+)'),
    'exp': re.compile(r'经验：\s*(\d+)'),
}
SKILL_RE = re.compile(r'\((\S+)\)\s*- \S+ (\d+)/(\d+)')
MILESTONES = [1, 10, 25, 50, 100, 200, 300, 500, 700, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000]
MILESTONE_TITLES = {
    1: '首次获得实战经验', 10: '经验达到 10', 25: '经验达到 25', 50: '经验达到 50',
    100: '经验达到 100', 200: '经验达到 200', 500: '经验达到 500', 1000: '经验达到 1000',
    2000: '经验达到 2000', 3000: '经验达到 3000', 5000: '经验达到 5000（过半）',
    8000: '经验达到 8000', 9000: '经验达到 9000', 10000: '经验达到 10000 —— 目标达成',
}

# ---- town map (room title -> {direction: room title}); doors are opened automatically ----
MAP = {
    '饮风客栈': {'east': '广场', 'up': '饮风客栈二楼'},
    '广场': {'north': '雪亭镇街道2', 'west': '饮风客栈', 'south': '雪亭镇街道6', 'east': '城隍庙'},
    '雪亭镇街道2': {'south': '广场', 'north': '雪亭镇街道', 'east': '淳风武馆大门'},
    '雪亭镇街道': {'south': '雪亭镇街道2', 'north': '雪亭镇街道5', 'west': '打铁铺子'},
    '雪亭镇街道5': {'south': '雪亭镇街道', 'north': '雪亭镇街道3', 'west': '桑邻药铺'},
    '雪亭镇街道3': {'south': '雪亭镇街道5', 'west': '雪亭驿'},
    '打铁铺子': {'east': '雪亭镇街道'},
    '桑邻药铺': {'east': '雪亭镇街道5'},
    '雪亭驿': {'east': '雪亭镇街道3'},
    '淳风武馆大门': {'west': '雪亭镇街道2', 'east': '淳风武馆教练场'},
    '淳风武馆教练场': {'west': '淳风武馆大门', 'east': '淳风武馆大厅', 'north': '兵器储藏室'},
    '淳风武馆大厅': {'west': '淳风武馆教练场'},
    '兵器储藏室': {'south': '淳风武馆教练场'},
    '城隍庙': {'south': '黄土小径3', 'west': '广场'},
}


def route(src, dst):
    from collections import deque
    prev = {src: None}
    dq = deque([src])
    while dq:
        cur = dq.popleft()
        if cur == dst:
            break
        for d, nxt in MAP.get(cur, {}).items():
            if nxt not in prev:
                prev[nxt] = (cur, d)
                dq.append(nxt)
    if dst not in prev:
        return None
    steps, cur = [], dst
    while prev[cur]:
        parent, d = prev[cur]
        steps.append((d, cur))
        cur = parent
    return steps[::-1]


def log(msg):
    line = '%s %s' % (time.strftime('%H:%M:%S'), msg)
    with open(os.path.join(LOG_DIR, 'bot.log'), 'a', encoding='utf-8') as fh:
        fh.write(line + '\n')
    try:
        print(line)
        sys.stdout.flush()
    except (BrokenPipeError, OSError, ValueError):
        pass


class Danger(Exception):
    """An NPC started a real (lethal) fight with us."""


class Player:
    def __init__(self):
        self.c = None
        self.st = dict(gin=100, kee=100, eff_kee=100, sen=100, water=100, pot=0, exp=0)
        self.session_log = os.path.join(LOG_DIR, time.strftime('session-%Y%m%d-%H%M%S') + '.raw.log')
        self.last_cmd, self.same_cnt = None, 0
        self.skills = {}
        self.alert = None
        self.rushing = False            # True while passing quickly through a room
        self.last_dir = None            # direction of the last successful move
        self.transit_cmd = {}           # room title -> command to type once while passing

    # ---- connection ----
    def connect(self):
        for attempt in range(1, 60):
            try:
                self.c = enter(CID, PW, logfile=self.session_log)
                self.last_cmd, self.same_cnt = None, 0
                log('connected; in room: %s' % (self.room() or '?'))
                return True
            except (LoginError, OSError) as e:
                log('connect attempt %d failed: %s' % (attempt, str(e)[-200:]))
                time.sleep(10)
        return False

    # ---- command I/O ----
    def cmd(self, line, timeout=2.0, guard=True):
        if guard and line == self.last_cmd:              # respect the mudlib robot check
            self.same_cnt += 1
            if self.same_cnt >= 25:
                self.cmd0('hp', 1.0)
        elif guard:
            self.same_cnt, self.last_cmd = 0, line
        return self.cmd0(line, timeout)

    def cmd0(self, line, timeout=2.0):
        c = self.c
        if c is None or c.closed:
            raise ConnectionError('not connected')
        self.scan(c.unread())                           # anything that arrived in between
        c.consume()
        try:
            c.send(line)
        except OSError:
            c.closed = True
            raise ConnectionError('send failed')
        end = time.time() + timeout
        while True:
            u = c.unread()
            if '\n> ' in u or u.startswith('> ') or c.closed or time.time() >= end:
                c.drain(quiet=0.03, max_wait=0.25)
                t = c.unread()
                self.scan(t)
                return t
            c._pump()
            time.sleep(0.005)

    def alive(self):
        return self.c is not None and not self.c.closed

    def scan(self, t):
        """Look at everything the MUD sends us for events we must react to."""
        if '侮天鬼王' in t:
            self.alert = 'ROBOT-CHECK: kicked by 侮天鬼王'
        if ('想杀死你' in t or '看招！' in t) and not self.rushing:
            raise Danger('an NPC attacked to kill')
        if '你死了' in t:
            self.alert = 'DIED'
        if '眼前一黑' in t:
            self.alert = 'UNCONSCIOUS'

    # ---- queries ----
    def room(self):
        t = self.cmd0('look', 2.0)
        m = re.search(r'▲\s*(\S+)', t)
        return m.group(1) if m else None

    def hp(self):
        t = self.cmd0('hp', 2.0)
        st = self.st
        for key in ('gin', 'kee', 'sen', 'water'):
            ms = HP_RE[key].findall(t)              # several hp blocks may be buffered: take the newest
            if ms:
                st[key] = int(ms[-1][0])
                if key == 'kee':
                    st['eff_kee'] = int(ms[-1][1])
        for key in ('pot', 'exp'):
            ms = HP_RE[key].findall(t)
            if ms:
                st[key] = int(ms[-1])
        if '鬼' in t.split('\n')[0]:
            self.alert = 'GHOST'
        return st

    def read_skills(self):
        for m in SKILL_RE.finditer(self.cmd0('skills', 2.0)):
            self.skills[m.group(1)] = (int(m.group(2)), int(m.group(3)))
        return self.skills

    def go(self, direction):
        t = self.cmd(direction, 3.0)
        if '打开' in t and '先把' in t:
            self.cmd('open door', 2.0)
            t = self.cmd(direction, 3.0)
        if '▲' in t:
            self.last_dir = direction
        return t

    def walk(self, steps):
        self.rushing = True
        try:
            for direction, title in steps:
                t = self.go(direction)
                if title and ('▲ ' + title) not in t:
                    log('walk: expected %s after %s, got: %r' % (title, direction, t[:120]))
                    return False
                extra = self.transit_cmd.pop(title, None)
                if extra:
                    self.cmd(extra, 3.0)
            return True
        finally:
            self.rushing = False

    def navigate(self, target):
        cur = self.room()
        if cur == target:
            return True
        steps = route(cur, target) if cur else None
        if not steps:
            log('navigate: no route from %r to %r' % (cur, target))
            return False
        return self.walk(steps)

    def flee(self):
        """Leave the current room, back the way we came if possible."""
        opp = {'east': 'west', 'west': 'east', 'north': 'south', 'south': 'north', 'up': 'down', 'down': 'up'}
        cur = self.room()
        exits = list(MAP.get(cur, {}).keys()) or ['east']
        if self.last_dir and opp[self.last_dir] in exits:
            exits.remove(opp[self.last_dir])
            exits.insert(0, opp[self.last_dir])
        for d in exits[:3]:
            t = self.go(d)
            if '▲' in t:
                log('fled %s from %s' % (d, cur))
                return True
        return False


class Band:
    """Non-lethal sparring with the NPCs of one room.

    `npc_sim` holds the partner's combat parameters for the simulator
    (attack power, dodge power, parry power, exp, damage per hit, ...).
    """

    def __init__(self, room, npc, count, max_exp, npc_sim, master='淳风武馆大厅'):
        self.room, self.npc, self.count, self.max_exp = room, npc, count, max_exp
        self.npc_sim, self.master = npc_sim, master
        self.k = count                 # how many partners to engage (set by the simulator)

    def engage(self, p, i):
        return p.cmd('fight %s %d' % (self.npc, i))


# damage per hit ~ 0.75 * str (NPC str is random 10..30 unless set)
TRAIN = sim.NPC('trainee', 50, 50, 50, 100, 16, 0.22, 0.6, 6)
SMITH = sim.NPC('smith', 200, 200, 200, 400, 16, 0.22, 0.6, 1)
JIADING = sim.NPC('jiading', 500, 500, 500, 500, 15, 0.19, 0.45, 3)
BANDS = [
    Band('淳风武馆教练场', 'trainee', 6, 100, TRAIN),
    Band('打铁铺子', 'wang', 1, 400, SMITH),
]


def levels(skills):
    """Current effective levels: unarmed (unarmed//2 + liuh-ken) and dodge (dodge//2)."""
    la = skills.get('unarmed', (0, 0))[0] // 2 + skills.get('liuh-ken', (0, 0))[0]
    ld = skills.get('dodge', (0, 0))[0] // 2
    return la, ld


def plan(p, band):
    """Ask the simulator for the best skill levels / partner count at the current exp.

    Skills can only go up, so only candidates >= the current levels are considered.
    Returns dict(rate, la, ld, k, raw_u, raw_k, raw_d).
    """
    E = p.st['exp']
    la0, ld0 = levels(p.skills)
    cap = sim.cap_raw(E)
    npc = band.npc_sim
    best = None
    for k in sorted({1, 2, 3, 4, band.count}):
        if k > band.count:
            continue
        n = sim.NPC(npc.name, npc.ap, npc.dp, npc.pp, npc.exp, npc.d, npc.q, npc.p_att, k, kee=npc.kee)
        for la in range(la0, cap // 2 + cap + 1):
            for ld in range(ld0, cap // 2 + 1):
                e, kl, busy = sim.simulate(E, la, ld, n, hbs=1500, engage=ENGAGE)
                if best is None or e > best[0]:
                    best = (e, la, ld, k)
    e, la, ld, k = best
    # raw levels: unarmed = liuh-ken = 2*la/3 split (u//2 + k), dodge raw = 2*ld
    raw_u = raw_k = cap
    while raw_u // 2 + raw_k > la and raw_k > 0:
        raw_k -= 1
    while raw_u // 2 + raw_k > la and raw_u > 0:
        raw_u -= 1
    return dict(rate=e, la=la, ld=ld, k=k, raw_u=raw_u, raw_k=raw_k, raw_d=2 * ld)


def learn(p, targets):
    """Walk to the master and raise skills to the given raw levels: {skill: raw}."""
    if not p.navigate(p.band.master):
        return
    p.cmd('unwield sword', 2.0)
    for _ in range(900):
        st = p.hp()
        if st['pot'] < 1:
            break
        cur = p.read_skills()
        todo = [s for s, want in targets.items() if cur.get(s, (0, 0))[0] < want]
        if not todo:
            break
        if st['gin'] < 16:
            time.sleep(3)
            continue
        t = p.cmd('learn %s from master' % todo[0], 3.0)
        if '没有办法学习' in t or '潜能已经发挥到极限' in t:
            log('learn refused: %r' % t.strip()[:80])
            break
    log('learned; skills=%s %s' % (p.read_skills(), p.hp()))
    if p.skills.get('liuh-ken', (0, 0))[0] >= 1 and p.skills.get('unarmed', (0, 0))[0] >= 1:
        p.cmd('enable unarmed liuh-ken', 2.0)
    if not p.navigate(p.band.room):
        raise RuntimeError('cannot return to sparring room')


def pick_band(p):
    """First band whose exp range still contains us."""
    for b in BANDS:
        if p.st['exp'] < b.max_exp:
            return b
    return BANDS[-1]


def manage_skills(p):
    """Keep skills (and the number of partners) at what the simulator recommends."""
    st = p.hp()
    band = p.band
    pl = plan(p, band)
    p.plan = pl
    band.k = pl['k']
    cur = p.skills
    need = {}
    for skill, want in (('unarmed', pl['raw_u']), ('liuh-ken', pl['raw_k']), ('dodge', pl['raw_d'])):
        if cur.get(skill, (0, 0))[0] < want:
            need[skill] = want
    if need:
        if st['pot'] >= 1 and st['gin'] >= 50:
            learn(p, need)
        else:
            log('want %s but pot=%d gin=%d' % (need, st['pot'], st['gin']))
    else:
        log('plan exp=%d: rate~%.3f/hb la=%d ld=%d k=%d (skills ok)' % (st['exp'], pl['rate'], pl['la'], pl['ld'], pl['k']))


def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    t_limit = float(sys.argv[1]) if len(sys.argv) > 1 else 0     # seconds, for short test runs
    p = Player()
    if not p.connect():
        return
    p.cmd('set wimpy 25', 2.0)                 # safety net: auto-flee if kee/gin/sen drop below 25%
    p.cmd('unwield sword', 2.0)                # spar bare-handed: no wounds to our partners
    p.hp()
    p.read_skills()
    band = pick_band(p)
    p.band = band
    if not p.navigate(band.room):
        return
    log('starting with band %s (%s x%d), exp=%d skills=%s' % (band.room, band.npc, band.count, p.st['exp'], p.skills))
    p.hp()
    p.read_skills()
    stats = open(os.path.join(LOG_DIR, 'stats.csv'), 'a', encoding='utf-8', newline='')
    wr = csv.writer(stats)
    if stats.tell() == 0:
        wr.writerow(['time', 'exp', 'pot', 'kee', 'eff_kee', 'gin', 'water'])
    done = set()
    cycle = 0
    t0 = time.time()
    exp0 = p.st['exp']
    last_report = time.time()
    while not os.path.exists(STOP_FILE) and not (t_limit and time.time() - t0 > t_limit):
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
            st = p.st
            for ms in MILESTONES:
                if st['exp'] >= ms and ms not in done:
                    done.add(ms)
                    log('MILESTONE exp>=%d %s' % (ms, st))
                    snapshot(p.c, 'M%d' % ms, MILESTONE_TITLES.get(ms, '经验达到 %d' % ms))
                    p.hp()
            if cycle % 20 == 0:
                st = p.hp()
                wr.writerow([time.strftime('%H:%M:%S'), st['exp'], st['pot'], st['kee'], st['eff_kee'], st['gin'], st['water']])
                stats.flush()
                manage_skills(p)
                st = p.st
                if st['exp'] >= band.max_exp:                 # time for the next sparring partner
                    band = pick_band(p)
                    p.band = band
                    log('switching to band %s (%s x%d)' % (band.room, band.npc, band.count))
                    if not p.navigate(band.room):
                        raise RuntimeError('cannot reach %s' % band.room)
                    manage_skills(p)
                    st = p.st
            if st['water'] < 60:
                p.cmd('drink wineskin', 2.0)
                p.hp()
            if cycle % 20 == 10 and p.room() != band.room:      # fled or drifted: go back
                log('not in %s (%s) -> walking back' % (band.room, p.room()))
                p.navigate(band.room)
                continue
            if st['kee'] * 100 >= ENGAGE * 100 * st['eff_kee'] and st['gin'] >= 45 and st['sen'] >= 45:
                for i in range(1, band.k + 1):
                    t = band.engage(p, i)
                    if '这里没有这个人' in t or '你想攻击谁' in t:
                        break
            else:
                time.sleep(0.7)
            cycle += 1
            if time.time() - last_report >= 300:
                last_report = time.time()
                st = p.hp()
                log('progress exp=%d (%.3f/s) kee=%d/%d pot=%d water=%d skills=%s k=%d plan=%s cycle=%d' % (
                    st['exp'], (st['exp'] - exp0) / (time.time() - t0), st['kee'], st['eff_kee'],
                    st['pot'], st['water'], p.skills, band.k, getattr(p, 'plan', None), cycle))
        except Danger as e:
            log('DANGER: %s -> leaving the room' % e)
            p.flee()
            time.sleep(5)
        except (ConnectionError, OSError) as e:
            log('connection lost (%s); reconnecting' % e)
            time.sleep(5)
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
