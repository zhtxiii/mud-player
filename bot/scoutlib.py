# -*- coding: utf-8 -*-
"""scoutlib.py - shared driver for the field-reconnaissance scout character.

Ordinary telnet client behaviour only: it logs in like a player, types
ordinary game commands and records what the game answers.  It never touches
mudlib code; save files are only deleted for its OWN throwaway character at
cleanup time (established practice).
"""
import json
import os
import re
import sys
import threading
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from login import enter, LoginError
from mudclient import strip_ansi

EV = r'C:\Users\project\mud\evidence\於兰天武\scout'
CID, PW, CNAME = 'scoutone', 'Sc-out-2026', '兰台小探'
GRAPh = os.path.join(HERE, 'logs', 'world_graph.json')
ROOM_BLACKLIST = {'淳风武馆大厅'}          # 顾星尘 is training there - keep out
# 卧龙岗 gangsters call kill_ob 1 s after you enter: cross the zone in a burst
HURRY_ZONE = {'卧龙岗北坡', '卧龙岗', '卧龙岗南坡'}

MAX_REPEAT_GUARD = 20                      # mudlib kicks at 31 identical inputs; well below


def now():
    return time.strftime('%H:%M:%S')


def log(msg):
    line = '%s %s' % (now(), msg)
    try:
        print(line)
        sys.stdout.flush()
    except Exception:
        pass


def load_world():
    g = json.load(open(GRAPh, encoding='utf-8'))
    world = {}
    for path, info in g.items():
        t = strip_ansi(info.get('short') or '').strip()
        if not t:
            continue
        ex = world.setdefault(t, {})
        for d, p in (info.get('exits') or {}).items():
            if p in g:
                t2 = strip_ansi(g[p].get('short') or '').strip()
                if t2:
                    ex.setdefault(d, t2)
    return world


