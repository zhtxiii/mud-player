#!/usr/bin/env python3
"""test_duel_sim.py - tx_duel.bout() against a scripted game that sends its bytes the way the game does.

    cd bot && python3 -X utf8 -u tools/test_duel_sim.py            > logs/xingchen/sims_HHMM.duel.out 2>&1
    cd bot && python3 -X utf8 -u tools/test_duel_sim.py --old     # the same bout against the code before patch_duel1

Why (2026-12-10, E record 十八.qq (14)): the character has never fought 於兰天武, so nothing of bout() has run
live.  The game here is a fake connection with the face of mudclient.MudClient (text that only grows, a read
position, unread / consume / drain / _pump) and a script of what it sends after `fight champion`, in seconds:
the answer with the driver's prompt '\\n> ' at its end - and whatever the game sends next is glued to it, as in
the raw logs ('> 看起来卧龙岗强盗想杀死你！') - colour codes included.  Through it run the REAL ask(), the real
Events (the prompt and the colour codes are taken off there), the real watch() and the real Player.cmd0;
only bout() is under test.

  A  his power-up 0.5 s after the command, three strikes of ours that miss, his blow with the power-up at 4.5 s
     (it ends the bout unless the surrender came first): 'window', surrendered 3.0 .. 3.4 s after his line
  B  our blow lands (a) in the answer itself, glued to the prompt, (b) in the first heartbeat read by the loop: 'win'
  C  his blow lands: 'hit'; we win with the loser's words ("这场比试算我输了，佩服，佩服") glued to the prompt: 'win';
     we lose with ours ("你脸色微变…佩服，佩服"): 'hit'
  D  killed, in the loop and in the answer: Dead is raised
  E  he does not take the fight: 'refused'
  F  nothing is decided: 'none', surrendered
  G  his power-up in the answer itself: 'window', surrendered 3.0 .. 3.4 s after the command
  H  his power-up, and our blow lands in the window: 'win', no surrender
"""
import importlib.util
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bot
import tx_run as X
import tx_duel as D

HIM = '於兰天武'
PROMPT = '\n> '
NOR = '\x1b[2;37;0m'


class Conn:
    """What MudClient is to the rest of the program: `text` that only grows, `pos`, unread(), consume(),
    drain(), _pump() (which waits up to 0.2 s, as the socket does).  The script is a list of
    (seconds after `fight`, text, kind): kind 'end' ends the fight, and nothing of the fight is sent
    after it has ended - by a blow or by our surrender."""

    def __init__(self, script, accept=True):
        self.script = [(at, txt, kind) for at, txt, kind in script]
        self.accept = accept
        self.text, self.pos, self.closed = '', 0, False
        self.t_fight, self.over, self.sent, self.delivered = None, False, [], []
        self.arrivals = []                         # (time, text) of everything sent

    def send(self, line):
        t = time.time()
        self.sent.append((t, line))
        if line.startswith('fight'):
            self.t_fight = t
            if self.accept:
                self.put(t, '\x1b[33m你对著於兰天武说道：在下顾星尘，领教前辈的高招！' + NOR + '\n'
                         '\x1b[33m於兰天武说道：既然壮士赐教，老夫只好奉陪。' + NOR + '\n' + PROMPT)
            else:
                self.put(t, '\x1b[33m你对著於兰天武说道：在下顾星尘，领教前辈的高招！' + NOR + '\n'
                         '\x1b[33m於兰天武说道：老夫现在没有心情跟你比试。' + NOR + '\n' + PROMPT)
        elif line == 'surrender':
            self.over = True
            self.put(t, '\x1b[33m你说道：「不打了，不打了，我投降....。」' + NOR + '\n' + PROMPT)
        else:
            self.put(t, PROMPT)

    def put(self, t, txt):
        self.text += txt
        self.arrivals.append((t, txt))

    def _pump(self):
        end = time.time() + 0.2
        got = False
        while True:
            if self.t_fight is not None:
                t = time.time() - self.t_fight
                while self.script and self.script[0][0] <= t:
                    at, txt, kind = self.script.pop(0)
                    if not self.over or kind == 'after':      # 'after': what the game says once the bout is over
                        self.put(time.time(), txt)
                        self.delivered.append((at, kind))
                        if kind == 'end':
                            self.over = True
                        got = True
            if got or self.closed or time.time() >= end:
                return got
            if self.script and not self.over:
                time.sleep(min(0.01, max(0.0, self.t_fight + self.script[0][0] - time.time())))
            else:
                time.sleep(0.02)

    def unread(self):
        return X.ANSI.sub('', self.text[self.pos:])

    def consume(self):
        self.pos = len(self.text)

    def drain(self, quiet=1.0, max_wait=20):
        end = time.time() + max_wait
        last = time.time()
        while time.time() < end:
            if self._pump():
                last = time.time()
            elif time.time() - last > quiet:
                break
            else:
                time.sleep(0.05)
        return self.unread()


