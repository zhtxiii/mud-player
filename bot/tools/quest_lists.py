#!/usr/bin/env python3
"""quest_lists.py - the fifteen quest lists of the mudlib (quest/qlist*.c), one line each.

    python3 -I quest_lists.py <mudlib dir>

Which list is drawn from is decided in u/cloud/npc/god.c give_quest(): the highest of the
levels 1000 .. 100000 that is not above the experience, plus tfinished / 3 (three finished
quests in a row raise the tier by one; an expired quest sets tfinished back to 0, unless it
is -10 or below), drawn uniformly; the reward is half the bonus to the whole of it
(adm/daemons/combatd.c killer_reward).  Nothing is executed; the files are only read.
"""
import re
import sys

LEVELS = ['1000', '1500', '2000', '3000', '5000', '8000', '10000', '13000', '17000', '22000',
          '40000', '50000', '60000', '80000', '100000']


def strip(s):
    s = re.sub(r'/\*.*?\*/', ' ', s, flags=re.S)
    return re.sub(r'//[^\n]*', ' ', s)


def lists(root):
    out = {}
    for tag in LEVELS:
        t = strip(open('%s/quest/qlist%s.c' % (root, tag), encoding='utf-8', errors='replace').read().replace('\r', ''))
        items = []
        for m in re.finditer(r'\(\[(.*?)\]\)', t, re.S):
            b = m.group(1)
            g = lambda k: (re.search(r'"%s"\s*:\s*("?)([^",]*)\1' % k, b) or [None, None, '?'])[2]
            n = lambda k: int(re.search(r'\d+', g(k)).group(0)) if re.search(r'\d+', g(k)) else 0
            items.append((g('quest'), g('quest_type'), n('time'), n('exp_bonus'), n('pot_bonus')))
        out[tag] = items
    return out


def tier(exp, tfinished=0):
    num = max(i for i, t in enumerate(LEVELS) if int(t) <= exp)
    num += tfinished // 3 if tfinished >= 0 else -((-tfinished) // 3)
    return max(0, min(len(LEVELS) - 1, num)), LEVELS[max(0, min(len(LEVELS) - 1, num))]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    L = lists(sys.argv[1])
    for tag, items in L.items():
        if not items:
            continue
        print('%-7s n=%2d  pot_bonus avg %.1f  time avg %.0f  types=%s' % (
            tag, len(items), sum(i[4] for i in items) / len(items), sum(i[2] for i in items) / len(items),
            sorted(set(i[1] for i in items))))
        print('    ' + ' | '.join('%s %ds +%dp' % (i[0], i[2], i[4]) for i in items))
    names = {}
    for tag, items in L.items():
        for i in items:
            names.setdefault(i[0], []).append(tag)
    print('%d distinct targets' % len(names))
