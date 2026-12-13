"""tx_join.py - the character joins 天邪派 (step between phase 1a and the long sparring run).

An ordinary in-game apprenticeship: at 水烟阁正厅, `apprentice master fighter`, then the
oath 萧辟尘 asks for (`swear 守门规`), then lessons in the inner-strength basics that
the experience allows.  Switching sects is recorded by the game as leaving the old
master (评价归零, 叛师 +1), which only limits how far 陈剑秋 still teaches afterwards.
"""
import sys
import time

from txlib import ANSI, go_to, hp, log, now, rec, skills, snapshot, write_record

HALL = '水烟阁正厅'
FORCE_GOAL = 21            # what a character of ~1000 exp may learn (21^3/10 <= 1000)


def convert(p, out):
    """Returns True once the character is a disciple of 天邪派 with a mapped inner strength."""
    st = hp(p)
    out.extend(['', '--- %s 出发去水烟阁（经验 %d）' % (now(), st['exp'][0])])
    if not go_to(p, HALL):
        out.append('走不到水烟阁正厅')
        return False
    rec(p, out, 'look', 0.5, 2)
    snapshot(p.c, 'C0', '改投天邪派之前（振远镖局弟子）', extra_cmds=('enable', 'i'))
    out.append('')
    out.append('--- 拜师与立誓')
    t = rec(p, out, 'apprentice master fighter', 2.0, 6)
    if '请安' not in t:
        rec(p, out, 'swear 守门规', 2.0, 6)
    t = rec(p, out, 'hp', 0.5, 2)
    ok = '天邪派' in t
    out.append('现在是天邪派弟子：%s' % ok)
    if not ok:
        return False
    snapshot(p.c, 'C1', '拜入天邪派（向萧辟尘立誓）', extra_cmds=('enable', 'i'))
    out.append('')
    out.append('--- 向萧辟尘请教内功基础和一级天邪神功，然后把内功设为天邪神功')
    for i in range(40):
        sk = skills(p)
        if sk.get('force', (0, 0))[0] >= FORCE_GOAL:
            break
        t = p.cmd('learn force from fighter', 3.0)
        if i % 6 == 5:
            out.extend(['> learn force from fighter', ANSI.sub('', t).strip()])
        if any(w in t for w in ('潜能已经发挥到极限', '不愿意教你', '必须找别人学', '没有办法学习')):
            out.extend(['> learn force from fighter', ANSI.sub('', t).strip()])
            break
        if '太累' in t:
            time.sleep(8)
    for i in range(6):
        if skills(p).get('celestial', (0, 0))[0] >= 1:
            break
        t = p.cmd('learn celestial from fighter', 3.0)
        out.extend(['> learn celestial from fighter', ANSI.sub('', t).strip()])
        if any(w in t for w in ('潜能已经发挥到极限', '不愿意教你', '必须找别人学', '没有办法学习', '杀气不够')):
            break
        if '太累' in t:
            time.sleep(8)
    rec(p, out, 'skills', 0.4, 2)
    t = rec(p, out, 'enable force celestial', 0.5, 2)
    ok = 'Ok' in t
    rec(p, out, 'enable', 0.5, 2)
    snapshot(p.c, 'C2', '天邪派：内功已设为天邪神功（打坐从此开始积累内力上限）', extra_cmds=('enable', 'i'))
    return ok