class Player:
    """The real cmd / cmd0 of bot.Player over the fake connection (scan: nothing to scan for here)."""
    cmd = bot.Player.cmd
    cmd0 = bot.Player.cmd0

    def __init__(self, c):
        self.c, self.last_cmd, self.same_cnt = c, None, 0

    def scan(self, t):
        pass

    def alive(self):
        return not self.c.closed


# the lines of a bout, as the game sends them
MY_STRIKE = '\x1b[33m你使一招「%s」，手中竹剑向於兰天武的%s刺去！' + NOR + '\n於兰天武身形微动，轻巧地避了开去。\n'
MY_WIN = ('\x1b[33m你使一招「空山鸟语」，手中竹剑向於兰天武的右臂刺去！' + NOR + '\n'
          '只听到「嗤」的一声，竹剑已经在於兰天武的右臂上刺出一个伤口。\n'
          '\x1b[33m你哈哈大笑，说道：承让了！' + NOR + '\n')
HIS_WIN = ('\x1b[33m於兰天武使一招「春风拂人醉」，手中妖刀狗屠轻飘飘地向你的左臂斩去！' + NOR + '\n'
           '一股鲜血从你的左臂溅出，你感到一阵剧痛！\n( 你看起来可能有些累了。 )\n'
           '\x1b[33m於兰天武哈哈大笑，说道：承让了！' + NOR + '\n')
POWER = '\x1b[31m於兰天武微一凝神，运起天邪神功，全身骨节发出一阵爆豆般的声响！' + NOR + '\n'
DEAD = '\n\x1b[31m你死了。' + NOR + '\n\n'


def one(script, accept=True, none_after=None, stale=None):
    """One bout over a fresh connection: (outcome or the exception, the lines, the connection).
    `stale`: text that reaches Events before the fight and is not taken (the listing of an `i`)."""
    c = Conn(script, accept)
    p = Player(c)
    X.EV = X.Events(c)
    if stale:
        c.put(time.time(), stale)
    X.log = lambda text: None
    D.log = lambda text: None
    was = D.NONE_AFTER
    if none_after:
        D.NONE_AFTER = none_after
    lines = []
    try:
        r = D.bout(p, lines)
    except X.Dead:
        r = 'dead'
    finally:
        D.NONE_AFTER = was
    return r, lines, c


def surrender(c):
    return next((t for t, line in c.sent if line == 'surrender'), None)


