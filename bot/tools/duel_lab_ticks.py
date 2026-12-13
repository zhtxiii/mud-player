#!/usr/bin/env python3
r"""duel_lab_ticks.py - the bouts of the lab read tick by tick, and what the game's numbers say of them.

    python3 -I bot/tools/duel_lab_ticks.py [--from 20:15] [--show] [--unknown]      (from anywhere)

Why (2026-12-10 21:20): the per-blow count of duel_lab_blow_stats.py is biased - a lost bout ends with his blow that
landed and a won one with ours, so the last blow of every bout is a landed one by construction.  Here every bout is
cut into ticks by the order of the lines, each blow is told by what it was (a regular attack, an answer - riposte or
quick blow - to a miss, a strike of ours while he was busy after his power-up), the last blow of a bout is left out of
the shares, and every rate is taken over the heartbeats in which it could have been drawn (a guard that goes on
prints nothing: such a tick counts as a heartbeat all the same).  What is counted is what the model
(tx_duel.bout_chance) can be checked on:

  * whose heartbeat comes first in a tick (whose line stands first in the bout);
  * how often we attack in one of our heartbeats, how often he does in one of his, how often he powers up;
  * of the regular blows that did not end the bout: dodged, parried (his on us, ours on him);
  * our strikes while he is busy (three after his power-up): landed.

The order of a tick, as the game plays it (the records say so, see the first number): we act (attack or guard), then
he (attack or guard, then his chat - a power-up line, or nothing: his other chat, "recover", has no file
daemon/class/fighter/celestial/recover.c, so it does nothing at all).  The answer to a missed blow is struck at once
inside the heartbeat of the one who missed (combatd.c do_attack: the guarding victim ripostes there).  A tick in
which he is busy (the three after his power-up) shows our strike only."""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = os.path.join(ROOT, 'evidence', '於兰天武', 'duel-lab')
HIS_BLOWS = ('春风拂人醉', '远山伴人痴', '飞花逐人香', '柳叶随人笑', '倩影惹人怜', '芦雪碎人影', '彩蝶灼人衣')
MY_BLOWS = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')


def clean(s):
    while s.startswith('>'):
        s = s[1:].lstrip()
    return s.strip()


def kind(line):
    """What a line of the record is: (who, what); who is 'we' or 'he', None for what belongs to no tick."""
    if line.startswith('你对著於兰天武说道') or '既然壮士赐教' in line:
        return None, 'greet'
    if '运起天邪神功' in line:
        return 'he', 'power'
    if '深深吸' in line or '好多了' in line:
        return 'he', 'recover'
    if line.startswith('你') and ('说道' in line or '哈哈大笑' in line):
        return None, 'end'
    if line.startswith('於兰天武') and ('说道' in line or '脸色' in line or '退了几步' in line or '躬身' in line):
        return None, 'end'
    if line.startswith('於兰天武见你攻击失误'):
        return 'he', 'answer'
    if line.startswith('你见於兰天武攻击失误'):
        return 'we', 'answer'
    if line.startswith('於兰天武一击不中'):
        return 'he', 'answer'
    if line.startswith('你一击不中'):
        return 'we', 'answer'
    if line.startswith('你') and any(b in line for b in MY_BLOWS):
        return 'we', 'blow'
    if line.startswith('於兰天武') and any(b in line for b in HIS_BLOWS):
        return 'he', 'blow'
    if line.startswith('你') and any(k in line for k in ('寻找机会', '移动', '伺机', '破绽', '盯著')):
        return 'we', 'guard'
    if line.startswith('於兰天武') and any(k in line for k in ('寻找机会', '注视', '伺机', '盯著', '破绽', '移动')):
        return 'he', 'guard'
    return None, 'text'


def result_of(text, who):
    """The line after a blow: 'l' landed, 'd' dodged, 'p' parried, '?' not understood."""
    if who == 'he':
        if '惨嚎' in text:
            return 'l'
        if any(k in text for k in ('闪了开去', '躲开', '避开')):
            return 'd'
        if any(k in text for k in ('架开', '挡开', '格开', '当')):
            return 'p'
    else:
        if any(k in text for k in ('闪了过去', '避开了', '躲了开去', '扑了个空', '一让', '挪开', '窜开')):
            return 'd'
        if any(k in text for k in ('架开', '挡开', '格开')):
            return 'p'
        if any(k in text for k in ('结果', '血痕', '伤口', '创口', '血洞', '划破', '刺入', '割裂')):
            return 'l'
    return '?'


