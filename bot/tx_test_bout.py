"""tx_test_bout.py - offline checks of the duel reader (no connection): the situations
the bout parser has to tell apart, written the way the game prints them to the character
(its own lines start with "你", the champion's with his name)."""
import sys

import tx_duel as D

WIN1 = '\n你哈哈大笑，说道：承让了！\n\n'
WIN2 = '\n於兰天武脸色微变，说道：佩服，佩服！\n\n'
POW = '於兰天武微一凝神，运起天邪神功，全身骨节发出一阵爆豆般的声响！\n'
MY = ['你使一招「峰回路转」，手中竹剑如一条银蛇般刺向於兰天武的左臂\n',
      '你使出封山剑法中的「空山鸟语」，剑光霍霍斩向於兰天武的腰部\n',
      '你一招「御风而行」，身形陡然滑出数尺，手中竹剑斩向於兰天武的右腿\n']
HIS = '於兰天武使一招「春风拂人醉」，手中妖刀狗屠轻飘飘地向你的颈部斩去！\n'
HIS_DODGE = '却见於兰天武足不点地，一招「夜蝠旋身」，往旁窜开数尺，躲了开去。\n'
HIS_PARRY = '但是被於兰天武用手中兵刃架开。\n'
GUARD_ME = '你注视著於兰天武的行动，企图寻找机会出手。\n'
GUARD_HIM = '於兰天武正盯著你的一举一动，随时准备发动攻势。\n'
RIPOSTE_ME = '於兰天武一击不中，露出了破绽！\n'

cases = [
    ('power-up, three strikes, no hit -> window', POW + HIS_DODGE + MY[0] + HIS_PARRY + MY[1] + HIS_DODGE + MY[2] + GUARD_HIM,
     dict(powered=True, wmy=3, my=3, his=0, result=None)),
    ('his regular blow before any power-up -> down', GUARD_HIM + HIS + '结果在你的颈部造成一处瘀青。\n你眼前一黑，接著什麽也不知道了....\n',
     dict(powered=False, wmy=0, my=0, his=1, result='down')),
    ('my regular strike parried, then his riposte lands -> down', GUARD_HIM + MY[0] + HIS_PARRY + RIPOSTE_ME + HIS + '你死了。\n',
     dict(powered=False, wmy=0, my=1, his=1, result='down')),
    ('power-up, my second strike lands -> win (he concedes)', POW + MY[0] + HIS_DODGE + MY[1] + WIN2, dict(powered=True, wmy=2, my=2, his=0, result='win')),
    ('power-up, my third strike lands -> win (I say 承让)', POW + MY[0] + HIS_PARRY + MY[1] + HIS_DODGE + MY[2] + WIN1,
     dict(powered=True, wmy=3, my=3, his=0, result='win')),
    ('no power-up, nobody lands anything', GUARD_HIM + GUARD_ME + GUARD_HIM, dict(powered=False, wmy=0, my=0, his=0, result=None)),
    ('his dodges (一招 in the text) are not his strikes', POW + MY[0] + HIS_DODGE + MY[1] + HIS_DODGE, dict(powered=True, wmy=2, my=2, his=0, result=None)),
]
ok = True
for name, text, want in cases:
    b = D.Bout()
    b.text = text
    b.parse()
    got = dict(powered=b.powered, wmy=b.wmy, my=b.my, his=b.his, result=b.result)
    good = got == want
    ok &= good
    print('%-52s %s' % (name, 'OK' if good else 'FAIL got %r want %r' % (got, want)))
print('ALL OK' if ok else 'SOME FAILED')
sys.exit(0 if ok else 1)
