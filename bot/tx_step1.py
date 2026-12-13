"""tx_step1.py - first steps of the new character, each one recorded.

Creates the character, walks to 水烟阁正厅, joins 天邪派 through 萧辟尘's oath,
learns the inner-strength basics, and checks by exercising that the inner-strength
capacity grows the way the code says.  Leaves with save + quit.
"""
import sys
import time

from txlib import (CID, CNAME, EV, Player2, connect, go_to, hp, now, rec, save_fields, skills,
                   snapshot, write_record, ANSI)

LOG = __import__('os').path.join(__import__('txlib').HERE, 'logs', 'tx-step1-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    out = ['记录 01：新建角色、拜入天邪派、学内功、打坐', '记录时间（本机时钟）：%s' % now(),
           '角色：%s（%s），新建；以下全部是游戏指令和游戏的回答。' % (CID, CNAME)]
    p = Player2()
    p.c = connect(new=True, logfile=LOG)
    try:
        p.cur = p.room()
        rec(p, out, 'hp')
        rec(p, out, 'set wimpy 25', 0.3, 1.5)
        out.append('')
        out.append('--- 走到水烟阁正厅：%s' % go_to(p, '水烟阁正厅'))
        rec(p, out, 'look', 0.5, 2)
        out.append('')
        out.append('--- 拜师')
        rec(p, out, 'apprentice master fighter', 2.0, 5)
        rec(p, out, 'swear 守门规', 2.0, 5)
        rec(p, out, 'hp', 0.5, 2)
        out.append('')
        out.append('--- 请教：内功、识字、天邪神功（每个潜能请教一次；精力不够时游戏会拒绝）')
        for i in range(9):
            rec(p, out, 'learn force from master fighter', 0.5, 2)
            if i % 3 == 2:
                rec(p, out, 'skills', 0.3, 1.5)
        for i in range(3):
            rec(p, out, 'learn literate from master fighter', 0.5, 2)
        for i in range(3):
            rec(p, out, 'learn celestial from master fighter', 0.5, 2)
        rec(p, out, 'skills', 0.3, 1.5)
        rec(p, out, 'enable force celestial', 0.5, 2)
        rec(p, out, 'hp', 0.5, 2)
        out.append('')
        out.append('--- 打坐：气够 40 就 exercise 30，持续约 4 分钟，看内力上限怎么涨')
        t0 = time.time()
        n = 0
        while time.time() - t0 < 240:
            st = hp(p)
            if st['kee'][0] >= 40 and st['sen'][2] >= 75 and st['gin'][2] >= 75:
                rec(p, out, 'exercise 30', 0.3, 1.5)
                n += 1
                if n % 4 == 0:
                    rec(p, out, 'hp', 0.3, 1.5)
            else:
                time.sleep(3)
        rec(p, out, 'hp', 0.5, 2)
        rec(p, out, 'skills', 0.3, 1.5)
        rec(p, out, 'save', 0.5, 2)
        rec(p, out, 'quit', 1.0, 3)
    finally:
        p.c.close()
    out.extend(['', '存档字段（游戏写出后只读查看）：%s' % save_fields()])
    write_record('01-拜师与内功.txt', out)
    name, sha = snapshot('S01')
    print('snapshot %s sha %s' % (name, sha[:16]))
    print('\n'.join(ANSI.sub('', l) for l in out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
