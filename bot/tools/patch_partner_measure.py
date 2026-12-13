#!/usr/bin/env python3
"""patch_partner_measure.py - the composure of each partner's present body, counted from its blows.  2026-12-07 05:40.

    python3 -X utf8 bot/tools/patch_partner_measure.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_partner_measure.py           # writes bot/tx_run.py (a backup first)

Why: spar_plan counts cor 20 for every partner whose file does not set it (the middle of the 10..30 the
game draws when it makes the body) and pick_partner takes the best by that model.  The bodies differ
widely: measured 2026-12-07, 船夫 at 江北渡口 struck 0.45 times a second and paid 858 an hour in the bout
(04:05), 郑屠夫 at 镇北肉铺 struck 0.16 times a second and paid 357 (04:08-04:58) - and the model, which
had them even, kept us with the slow one for fifty minutes.  A room without a player for twenty minutes
loses its NPCs (feature/clean_up.c, time to clean up 1200 s): the body and its cor are new then.

What: spar() counts the partner's blow lines while a bout runs and the seconds a bout ran
(R['spar_meas'][room] = [blows a copy, seconds, when]); pick_partner models a measured partner with
its counted cor, and an unmeasured one as if it struck 30 % oftener (SPAR_EXPLORE), so that every new
body is tried for a minute of bouts before it is judged.  The bookkeeping is wrapped: nothing of it can
stop the bouts.

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves the
file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-partner-measure-20261207'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    s = sub1(s, """    R['armor'] = int(d.get('armor', 1))            # the cloth alone until gear_up has seen what is worn
""", """    R['armor'] = int(d.get('armor', 1))            # the cloth alone until gear_up has seen what is worn
    R['spar_meas'] = dict((k, list(v)) for k, v in d['spar_meas'].items() if isinstance(v, list) and len(v) == 3) \
        if isinstance(d.get('spar_meas'), dict) else {}   # per room of a partner: [blows, seconds, when] (measured_cor)
""")
    s = sub1(s, """def pick_partner(p, sk, st, c, here=None, budget=None):
    \"\"\"The partner whose bouts pay most just now; with a clock running (`budget` seconds)
    only rooms that are close enough for the walk there and back to cost less than a third
    of it, and the walk is taken off the rate.\"\"\"
    best = None
    for pt in PARTNERS:
        if pt['room'] in R['bad_rooms']:
            continue
        rate = spar_plan(pt, sk, st, c)[0]
        if rate <= 0:
            continue
""", """SPAR_EXPLORE = 1.3            # a partner whose present body has not been counted yet is taken as if it struck
                              # 30 % oftener than the model says, until SPAR_MEASURE seconds of its bouts are counted
SPAR_MEASURE = 60.0           # ... that is about two to four minutes of bouts
BODY_TTL = 20 * 60            # a room without a player for this long loses its NPCs (feature/clean_up.c, time to
                              # clean up 1200 s): the body is another one then, with another composure


def measured_cor(pt):
    \"\"\"The composure of the partner's present body, from the blows it struck in its bouts (fight(): a body
    strikes with the chance cor / (3 x our cps of 22) a second); None when there are less than
    SPAR_MEASURE seconds of them, or when the room was not fought in for BODY_TTL - then the count is
    dropped, for the body may be another one (2026-12-07: 船夫 struck 0.45 times a second, 郑屠夫 0.16).\"\"\"
    m = R.get('spar_meas', {}).get(pt['room'])
    if not m:
        return None
    if time.time() - m[2] > BODY_TTL:
        del R['spar_meas'][pt['room']]
        return None
    return None if m[1] < SPAR_MEASURE else min(70.0, max(5.0, 66.0 * m[0] / m[1]))


def pick_partner(p, sk, st, c, here=None, budget=None):
    \"\"\"The partner whose bouts pay most just now - by the counted composure of its present body where
    there is one, by the model (a little optimistic) where there is none; with a clock running
    (`budget` seconds) only rooms that are close enough for the walk there and back to cost less than a
    third of it, and the walk is taken off the rate.\"\"\"
    best = None
    for pt in PARTNERS:
        if pt['room'] in R['bad_rooms']:
            continue
        rate = spar_plan(pt, sk, st, c)[0]
        if rate <= 0:
            continue
        cor = measured_cor(pt)
        if cor is not None:
            rate = spar_plan(dict(pt, cor=cor), sk, st, c)[0]
        else:
            rate *= SPAR_EXPLORE
