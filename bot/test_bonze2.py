"""test_bonze2.py - second part of the record on master bonze (2026-11-27).

The throwaway character of test_bonze.py is now ordained (class bonze).  A fresh login
has cleared its pending "apprentice" request, so this run asks again and records
whether the abbot recruits.  Leaves with `quit`.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bot2 import Player2
from bot import log
from test_bonze import go_to, connect, TNAME, TCID

EV = r'C:\Users\project\mud\evidence'


def rec(p, out, cmd, quiet=0.6, max_wait=4.0):
    """Send one command and keep the answer.  The abbot answers through a call_out
    two seconds later, so `quiet` must exceed that for the steps that involve him."""
    t = p.cmd(cmd, 2.5)
    p.c.consume()
    t += p.c.drain(quiet=quiet, max_wait=max_wait)
    out.extend(['', '> ' + cmd, t.strip()])
    return t


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    out = ['调查记录：玄智和尚（master bonze）——出家之后拜师',
           '记录时间（本机时钟）：%s' % time.strftime('%Y-%m-%d %H:%M:%S'),
           '服务器：127.0.0.1:4000（本机 FluffOS driver）',
           '测试角色：%s（%s），上一轮已剃度；这一轮是重新登录之后（上次的“待答复”申请已随重新登录清空）' % (TCID, TNAME),
           '']
    res = {}
    p = Player2()
    p.c = connect()
    try:
        p.cur = p.room()
        p.rushing = True                     # the bandits' threats on 卧龙岗 are expected
        p.c.consume()
        log('logged in, in %s' % p.cur)
        rec(p, out, 'hp', 0.6, 3.0)
        ok = go_to(p, '大雄宝殿')
        out.append('')
        out.append('走到 大雄宝殿：%s' % ok)
        t = rec(p, out, 'look', 0.6, 3.0)
        out.append('')
        out.append('--- 出家之后拜师（等足 8 秒，玄智和尚隔 2 秒才回答）')
        t = rec(p, out, 'apprentice master bonze', 3.0, 9.0)
        res['玄智和尚收下了（成为山烟寺弟子）'] = '恭喜您成为山烟寺' in t
        out.append('')
        out.append('--- 拜师之后')
        rec(p, out, 'hp', 0.6, 3.0)
        t = rec(p, out, 'apprentice master bonze', 0.6, 3.0)
        res['再拜一次变成向师父请安'] = '请安' in t
        rec(p, out, 'skills', 0.6, 3.0)
        out.append('')
        out.append('--- 向他学一门功夫（每个弟子可学的范围由 F_MASTER::prevent_learn 决定）')
        t = rec(p, out, 'learn literate from master bonze', 1.5, 5.0)
        rec(p, out, 'skills', 0.6, 3.0)
    except Exception as e:
        out.extend(['', '测试中断：%r' % e])
        log('test interrupted: %r' % e)
    finally:
        p.rushing = True
        if not p.c.closed:
            try:
                rec(p, out, 'quit', 0.6, 3.0)
            except Exception as e:
                out.append('quit failed: %r' % e)
        p.c.close()
    out.extend(['', '====== 自动判定的结果 ======'] + ['- %s：%s' % kv for kv in res.items()])
    text = '\n'.join(out)
    with open(os.path.join(EV, '调查-玄智和尚-出家后拜师.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text + '\n')
    print(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
