#!/usr/bin/env python3
r"""patch_potspent.py - 采药老者 counts as SPENT when the body fled from him and he had landed more blows than we
did, and when a stretch of five minutes or more brought less than five of potential a minute with him landing as
often as we do (tx_run.py, pot_fight).

    python3 -I bot/tools/patch_potspent.py [bot directory]          (run once; --dry prints the diff and writes nothing)
    python3 -I bot/tools/patch_potspent.py bot --from backups/tx_run.py.before-potspent-20261212 [--dry]

Why (2026-12-12 07:17, E record 十八.qq (18) t).  The old man was opened at 132k experience at 04:36 and the
shuttle turned him against the hall's lessons.  A copy of him wears out: his reset() turns the potential our
landed blows give him into apply/attack, apply/dodge and apply/damage alike, so from hour to hour our blows land
less often (2,000 an hour at the start, 385 after two hours) and his land more (1 a stretch, then 14, 38, 142),
until our body runs from the fight (env/wimpy 25 %).  pot_fight knew only one sign of "spent" - his landed blows
>= 2 x ours over >= 30 bouts, on a stretch that ran to its time - and 'fled' ended a stretch with 'time' and
nothing else.  So at 07:17:34 and 07:17:41 (and again 07:35:19, 07:35:24 after the next spar block) the body
fled, no 'spent' was recorded, and the shuttle came back to him after every spar block: two beaten legs, then
'none', for as long as the room is not rebuilt - which it never is while we keep coming.  It cost nothing but
time (his damage is a few points a blow: "let combat exp take effect" cuts it by two thirds while random(our
experience) > his), but a third of every block.

What it changes in tx_run.py (pot_fight only; no configuration key):
  * end(): 'down' / 'fled' with more of his landed blows than of ours (bouts - landed > landed) sets the result
    to 'spent' - and 'spent' keeps him off for pot_spent_min (60 min since 12-12: without a player for 20 .. 40
    minutes the room is made anew, and he with it).
  * pot_worn(): a stretch of >= 5 minutes that brought < 5 pot a minute while he landed at least as many blows
    as we did is 'spent' as well (07:01-07:14: 9.8 and 13 minutes for 48 and 49).  The legs of 12-12 04:51-07:35
    are gone through with it in tools/test_pot_sim.py: only the 13-minute one is worn.
  * the comment block above POT_PARTNER says what the sources and 12-12 showed (it had "his reset() saves it",
    "(unarmed + 10)^3 / 3" and "with what he has saved").

Applied to tx_run.py as it stood on 2026-12-12 07:36 (md5 fc5431720de6448b79f816e5584690bc, the file of
patch_shield1); backup backups/tx_run.py.before-potspent-20261212.
"""
import io
import os
import py_compile
import sys

BOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
DRY = '--dry' in sys.argv
PATH = os.path.join(BOT, 'tx_run.py')
SRC = PATH
if '--from' in sys.argv:
    SRC = sys.argv.pop(sys.argv.index('--from') + 1)
    sys.argv.remove('--from')
s = io.open(SRC if os.path.isabs(SRC) else os.path.join(BOT, SRC), encoding='utf-8').read()
n0 = len(s)

EDITS = [
    # 1. the comment block: what was wrong in it
    ('''#     with attack power / (attack power + 205k) - our attack power is the experience plus the fists
#     (unarmed and its art: about 25k more) - and is +1 experience, +1 potential (75 %) and +1 point
''', '''#     with attack power / (attack power + 205k) - our attack power is the experience plus the fists
#     ((基本拳脚 / 2 + 柳家拳法)^3 / 3: 2.3k on 12-06, 6.6k on 2026-12-12, a level more every 1,500 .. 2,000
#     paid blows) - and is +1 experience, +1 potential (75 %) and +1 point
'''),
    ('''#     His attack power is (unarmed + 10)^3 / 3 + experience: 10k after six minutes, 34k after half an
#     hour, 60k after an hour - and it never comes down (his reset() saves it).  Once it is above our
#     dodge power his blows end the bouts as well; then he is left alone until our experience has
#     passed his attack power again (pot_spent_min).
''', '''#     His attack power is (unarmed / 2 + 10 + apply/attack)^3 / 3 + experience, and his reset() (every
#     400 .. 800 s) turns the potential our landed blows give him (random(his max kee + kee) < our damage)
#     into apply/attack, apply/dodge and apply/damage alike: his dodge power grows as well, and a blow
#     of ours lands less and less often.  Measured 2026-12-12 04:50-07:35 at 133k experience: 2,000
#     landed an hour at the start, 385 after two hours; his landed blows a stretch 1, then 14, 38, 142;
#     about 900 of potential and 1,100 of experience in 2.2 hours from one copy.  Then our body ran
#     ('fled' twice), and that is 'spent' now (patch_potspent): he is left alone for pot_spent_min, and
#     the room, without a player for 20 .. 40 minutes, makes him anew - he has no save at all.
'''),
    ('''#     (feature/clean_up.c) and he is made anew - at home, with what he has saved - when we come
''', '''#     (feature/clean_up.c) and he is made anew - at home, as new - when we come
'''),
    # 2. the rule of a worn copy, as a function of the stretch's figures
    ('''

def pot_fight(p, sk, st, c, out, deadline):
''', '''

def pot_worn(mins, gain, lost, landed):
    """Whether a stretch showed this copy of 采药老者 to be worn out (patch_potspent, 2026-12-12): five minutes
    or more, less than five of potential a minute, and he landed at least as many blows as we did.  The legs
    of 12-12 04:51-07:35 through it: 3.0 min / +47 / 1 : 56, 6.9 / +48 / 3 : 74, 9.8 / +48 / 38 : 71 are not,
    13.0 / +49 / 142 : 75 is - and after that one the body fled twice."""
    return mins >= 5 and lost >= landed and gain < 5.0 * mins


def pot_fight(p, sk, st, c, out, deadline):
'''),
    # 3. the body fled or fell: spent when he had landed more than we had
    ('''        nonlocal active, bouts, landed
        if w in ('down', 'fled'):
            log('pot: %s' % w)
            return True
''', '''        nonlocal active, bouts, landed, result
        if w in ('down', 'fled'):
            log('pot: %s' % w)
            if bouts - landed > landed:              # he landed more than we did: this one is too strong for
                result = 'spent'                     # us now (patch_potspent: 07:17 and 07:35 on 12-12)
            return True
'''),
    # 4. the worn copy
    ('''    lost = bouts - landed
    if result == 'time' and bouts >= 30 and lost >= 2 * landed:
        result = 'spent'
''', '''    lost = bouts - landed
    if result == 'time' and bouts >= 30 and lost >= 2 * landed:
        result = 'spent'
    if result != 'spent' and pot_worn(mins, st['pot'][0] - pot0, lost, landed):
        result = 'spent'
'''),
]

for old, new in EDITS:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

if DRY:
    import difflib
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    old_text = io.open(PATH, encoding='utf-8').read()
    sys.stdout.writelines(difflib.unified_diff(old_text.splitlines(True), s.splitlines(True), 'tx_run.py', 'tx_run.py (patch_potspent)', n=1))
    raise SystemExit(0)

with io.open(PATH + '.potspent.tmp', 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH + '.potspent.tmp', doraise=True)
os.replace(PATH + '.potspent.tmp', PATH)          # whole at once: a session that starts now gets the old or the new
print('patched tx_run.py (%d -> %d); it compiles' % (n0, len(s)))
