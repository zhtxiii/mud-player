#!/usr/bin/env python3
"""blow_shares.py - how the blows of one NPC come out against us in a raw log: dodged, turned aside, landed.

    python3 -I bot/tools/blow_shares.py <raw log> --name 瓜农 [--from "你对著瓜农喝道"]

A blow has exactly one result (adm/daemons/combatd.c do_attack): the message of the dodge art ("但是你
身子一侧，闪了开去" and the like), that of the parry ("结果被你挡开了" or "但是被你格开了"), or the
damage message ("结果…").  Each result line is counted for the NPC whose blow line came last; with
`--name` only that NPC's are counted, so a file with several fights can be read.  The shares tell our
powers against his - dodge / (his attack power + our dodge power), then the doubled parry against what
is left - and how many of his blows land.

Written 2026-12-07.  Its first version told the three apart by the first two letters of the line and
counted "但是被你格开了" as a dodge: our dodge power looked like experience + 40,000 for half an hour
(the `enable` listing of the snapshot said 6, as the model does; the shares, counted right, agree).
"""
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
EXP = re.compile(r'经验：\s*(\d+)')
GUARDS = ('盯', '伺机', '移动', '破绽', '注视', '想杀', '喝道', '说道', '买')


def is_blow(s):
    return bool(s) and '你' in s and not any(k in s for k in GUARDS) and ('往你' in s or '向你' in s or '击向' in s or '挥' in s or '踢' in s
                                                            or '拳' in s or '掌' in s or '抓' in s or '劈' in s or '砍' in s or '刺' in s)


def main(argv):
    path = argv[0]
    name = argv[argv.index('--name') + 1] if '--name' in argv else None
    on = argv[argv.index('--from') + 1] if '--from' in argv else None
    lines = [l.strip() for l in ANSI.sub('', open(path, encoding='utf-8', errors='replace').read()).split('\n')]
    res, last, active, exps = {}, None, on is None, []
    for l in lines:
        if on and l.startswith(on):
            active = True
        if not active or not l:
            continue
        m = EXP.search(l)
        if m:
            exps.append(int(m.group(1)))
        if is_blow(l) and not l.startswith('你'):
            last = l[:2] if name is None else (name if l.startswith(name) else None)
            if last:
                res.setdefault(last, {'dodge': 0, 'parry': 0, 'hit': 0})
            continue
        if last is None:
            continue
        if '挡开' in l or '格开' in l:
            res[last]['parry'] += 1
        elif l.startswith('结果'):
            res[last]['hit'] += 1
        elif l.startswith('但是'):
            res[last]['dodge'] += 1
    for who, r in res.items():
        n = sum(r.values())
        d, p, h = r['dodge'], r['parry'], r['hit']
        print('%s: %d blows: dodged %d (%.1f %%), turned aside %d (%.1f %%), landed %d (%.1f %%); of those not dodged %.0f %% parried' % (
            who, n, d, 100.0 * d / max(n, 1), p, 100.0 * p / max(n, 1), h, 100.0 * h / max(n, 1), 100.0 * p / max(p + h, 1)))
    if exps:
        print('   experience %d -> %d in the file' % (exps[0], exps[-1]))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
