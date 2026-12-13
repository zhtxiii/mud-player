#!/usr/bin/env python3
r"""patch_duel_lab1.py - tx_duel.bout(): a death after a lost bout is seen; the record holds the answer once.

    python3 -I bot/tools/patch_duel_lab1.py          (from anywhere; run once)

Why (2026-12-10 20:18:43, the duel lab, E record 十八.qq (18) e).  於兰天武's first blow was 春风拂人醉 and
took the effective kee from 307 below zero.  The game ends a lost bout with the loser's words and says 你死了
one heartbeat later; bout() had answered 'hit' on the loser's words, so visit() and the lab went on with a
ghost: no after_death(), no salvage, the session ended in 鬼门关.  The character being trained would have
waited out duel_minutes as a ghost, and the corpse with all it carried would have been lost.  So a bout that
is lost is answered only after 2.5 s more of listening (raises Dead).

The second thing was known (the record of a bout decided in the answer held the answer twice: ask() gives
the answer and then what Events has of it), seen in every bout of the lab: the answer is taken apart and the
record keeps one copy; what stood in Events before the fight is left off too.  The decisions are made on
exactly ask()'s text, as before.

Backups: backups/tx_duel.py.before-lab1-20261210, backups/test_duel_sim.py.before-lab1-20261210.
The sim: python3 -X utf8 tools/sim_isolated.py test_duel_sim.py   (cases I and J are new).
"""
import io
import os
import py_compile
import shutil
import sys

BOT = sys.argv[1] if len(sys.argv) > 1 else '.'
DUEL, SIM = os.path.join(BOT, 'tx_duel.py'), os.path.join(BOT, 'tools', 'test_duel_sim.py')
BACK = os.path.join(BOT, 'backups')
os.makedirs(BACK, exist_ok=True)
for path in (DUEL, SIM):
    shutil.copyfile(path, os.path.join(BACK, os.path.basename(path) + '.before-lab1-20261210'))


def once(text, part):
    assert text.count(part) == 1, (text.count(part), part[:90])
    return text.index(part)


def swap(text, old, new):
    i = once(text, old)
    return text[:i] + new + text[i + len(old):]


# ---- tx_duel.py -----------------------------------------------------------------------------------------
s = io.open(DUEL, encoding='utf-8').read()
n0, m0 = len(s), len(io.open(SIM, encoding='utf-8').read())
n1 = m1 = 0

