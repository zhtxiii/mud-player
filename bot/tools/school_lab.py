#!/usr/bin/env python3
"""school_lab.py - one character per school, raised with the training dummy, for the demonstration of every art.

Why (2026-12-23, the user: “关于正循环的也写一篇攻略，放在攻略文件夹里面。之后允许使用修炼傀儡，各个门派角色都修炼一个到顶级，然后把
各个功夫和特殊招式都演示一下，最后获得资料添加到攻略里面。”):  the 修炼傀儡 (d/snow/npc/dummy.c; it stands in 淳风武馆教练场 since
2026-12-23 13:01, when the line that loads it was restored in d/snow/school2.c) gives every user who fights it
+max(2, exp/500) exp and +max(1, exp/2000) potential a heartbeat.  These characters are throw-away like the duel
lab's; 顾星尘 and 顾星尘二 are never touched.  Their accounts are in the lab's accounts.json (passwords never printed).

    cd bot && python3 -X utf8 tools/school_lab.py new <id> <中文名> <m|f>
    cd bot && python3 -X utf8 tools/school_lab.py dummy <id> <seconds> [--low 35] [--to <exp>]
    cd bot && python3 -X utf8 tools/school_lab.py say <id> "<command>" ["<command>" ...]     # logged in at home, one by one
    cd bot && python3 -X utf8 tools/school_lab.py go <id> <room> "<command>" ...             # the same, after walking there

`dummy` fights the training dummy (`kill dummy`: a fight to first blood ends the moment the character lands one hit,
a kill relation never ends by itself, and the dummy's own blows do 0 damage - combatd.c, dummy.c) for <seconds>, reading
hp every 5 s; it steps out to the north when 气 falls under --low % of its effective value, comes back when 气 is whole
again, and stops at --to exp.  A transcript (one line
per reading) is printed and kept in logs/duel-lab/<id>/dummy-<time>.txt; the raw session log beside it.
Every session logs in where the character saves (城隍庙 for these), reads the body first, and quits there.
"""
import contextlib
import fcntl
import io
import os
import re
import secrets
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duel_lab as L                                          # noqa: E402  (bind, accounts, lock_file, lab_dir, login_file)

DUMMY_ROOM = '淳风武馆教练场'        # d/snow/school2.c: 6 trainees, 拳法教练 李火狮 and the dummy; east is the hall whose
STEP_OUT = ('north', 'south')        # floor holds 顾星尘's gear - never go east.  north = 兵器储藏室, a quiet room.
HOLDERS = ('试剑', '顾星尘', '尸体', '骸骨', 'corpse', 'skeleton')


def say(p, X, cmd, quiet=0.5, limit=2.5):
    """One command, its answer without colour codes."""
    return X.ANSI.sub('', X.ask(p, cmd, quiet, limit))


