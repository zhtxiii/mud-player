#!/usr/bin/env python3
"""stay_profile.py - blows of one NPC per reading after the first kill of every stay in its room.

    python3 -I bot/tools/stay_profile.py <raw log> --name 渔夫 --room 玉螺湖以产的螺蛳 [--guard 小兵]

The raw log has no clock, but the scheduler reads `hp` once every loop (about 4 s); every reading
is one tick.  A stay begins at the first line of `--name` saying "你对著…喝道" in the room
(--room: a piece of the room's description) and ends when the room is left.  For every stay the
blows of the NPC (a blow line of is_blow, blow_shares.py) are counted tick by tick after that
first kill; the table gives, per tick, how many stays reached it and the blows they got there -
a slow set of copies shows a low number on every tick, a dead period after the kills shows a low
number on the first ticks only.  The ticks are also summed over each whole stay ("in the room")
and over the readings before the first kill of a stay (the fishers set on us on sight, the
scheduler sends its kills a few seconds later).

Written 2026-12-07 19:55, for the 渔夫 blocks that paid 811/h where the model said 1,457/h.  The readings are NOT a
uniform clock outside the room of the prey (rest() reads, then sleeps five seconds when the inner strength is short),
so the table says how the blows are spread over a stay, not blows a second; the time in the room is the event line's
'min in the fight' plus about five seconds a stay (entry to the end of the kills).
"""
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')
KEE = re.compile(r'^气：\s*(\d+)/\s*(\d+)')
EXP = re.compile(r'经验：\s*(\d+)')
GUARDS = ('盯', '伺机', '移动', '破绽', '注视', '想杀', '喝道', '说道', '买')


def is_blow(s):
    return bool(s) and '你' in s and not any(k in s for k in GUARDS) and ('往你' in s or '向你' in s or '击向' in s or '挥' in s
                                                            or '拳' in s or '掌' in s or '抓' in s or '劈' in s or '砍' in s or '刺' in s)


def main(argv):
    path = argv[0]
    name = argv[argv.index('--name') + 1]
    room = argv[argv.index('--room') + 1]
    # a reading taken right after other output begins with the prompt on the same line ("> ▼ 【 剑  士 】"):
    # the first version of this tool and two quick counts of mine missed those - half of the readings
    lines = [l.strip().lstrip('> ').strip() for l in ANSI.sub('', open(path, encoding='utf-8', errors='replace').read()).split('\n')]
    stays = []                       # each: {'pre': n, 'rest': n, 'ticks': [blows ...], 'kee': [..], 'exp': [..], 'guard': [..]}
    cur, where, blows, guards, rest = None, None, 0, 0, 0

    def reading():
        """one `hp` reading: the blows since the previous one go to the current tick; a reading outside
        the room is a tick of rest (since the end of the last stay)"""
        nonlocal blows, guards, rest, cur
        if where:
            if cur is None:                       # in the room, the kills not sent yet
                cur = {'pre': 0, 'rest': rest, 'ticks': [], 'guard': [], 'kee': [], 'exp': [], 'on': False}
                rest = 0
            if cur['on']:
                cur['ticks'].append(blows)
                cur['guard'].append(guards)
            else:
                cur['pre'] += 1
                cur['preb'] = cur.get('preb', 0) + blows
            cur['kee'].append(kee_now)
            cur['exp'].append(exp_now)
        elif cur is not None:                     # the stay is over
            stays.append(cur)
            cur = None
            rest += 1
        else:
            rest += 1
        blows, guards = 0, 0

    kee_now = exp_now = None
    for i, l in enumerate(lines):
        if l.startswith('▲'):                        # a look: where we are
            desc = lines[i + 1] if i + 1 < len(lines) else ''
            here = room in desc
            where = here
            continue
        if l.startswith('▼'):                        # an hp reading: the header line, then 精 / 气 / 神, then food
            if i + 2 < len(lines) and lines[i + 1].startswith('精：') and KEE.match(lines[i + 2]):
                m = KEE.match(lines[i + 2])
                kee_now = int(m.group(1))
                for k in range(i + 3, min(i + 8, len(lines))):
                    m = EXP.search(lines[k])
                    if m:
                        exp_now = int(m.group(1))
                        break
                reading()
            continue
        if is_blow(l) and l.startswith(name):
            blows += 1
            continue
        if l.startswith(name) and any(k in l for k in GUARDS[0:6]):
            guards += 1
            continue
        if l.startswith('你对著' + name + '喝道') and where and (cur is None or not cur['on']):
            if cur is None:
                cur = {'pre': 0, 'rest': rest, 'ticks': [], 'guard': [], 'kee': [], 'exp': [], 'on': False, 'preb': 0}
                rest = 0
            cur['on'] = True
            cur['k0'] = len(cur['kee'])
    reading()                                     # the stay that was on when the log ends
    if not stays:
        print('no stay found')
        return 1
    n = len(stays)
    print('%d stays in "%s"' % (n, room))
    print('ticks before the first kill: %d readings in all (%.1f a stay)' % (sum(s['pre'] for s in stays), sum(s['pre'] for s in stays) / n))
    print('length of a stay after the kill: %.1f readings (mean), %d in all' % (sum(len(s['ticks']) for s in stays) / n,
                                                                          sum(len(s['ticks']) for s in stays)))
    allb = sum(sum(s['ticks']) for s in stays)
    allg = sum(sum(s['guard']) for s in stays)
    pre, rest = sum(s['pre'] for s in stays), sum(s['rest'] for s in stays[1:])
    print('readings in the room before the first kill: %d (%.1f a stay; blows there: %d)' % (pre, pre / n, sum(s.get('preb', 0) for s in stays)))
    print('readings outside between two stays: %d (%.1f a stay)' % (rest, rest / max(1, n - 1)))
    tk = sum(len(s['ticks']) for s in stays)
    print('share of the readings: after the kills %.0f %%, before them %.0f %%, outside %.0f %%' % (
        100.0 * tk / (tk + pre + rest), 100.0 * pre / (tk + pre + rest), 100.0 * rest / (tk + pre + rest)))
    print('blows after the kills: %d, guard messages: %d  -> %.2f blows a reading, %.2f guard messages a reading' % (
        allb, allg, allb / max(1, sum(len(s['ticks']) for s in stays)), allg / max(1, sum(len(s['ticks']) for s in stays))))
    print('\ntick  stays  blows/stay  guard/stay   (a tick = one reading, about 4 s)')
    top = max(len(s['ticks']) for s in stays)
    for t in range(min(top, 30)):
        col = [s['ticks'][t] for s in stays if len(s['ticks']) > t]
        gol = [s['guard'][t] for s in stays if len(s['guard']) > t]
        print('%4d  %5d  %10.2f  %10.2f' % (t + 1, len(col), sum(col) / len(col), sum(gol) / max(1, len(gol))))
    kee0 = sum(s['kee'][s.get('k0', 0)] for s in stays if s.get('k0', 0) < len(s['kee'])) / n
    print('\nkee at the first kill: %.0f a stay' % kee0)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