OLD = r'''def bout(p, lines):
    """One bout: `fight champion`, then everything the game says until it is decided; the
    lines go into `lines` (so that there is a record even when X.watch raises Dead here).
    Returns the outcome: 'win', 'hit' (a blow of his landed: we lost, and perhaps more),
    'window' (his power-up came, three sure strikes, none landed: surrendered), 'refused'
    (he did not take the fight), or 'none' (nothing decided in NONE_AFTER s: surrendered).
    Every line is read, the prompt taken off it first (patch_duel1, E record 十八.qq (14)):
    a bout decided in the first heartbeat after the command was waited out as 'none' until
    now, and a power-up line glued to the prompt was not surrendered after."""
    t_send = time.time()
    r = X.ask(p, 'fight %s' % HID, 0.05, 2.0)       # heard to the prompt and 50 ms on: the rest comes through the loop
    first = [clean(x) for x in r.split('\n')]
    lines += first
'''
NEW = r'''def one_copy(answer, more):
    """The first lines of a bout's record: its answer, once, then what came after it.  Events has the
    answer's lines too (they came through the socket), so ask()'s text - the answer and then what Events
    gives - held them twice, and the counts of a bout decided in the answer were doubled (every bout of
    the lab, 2026-12-10).  `answer`: the answer as the game gave it (colour codes may be on); `more`: the
    lines Events gave after it.  The copy in `more` is left off, and what stood in Events before the
    answer (the listing of an `i` not yet taken) with it.  Empty lines are left out (Events has one where
    the prompt stood).  The answer not found in `more` as it is: both kept, as before."""
    a = [clean(x) for x in X.ANSI.sub('', answer).split('\n') if clean(x)]
    m = [clean(x) for x in (more.split('\n') if isinstance(more, str) else more) if clean(x)]   # no empty lines
    for i in range(len(m) - len(a) + 1):
        if a and m[i:i + len(a)] == a:
            return a + m[i + len(a):]
    return a + m


def bout(p, lines):
    """One bout: `fight champion`, then everything the game says until it is decided; the
    lines go into `lines` (so that there is a record even when X.watch raises Dead here).
    Returns the outcome: 'win', 'hit' (a blow of his landed: we lost, and perhaps more),
    'window' (his power-up came, three sure strikes, none landed: surrendered), 'refused'
    (he did not take the fight), or 'none' (nothing decided in NONE_AFTER s: surrendered).
    Every line is read, the prompt taken off it first (patch_duel1, E record 十八.qq (14)):
    a bout decided in the first heartbeat after the command was waited out as 'none' until
    now, and a power-up line glued to the prompt was not surrendered after.
    A bout that is lost is answered 2.5 s later, when 你死了 has not come (patch_lab1, E record
    十八.qq (18) e): the game ends a lost bout with the loser's words and says 你死了 one
    heartbeat later when the wound was above the effective kee.  The record holds the
    answer once (one_copy)."""
    def lost(w):
        """A bout we lost (outcome 'hit': 'down', or 'end' with his 承让 / our 佩服): the blow
        may have been mortal - the lab saw
        佩服，佩服！ and 你死了。 a heartbeat apart (2026-12-10 20:18:43).  Reads what follows
        for 2.5 s; raises Dead as watch() does."""
        time.sleep(2.5)
        after = [clean(x) for x in X.EV.drain(0.2, 0.5)]
        lines.extend(after)
        X.watch(after)                              # raises Dead on 你死了
        return w

    t_send = time.time()
    t = p.cmd('fight %s' % HID, 2.5)                # ask() taken apart: the answer, then what Events has
    p.c.consume()                                   # of it - heard to the prompt and 50 ms on; the rest comes
    X.EV.check()                                    # through the loop
    more = X.EV.drain(0.05, 2.0)
    r = X.ANSI.sub('', t) + '\n' + '\n'.join(more)  # what is decided on: ask()'s text, as before
    first = [clean(x) for x in r.split('\n')]
    lines += one_copy(t, more)                      # the record: the answer once
'''
s = swap(s, OLD, NEW)

