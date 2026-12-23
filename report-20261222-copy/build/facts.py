#!/usr/bin/env python3
"""facts.py - what the summary document prints, read from the files of the project (2026-12-22).

Nothing in the document is filled in from memory: the bouts come from evidence/於兰天武/copy-duel/bouts.tsv,
the moment the copy was trained for them from bot/logs/xingchener/DUEL_READY, the end of the bouts from
DUEL_DONE, the copy's figures of today from bot/logs/xingchener/status.txt, and the odds are computed
here with tools/bout_sim.py (the same simulator the plan was made with).
"""
import csv
import os
import re
import sys
import time

ROOT = '/home/user/project/mud_player/mud-migration-20261130'
sys.path.insert(0, os.path.join(ROOT, 'bot', 'tools'))
import bout_sim as SIM                                        # noqa: E402

DUEL = os.path.join(ROOT, 'evidence', '於兰天武', 'copy-duel', 'bouts.tsv')
MYLOG = os.path.join(ROOT, 'bot', 'logs', 'xingchener')

INTS = ('n', 'exp', 'sword', 'F', 'parry', 'dodge', 'kee', 'eff_pct', 'mine', 'his', 'seal', 'stunned', 'resisted')


def _read(path):
    try:
        return open(path, encoding='utf-8').read().strip()
    except OSError:
        return None


def ready():
    """(the line of DUEL_READY, its time 'YYYY-MM-DD HH:MM:SS') or (None, None)."""
    t = _read(os.path.join(MYLOG, 'DUEL_READY'))
    if not t:
        return None, None
    return t, t[:19]


def done():
    return _read(os.path.join(MYLOG, 'DUEL_DONE'))


def bouts():
    """every bout fought, oldest first: dicts with ints where the column is one."""
    if not os.path.exists(DUEL):
        return []
    out = []
    for r in csv.DictReader(open(DUEL, encoding='utf-8'), delimiter='\t'):
        if not r['n'].isdigit():
            continue
        for k in INTS:
            r[k] = int(r[k])
        r['steps'] = int(r['steps'] or 0)           # 倒乱七星步: a column since 2026-12-22 (none in the ten bouts before)
        r['seconds'] = float(r['seconds'])
        out.append(r)
    return out


def split(rows=None):
    """(the bouts before the copy was trained for them, those after): by the time of DUEL_READY."""
    rows = bouts() if rows is None else rows
    _, t = ready()
    if not t:
        return rows, []
    return [r for r in rows if r['time'] < t], [r for r in rows if r['time'] >= t]


def tally(rows):
    """wins, losses, undecided, stun losses, seconds - of a list of bouts (refused attempts left out)."""
    rows = [r for r in rows if r['outcome'] in ('win', 'hit', 'none', 'killed')]
    return dict(n=len(rows), win=sum(r['outcome'] == 'win' for r in rows), hit=sum(r['outcome'] == 'hit' for r in rows),
                none=sum(r['outcome'] == 'none' for r in rows), killed=sum(r['outcome'] == 'killed' for r in rows),
                stun=sum(r['outcome'] == 'hit' and r['stunned'] > 0 for r in rows),
                seconds=sum(r['seconds'] for r in rows), first=rows[0]['time'] if rows else None)


def first_win(rows):
    for r in rows:
        if r['outcome'] == 'win':
            return r
    return None


def bout_text(row):
    """the game's words of one bout (the file named in its row)."""
    p = os.path.join(os.path.dirname(DUEL), row['file'])
    try:
        return open(p, encoding='utf-8').read().split('\n\n', 1)[1].strip()
    except OSError:
        return ''


def status():
    """the copy's figures as the trainer last wrote them (status.txt: key=value ...)."""
    t = _read(os.path.join(MYLOG, 'status.txt')) or ''
    line = [l for l in t.split('\n') if '=' in l]
    return dict(re.findall(r'(\w+)=([^\s]+)', line[-1])) if line else {}


def last_start():
    """the copy's figures at its last login (long.out: 'start: in ... | 伏蛟功 855 基本内功 855 轻功 75 剑法 91 招架 66')."""
    t = _read(os.path.join(MYLOG, 'long.out')) or ''
    m = None
    for m in re.finditer(r'start: in .*?伏蛟功 (\d+) 基本内功 (\d+) 轻功 (\d+) 剑法 (\d+) 招架 (\d+)', t):
        pass
    return dict(art=int(m.group(1)), force=int(m.group(2)), dodge=int(m.group(3)), sword=int(m.group(4)), parry=int(m.group(5))) if m else {}


def detail(row, kind='liu', n=50000, seed=11):
    """what else the model says of a bout fought with these figures (tools/bout_sim.py): the win per bout, the share of
    the losses that come with a stun (his 「封」字诀), the share of the wins that are the first strike of the bout."""
    import collections
    import random
    rnd = random.Random(seed)
    us = SIM.copy(row['exp'], row['sword'], row['F'], row['parry'], row['dodge'], row.get('steps', 0))
    him = SIM.npc(kind)
    c = collections.Counter()
    for _ in range(n):
        s = SIM.Sim(rnd, us, him, None, 400)
        c[(s.bout(), bool(s.stunned), s.hb == 1)] += 1
    win = sum(v for (r, _, _), v in c.items() if r == 'win')
    lost = n - win
    return dict(win=100.0 * win / n,
                stun_loss=100.0 * sum(v for (r, st, _), v in c.items() if r == 'lost' and st) / lost if lost else 0.0,
                first_win=100.0 * sum(v for (r, _, h1), v in c.items() if r == 'win' and h1) / win if win else 0.0)