class Stamp:
    """Daemon thread: pump the socket continuously and timestamp every chunk."""

    def __init__(self, c):
        self.c = c
        self.chunks = []            # (time.time(), direction, text)
        self.nlines = 0             # lines already handed out by line_times()
        self.stop = False
        self.lock = threading.Lock()
        self.th = threading.Thread(target=self._loop, daemon=True)

    def _loop(self):
        while not self.stop:
            c = self.c
            if c.closed:
                break
            n0 = len(c.text)
            got = c._pump()
            n1 = len(c.text)
            if n1 > n0:
                with self.lock:
                    self.chunks.append((time.time(), 'IN', c.text[n0:]))
            elif not got:
                time.sleep(0.005)

    def start(self):
        self.th.start()

    def reset(self):
        """Forget everything received so far (under lock)."""
        with self.lock:
            self.chunks = []
            self.nlines = 0

    def send(self, line):
        self.c.send(line)
        with self.lock:
            self.chunks.append((time.time(), 'OUT', line + '\n'))

    def lines(self):
        """All complete lines with arrival times [(t, line)], plus last partial."""
        with self.lock:
            data = ''.join(s for _, d, s in self.chunks if d == 'IN')
            out = []
            for t, d, s in self.chunks:
                if d != 'IN':
                    continue
                for ln in s.split('\n'):
                    if ln:
                        out.append((t, ln.rstrip('\r')))
        return out

    def dump(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with self.lock:
            rows = list(self.chunks)
        with open(path, 'w', encoding='utf-8') as fh:
            for t, d, s in rows:
                ms = int((t % 1) * 1000)
                fh.write('[%s.%03d]%s %s\n' % (
                    time.strftime('%H:%M:%S', time.localtime(t)), ms, d, s.replace('\n', '\\n')))
        return path

    def line_times(self, fresh=False):
        """Incremental: return only IN lines not returned before, each stamped
        with the time of the chunk that completed it.  fresh=True restarts."""
        if fresh:
            self.nlines = 0
        with self.lock:
            rows = [(t, s) for t, d, s in self.chunks if d == 'IN']
        out, pend = [], ''
        for t, s in rows:
            parts = (pend + s).split('\n')
            pend = parts[-1]
            for ln in parts[:-1]:
                out.append((t, ln.rstrip('\r')))
        if pend:
            out.append((rows[-1][0] if rows else time.time(), pend.rstrip('\r')))
        new = out[self.nlines:]
        self.nlines = len(out)
        return new


ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
HP_RE = {
    'gin': re.compile(r'精：\s*(\d+)/\s*(\d+)'),
    'kee': re.compile(r'气：\s*(\d+)/\s*(\d+)'),
    'sen': re.compile(r'神：\s*(\d+)/\s*(\d+)'),
    'water': re.compile(r'饮水：\s*(\d+)/\s*(\d+)'),
    'food': re.compile(r'食物：\s*(\d+)/\s*(\d+)'),
    'pot': re.compile(r'潜能：\s*(\d+)'),
    'exp': re.compile(r'经验：\s*(\d+)'),
}
BUSY_WORDS = ('不能移动', '动作还没有完成', '你的动作')


class Scout:
    def __init__(self, cid=CID, pw=PW, cname=CNAME, logfile=None):
        self.cid, self.pw = cid, pw
        c = enter(cid, pw, newname=cname, logfile=logfile)
        self.stamper = Stamp(c)
        self.stamper.start()
        self.world = load_world()
        self.last_cmd, self.same_cnt = None, 0
        self.alert = None
        self.dead = False

    # ---- raw I/O ----
    def raw_send(self, line):
        self.stamper.send(line)

    def read_until_prompt(self, timeout=2.0):
        """Wait for the '> ' prompt; return text since the last prompt."""
        c = self.c
        end = time.time() + timeout
        while time.time() < end:
            u = c.unread()
            if '\n> ' in u or u.startswith('> ') or c.closed:
                break
            time.sleep(0.01)
        time.sleep(0.05)
        return c.unread()

    def cmd(self, line, timeout=2.0, settle=0.15):
        """Send one command (with the repeat-guard), wait for its answer."""
        c = self.c
        if c.closed:
            raise ConnectionError('connection closed')
        # robot-check guard: the mudlib kicks after 31 identical inputs in a
        # row, so break any run of identical commands with a different one
        if line == self.last_cmd:
            self.same_cnt += 1
        else:
            self.same_cnt, self.last_cmd = 0, line
        if self.same_cnt >= MAX_REPEAT_GUARD - 1:
            alt = 'hp' if line != 'hp' else 'look'
            self._send_and_wait(alt, 1.5)
            self.same_cnt = 0
        return self._send_and_wait(line, timeout, settle)

    def _send_and_wait(self, line, timeout, settle=0.15):
        c = self.c
        self.scan(c.unread())
        c.consume()
        self.stamper.send(line)
        end = time.time() + timeout
        while True:
            u = c.unread()
            if '\n> ' in u or u.startswith('> ') or c.closed or time.time() >= end:
                time.sleep(settle)
                t = c.unread()
                self.scan(t)
                return t
            time.sleep(0.01)

    def scan(self, t):
        if '侮天鬼王' in t:
            self.alert = 'ROBOT-CHECK'
        if '你死了' in t:
            self.alert = self.dead = 'DIED'
        if '眼前一黑' in t:
            self.alert = 'UNCONSCIOUS'

    # ---- state ----
    @property
    def c(self):
        return self.stamper.c

    def room(self):
        t = self.cmd('look', 2.0)
        m = re.search(r'▲\s*(\S+)', t)
        return m.group(1) if m else None

    def hp(self):
        t = self.cmd('hp', 2.0)
        st = {}
        for k, rx in HP_RE.items():
            ms = rx.findall(t)
            if ms:
                st[k] = tuple(int(x) for x in ms[-1])
        return st

    def score(self):
        return ANSI.sub('', self.cmd('score', 2.0))

    # ---- walking ----
    def route(self, src, dst):
        prev = {src: None}
        dq = deque([src])
        while dq:
            cur = dq.popleft()
            if cur == dst:
                break
            for d, nxt in self.world.get(cur, {}).items():
                if nxt in prev or nxt in ROOM_BLACKLIST:
                    continue
                prev[nxt] = (cur, d)
                dq.append(nxt)
        if dst not in prev:
            return None
        steps, cur = [], dst
        while prev[cur]:
            pa, d = prev[cur]
            steps.append((d, cur))
            cur = pa
        return steps[::-1]

    def go_to(self, target, max_attempts=6):
        for _ in range(max_attempts):
            cur = self.room()
            if cur == target:
                return True
            if cur is None:
                time.sleep(1.2)
                continue
            self.c.consume()
            steps = self.route(cur, target)
            if not steps:
                log('go_to: no route from %r to %r' % (cur, target))
                return False
            ok_all = True
            i = 0
            while i < len(steps):
                d, expect = steps[i]
                if expect in HURRY_ZONE:
                    # burst through the gangster zone: fire the moves with no
                    # prompt-waiting (incl. the step that exits the zone),
                    # verify once we are out the other side
                    while i < len(steps) and (steps[i][1] in HURRY_ZONE
                                              or (i > 0 and steps[i - 1][1] in HURRY_ZONE)):
                        self.c.consume()
                        self.stamper.send(steps[i][0])
                        time.sleep(0.12)
                        i += 1
                    time.sleep(0.6)
                    cur2 = self.room()
                    if cur2 is None or cur2 in HURRY_ZONE:
                        continue
                    # walk the remainder normally: rebuild from here
                    self.c.consume()
                    rest = self.route(cur2, target)
                    if not rest:
                        ok_all = False
                        break
                    steps = rest
                    i = 0
                    continue
                ok, tries = False, 0
                while tries < 8 and not ok:
                    tries += 1
                    t = self.cmd(d, 2.5)
                    if '先把' in t and '打开' in t:
                        self.cmd('open door', 2.0)
                        t = self.cmd(d, 2.5)
                    titles = re.findall(r'▲\s*(\S+)', t)
                    ti = titles[-1] if titles else None
                    if ti == expect:
                        ok = True
                    elif ti is None and any(w in t for w in BUSY_WORDS):
                        time.sleep(1.2)
                    else:
                        break
                if not ok:
                    ok_all = False
                    break
                self.c.consume()
                i += 1
            if ok_all and self.room() == target:
                return True
            time.sleep(1.0)
        return self.room() == target

    def close(self):
        try:
            self.stamper.stop = True
            self.c.sock.close()
        except Exception:
            pass


def new_scout(cid=CID, pw=PW, cname=CNAME, logfile=None):
    os.makedirs(EV, exist_ok=True)
    if logfile is None:
        logfile = os.path.join(EV, 'raw_%s.log' % time.strftime('%Y%m%d-%H%M%S'))
    s = Scout(cid, pw, cname=cname, logfile=logfile)
    return s


_CN_NUM = {'零': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6,
           '七': 7, '八': 8, '九': 9, '两': 2}


def cn_to_int(s):
    """Parse a simple Chinese numeral like 十五 / 九十九 / 一百二十."""
    if not s:
        return 0
    if s.isdigit():
        return int(s)
    total, cur = 0, 0
    for ch in s:
        if ch in _CN_NUM:
            cur = _CN_NUM[ch]
        elif ch == '十':
            total += (cur or 1) * 10
            cur = 0
        elif ch == '百':
            total += (cur or 1) * 100
            cur = 0
        elif ch == '千':
            total += (cur or 1) * 1000
            cur = 0
    return total + cur


def coin_total(inv_text):
    """Total copper coins shown in an inventory text (stacks print as 中文数字)."""
    n = 0
    for m in re.finditer(r'([\u4e00-\u9fa50-9]+)文钱', inv_text):
        n += cn_to_int(m.group(1))
    return n