@contextlib.contextmanager
def session(cid):
    """One connection to a lab character; logs in, reads the body, and in the end quits where it is."""
    acc = L.accounts()
    assert cid in acc, 'no such character: new first'
    assert cid not in ('xingchen', 'xingchener', 'abc'), 'never this one'
    txlib, tx_boot, T, X, D = L.bind(cid, acc[cid]['password'], acc[cid]['name'])
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    lock = L.lock_file(cid)
    os.makedirs(L.lab_dir(cid), exist_ok=True)
    if os.path.exists(lock):
        old = io.open(lock).read().strip()
        assert not (old.isdigit() and os.path.exists('/proc/%s' % old)), \
            'a session of %s is still running (pid %s)' % (cid, old)
    with io.open(lock, 'w') as fh:
        fh.write(str(os.getpid()))
    tx_boot.overrides()
    T.load_state()
    X.load_state()
    import bot
    bot.Player.cmd0 = X.cmd0
    p = X.Player2()
    p.pt, p.plan = None, None
    os.makedirs(txlib.MYLOG, exist_ok=True)
    p.session_log = os.path.join(txlib.MYLOG, 'session-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = X.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    try:
        yield p, X, txlib
    finally:
        try:
            p.cmd('quit', 3.0)
            time.sleep(1.0)
        except Exception:
            pass
        try:
            p.c.close()
        except Exception:
            pass
        os.remove(lock)


def body(p, X, txlib):
    """('ok', hp figures, room) or ('ghost', None, room): read before anything else."""
    room = p.room()
    if room == X.DEATH_ROOM:
        return 'ghost', None, room
    return 'ok', txlib.hp(p), room


def stop_file(cid):
    """A file whose presence tells the session of `cid` to end its round the usual way (touch it; the session removes it).
    Signals are no use here: a Python started as a background job of a non-interactive shell inherits SIGINT ignored."""
    return os.path.join(L.lab_dir(cid), 'STOP')


def walk(txlib, p, target):
    t0 = time.time()
    ok = txlib.go_to(p, target)
    return ok, p.room(), time.time() - t0


# ---- new -----------------------------------------------------------------------------------------------

def cmd_new(cid, name, gender):
    from login import enter
    acc = L.accounts()
    assert cid not in acc and not os.path.exists(L.login_file(cid)), 'the id exists already'
    assert re.fullmatch(r'[a-z][a-z0-9]{2,11}', cid), cid
    assert gender in ('m', 'f') and 2 <= len(name) <= 6, (gender, name)
    pw = 'Sch-' + secrets.token_hex(6)
    os.makedirs(L.lab_dir(cid), exist_ok=True)
    c = enter(cid, pw, newname=name, gender=gender,
              logfile=os.path.join(L.lab_dir(cid), 'create-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S')))
    t = ''
    for cmd in ('score', 'hp', 'skills', 'inventory'):
        c.send(cmd)
        t += '\n> %s\n' % cmd + c.drain(quiet=0.8, max_wait=3)
    c.send('quit')
    t += c.drain(quiet=1.5, max_wait=4)
    c.close()
    import txlib
    text = txlib.ANSI.sub('', t)
    print(text[-3500:])
    acc[cid] = dict(password=pw, name=name, gender=gender)
    L.save_accounts(acc)
    print('user file: %s (%d bytes); login file: %s (%d bytes)' % (
        L.user_file(cid), os.path.getsize(L.user_file(cid)) if os.path.exists(L.user_file(cid)) else 0,
        L.login_file(cid), os.path.getsize(L.login_file(cid))))


# ---- dummy ---------------------------------------------------------------------------------------------