def read(path):
    """The bout as events (who, what, result) in the order of the lines, its head line, and the lines after a
    blow that were not understood."""
    text = open(path, encoding='utf-8').read().split('\n')
    s = [clean(x) for x in text[1:] if clean(x)]
    for k in range(1, len(s) // 2 + 1):                  # the first bouts: the answer stood twice in the record
        if s[:k] == s[k:2 * k]:
            s = s[k:]
            break
    events, i, unknown = [], 0, []
    while i < len(s):
        who, what = kind(s[i])
        if what == 'end':
            break
        if what in ('greet', 'text'):
            i += 1
            continue
        if what == 'blow':
            events.append((who, what, result_of(s[i + 1] if i + 1 < len(s) else '', who)))
            if events[-1][2] == '?':
                unknown.append(s[i + 1] if i + 1 < len(s) else '')
            i += 2
            continue
        events.append((who, what, ''))
        i += 1
    return text[0], events, unknown


def ticks(events):
    """Events cut into ticks (our heartbeat, then his; in a tick in which he is busy our strike only): a
    new tick begins when we act after anything of his, or with a second blow of ours - the strikes of his
    busy ticks come one a tick, and nothing of his stands between them."""
    out, cur = [], []
    for e in events:
        answer = cur and cur[-1] == ('we', 'answer', '')     # our riposte: struck inside his heartbeat, no new tick
        if e[0] == 'we' and e[1] in ('blow', 'guard') and not answer and (
                any(x[0] == 'he' for x in cur)
                or (cur and cur[-1][0] == 'we' and e[1] == 'blow' and cur[-1][1] == 'blow')):
            out.append(cur)
            cur = []
        cur.append(e)
    if cur:
        out.append(cur)
    return out


def show(t):
    s = ''
    for who, what, r in t:
        if who == 'we':
            s += {'guard': '.', 'blow': 'M' + r, 'answer': 'm'}.get(what, '')
        else:
            s += {'guard': ' g', 'blow': ' H' + r, 'answer': ' h', 'power': ' *', 'recover': ' o'}.get(what, '')
    return s.strip()


def analyse(events, outcome, st):
    """One bout counted into `st` (a dict of counters).  The last blow of a bout is left out of the shares
    (it landed by construction); the heartbeats are counted as the module's doc says."""
    st['bouts'] += 1
    st[outcome] = st.get(outcome, 0) + 1
    ts = ticks(events)
    st['ticks'] += len(ts)
    actors = [e for e in events if e[1] in ('blow', 'guard')]
    if actors:
        st['first_' + actors[0][0]] += 1               # whose line stands first in the bout
    last = events[-1] if events and events[-1][1] == 'blow' else None   # the blow that ended it
    busy, k = 0, 0                                      # his busy heartbeats left; our strikes since his power-up
    for i, t in enumerate(ts):
        final = i == len(ts) - 1
        if busy > 0:                                     # he is busy: one strike of ours, for certain
            busy -= 1
            for e in t:
                if e[0] == 'we' and e[1] == 'blow':
                    k += 1
                    st['sure'] += 1
                    st['sure_' + e[2]] += 1
            if final or busy == 0:
                st['seq'] += 1                           # the strikes of one power-up, as far as the bout went
                st['seq_k'] += k
                st['seq_won'] += 1 if (final and outcome == 'win') else 0
            continue
        blows, answer = [], None                        # (who, is it the answer to a miss, event)
        for e in t:
            if e[1] == 'answer':
                answer = e[0]
            elif e[1] == 'blow':
                blows.append((e[0], answer == e[0], e))
                answer = None
        st['our_beats'] += 1                             # our heartbeat: an attack, or a guard (a line, or silence)
        st['his_beats'] += 1                             # his ran, unless the bout ended inside our heartbeat:
        if final and t[-1] is last and ((last[0] == 'we' and not blows[-1][1]) or (last[0] == 'he' and blows[-1][1])):
            st['his_beats'] -= 1                         # our blow landed, or his answer to our miss did
        for who, is_answer, e in blows:
            key = ('our' if who == 'we' else 'his') + ('_ans' if is_answer else '_reg')
            st[key] += 1
            if e is last:
                st[key + '_final'] = st.get(key + '_final', 0) + 1
            else:
                st[key + '_' + e[2]] += 1
        if any(e[1] == 'power' for e in t):
            st['power'] += 1
            busy, k = 3, 0
    return ts


def main():
    since = sys.argv[sys.argv.index('--from') + 1] if '--from' in sys.argv else ''
    verbose = '--show' in sys.argv
    files = sorted(glob.glob(os.path.join(EV, '*', 'duel', 'bout_*.txt')), key=os.path.getmtime)
    st = dict(bouts=0, ticks=0, first_we=0, first_he=0, our_beats=0, his_beats=0, power=0, sure=0, seq=0, seq_k=0,
              seq_won=0, our_reg=0, our_ans=0, his_reg=0, his_ans=0)
    for key in ('our_reg', 'our_ans', 'his_reg', 'his_ans', 'sure'):
        for r in 'ldp?':
            st[key + '_' + r] = 0
    unknown = []
    for f in files:
        head, events, unk = read(f)
        m = re.search(r'(\d\d:\d\d:\d\d)：结果 (\w+)', head)
        if not m or (since and m.group(1) < since):
            continue
        unknown += [(os.path.basename(f), u) for u in unk]
        ts = analyse(events, m.group(2), st)
        if verbose:
            print('%s %-7s %-11s %s' % (m.group(1), m.group(2), os.path.basename(os.path.dirname(os.path.dirname(f))),
                                        ' | '.join(show(t) for t in ts)))
    if verbose:
        print()

    def share(a, b):
        return '%d/%d (%.3f)' % (a, b, a / float(b)) if b else '0/0'
    n = st['bouts']
    w, h, k = st.get('win', 0), st.get('hit', 0), st.get('killed', 0)
    print('bouts %d: won %d (%.3f)  lost alive %d (%.3f)  dead %d (%.3f)  given up %d (%.3f)      of those decided '
          '(won or his blow landed) ours %.3f;  of his blows that landed deadly %.3f;  %.2f ticks a bout' % (
              n, w, w / n, h, h / n, k, k / n, st.get('window', 0), st.get('window', 0) / n,
              w / float(w + h + k), k / float(h + k), st['ticks'] / float(n)))
    print('whose line stands first in the bout: ours %d, his %d' % (st['first_we'], st['first_he']))
    print('we attack in one of our heartbeats: %s       [model 0.366 = (18 + 749/50) / (3 x 30)]' % share(
        st['our_reg'], st['our_beats']))
    print('he attacks in one of his heartbeats: %s       [model 0.455 = 30 / (3 x 22)]' % share(
        st['his_reg'], st['his_beats']))
    print('his power-up in one of his heartbeats: %s   [the code: 0.8 chat, one of two - the other has no file]' % share(
        st['power'], st['his_beats']))
    a = st['our_reg'] - st.get('our_reg_final', 0)
    print('our regular blows that did not end the bout: %d   dodged by him %s, parried %s, not understood %d'
          '   [model, of those not landed: dodged %.3f, parried %.3f]' % (
              a, share(st['our_reg_d'], a), share(st['our_reg_p'], a), st['our_reg_?'],
              (1 - 0.4648) / (1 - 0.2746), 0.5352 * (1 - 0.5909) / (1 - 0.2746)))
    b = st['his_reg'] - st.get('his_reg_final', 0)
    print('his regular blows that did not end the bout: %d   dodged by us %s, parried %s, not understood %d'
          '   [model, of those not landed: dodged %.3f, parried %.3f]' % (
              b, share(st['his_reg_d'], b), share(st['his_reg_p'], b), st['his_reg_?'],
              (1 - 0.8791) / (1 - 0.4008), 0.8791 * (1 - 0.4559) / (1 - 0.4008)))
    print('his answers to our miss: %s (landed, of all);  our answers to his: %s' % (
        share(st['his_ans_l'], st['his_ans']), share(st['our_ans_l'], st['our_ans'])))
    print('our strikes while he was busy after his power-up: %s landed;  %d power-ups, %.2f strikes each, the bout won '
          'by such a strike %d   [corrected model 0.502 a strike = 0.6183 x 0.8126: his dodge and parry powers a third while he is busy (tx_duel.py lab2); the first model said 0.437 / 0.492]' % (
              share(st['sure_l'], st['sure']), st['seq'], st['seq_k'] / float(st['seq']) if st['seq'] else 0,
              st['seq_won']))
    for name, u in unknown if '--unknown' in sys.argv else []:
        print('not understood (%s): %s' % (name, u[:120]))


if __name__ == '__main__':
    main()
