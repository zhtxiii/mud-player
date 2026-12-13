#!/usr/bin/env python3
r"""patch_duel1.py - tx_duel.py: the lines of a bout read without depending on what they begin with.

    python3 -X utf8 bot/tools/patch_duel1.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_duel1.py           # writes bot/tx_duel.py (a backup first)

Why (2026-12-10 15:00, E record 十八.qq (14)).  The bout code has never run against him, so it was read line by
line against the raw logs of the game.  Two things would have gone wrong in the first real bout:

  * the driver prints its prompt '> ' after every command, and the first line the game sends after that is glued
    to it: the raw logs hold '> 看起来卧龙岗强盗想杀死你！', '> 你深深地吸了口气…', '> ▼ 【 剑 士 】…'.  bout()
    knew his power-up by `s.startswith(HIM)` - glued, it is not seen, the bout is not surrendered after the window,
    and his first blow with the power-up (75 more damage) ends it.  watch() reads who won from the first word
    ('你…承让' / '於兰天武…佩服') in the same way, and counts() counts the strikes so.
  * the answer to `fight` was only searched for the words of acceptance: a bout decided in the first heartbeat,
    while ask() still listened, or a power-up line in that answer, was not read - the bout was waited out as 'none'.

So: clean() takes the prompt off every line before anything is read from it; the lines of the answer are read
like all the others (the answer is heard for 50 ms after the prompt only, the rest comes through the loop, where
each line's arrival is known to a tenth of a second); the surrender after a power-up is timed from the arrival of
his line (X.EV.last), and the loop listens in stretches of 0.15 s so that the window is given up at 3.0 .. 3.3 s,
before his fourth heartbeat.  A power-up line in the answer itself is stamped with the moment the command was sent
(the earliest it can have come): a little of the window is lost then, nothing is risked.

On top of tx_duel.py of 2026-12-07 (c5b4f825).  Tested by tools/test_duel_sim.py against a scripted game that
sends the bytes as the game does (colour codes, the glued prompt, the heartbeats).

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves the file
untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-duel1-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch(s):
    # 1. the constant
    s = sub1(s, r'''WINDOW = 3.0                                         # seconds after his power-up line: then the bout is given up
''', r'''WINDOW = 3.0                                         # seconds after his power-up line: then the bout is given up
NONE_AFTER = 60.0                                    # seconds without a decision: the bout is given up
LISTEN = 0.15                                        # seconds of one stretch of listening in a bout (patch_duel1): the
                                                     # surrender after a power-up is sent at 3.0 .. 3.0 + LISTEN s
''')
    # 2. counts(): the prompt is off the lines
    s = sub1(s, r'''def counts(text):
    """(our strikes, our strikes after his power-up, his strikes, his power-ups)."""
    mine = mine_w = his = pow = 0
    powered = False
    for s in text:
        if s.startswith('你') and any(w in s for w in MY_BLOWS):
''', r'''def clean(s):
    """A line as Events gives it, without the prompt: the driver prints '> ' after a command and the first line
    the game sends after that is glued to it ('> 看起来卧龙岗强盗想杀死你！', '> 你深深地吸了口气…' - the raw logs
    of 12-10).  What a line begins with matters here: who won (X.watch), his power-up line, the counts."""
    while s.startswith('>'):
        s = s[1:].lstrip()
    return s


def counts(text):
    """(our strikes, our strikes after his power-up, his strikes, his power-ups)."""
    mine = mine_w = his = pow = 0
    powered = False
    for s in text:
        s = clean(s)
        if s.startswith('你') and any(w in s for w in MY_BLOWS):
''')
    # 3. bout()
    s = sub1(s, r'''def bout(p, lines):
    """One bout: `fight champion`, then everything the game says until it is decided; the
    lines go into `lines` (so that there is a record even when X.watch raises Dead here).
    Returns the outcome: 'win', 'hit' (a blow of his landed: we lost, and perhaps more),
    'window' (his power-up came, three sure strikes, none landed: surrendered), 'refused'
    (he did not take the fight), or 'none' (nothing decided in 60 s: surrendered)."""
    r = X.ask(p, 'fight %s' % HID, 0.3, 2.0)
    lines += r.split('\n')
    if not any(x in r for x in X.ACCEPT):
        return 'hit' if any(x in r for x in X.END_WORDS) else 'refused'
    t0, powered = time.time(), None
    while time.time() - t0 < 60:
        got = X.EV.drain(0.1, 0.4)
        lines += got
        w = X.watch(got)                              # raises Dead on 你死了
        for s in got:
            if s.startswith(HIM) and POWER in s:
                powered = time.time()
        if w and w[0] == 'end':
            return 'win' if w[1] else 'hit'
        if w == 'down':
            return 'hit'
''', r'''def outcome(w):
    """What X.watch made of the lines of a bout: the outcome of the bout, or None."""
    if w is None:
        return None
    if w in ('down', 'fled', 'won'):
        return 'hit'                                  # knocked out, fled, a kill paid: no win of ours
    return 'win' if w[1] else 'hit'


def powered_up(got):
    """Whether his power-up line is among these lines (cleaned)."""
    return any(POWER in s and HIM in s for s in got)


def bout(p, lines):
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
    if not any(x in r for x in X.ACCEPT):
        return 'hit' if any(x in r for x in X.END_WORDS) else 'refused'
    powered = t_send if powered_up(first) else None   # in the answer: it came at the earliest with the command
    w = outcome(X.watch(first))                       # raises Dead on 你死了
    if w is not None:
        return w
    t0 = time.time()
    while time.time() - t0 < NONE_AFTER:
        got = [clean(x) for x in X.EV.drain(0.1, LISTEN)]
        lines += got
        if powered is None and powered_up(got):
            powered = X.EV.last                       # when this text came in: his line, or at most LISTEN s after it
        w = outcome(X.watch(got))                     # raises Dead on 你死了
        if w is not None:
            return w
''')
    return s


def main(argv):
    dry = '--dry' in argv
    path = os.path.join(BOT, 'tx_duel.py')
    old = io.open(path, encoding='utf-8').read()
    new = patch(old)
    backup = os.path.join(BOT, 'backups', 'tx_duel.py.%s' % STAMP)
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