def cmd_dummy(cid, seconds, low=35, to_exp=None, stock=False):
    rows, out, code = [], [], 0
    with session(cid) as (p, X, txlib):
        state, st, room = body(p, X, txlib)
        B = Body(p, X, txlib, cid)
        if stock:
            if room == L.LAB_HOME:
                B.cmd('get all', 0.5, 2.0)      # what the last quit left here
            if not provision(B):
                print('备粮没成，停。')
                return 2
            state, st, room = body(p, X, txlib)
        print('登录在：%s（%s）' % (room, state))
        if state != 'ok':
            return 2
        start = st
        ok, room, dt = walk(txlib, p, DUMMY_ROOM)
        print('走到 %s：%s（%s，%.0f 秒）' % (DUMMY_ROOM, '到了' if ok else '没到', room, dt))
        if not ok:
            return 2
        t = say(p, X, 'look', 0.4, 2.0)
        if '修炼傀儡' not in t:
            print('屋里没有修炼傀儡：%s' % ' '.join(t.split())[:300])
            return 2
        if any(h in t for h in HOLDERS):
            print('屋里有不该在的人或东西，停。')
            return 2
        t0 = time.time()
        fighting, out_count, n = False, 0, 0

        def read(tag):
            nonlocal n
            n += 1
            s = txlib.hp(p)
            r = (round(time.time() - t0), s['kee'][0], s['kee'][1], s['kee'][2], s.get('sen', (0, 0, 0))[2],
                 s.get('force', (0, 0, 0))[0], s.get('force', (0, 0, 0))[1], s['exp'][0], s['pot'][0], tag)
            rows.append(r)
            return s

        say(p, X, 'kill dummy', 1.0, 3.0)
        fighting = True
        last_print = -999
        try:
         while time.time() - t0 < seconds:
              if os.path.exists(stop_file(cid)):
                  os.remove(stop_file(cid))
                  print('收到停止文件：%d 秒，经验 %d' % (round(time.time() - t0), rows[-1][7] if rows else start['exp'][0]))
                  break
              time.sleep(5)
              s = read('fight' if fighting else 'out')
              if stock and n % 12 == 0:
                  B.upkeep()
              el = rows[-1][0]
              if el - last_print >= 60:
                  last_print = el
                  print('%4d 秒  气 %5d/%5d (%3d%%)  神 %3d%%  内力 %d/%d  经验 %9d  潜能 %7d  %s' % (
                      el, rows[-1][1], rows[-1][2], rows[-1][3], rows[-1][4], rows[-1][5], rows[-1][6],
                      rows[-1][7], rows[-1][8], rows[-1][9]))
              sys.stdout.flush()
              if p.room() == X.DEATH_ROOM:
                  print('死了！停。')
                  code = 2
                  break
              if fighting and rows[-1][3] < low:
                  say(p, X, STEP_OUT[0], 0.8, 2.5)            # out of the room: the fight is over
                  fighting = False
                  out_count += 1
                  print('%4d 秒  气到 %d%%，退到北边歇息' % (el, rows[-1][3]))
              elif not fighting and rows[-1][3] >= 95:
                  say(p, X, STEP_OUT[1], 0.8, 2.5)
                  if p.room() != DUMMY_ROOM:
                      print('不在 %s（%s），停。' % (DUMMY_ROOM, p.room()))
                      code = 2
                      break
                  say(p, X, 'kill dummy', 1.0, 3.0)
                  fighting = True
                  print('%4d 秒  气回满了，回去接着练' % el)
              if to_exp and rows[-1][7] >= to_exp:
                  print('经验到了 %d，停。' % rows[-1][7])
                  break
        except KeyboardInterrupt:      # one SIGINT ends the round the usual way (home, save, quit)
            print('收到停止信号：%d 秒，经验 %d' % (round(time.time() - t0), rows[-1][7] if rows else start['exp'][0]))
        if fighting:
            say(p, X, STEP_OUT[0], 0.8, 2.5)
        end = read('end')
        print('开始：气 %d/%d  经验 %d  潜能 %d' % (start['kee'][0], start['kee'][1], start['exp'][0], start['pot'][0]))
        print('结束：气 %d/%d  经验 %d  潜能 %d  退出去歇了 %d 次，用时 %d 秒' % (
            end['kee'][0], end['kee'][1], end['exp'][0], end['pot'][0], out_count, rows[-1][0]))
        print('每分钟：经验 ×%.3f，潜能 +%d' % (
            ((end['exp'][0] / start['exp'][0]) ** (60.0 / max(1, rows[-1][0]))) if start['exp'][0] else 0,
            (end['pot'][0] - start['pot'][0]) * 60 // max(1, rows[-1][0])))
        ok, room, dt = walk(txlib, p, L.LAB_HOME)
        print('回到 %s：%s（%s）' % (L.LAB_HOME, '到了' if ok else '没到', room))
        print('> save: %s' % ' '.join(say(p, X, 'save', 0.6, 2.5).split())[:80])
        if stock:
            B.save_log('phase1')
        out = ['%s（%s）和修炼傀儡对练 %d 秒：%s' % (L.accounts()[cid]['name'], cid, seconds, time.strftime('%Y-%m-%d %H:%M:%S')),
               '秒  气now 气eff 气% 神now 内力now 内力max 经验 潜能 状态'] + ['%d %d %d %d %d %d %d %d %d %s' % r for r in rows]
    name = os.path.join(L.lab_dir(cid), 'dummy-%s.txt' % time.strftime('%Y%m%d-%H%M%S'))
    with io.open(name, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(out) + '\n')
    print('记录：%s' % name)
    return code


# ---- provisions ----------------------------------------------------------------------------------------
# Everything a long session needs, all in 雪亭镇: money by `work` at the mill (1 两银子 = 100 文 a time, 30 精 + 30 神),
# coins at the bank (`convert 2 silver`), a 牛皮酒袋 (20 文) and 包子 (15 文; three `eat` of one) from the inn's waiter,
# water at the well of 工作站2 (`fill wineskin`).  The waiter cannot give change: pay in coins of the exact amount.
# `quit` drops whatever is not autoload (cmds/usr/quit.c) - so one session carries everything from start to end.

INN, SQUARE, WELL, MILL, BANK = '饮风客栈', '广场', '工作站2', '谷物加工厂', '安记钱庄'
ROUTES = {WELL: ['north'] * 5 + ['east'] * 3, MILL: ['north', 'north', 'east'], BANK: ['north', 'west']}
BACK = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
NUM = {'零': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}


def cn_num(t):
    """一二三 / 十五 / 三十四 / 一百 / 二百零五 -> a number"""
    if '百' in t:
        h, t = t.split('百', 1)
        n = NUM.get(h, 1) * 100
        return n + (cn_num(t) if t else 0)
    if '十' in t:
        a, b = t.split('十', 1)
        return (NUM.get(a, 1) if a else 1) * 10 + (NUM.get(b, 0) if b else 0)
    return NUM.get(t, 0) if t else 0


def burst(p, X, lines, chunk=20, quiet=0.35, limit=5.0):
    """Lines sent in as few writes as possible, 20 a write (the game works a batch off at once; a different line
    must come before the 31st identical one - feature/alias.c - so callers keep batches short); the answer."""
    if not lines:
        return ''
    p.c.consume()
    t = []
    for i in range(0, len(lines), chunk):
        p.c.sock.sendall(('\n'.join(lines[i:i + chunk]) + '\n').encode('utf-8'))
        p.c.drain(quiet=quiet, max_wait=limit)
        t.append(p.c.unread())
        p.c.consume()
    txt = '\n'.join(t)
    try:
        p.scan(txt)
        X.EV.check()
        X.EV.drain(0, 0)
    except Exception:
        pass
    return X.ANSI.sub('', txt)


def steps(p, dirs, expect):
    """Walk these directions one by one from where the character stands; True when the title is `expect`."""
    p.c.consume()
    for d in dirs:
        t = p.cmd(d, 2.5)
        if '先把' in t and '打开' in t:
            p.cmd('open door', 2.5)
            p.cmd('open %s' % d, 2.5)
            t = p.cmd(d, 2.5)
        t += p.c.drain(quiet=0.2, max_wait=0.6)
        p.c.consume()
    return p.room() == expect, p.room()


WELL_LOCK = os.path.join(HERE, '..', 'logs', 'duel-lab', 'well.lock')


@contextlib.contextmanager
def well_lock():
    """Only one session at the well's floor at a time: the skins put down there while being filled are alike."""
    os.makedirs(os.path.dirname(WELL_LOCK), exist_ok=True)
    fh = io.open(WELL_LOCK, 'a')
    try:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fh, fcntl.LOCK_UN)
        fh.close()


def fill_all(B, skins):
    """Every skin filled in turn (fill always takes the first skin in the inventory), the full ones put down while
    the rest are done, then everything picked up again.  Returns the number filled."""
    with well_lock():
        n = 0
        for i in range(skins):
            if '装满清水' not in B.cmd('fill wineskin', 0.4, 1.5):
                break
            n += 1
            if i < skins - 1:
                B.cmd('drop wineskin', 0.3, 1.0)
        B.cmd('get all', 0.5, 2.0)
    return n


class Body:
    """One character in one session: hp, food and water, money, and a log."""

    def __init__(self, p, X, txlib, cid):
        self.p, self.X, self.tx, self.cid = p, X, txlib, cid
        self.log = []

    def note(self, s):
        self.log.append('%s %s' % (time.strftime('%H:%M:%S'), s))
        try:                               # a closed pipe (the launching shell gone) must not end the session
            print(s)
            sys.stdout.flush()
        except Exception:
            pass

    def cmd(self, c, quiet=0.5, limit=2.5):
        self.p.c.consume()
        self.X.EV.drain(0, 0)                   # what earlier commands left behind is not this answer
        t = say(self.p, self.X, c, quiet, limit)
        self.log.append('> %s\n%s' % (c, ' '.join(t.split())[:600]))
        return t

    def hp(self):
        return self.tx.hp(self.p)

    def skills(self):
        return self.tx.skills(self.p)

    def go(self, room):
        ok, r, dt = walk(self.tx, self.p, room)
        self.note('走到 %s：%s（%s，%.0f 秒）' % (room, '到了' if ok else '没到', r, dt))
        return ok

    def back_to_square(self):
        """From the mill, the bank or the well the way back to 广场 step by step (the route planner has no routes
        from these three rooms); from anywhere else the planner's way to 广场."""
        here = self.p.room()
        if here in ROUTES:
            ok, r = steps(self.p, [BACK[d] for d in reversed(ROUTES[here])], SQUARE)
            self.note('往回走 %s：%s（%s）' % (' '.join(BACK[d] for d in reversed(ROUTES[here])), '到了' if ok else '没到', r))
            return ok
        return here == SQUARE or self.go(SQUARE)

    def to(self, room):
        """To the inn, to 广场, or step by step from 广场 to the mill, the bank or the well."""
        if room in (INN, SQUARE):
            return self.go(room)
        if self.p.room() == room:
            return True
        if not self.back_to_square():
            return False
        ok, r = steps(self.p, ROUTES[room], room)
        self.note('从广场走 %s：%s（%s）' % (' '.join(ROUTES[room]), '到了' if ok else '没到', r))
        return ok

    def carried(self):
        """The lines of the `inventory` list, and nothing else that came with the answer."""
        lines, on = [], False
        for ln in self.cmd('inventory', 0.4, 2.0).splitlines():
            if ln.startswith('你身上带著'):
                on, lines = True, []
            elif on and (ln[:1] in ('□', ' ') or not ln.strip()):
                lines.append(ln)
            elif on and lines:
                break
        return lines

    def money(self):
        """(silver, coins) as `inventory` lists them"""
        t = '\n'.join(self.carried())
        silver = sum(cn_num(x) for x in re.findall(r'([一二三四五六七八九十百零]+)两银子', t))
        coins = sum(cn_num(x) for x in re.findall(r'([一二三四五六七八九十百零]+)文钱', t))
        return silver, coins

    def drink(self, want=260):
        """Water up to `want`: from the first wineskin; an empty one is dropped and the next is used."""
        for _ in range(16):
            st = self.hp()
            if st['water'][0] >= want:
                return True
            before = st['water'][0]
            self.cmd('drink wineskin', 0.4, 1.5)
            if self.hp()['water'][0] > before:
                continue
            self.cmd('drop wineskin', 0.3, 1.0)            # empty (the skin, not the water, is what ran out)
            if '牛皮酒袋' not in self.cmd('inventory', 0.3, 1.0):
                return False                   # no skin at all: nothing to drink (not an error before provisioning)
        return self.hp()['water'][0] >= want

    def eat(self, want=200):
        st = self.hp()
        while st['food'][0] < want:
            before = st['food'][0]
            self.cmd('eat dumpling', 0.4, 1.5)
            st = self.hp()
            if st['food'][0] <= before:
                return False                  # nothing to eat (not an error before provisioning)
        return True

    def upkeep(self, water=120, food=100):
        """Drink and eat before the figures run out: without water nothing recovers, without food no inner strength."""
        st = self.hp()
        if st['water'][0] < water:
            self.drink(min(water + 150, st['water'][1]))
        st = self.hp()
        if st['food'][0] < food:
            self.eat(min(food + 120, st['food'][1]))
        return self.hp()

    def work(self, silver_want, minutes=20):
        """At the mill: work until the silver wanted is there (精 and 神 30 each; they recover with water and food)."""
        t0 = time.time()
        while time.time() - t0 < minutes * 60:
            if self.money()[0] >= silver_want:
                return True
            st = self.upkeep()
            if st['gin'][0] >= 30 and st['sen'][0] >= 30:
                self.cmd('work', 0.6, 2.0)
            else:
                time.sleep(10)
                self.hp()
        return self.money()[0] >= silver_want

    def earn(self, coins):
        """Coins in hand ≥ coins: worked for at the mill (精 and 神 30 a work) and changed at the bank."""
        silver, have = self.money()
        if have >= coins:
            return True
        k = (coins - have + 99) // 100
        if silver < k and not (self.to(MILL) and self.work(k, 15)):
            return False
        if not self.to(BANK):
            return False
        k = min(k, self.money()[0])
        self.cmd('convert %d silver to coin' % k, 0.8, 3.0)
        silver, have = self.money()
        self.note('换了零钱：%d 两银子，%d 文钱' % (silver, have))
        return have >= coins

    def save_log(self, name):
        path = os.path.join(L.lab_dir(self.cid), '%s-%s.txt' % (name, time.strftime('%Y%m%d-%H%M%S')))
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(self.log) + '\n')
        self.note('记录：%s' % path)