def observed(rows):
    """the same three things as counted in the bouts fought."""
    rows = [r for r in rows if r['outcome'] in ('win', 'hit')]
    lost = [r for r in rows if r['outcome'] == 'hit']
    win = [r for r in rows if r['outcome'] == 'win']
    return dict(n=len(rows), win=len(win), hit=len(lost),
                stun_loss=100.0 * sum(r['stunned'] > 0 for r in lost) / len(lost) if lost else 0.0,
                first_win=100.0 * sum(r['seconds'] < 1.5 and r['mine'] == 1 for r in win) / len(win) if win else 0.0)


def share(res):
    """the wins as a share of all the bouts."""
    return round(100.0 * res['win'] / float(sum(res[k] for k in ('win', 'lost', 'undecided', 'surrendered'))), 1)


def as_fought():
    """the figures the bouts after DUEL_READY were fought at: (exp, 剑法, 封山剑法, 招架, 轻功, 倒乱七星步) from their first
    row, or None."""
    _, after = split()
    if not after:
        return None
    r = after[0]
    return r['exp'], r['sword'], r['F'], r['parry'], r['dodge'], r.get('steps') or 0


def odds(n=20000):
    """the model's win per bout: {npc name: [now, plan A (126, no dodge art), plan B (128 with 倒乱七星步 128),
    plan C (137 with it 137), as fought (the figures of the formal bouts)]} as percentages (tools/bout_sim.py plans)."""
    out = {}
    fought = as_fought()
    for kind in ('liu', 'luo', 'waiter', 'nan', 'yen', 'yu'):
        him = SIM.npc(kind)
        row = []
        for label, E, sword, F, parry, dodge, art in SIM.plans():
            row.append(share(SIM.table(SIM.copy(E, sword, F, parry, dodge, art), him, n=n)[0]))
        if fought:
            row.append(share(SIM.table(SIM.copy(*fought), him, n=n)[0]))
        out[him.name] = row
    return out


EVENTS = os.path.join(MYLOG, 'run_events.log')
LESSON = re.compile(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\t(learn|selflearn)\t(\S+) -> (\d+): (\d+) lessons for (\d+) potential')


def spent(skill, since):
    """lessons given and potential spent on a skill since a moment ('YYYY-MM-DD HH:MM'): what the event log says."""
    n = pot = 0
    for m in LESSON.finditer(_read(EVENTS) or ''):
        if m.group(3) == skill and m.group(1) >= since:
            n += int(m.group(5))
            pot += int(m.group(6))
    return n, pot


def levels(skill, since):
    """the levels a skill gained by lessons or self-study since a moment: (first level after, last level) - what the
    event log says, None when there is nothing."""
    ls = [int(m.group(4)) for m in LESSON.finditer(_read(EVENTS) or '') if m.group(3) == skill and m.group(1) >= since]
    return (ls[0], ls[-1]) if ls else None


def blade():
    """the blade session of 2026-12-23 (tools/copy_blade.py) as the event log tells it: when, 刀法 and 春风快刀 before and
    after, what the bandits gave, how many practices the art took.  None when there was no such session."""
    out = {}
    # when the session began: its raw log is named by the moment of the login (blade-YYYYMMDD-HHMMSS.raw.log)
    logs = sorted(f for f in os.listdir(MYLOG) if re.match(r'blade-\d{8}-\d{6}\.raw\.log$', f))
    if logs:
        out['t_start'] = time.strftime('%Y-%m-%d %H:%M:%S', time.strptime(logs[-1][6:21], '%Y%m%d-%H%M%S'))
    for line in (_read(EVENTS) or '').split('\n'):
        parts = line.split('\t', 2)
        if len(parts) != 3:
            continue
        t, kind, text = parts
        if kind == 'blade':
            out.setdefault('t0', t)
            out['t1'] = t
            m = re.search(r'the bandits: (\S+) \(blade carried: (\S+)\)', text)
            if m:
                out['bandits'], out['carried'] = m.group(1), m.group(2)
            m = re.search(r'the end: 刀法 (\d+) -> (\d+), 春风快刀 (\d+) -> (\d+), blade carried (\S+)', text)
            if m:
                out.update(blade0=int(m.group(1)), blade=int(m.group(2)), art0=int(m.group(3)), art=int(m.group(4)),
                           carried=m.group(5))
        elif kind == 'practice' and text.startswith('spring-blade -> ') and out.get('t0'):
            m = re.search(r'-> (\d+): (\d+) practices in ([\d.]+) s of game time \((\d+) lines\), (\d+) levels', text)
            if m:
                out['practices'] = out.get('practices', 0) + int(m.group(2))
                out['seconds'] = out.get('seconds', 0.0) + float(m.group(3))
                out['lines'] = out.get('lines', 0) + int(m.group(4))
    return out or None


if __name__ == '__main__':
    print(ready(), done())
    b, a = split()
    print('before', tally(b), '\nafter', tally(a))
    print(status())
    print(odds())
    print('as fought', as_fought(), 'blade', blade(), 'sword since 12-22 22:50', spent('sword', '2026-12-22 22:50'), levels('sword', '2026-12-22 22:50'))
