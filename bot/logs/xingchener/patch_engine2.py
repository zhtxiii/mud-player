# one-off patch of bot/copy_run.py (2026-12-21 20:5x): tidy engine_run / engine_batches; the exercise block on
# the same helpers (fit_for_engine, log_off / log_on, con_at).
# Run once from bot/:  python3 -X utf8 logs/xingchener/patch_engine2.py
p = 'copy_run.py'
s = open(p, encoding='utf-8').read()


def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:80])
    s = s.replace(old, new)


sub('''def engine_run(p, sk, st, art):
    """The loop of engine_practice for one art: batches planned line by line (engine_plan), sent in one
    write (engine_send), then the figures taken from the game anew."""
    base = 'unarmed' if art == 'spicyclaw' else 'force'
    cost = (25, 3) if art == 'spicyclaw' else (30, 10)   # what one practice takes (the art's practice_skill)
    points = X.lv(sk, base) // 5 + 1            # what one practice gives (cmds/std/practice.c)
    line = 'practice ' + base
    F = X.lv(sk, 'force')
    t_start, n0, sent, busy, ups_all, waited = time.time(), S['practices'], 0, 0.0, 0, 0
    result, spend = 'done', st['force'][0] >= N_HIGH
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    num, den = F + CON, 300
    st = fit_for_engine(p, st, 'practice')
    if st is None:
        return 'unfit'
    limit = min(X.lv(sk, base), cap_level(st))
    a = X.lv(sk, art)
    log_off(p)
    try:
        return engine_batches(p, sk, st, art, base, cost, points, line, a, limit, spend, t_start, n0)
    finally:
        log_on(p)


def engine_batches(p, sk, art, base, cost, points, line, a, limit, spend, t_start, n0):
    """engine_run's loop: batches planned line by line (engine_plan), sent in one write (engine_send),
    then the figures taken from the game anew."""
    F = X.lv(sk, 'force')
    result, sent, busy, ups_all, waited = 'done', 0, 0.0, 0, 0
    st = hp(p)
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    num, den = F + con_at(F), 300
    while a < limit and not X.stopped():
''', '''def engine_run(p, sk, st, art):
    """The loop of engine_practice for one art: batches planned line by line (engine_plan), sent in one
    write (engine_send), then the figures taken from the game anew."""
    base = 'unarmed' if art == 'spicyclaw' else 'force'
    cost = (25, 3) if art == 'spicyclaw' else (30, 10)   # what one practice takes (the art's practice_skill)
    points = X.lv(sk, base) // 5 + 1            # what one practice gives (cmds/std/practice.c)
    st = fit_for_engine(p, st, 'practice')
    if st is None:
        return 'unfit'
    log_off(p)
    try:
        return engine_batches(p, sk, st, art, base, cost, points, 'practice ' + base)
    finally:
        log_on(p)


def engine_batches(p, sk, st, art, base, cost, points, line):
    F = X.lv(sk, 'force')
    t_start, n0, sent, busy, ups_all, waited = time.time(), S['practices'], 0, 0.0, 0, 0
    result, spend = 'done', st['force'][0] >= N_HIGH
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    num, den = F + con_at(F), 300
    limit = min(X.lv(sk, base), cap_level(st))
    a = X.lv(sk, art)
    while a < limit and not X.stopped():
''')

sub('''    st = hp(p)
    sk = skills(p)
    X.event('practice', '%s -> %d: %d practices in %.1f s of game time (%d lines), %d levels; 内力 %d/%d, '
''', '''    if ups_all:
        S['progress_t'] = time.time()
    st = hp(p)
    sk = skills(p)
    X.event('practice', '%s -> %d: %d practices in %.1f s of game time (%d lines), %d levels; 内力 %d/%d, '
''')

a = s.index('def exercise_block(p, sk, st, c, out, minutes):')
b = s.index('# ---- the old man ----')
new = '''def exercise_block(p, sk, st, c, out, minutes):
    """The inner strength's maximum by `exercise`: it grows by one whenever the strength is above twice it
    (cmds/std/exercise.c).  By the engine - the storing rounds of the loop without the spending: 20 内力
    are more 气 by `exert recover` than they cost in the 内力 the 气 gives back by `exercise`, and the
    exercise that carries the strength over twice the maximum makes the maximum grow (the game then sets
    the strength back to the new maximum).  With 基本内功 and 伏蛟功 at 100 a round gains 20 (5 recovers,
    one exercise): from 350 to 1,300 took 192,623 lines, 4.2 s of the game (2026-12-21 20:32), where the
    block that waited for heal_up grew it by one in several minutes.  On the way every exert trains
    基本内功 a little (force_block).  Returns 'exercise N', 'unfit', 'lost'."""
    top0 = st['force'][1]
    st = fit_for_engine(p, st, 'exercise')
    if st is None:
        return 'unfit'
    F, a = X.lv(sk, 'force'), X.lv(sk, C.ART)
    log_off(p)
    try:
        grown, sent, busy, result = exercise_batches(p, st, F, a, force_cap(sk))
    finally:
        log_on(p)
    st = hp(p)
    if st['force'][1] > top0:
        S['progress_t'] = time.time()
    X.event('exercise', '内力 %d/%d (was %d/%d): the maximum grew %d in %.1f s of game time (%d lines); '
                        '气 %d/%d%s' % (st['force'][0], st['force'][1], st['force'][0], top0, grown, busy, sent,
                                        st['kee'][0], st['kee'][1], result))
    save()
    return 'lost' if 'did not come' in result else 'exercise %d' % grown


def exercise_batches(p, st, F, a, cap):
    """exercise_block's loop, with the raw log off: (how much the maximum grew, lines, seconds of the game,
    a note).  The figures are taken from the game anew after every batch."""
    t_start, sent, busy, grown, waited, result = time.time(), 0, 0.0, 0, 0, ''
    num, den = F + con_at(F), 300
    k, n, kmax, nmax = st['kee'][0], st['force'][0], st['kee'][1], st['force'][1]
    while nmax < cap and not X.stopped():
        gain, lines, km, nm, nm_max = (F // 2 + a) // 3 + 10, [], k, n, nmax
        while len(lines) < K['engine_batch'] and nm_max < cap:
            if nm >= 20 and km + gain <= kmax:
                lines.append('exert recover')
                km, nm = km + gain, nm - 20
            elif km >= 10:
                lines.append('exercise %d' % (km - 7))
                km, nm = 7, nm + (km - 7) * num // den
                if nm > 2 * nm_max:
                    nm_max += 1
                    nm = nm_max
            else:
                break
        if not lines:
            if waited >= 60:
                result = ' (nothing left to run on)'
                break
            time.sleep(6)                       # a tick of heal_up brings 气 and 内力
            waited += 6
            st = hp(p)
            k, n = st['kee'][0], st['force'][0]
            continue
        waited = 0
        t, complete, took = engine_send(p, lines)
        fresh = read_hp(t)
        if 'kee' in fresh and 'force' in fresh:
            k, n, nmax = fresh['kee'][0], fresh['force'][0], fresh['force'][1]
        busy += took
        sent += len(lines)
        grown += t.count('内力增强了')
        if '瓶颈' in t:
            result = ' (the game speaks of a limit)'
            break
        if not complete or time.time() - t_start > 20 * 60:
            result = '' if complete else ' (the answer did not come)'
            break
    return grown, sent, busy, result


'''
s = s[:a] + new + s[b:]
open(p, 'w', encoding='utf-8').write(s)
print('patched')