""")
    s = sub1(s, """    if p.room() != room:
        if not go_to(p, room):
            R['bad_rooms'].append(room)
            return 'lost'
    if not T.dagger_carried(p) and not T.ensure_dagger(p):
        return 'lost'
""", """    if p.room() != room:
        if not go_to(p, room):
            R['bad_rooms'].append(room)
            return 'lost'
    try:                                            # the count of this body's blows begins here (measured_cor)
        now = time.time()
        m = R.setdefault('spar_meas', {}).get(room)
        if m is None or now - m[2] > BODY_TTL:      # another body, perhaps: not mixed with the old count
            R['spar_meas'][room] = m = [0.0, 0.0, now]
        m[2] = now
    except Exception as e:
        log('spar: the count of the blows could not be begun: %r' % (e,))
    if not T.dagger_carried(p) and not T.ensure_dagger(p):
        return 'lost'
""")
    s = sub1(s, """    fought = 0.0                                  # seconds a bout was running (the measure of the overhead)
    t_act = None
""", """    fought = 0.0                                  # seconds a bout was running (the measure of the overhead)
    blows = 0                                     # of his blow lines while a bout ran: his composure (measured_cor)
    t_act = None
""")
    s = sub1(s, """        lines = EV.drain(0.15, 0.6) if active else EV.drain(0.4, 2.0)
        w = watch(lines)
        if w and note(w, lines):
            ends_top += 1
            t_next = time.time() + 0.3
""", """        lines = EV.drain(0.15, 0.6) if active else EV.drain(0.4, 2.0)
        if active:                                # his blows (the line of an attack names us: 往你 / 向你)
            blows += sum(1 for s in lines if s.lstrip('> ').startswith(name) and ('往你' in s or '向你' in s))
        w = watch(lines)
        if w and note(w, lines):
            ends_top += 1
            t_next = time.time() + 0.3
""")
    s = sub1(s, """    mins = (time.time() - t0) / 60.0
    st = hp(p)
    T.kee_now(st)
    gain = st['exp'][0] - exp0
    R['spar_bouts'] += bouts
    R['spar_lost'] += lost
""", """    mins = (time.time() - t0) / 60.0
    st = hp(p)
    T.kee_now(st)
    gain = st['exp'][0] - exp0
    cor = None
    try:                                            # into the count of the body (measured_cor): a copy's blows a second
        m = R.setdefault('spar_meas', {}).setdefault(room, [0.0, 0.0, time.time()])
        if fought > 0:
            m[0] += blows / float(max(k, 1))
            m[1] += fought
        m[2] = time.time()
        if m[1] >= SPAR_MEASURE and m[0] > 0:
            cor = min(70.0, max(5.0, 66.0 * m[0] / m[1]))
    except Exception as e:
        log('spar: the blows could not be counted: %r' % (e,))
    R['spar_bouts'] += bouts
    R['spar_lost'] += lost
""")
    s = sub1(s, """        '; %d practices, art %d' % (practised, lv(sk, 'fonxansword')) if practised else ''))
    if ends_ans or fought < 0.5 * mins * 60:
""", """        '; %d practices, art %d' % (practised, lv(sk, 'fonxansword')) if practised else '')
        + ('; cor %.0f' % cor if cor is not None else ''))     # the composure of this body, counted (measured_cor)
    if ends_ans or fought < 0.5 * mins * 60:
""")
    return s


def main(argv):
    dry = '--dry' in argv
    path = os.path.join(BOT, 'tx_run.py')
    old = io.open(path, encoding='utf-8').read()
    new = patch(old)
    backup = os.path.join(BOT, 'backups', 'tx_run.py.%s' % STAMP)
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), path, path + ' (patched)', n=1))
        return 0
    assert os.path.exists(backup) is False or io.open(backup, encoding='utf-8').read() == old, 'the backup is not this version'
    if not os.path.exists(backup):
        shutil.copy2(path, backup)
    io.open(path, 'w', encoding='utf-8').write(new)
    print('patched %s (%d -> %d lines); backup %s' % (path, old.count('\n'), new.count('\n'), backup))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
