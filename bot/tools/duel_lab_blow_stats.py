#!/usr/bin/env python3
r"""duel_lab_blow_stats.py - every blow of every bout of the lab, counted as the game showed it.

    python3 -I bot/tools/duel_lab_blow_stats.py [--from 20:15]        (from anywhere)

Why (2026-12-10 20:40): whether the model (tx_duel.bout_chance) is right is seen blow by blow - his chance
to land one on us, ours to land one on him, how often he powers up - not only bout by bout.  The bout files
(evidence/於兰天武/duel-lab/<id>/duel/bout_*.txt) are what bout() heard; their first lines were doubled before
patch_duel_lab1 (the copy is left off), and a line of the answer of a command before the fight may stand in
them.  A blow is the line of a move; what the game says of it is the next line that is one of the answers
below (sure strikes of ours after his power-up are told apart by the power-up line before them)."""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.join(ROOT, 'evidence', '於兰天武', 'duel-lab')
HIS_BLOWS = ('春风拂人醉', '远山伴人痴', '飞花逐人香', '柳叶随人笑', '倩影惹人怜', '芦雪碎人影', '彩蝶灼人衣')
MY_BLOWS = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')
HIS_HIT = ('你一声惨嚎', )
HIS_MISS = ('闪了开去', '躲开了', '避开了')
HIS_PARRY = ('架开', '挡开')
MY_HIT = ('结果在他', '刺出一个创口', '划出一道', '血痕', '刺出一个血洞', '伤口')
MY_MISS = ('闪了过去', '避开了', '躲了开去', '扑了个空')
MY_PARRY = ('架开', '挡开')


def one_copy(lines):
    s = [x for x in lines if x.strip()]
    for k in range(1, len(s) // 2 + 1):
        if s[:k] == s[k:2 * k]:
            return s[k:]
    return s


def clean(s):
    while s.startswith('>'):
        s = s[1:].lstrip()
    return s.strip()


def classify(files, since):
    his = dict(att=0, hit=0, dodge=0, parry=0, first_hit=0, first_att=0)      # his regular attacks
    my = dict(att=0, hit=0, dodge=0, parry=0, sure_att=0, sure_hit=0, first_att=0, first_hit=0)
    moves = {}
    bouts = 0
    power_bouts = 0
    for f in files:
        text = open(f, encoding='utf-8').read().split('\n')
        head = text[0]
        if since and re.search(r'(\d\d:\d\d:\d\d)：结果', head) and re.search(r'(\d\d:\d\d:\d\d)：结果', head).group(1) < since:
            continue
        bouts += 1
        s = one_copy([clean(x) for x in text[1:]])
        powered = False
        first_done = False
        i = 0
        while i < len(s):
            l = s[i]
            if l.startswith('於兰天武') and '运起天邪神功' in l:
                powered = True
                power_bouts += 1
            elif l.startswith('於兰天武') and any(b in l for b in HIS_BLOWS):
                his['att'] += 1
                if not first_done:
                    his['first_att'] += 1
                r = s[i + 1] if i + 1 < len(s) else ''
                if any(k in r for k in HIS_HIT):
                    his['hit'] += 1
                    if not first_done:
                        his['first_hit'] += 1
                    m = next(b for b in HIS_BLOWS if b in l)
                    moves.setdefault(m, [0, 0])
                    moves[m][1] += 1
                elif any(k in r for k in HIS_MISS):
                    his['dodge'] += 1
                elif any(k in r for k in HIS_PARRY):
                    his['parry'] += 1
                first_done = True
            elif l.startswith('你') and any(b in l for b in MY_BLOWS):
                r = s[i + 1] if i + 1 < len(s) else ''
                hit = any(k in r for k in MY_HIT) and not any(k in r for k in MY_MISS + MY_PARRY)
                if powered:
                    my['sure_att'] += 1
                    my['sure_hit'] += 1 if hit else 0
                else:
                    my['att'] += 1
                    my['hit'] += 1 if hit else 0
                    if not first_done:
                        my['first_att'] += 1
                        my['first_hit'] += 1 if hit else 0
                    first_done = True
            i += 1
        for b in HIS_BLOWS:                        # every move of his that landed, counted once above: add the misses
            pass
    return bouts, power_bouts, his, my, moves


def main():
    since = sys.argv[sys.argv.index('--from') + 1] if '--from' in sys.argv else ''
    files = sorted(glob.glob(os.path.join(EV, '*', 'duel', 'bout_*.txt')), key=os.path.getmtime)
    n, pw, his, my, moves = classify(files, since)
    print('bouts %d (files %d), his power-up seen in %d (%.3f)' % (n, len(files), pw, pw / n if n else 0))
    a = his['att']
    print('his regular attacks: %d  landed %d (%.3f)  dodged %d (%.3f)  parried %d (%.3f)   [model, not busy: land 0.400, dodge 0.123, '
          'parry 0.477; of those not dodged parried 0.544]' % (a, his['hit'], his['hit'] / a if a else 0, his['dodge'],
                                                               his['dodge'] / a if a else 0, his['parry'], his['parry'] / a if a else 0))
    nd = his['hit'] + his['parry']
    print('   of his attacks we did not dodge: %d, parried %d (%.3f)' % (nd, his['parry'], his['parry'] / nd if nd else 0))
    b = my['att']
    print('our attacks (regular, riposte): %d  landed %d (%.3f)   [model: 0.275]' % (b, my['hit'], my['hit'] / b if b else 0))
    print('our sure strikes after his power-up: %d  landed %d (%.3f)   [model: 0.437]' % (
        my['sure_att'], my['sure_hit'], my['sure_hit'] / my['sure_att'] if my['sure_att'] else 0))
    print('the first blow of a bout: his %d (landed %d), ours %d (landed %d)' % (
        his['first_att'], his['first_hit'], my['first_att'], my['first_hit']))
    print('his moves that landed: %s' % ', '.join('%s %d' % (k, v[1]) for k, v in sorted(moves.items(), key=lambda kv: -kv[1][1])))


if __name__ == '__main__':
    main()