def arrival(c, part):
    return next((t for t, txt in c.arrivals if part in txt), None)


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    good = True

    def check(name, ok, text):
        nonlocal good
        print('%s %s' % ('OK  ' if ok else 'FAIL', name))
        if text:
            print('     %s' % text)
        good &= ok

    # A. the window, lost: surrendered before his blow with the power-up
    t = time.time()
    r, lines_a, c = one([(0.5, POWER, 'line'), (1.2, MY_STRIKE % ('峰回路转', '左臂'), 'line'),
                         (2.2, MY_STRIKE % ('空山鸟语', '右臂'), 'line'), (3.2, MY_STRIKE % ('御风而行', '小腹'), 'line'),
                         (4.5, HIS_WIN, 'end')])
    ts, ta = surrender(c), arrival(c, '运起天邪神功')
    glued = [txt for _, txt in c.arrivals if txt.startswith('\x1b[31m' + HIM)]
    check('A  his power-up 0.5 s after the command, glued to the prompt, our three strikes miss: window, surrendered '
          '3.0 .. 3.4 s after his line',
          r == 'window' and ta is not None and ts is not None and 2.95 <= ts - ta <= 3.4
          and all(at != 4.5 for at, _ in c.delivered) and bool(glued)
          and any(s == HIM + '微一凝神，运起天邪神功，全身骨节发出一阵爆豆般的声响！' for s in lines_a),
          'outcome %r, the surrender %.2f s after his line, %.1f s in all, delivered %s; his line in the record without the prompt: %s' % (
              r, (ts or 0) - (ta or 0), time.time() - t, c.delivered,
              [s for s in lines_a if '凝神' in s][:1]))
    mine, mine_w, his, pow = D.counts(lines_a)
    check('   counts() on the lines of bout A: 3 strikes of ours, all after his power-up; 1 power-up (it was glued)',
          (mine, mine_w, his, pow) == (3, 3, 0, 1), 'ours %d (after his power-up %d), his %d, power-ups %d' % (mine, mine_w, his, pow))
    # G. the power-up in the answer itself (glued to the prompt)
    t_send = time.time()
    r, lines, c = one([(0.01, POWER, 'line'), (1.2, MY_STRIKE % ('峰回路转', '左臂'), 'line'),
                       (2.2, MY_STRIKE % ('空山鸟语', '右臂'), 'line'), (3.2, MY_STRIKE % ('御风而行', '小腹'), 'line'),
                       (4.5, HIS_WIN, 'end')])
    ts = surrender(c)
    check('G  his power-up in the answer to `fight` (glued to the prompt): window, surrendered 3.0 .. 3.4 s after the command',
          r == 'window' and ts is not None and 2.95 <= ts - t_send <= 3.5 and all(k != 'end' for _, k in c.delivered),
          'outcome %r, the surrender %.2f s after the command was sent' % (r, (ts or 0) - t_send))
    # H. the window, won
    r, lines, c = one([(0.5, POWER, 'line'), (1.5, MY_WIN, 'end')])
    check('H  his power-up, our blow lands in the window: win, no surrender', r == 'win' and surrender(c) is None,
          'outcome %r, sent %s' % (r, [l for _, l in c.sent]))
    # B. a win
    r, lines, c = one([(0.01, MY_WIN, 'end')])
    check('B1 our blow lands in the answer to `fight`, the line glued to the prompt: win', r == 'win' and surrender(c) is None,
          'outcome %r, first lines %r' % (r, lines[:4]))
    r, lines, c = one([(0.4, MY_WIN, 'end')])
    check('B2 our blow lands in the first heartbeat the loop reads: win', r == 'win' and surrender(c) is None,
          'outcome %r' % r)
    r, lines, c = one([(0.4, HIS_WIN.replace('哈哈大笑，说道：承让了', '向後退了几步，说道：这场比试算我输了，佩服，佩服'), 'end')])
    check('C2 we win, he says the loser\'s words (这场比试算我输了，佩服，佩服), glued to the prompt: win',
          r == 'win' and surrender(c) is None, 'outcome %r' % r)
    # C. lost
    r, lines, c = one([(0.6, HIS_WIN, 'end')])
    check('C  his blow lands, he says 承让: hit', r == 'hit' and surrender(c) is None, 'outcome %r' % r)
    r, lines, c = one([(0.6, HIS_WIN.replace('於兰天武哈哈大笑，说道：承让了', '你脸色微变，说道：佩服，佩服'), 'end')])
    check('C3 his blow lands, we say the loser\'s words (你脸色微变…佩服，佩服): hit', r == 'hit', 'outcome %r' % r)
    r, lines, c = one([(0.6, HIS_WIN.split('( 你')[0] + '你的眼前一黑，接著什麽也不知道了....\n\n你脚下一个不稳，跌在地上一动也不动了。\n', 'end')])
    check('C4 his blow knocks us out (眼前一黑): hit', r == 'hit', 'outcome %r' % r)
    # D. killed
    r, lines, c = one([(0.3, DEAD, 'end')])
    check('D1 killed in the loop: Dead is raised, the lines kept', r == 'dead' and any('你死了' in s for s in lines),
          'outcome %r' % r)
    r, lines, c = one([(0.01, DEAD, 'end')])
    check('D2 killed in the answer to `fight`: Dead is raised', r == 'dead', 'outcome %r' % r)
    # I. lost - and the game says 你死了 one heartbeat after the loser's words (patch_lab1)
    LOST = HIS_WIN.replace('於兰天武哈哈大笑，说道：承让了', '你脸色微变，说道：佩服，佩服')       # (as C3)
    KNOCK = HIS_WIN.split('( 你')[0] + '你的眼前一黑，接著什麽也不知道了....\n\n你脚下一个不稳，跌在地上一动也不动了。\n'
    t = time.time()
    r, lines, c = one([(0.6, LOST, 'end'), (1.8, DEAD, 'after')])
    check('I1 his blow lands, we say 佩服 (the bout is over), 你死了 follows a heartbeat later: Dead is raised, both kept',
          r == 'dead' and any('佩服' in s for s in lines) and any('你死了' in s for s in lines),
          'outcome %r, %.1f s' % (r, time.time() - t))
    t = time.time()
    r, lines, c = one([(0.6, LOST, 'end')])
    check('I2 his blow lands and we live on: hit, answered after the heartbeat in which 你死了 would have come',
          r == 'hit' and surrender(c) is None and 2.4 <= time.time() - t <= 4.0, 'outcome %r, %.1f s' % (r, time.time() - t))
    r, lines, c = one([(0.6, KNOCK, 'end'), (1.9, DEAD, 'after')])
    check('I3 knocked out by his blow, 你死了 follows: Dead is raised', r == 'dead' and any('你死了' in s for s in lines),
          'outcome %r' % r)
    r, lines, c = one([(0.6, HIS_WIN, 'end'), (1.8, DEAD, 'after')])
    check('I4 his blow lands, he says 承让, 你死了 follows: Dead is raised', r == 'dead', 'outcome %r' % r)
    # J. the record holds the answer once
    r, lines, c = one([(0.01, MY_WIN, 'end')])
    check('J1 a bout decided in the answer: the record holds the answer once',
          r == 'win' and sum('空山鸟语' in s for s in lines) == 1 and sum(1 for s in lines if s.endswith('老夫只好奉陪。')) == 1,
          'outcome %r, the winning line %d times, the greeting %d times' % (
              r, sum('空山鸟语' in s for s in lines), sum(1 for s in lines if s.endswith('老夫只好奉陪。'))))
    r, lines, c = one([(0.5, POWER, 'line'), (1.5, MY_WIN, 'end')])
    check('J2 the answer once, then what the loop read (his power-up, our blow)',
          r == 'win' and sum(1 for s in lines if s.endswith('老夫只好奉陪。')) == 1 and sum('空山鸟语' in s for s in lines) == 1
          and any('凝神' in s for s in lines) and lines[0].endswith('领教前辈的高招！'),
          'outcome %r, first line %r' % (r, lines[:1]))
    r, lines, c = one([(0.4, MY_WIN, 'end')], stale='你身上带著下列这些东西(负重 43%)：\n□紫铜战盔(Armor)\n')
    check('J3 what stood in Events before the fight (the listing of an `i`) is not in the record; the answer once',
          r == 'win' and not any('紫铜战盔' in s for s in lines) and sum('空山鸟语' in s for s in lines) == 1
          and lines[0].endswith('领教前辈的高招！'), 'outcome %r, first lines %r' % (r, lines[:2]))
    # E. refused
    r, lines, c = one([], accept=False)
    check('E  he does not take the fight: refused', r == 'refused' and surrender(c) is None, 'outcome %r' % r)
    # F. nothing decided
    r, lines, c = one([(0.3, MY_STRIKE % ('峰回路转', '左臂'), 'line'), (0.5, MY_STRIKE % ('空山鸟语', '右臂'), 'line')], none_after=0.7)
    check('F  nothing decided: none, surrendered', r == 'none' and surrender(c) is not None, 'outcome %r' % r)

    if '--old' in sys.argv:
        import importlib.machinery
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'backups', 'tx_duel.py.before-duel1-20261210')
        loader = importlib.machinery.SourceFileLoader('tx_duel_old', path)    # the backup's name does not end in .py
        spec = importlib.util.spec_from_loader('tx_duel_old', loader)
        old = importlib.util.module_from_spec(spec)
        loader.exec_module(old)
        was = D.bout
        D.bout = old.bout
        try:
            r, lines, c = one([(0.5, POWER, 'line'), (1.2, MY_STRIKE % ('峰回路转', '左臂'), 'line'),
                               (2.2, MY_STRIKE % ('空山鸟语', '右臂'), 'line'), (3.2, MY_STRIKE % ('御风而行', '小腹'), 'line'),
                               (4.5, HIS_WIN, 'end')])
            print('     the code before patch_duel1, bout A: outcome %r, surrendered %s, his blow with the power-up delivered %s'
                  % (r, surrender(c) is not None, any(k == 'end' for _, k in c.delivered)))
        finally:
            D.bout = was

    print('%s' % ('ALL OK' if good else 'SOMETHING FAILED'))
    return 0 if good else 1


if __name__ == '__main__':
    sys.exit(main())