def goods(B):
    """(牛皮酒袋, 包子) carried, as `inventory` lists them."""
    t = '\n'.join(B.carried())
    return t.count('牛皮酒袋'), t.count('包子')


def pick_up(B, skins, dumplings):
    """From the floor of 城隍庙 up to so many of each, one `get` at a time (there is no `get all <thing>` here, and
    a get keeps one busy for a moment).  Only skins and dumplings are touched: the floor holds other people's things."""
    for item, want in (('wineskin', skins), ('dumpling', dumplings)):
        have = goods(B)['wineskin dumpling'.split().index(item)]
        for _ in range(max(0, want - have)):
            t = B.cmd('get ' + item, 0.5, 1.5)
            if '附近没有' in t or '没有这样东西' in t:
                break


HOME = L.LAB_HOME                                       # 城隍庙: the floor where sessions leave their stock


def provision(B, skins=8, dumplings=24, collect=True, buy=True):
    """Skins and dumplings for one session.  With `collect` first what earlier sessions left at 城隍庙 (they are all
    alike, so the stock goes round), then bought up to the numbers wanted: 1 两银子 = 100 文 (obj/money), earned by
    `work` at the mill (30 精 + 30 神 a time) and changed at the bank; a skin holds 15 drinks of 30 water, a dumpling
    three bites of 60 food (obj/example/); food and water go down 1 a regen tick (damage.c).  A new character logs in
    at the inn whatever `save` said elsewhere (only valid_startroom rooms take a save), and `quit` drops what is not
    autoload - hence one session carries its stock from start to end.  Ends at the well, every skin full, fed."""
    want = skins * 20 + dumplings * 15                 # coins for the whole stock

    if collect:
        if B.p.room() != HOME and not B.go(HOME):
            return False
        pick_up(B, skins, dumplings)
    have = goods(B)
    B.note('带着 %d 个酒袋、%d 个包子' % have)
    if not buy:                                     # no money may be earned before this session's join
        return B.to(WELL) and fill_all(B, have[0]) >= 1
    if B.p.room() != INN and not B.go(INN):
        return False
    # a skin and two dumplings first (50 coins), so that water and food make 精 and 神 recover for more work
    if (not have[0] or not have[1]) and not (B.earn(50) and B.go(INN)):
        return False
    if not have[0]:
        B.cmd('buy wineskin from waiter', 0.5, 2.0)
    for _ in range(2 - min(2, have[1])):
        B.cmd('buy dumpling from waiter', 0.4, 2.0)
    if not have[0] or not have[1]:
        if not B.to(WELL):
            return False
        with well_lock():
            B.cmd('fill wineskin', 0.5, 2.0)           # the wine goes out, water comes in
        B.drink(250)
        B.eat(250)
        B.note('有吃有喝了：水 %d，食物 %d' % (B.hp()['water'][0], B.hp()['food'][0]))
    have = goods(B)
    buy_skins, buy_dumplings = max(0, skins - have[0]), max(0, dumplings - have[1])
    need = buy_skins * 20 + buy_dumplings * 15
    if need and not (B.earn(need) and B.go(INN)):
        return False
    if buy_skins:
        burst(B.p, B.X, ['buy wineskin from waiter'] * buy_skins + ['hp'])
    if buy_dumplings:
        burst(B.p, B.X, (['buy dumpling from waiter'] * 20 + ['hp']) * ((buy_dumplings + 19) // 20))
    have = goods(B)
    B.note('现有 %d 个酒袋、%d 个包子' % have)
    if not B.to(WELL):
        return False
    n = fill_all(B, have[0])
    B.upkeep(500, 500)
    st = B.hp()
    B.note('备好了（装满了 %d 个酒袋）：水 %d/%d，食物 %d/%d' % (n, st['water'][0], st['water'][1], st['food'][0], st['food'][1]))
    return n >= min(skins, have[0]) and have[0] >= 1


# ---- say / go ------------------------------------------------------------------------------------------

def cmd_say(cid, cmds, target=None):
    with session(cid) as (p, X, txlib):
        state, st, room = body(p, X, txlib)
        print('登录在：%s（%s）  气 %s  经验 %s  潜能 %s' % (room, state, st and st['kee'][:3], st and st['exp'], st and st['pot']))
        if state != 'ok':
            return 2
        if target:
            ok, room, dt = walk(txlib, p, target)
            print('走到 %s：%s（%s，%.0f 秒）' % (target, '到了' if ok else '没到', room, dt))
            if not ok:
                return 2
        for cmd in cmds:
            t = say(p, X, cmd, 0.6, 3.0)
            print('> %s\n%s\n' % (cmd, ' '.join(t.split())[:1500]))
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd, cid = argv[0], (argv[1] if len(argv) > 1 else '')
    assert cid not in ('xingchen', 'xingchener', 'abc'), 'never this one'
    if cmd == 'new':
        cmd_new(cid, argv[2], argv[3] if len(argv) > 3 else 'm')
    elif cmd == 'dummy':
        args = [a for a in argv[2:] if not a.startswith('--')]
        low = float(argv[argv.index('--low') + 1]) if '--low' in argv else 35
        to = int(argv[argv.index('--to') + 1]) if '--to' in argv else None
        return cmd_dummy(cid, float(args[0]), low, to, stock='--stock' in argv)
    elif cmd == 'prov':
        with session(cid) as (p, X, txlib):
            B = Body(p, X, txlib, cid)
            ok = provision(B)
            B.save_log('prov')
        return 0 if ok else 2
    elif cmd == 'say':
        return cmd_say(cid, argv[2:])
    elif cmd == 'go':
        return cmd_say(cid, argv[3:], argv[2])
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
