#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""copy_engine_probe.py - how fast does the game work off the inner strength's commands?  (2026-12-21)

    cd bot
    python3 -X utf8 tools/copy_engine_probe.py [lines a batch] [batches] [--art N]

Logs the copy in, walks to 南门广场 and sends batches of `exert recover` / `exercise N` / `practice force`
that the body can afford, planned line by line from its figures as the game keeps them (d/force/recover.c,
cmds/std/exercise.c, daemon/skill/serpentforce.c), each batch closed by `hp`.  For every batch it prints
how many lines went out, when the game's prompts came back, what it refused, and the figures it reports
beside those the plan expected.  --art N: no practice once 伏蛟功 has reached N.  Then home, `save` and
`quit`.  Appends to evidence/於兰天武/H-副本入花紫会-20261221.txt.

The user's question of 2026-12-21: “既然正循环了，那些可以practice 的技能应该是瞬间到顶？”
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
sys.path.insert(0, BOT)
sys.path.insert(0, HERE)

import copylib as C                      # noqa: E402
from txlib import HP_RE, go_to, skills   # noqa: E402

RECORD = os.path.join(C.EV, 'H-副本入花紫会-20261221.txt')
CON = 23                                  # 根骨 of the copy (its save: "con":23; the probe of 20:01 measured 123 / 300)
N_LOW, N_HIGH = 130, 260                  # the inner strength between which the plan lives (its maximum is 350)
TOP = 2 * 10                              # exercise.c sets the strength back to its maximum above twice it


def figures(t):
    st = {}
    for k, rx in HP_RE.items():
        ms = rx.findall(t)
        if ms:
            st[k] = tuple(int(x) for x in ms[-1])
    return st


def plan(k, n, kmax, nmax, gain, num, den, count, art, limit, spend, fit=True):
    """At most `count` lines for a body with 气 k (of kmax) and 内力 n; the figures they leave; and
    whether it is spending (kept between calls).
    Two phases by the 内力.  Storing: `exert recover` while the 气 has room for a whole heal, then the
    气 goes into 内力 by one `exercise` - a round of 20 内力 comes back as more (the loop).  Spending
    (from N_HIGH down to N_LOW): `practice force` while there is 气 for it, a recover when there is not.
    What is below N_LOW is never spent, so a late tick of heal_up cannot leave the body empty."""
    lines = []
    while len(lines) < count:
        spend = art < limit and (n >= N_HIGH or (spend and n > N_LOW))
        if spend:
            if k >= 30 and n >= 10:
                lines.append('practice force')
                k, n = k - 30, n - 10
                continue
            if n - 20 > N_LOW:
                lines.append('exert recover')
                k, n = min(k + gain, kmax), n - 20
                continue
        if n >= 20 and k + gain <= kmax:
            lines.append('exert recover')
            k, n = k + gain, n - 20
            continue
        if fit and k >= 10:
            take = min(k - 7, int((2 * nmax - TOP - n) / (num / den)))
            if take >= 10:
                lines.append('exercise %d' % take)
                k, n = k - take, n + take * num // den
                continue
        break
    return lines, k, n, spend


def prompts(text):
    return text.count('\n> ') + (1 if text.startswith('> ') else 0)