OLD = r'''    w = outcome(X.watch(first))                       # raises Dead on 你死了
    if w is not None:
        return w
'''
NEW = r'''    w = outcome(X.watch(first))                       # raises Dead on 你死了
    if w is not None:
        return lost(w) if w == 'hit' else w
'''
s = swap(s, OLD, NEW)
OLD = r'''        w = outcome(X.watch(got))                     # raises Dead on 你死了
        if w is not None:
            return w
'''
NEW = r'''        w = outcome(X.watch(got))                     # raises Dead on 你死了
        if w is not None:
            return lost(w) if w == 'hit' else w
'''
s = swap(s, OLD, NEW)
n1 = len(s)
with io.open(DUEL, 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(DUEL, doraise=True)

# ---- tools/test_duel_sim.py -----------------------------------------------------------------------------
s = io.open(SIM, encoding='utf-8').read()

OLD = r'''                    at, txt, kind = self.script.pop(0)
                    if not self.over:
'''
NEW = r'''                    at, txt, kind = self.script.pop(0)
                    if not self.over or kind == 'after':      # 'after': what the game says once the bout is over
'''
s = swap(s, OLD, NEW)

OLD = r'''def one(script, accept=True, none_after=None):
    """One bout over a fresh connection: (outcome or the exception, the lines, the connection)."""
    c = Conn(script, accept)
    p = Player(c)
    X.EV = X.Events(c)
'''
NEW = r'''def one(script, accept=True, none_after=None, stale=None):
    """One bout over a fresh connection: (outcome or the exception, the lines, the connection).
    `stale`: text that reaches Events before the fight and is not taken (the listing of an `i`)."""
    c = Conn(script, accept)
    p = Player(c)
    X.EV = X.Events(c)
    if stale:
        c.put(time.time(), stale)
'''
s = swap(s, OLD, NEW)

OLD = r'''    # E. refused
    r, lines, c = one([], accept=False)
'''
NEW = r'''    # I. lost - and the game says 你死了 one heartbeat after the loser's words (patch_lab1)
    LOST = HIS_WIN.replace('於兰天武哈哈大笑，说道：承让了', '你脸色微变，说道：佩服，佩服')       # (as C3)
    KNOCK = HIS_WIN.split('( 你')[0] + '你的眼前一黑，接著什麽也不知道了....\n\n你脚下一个不稳，跌在地上一动也不动了。\n'
    t = time.time()
    r, lines, c = one([(0.6, LOST, 'end'), (1.8, DEAD, 'after')])
    check('I1 his blow lands, we say 佩服 (the bout is over), 你死了 follows a heartbeat later: Dead is raised, both kept',
          r == 'dead' and any('佩服' in s for s in lines) and any('你死了' in s for s in lines),
          'outcome %r, %.1f s' % (r, time.time() - t))
    t = time.time()
    r, lines, c = one([(0.6, LOST, 'end')])
    check('I2 his blow lands and we live on: hit, answered after the heartbeat in which 你死了 would have come',
          r == 'hit' and surrender(c) is None and 2.4 <= time.time() - t <= 4.0, 'outcome %r, %.1f s' % (r, time.time() - t))
    r, lines, c = one([(0.6, KNOCK, 'end'), (1.9, DEAD, 'after')])
    check('I3 knocked out by his blow, 你死了 follows: Dead is raised', r == 'dead' and any('你死了' in s for s in lines),
          'outcome %r' % r)
    r, lines, c = one([(0.6, HIS_WIN, 'end'), (1.8, DEAD, 'after')])
    check('I4 his blow lands, he says 承让, 你死了 follows: Dead is raised', r == 'dead', 'outcome %r' % r)
    # J. the record holds the answer once
    r, lines, c = one([(0.01, MY_WIN, 'end')])
    check('J1 a bout decided in the answer: the record holds the answer once',
          r == 'win' and sum('空山鸟语' in s for s in lines) == 1 and sum(1 for s in lines if s.endswith('老夫只好奉陪。')) == 1,
          'outcome %r, the winning line %d times, the greeting %d times' % (
              r, sum('空山鸟语' in s for s in lines), sum(1 for s in lines if s.endswith('老夫只好奉陪。'))))
    r, lines, c = one([(0.5, POWER, 'line'), (1.5, MY_WIN, 'end')])
    check('J2 the answer once, then what the loop read (his power-up, our blow)',
          r == 'win' and sum(1 for s in lines if s.endswith('老夫只好奉陪。')) == 1 and sum('空山鸟语' in s for s in lines) == 1
          and any('凝神' in s for s in lines) and lines[0].endswith('领教前辈的高招！'),
          'outcome %r, first line %r' % (r, lines[:1]))
    r, lines, c = one([(0.4, MY_WIN, 'end')], stale='你身上带著下列这些东西(负重 43%)：\n□紫铜战盔(Armor)\n')
    check('J3 what stood in Events before the fight (the listing of an `i`) is not in the record; the answer once',
          r == 'win' and not any('紫铜战盔' in s for s in lines) and sum('空山鸟语' in s for s in lines) == 1
          and lines[0].endswith('领教前辈的高招！'), 'outcome %r, first lines %r' % (r, lines[:2]))
    # E. refused
    r, lines, c = one([], accept=False)
'''
s = swap(s, OLD, NEW)
m1 = len(s)
with io.open(SIM, 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(SIM, doraise=True)
print('patched tx_duel.py (%d -> %d) and tools/test_duel_sim.py (%d -> %d); both compile' % (n0, n1, m0, m1))
