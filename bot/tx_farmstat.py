# -*- coding: utf-8 -*-
"""tx_farmstat.py <raw log> - what a farm/brawl session really did (strikes, outcomes, wins)."""
import io
import re
import sys

ANSI = re.compile(chr(27) + r'\[[0-9;?]*[ -/]*[@-~]')
t = ANSI.sub('', io.open(sys.argv[1], encoding='utf-8', errors='replace').read())
lines = [re.sub(r'^>\s*', '', l.strip()) for l in t.split('\n')]
c = dict(strikes=0, dodged=0, parried=0, wins=0, lost=0, refusals=0, guards=0, flee=0)
for l in lines:
    if l.startswith('你') and any(w in l for w in ('挥拳攻击', '一抓', '狠狠地踢了一脚', '捶去', '用力挥出一拳',
                                                   '古松挂月', '傲雪冬梅', '孤崖听涛', '荒山虎吟',
                                                   '峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')):
        c['strikes'] += 1
    elif any(w in l for w in ('闪了开去', '躲开', '避开', '躲开了', '偏了几寸', '不慌不忙的')) and l.startswith('但'):
        c['dodged'] += 1
    elif l.startswith('但') and ('格开' in l or '架开' in l):
        c['parried'] += 1
    if ('承让' in l or '佩服，佩服' in l or '果然高明' in l):
        if ('承让' in l) == l.startswith('你'):
            c['wins'] += 1
        else:
            c['lost'] += 1
    if '并不想' in l:
        c['refusals'] += 1
    if l.startswith('你') and ('伺机出手' in l or '破绽' in l or '准备发动' in l or '寻找机会' in l):
        c['guards'] += 1
    if '慌里慌张' in l:
        c['flee'] += 1
print(c)
hp = [l for l in lines if '潜能：' in l]
print('potential/exp lines:', len(hp), '| first', hp[0].strip() if hp else None, '| last', hp[-1].strip() if hp else None)
if len(sys.argv) > 2:
    tail = [l for l in lines if l and not re.match(r'^\d+/\s*\d+', l)][-int(sys.argv[2]):]
    print('\n'.join(x[:100] for x in tail))