def run_batch(p, lines):
    """The lines and `hp` in one write; when each prompt came (seconds after the write); the answer."""
    p.c.consume()
    t0 = time.time()
    p.c.sock.sendall(('\n'.join(lines + ['hp']) + '\n').encode('utf-8'))
    need, marks, seen, end = len(lines) + 1, [], 0, t0 + 60
    while time.time() < end:
        if p.c._pump():
            u = p.c.unread()
            c = prompts(u)
            if c > seen:
                seen = c
                marks.append((time.time() - t0, c))
            if c >= need or p.c.closed:
                break
        else:
            time.sleep(0.001)
    t = p.c.unread()
    p.c.consume()
    time.sleep(0.05)
    p.c._pump()
    t += p.c.unread()
    p.c.consume()
    return t0, marks, t


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opts = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    count = int(args[0]) if args else 12
    batches = int(args[1]) if len(args) > 1 else 3
    limit = int(opts.get('--art', 10 ** 6))
    p = C.player()
    out = ['', '', '=' * 90,
           '【实测】内力指令的批次：游戏多快做完、做得对不对   %s' % time.strftime('%Y-%m-%d %H:%M:%S')]
    try:
        p.cmd('look', 2.5)
        if p.room() != C.WATER_ROOM and not go_to(p, C.WATER_ROOM):
            raise RuntimeError('no way to %s (in %s)' % (C.WATER_ROOM, p.room()))
        sk = skills(p)
        if not any(l.strip().startswith('□serpentforce') for l in p.cmd0('skills', 2.5).split('\n')):
            p.cmd('enable force serpentforce', 2.0)
        lv = lambda s: sk[s][0] if s in sk else 0   # noqa: E731
        F = lv('force')
        num, den = F + CON, 300
        t_hp = p.cmd0('hp', 2.5)
        st = figures(t_hp)
        k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
        gain = (F // 2 + lv(C.ART)) // 3 + 10
        spend = n >= N_HIGH
        out.append('身体：气 %d/%d，内力 %d/%d，精 %d%%，神 %d%%；基本内功 %d，伏蛟功 %d；一次 recover 回 %d 气，'
                   'exercise 的换率 %d/%d' % (k, kmax, n, nmax, st['gin'][2], st['sen'][2], F, lv(C.ART), gain, num, den))
        print('\n'.join(out[3:]))
        total, done = [0, 0.0, 0], 0
        for i in range(batches):
            sk = skills(p)
            fit = st['gin'][2] >= 70 and st['sen'][2] >= 70
            lines, k1, n1, spend = plan(k, n, kmax, nmax, gain, num, den, count, lv(C.ART), limit, spend, fit)
            if not lines:
                out.append('  nothing the body can afford now: 气 %d 内力 %d' % (k, n))
                break
            t0, marks, t = run_batch(p, lines)
            st = figures(t)
            k, n = st['kee'][0], st['force'][0]
            refusals = {w: t.count(w) for w in ('气不够', '内力不够', '恢复到上限', '气太少', '精力不够', '精神状况太差') if w in t}
            out.append('批次 %d：%d 行 + hp；提示符 %d/%d，首 %.1f ms，末 %.0f ms → %.0f 行/秒；practice %d（升级 %d），recover %d，exercise %d；'
                       '拒 %s；模型 气 %d 内力 %.0f → 游戏 气 %d 内力 %d（精 %d%% 神 %d%%）' % (
                           i + 1, len(lines), marks[-1][1] if marks else 0, len(lines) + 1,
                           marks[0][0] * 1000 if marks else -1, marks[-1][0] * 1000 if marks else -1,
                           len(lines) / marks[-1][0] if marks and marks[-1][0] > 0 else 0,
                           t.count('进步了！') - t.count('「serpentforce」进步了'), t.count('「serpentforce」进步了'),
                           t.count('脸色看起来好多了'), t.count('你坐下来'), refusals or '无', k1, n1, k, n, st['gin'][2], st['sen'][2]))
            out.append('  行：' + ' | '.join(lines[:60]) + (' …' if len(lines) > 60 else ''))
            print(out[-2]); print(out[-1])
            total[0] += len(lines); total[1] += marks[-1][0] if marks else 0; total[2] += t.count('「serpentforce」进步了')
            done += 1
        out.append('合计 %d 批 %d 行，%.2f 秒，%.0f 行/秒，伏蛟功升级 %d 次' % (done, total[0], total[1], total[0] / total[1] if total[1] else 0, total[2]))
        print(out[-1])
        if p.room() != C.HOME:
            go_to(p, C.HOME)
        p.cmd('save', 2.0)
        p.cmd('quit', 2.0)
    finally:
        p.c.close()
        with open(RECORD, 'a', encoding='utf-8') as fh:
            fh.write('\n'.join(out) + '\n')


if __name__ == '__main__':
    main()
