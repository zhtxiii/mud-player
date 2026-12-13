"""tx_setup.py - the recorded first steps of the new character 顾星尘.

Everything below is an ordinary player's opening: pick up the coins lying in the inn,
buy a water bag, take the practice sword lying in the martial school's storage room,
join 振远镖局 (which teaches the blade art used for parrying), learn what a character
with no experience can learn, fill the bag with water, walk to the first sparring
partners, take the first evidence snapshot, save and quit.
"""
import os
import sys
import time

import txlib
from txlib import (ANSI, CID, CNAME, MYLOG, Player2, connect, go_to, now, rec, snapshot, write_record)

LOG = os.path.join(MYLOG, 'tx-setup-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    os.makedirs(MYLOG, exist_ok=True)
    out = ['记录 00：新角色的起步（捡钱、买水袋、取竹剑、入振远镖局、学招架、灌水）',
           '记录时间（本机时钟）：%s' % now(),
           '角色：%s（%s），新建。以下是游戏指令和游戏的回答。' % (CNAME, CID)]
    p = Player2()
    p.c = connect(new=True, logfile=LOG)
    ok = False
    try:
        p.cur = p.room()
        rec(p, out, 'hp', 0.5, 2)
        rec(p, out, 'look', 0.5, 2)
        out.append('')
        out.append('--- 客栈地上的铜钱：三种写法轮流捡（同一条指令连发 31 次会被当成机器人）')
        for i in range(14):
            for cmd in ('get coin', 'get coins', 'get coin_money'):
                p.cmd(cmd, 2.0)
        rec(p, out, 'i', 0.5, 2)
        out.append('')
        out.append('--- 向店小二买水袋和一个包子')
        rec(p, out, 'buy wineskin from waiter', 1.0, 4)
        rec(p, out, 'buy dumpling from waiter', 1.0, 4)
        rec(p, out, 'i', 0.5, 2)
        out.append('')
        out.append('--- 到淳风武馆的兵器储藏室拿竹剑：%s' % go_to(p, '兵器储藏室'))
        rec(p, out, 'look', 0.5, 2)
        rec(p, out, 'get sword', 1.0, 3)
        rec(p, out, 'wield sword', 1.0, 3)
        out.append('')
        out.append('--- 过卧龙岗到绮云镇，入振远镖局：%s' % go_to(p, '镖局'))
        rec(p, out, 'apprentice master guardman', 1.5, 5)
        out.append('')
        out.append('--- 向陈剑秋请教春风快意刀和基本招架（经验为 0 时最多学到 2 级）')
        for sk in ('spring-blade', 'parry'):
            for i in range(4):
                t = p.cmd('learn %s from guardman' % sk, 3.0)
                out.extend(['', '> learn %s from guardman' % sk, ANSI.sub('', t).strip()])
                if '无法领会' in t:
                    break
        rec(p, out, 'skills', 0.4, 2)
        rec(p, out, 'enable parry spring-blade', 0.5, 2)
        rec(p, out, 'wield sword', 0.5, 2)
        out.append('')
        out.append('--- 到乔阴县南门广场灌水、喝水：%s' % go_to(p, '南门广场'))
        rec(p, out, 'fill wineskin', 1.0, 3)
        rec(p, out, 'drink wineskin', 1.0, 3)
        rec(p, out, 'hp', 0.5, 2)
        out.append('')
        out.append('--- 到福林酒楼二楼（三个家丁，第一组陪练）：%s' % go_to(p, '福林酒楼2'))
        rec(p, out, 'look', 0.5, 2)
        ok = True
    finally:
        if ok:
            snapshot(p.c, 'J1', '起步完成：振远镖局弟子，带竹剑和水袋，在福林酒楼2', extra_cmds=('enable', 'i'))
            open(os.path.join(MYLOG, 'joined_agency.txt'), 'w').write('joined %s\n' % now())
            rec(p, out, 'quit', 1.0, 3)
        p.c.close()
    write_record('00-起步.txt', out)
    print('\n'.join(ANSI.sub('', l) for l in out[-70:]))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
