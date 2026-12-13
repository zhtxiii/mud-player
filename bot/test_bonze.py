"""test_bonze.py - in-game record of how master bonze (玄智和尚) recruits (2026-11-27).

Uses the throwaway test character created by test_guildhall_bonze.py (never 云无心):
logs in, walks to 大雄宝殿, tries `apprentice` before ordination, asks about 剃度,
kneels, tries `apprentice` again, records what the game answers and the raw bytes of
the new name, and leaves with `quit`.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot2
from bot2 import Player2, Danger
from bot import log
from login import enter

EV = r'C:\Users\project\mud\evidence'
TCID, TPW, TNAME = 'shiseng', 'test-12345', '测试僧'
ANSI = re.compile(chr(27) + r'\[[0-9;?]*[ -/]*[@-~]')
HAZ_ALL = set(bot2.HAZARD)
STAMP = time.strftime('%Y%m%d-%H%M%S')
RAW = os.path.join(HERE, 'logs', 'test-bonze-%s.raw.log' % STAMP)


def rec(p, out, cmd, wait=3.0):
    """Send one command; keep what the game answers during the next `wait` seconds."""
    t = p.cmd(cmd, 2.5)
    p.c.consume()
    t += p.c.drain(quiet=0.6, max_wait=wait)
    out.extend(['', '> ' + cmd, t.strip()])
    return t


def go_to(p, target):
    """Walk to a room step by step, checking the last room title of each reply.

    卧龙岗 is the only hazardous room on the way (its bandits threaten to kill); from
    the step into it the "wants to kill you" lines are expected and no longer count
    as danger."""
    p.bad_edges.add(('青石官道5', 'west'))      # that exit is commented out in the room's source
    for _ in range(3):
        cur = p.room()
        p.cur = cur
        if cur == target:
            return True
        bot2.HAZARD = HAZ_ALL - {'卧龙岗'}       # planning: every other hazardous room is avoided
        steps = p.route(cur, target)
        bot2.HAZARD = HAZ_ALL
        if not steps:
            return False
        ok = True
        for d, expect in steps:
            if expect in HAZ_ALL:
                p.rushing = True
            t = p.cmd(d, 2.5)
            t += p.c.drain(quiet=0.15, max_wait=0.6)
            p.c.consume()
            titles = re.findall(r'▲\s*(\S+)', t)
            ti = titles[-1] if titles else None
            if ti != expect:
                log('walk: %s from %s led to %r (expected %s): %r' % (d, p.cur, ti, expect, t.strip()[-160:]))
                ok = False
                break
            p.cur = ti
        if ok:
            return True
        time.sleep(2)
    return p.room() == target


def connect():
    c = enter(TCID, TPW, logfile=RAW)
    c.drain(quiet=0.8, max_wait=3)
    c.consume()
    return c


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    out = ['调查记录：玄智和尚（master bonze）怎样收徒',
           '记录时间（本机时钟）：%s' % time.strftime('%Y-%m-%d %H:%M:%S'),
           '服务器：127.0.0.1:4000（本机 FluffOS driver）',
           '测试角色：%s（%s），一次性角色，位于 大雄宝殿（d/sanyen/temple.c）；云无心没有登录' % (TCID, TNAME),
           '']
    res = {}
    p = Player2()
    # the body of the previous run is stuck in the "busy" state that `suicide -f` leaves
    # behind: leave with quit first, then log in again for a fresh body
    c = connect()
    c.send('quit')
    c.drain(quiet=0.6, max_wait=3)
    c.close()
    time.sleep(2)
    p.c = connect()
    try:
        p.cur = p.room()
        p.rushing = True                         # the previous run's body may have left threats here
        p.c.consume()
        log('logged in, in %s' % p.cur)
        rec(p, out, 'uptime', 1.0)
        rec(p, out, 'hp', 1.0)
        ok = go_to(p, '大雄宝殿')
        out.append('')
        out.append('走到 大雄宝殿：%s' % ok)
        t = rec(p, out, 'look', 3.0)
        res['到了大雄宝殿、玄智和尚在场'] = ok and '玄智和尚' in t
        out.append('')
        out.append('--- a. 还没出家就拜师')
        t = rec(p, out, 'apprentice master bonze', 5.0)
        res['出家前拜师被拒（请先剃度）'] = '请先到小寺剃度出家' in t
        out.append('')
        out.append('--- b. 向他打听（先不带话题，列出可打听的事）')
        rec(p, out, 'ask master bonze', 2.0)
        out.append('')
        out.append('--- c. ask master bonze about 剃度')
        t = rec(p, out, 'ask master bonze about 剃度', 3.0)
        res['打听剃度后被要求跪下'] = ('跪下' in t and 'kneel' in t)
        out.append('')
        out.append('--- d. 剃度：kneel')
        t = rec(p, out, 'kneel', 4.0)
        res['剃度后宣布了法名'] = '法名叫做' in t
        out.append('')
        out.append('--- e. 剃度之后')
        rec(p, out, 'hp', 2.0)
        out.append('')
        out.append('--- f. 出家之后拜师')
        t = rec(p, out, 'apprentice master bonze', 5.0)
        res['出家后拜师成功（成为山烟寺弟子）'] = '恭喜您成为山烟寺' in t
        rec(p, out, 'hp', 2.0)
        rec(p, out, 'skills', 2.0)
    except Exception as e:
        out.extend(['', '测试中断：%r' % e])
        log('test interrupted: %r' % e)
    finally:
        bot2.HAZARD = HAZ_ALL
        p.rushing = True                         # stale threats of the bandits must not block leaving
        if not p.c.closed:
            try:
                rec(p, out, 'quit', 3.0)
            except Exception as e:
                out.append('quit failed: %r' % e)
        p.c.close()
    # the raw bytes of the new name, straight from the session log
    out.extend(['', '====== 法名的原始字节（取自会话原始日志 %s）======' % os.path.basename(RAW)])
    try:
        raw = open(RAW, 'rb').read()
        head = '法名叫做'.encode('utf-8')
        i = raw.find(head)
        j = raw.find('。'.encode('utf-8'), i) if i >= 0 else -1
        if i < 0 or j < 0:
            out.append('（日志里没有找到法名那一行）')
        else:
            nb = raw[i + len(head):j]
            out.extend(['原名字「%s」的 UTF-8 字节：%s' % (TNAME, ' '.join('%02X' % b for b in TNAME.encode('utf-8'))),
                        '游戏给出的新法名字节：%s' % ' '.join('%02X' % b for b in nb),
                        '按 UTF-8 解码（无法解码的字节用 � 代替）：%s' % nb.decode('utf-8', 'replace'),
                        '是否合法的 UTF-8：%s' % _valid(nb)])
    except OSError as e:
        out.append('(raw log not readable: %s)' % e)
    out.extend(['', '====== 自动判定的结果 ======'] + ['- %s：%s' % kv for kv in res.items()])
    text = '\n'.join(ANSI.sub('', l) for l in out)
    with open(os.path.join(EV, '调查-玄智和尚.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text + '\n')
    print(text)
    return 0


def _valid(b):
    try:
        b.decode('utf-8')
        return '是'
    except UnicodeDecodeError:
        return '否（含有被截断的汉字）'


if __name__ == '__main__':
    sys.exit(main())
