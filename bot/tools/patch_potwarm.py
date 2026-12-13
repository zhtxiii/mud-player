#!/usr/bin/env python3
r"""patch_potwarm.py - 采药老者 stays on the list above the dodge power of a fresh copy (tx_run.py: pot_open, shuttle).

    cd bot && python3 -I tools/patch_potwarm.py [--dry]          (run once; --dry prints the diff and writes nothing)
    python3 -I tools/patch_potwarm.py bot --from backups/<older> [--dry]

Why (2026-12-12 16:40, E record 十八.qq (18) aa).  pot_open kept the old man on the list only while our bare attack
power (experience + the cube of the fists) was below 204,958 - the dodge power of a FRESH copy.  With the cube grown
to 7,317 that closes him for good at 195.6k experience, and the lessons with him - and the gate (tx_duel.py's model
without the shield) opens only at 205-210k with 封山剑法 at its cap: without him 封山剑法 would stay at 124 and the
gate would wait for 240-250k, about twenty hours more.

But his dodge power is not fixed.  combatd.c do_attack (7): a blow of ours that hits him hard (random(his max kee +
kee) < our damage - whatever our attack power is) gives him potential, and his reset() (every 400 .. 800 s) turns it
into apply/attack, apply/dodge and apply/damage alike, 3 of potential a point; query_skill() counts apply/dodge
(feature/skill.c), so his dodge power is (85 + apply/dodge)^3 / 3 - 7.4k more for every 3 of potential at his level.
That is what wears a copy out: his blows that land double every twenty minutes (a leg 1, then 14, 38, 142) until
two of three bouts are his.  So above 204.7k a fresh copy pays nothing AT FIRST: it begins to pay when its dodge
power has passed our attack power - after 9 of potential at 220k, 15 at 240k, 24 at 260k; by the model of his
powers on the fourth copy of 12-12 (763 blows of ours landed in 2.1 h, about 160 of his potential at its end) one
of five of ours hits hard, and 52 .. 56 % of ours land at first: two .. eight minutes of blows and a reset.  Never
watched yet: our attack power has always been below 204.7k at a copy's start; the first copy to warm up is
expected at 194.8 .. 195.6k experience (the patch is loaded at the session start after the sims).

What it changes in tx_run.py (no configuration key):
  * POT_AP_MAX = 260,000 after POT_PARTNER: pot_open keeps him on the list while experience + the cube of the fists
    is below it (was: his fresh dodge power - 2,000).  Up to there a fresh copy warms up in at most half an hour;
    the gate opens at about 225k.
  * shuttle(): two legs from him without a point of potential while our attack power is above his fresh dodge
    power - the copy did not grow past us: 'none' as before, and he counts as spent (pot_spent_t): pot_spent_min
    off, the room is made anew meanwhile.  Below 204.7k nothing changes.
  * the comments that said his dodge power was 203k / fixed (DEFAULT_CFG pot_exp_min, pot_open, POT_PARTNER).

Applied to tx_run.py as it stood on 2026-12-12 (md5 b6b48a9c573ca71e0a2e60bbcb71a561, the file of patch_potspent);
backup backups/tx_run.py.before-potwarm-20261212.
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
    # 1. the comment of pot_exp_min
    ('''                            # (model; 90 measured at 9k).  And it pays NOTHING once our bare attack
                            # power (experience + 2.3k) has passed his dodge power: 203k (pot_open
                            # looks at that too).  Until 2026-12-06 04:10 it was 80,000 - his least
''', '''                            # (model; 90 measured at 9k).  And a blow pays nothing while our bare
                            # attack power (experience + the cube of the fists: 2.3k on 12-06, 7.3k
                            # on 12-12) is above HIS dodge power - 205k for a fresh copy, more for one
                            # that has grown (patch_potwarm: POT_AP_MAX; pot_open looks at that).
                            # Until 2026-12-06 04:10 it was 80,000 - his least
'''),
    # 2. the new limit, with what the source and the copies of 12-12 showed
    ('''POT_PARTNER = dict(room='青石峪', id='old man', name='老者', dp=204958)
# followed this far and no further: rooms that load no NPC''', '''POT_PARTNER = dict(room='青石峪', id='old man', name='老者', dp=204958)
# ... and up to this bare attack power a FRESH copy is worth fighting although its first blows pay nothing
# (patch_potwarm, 2026-12-12): the dodge power of a copy that has gained 24 of potential, (85 + 8)^3 / 3 - 2,000.
# His dodge power is not fixed.  A blow of ours that hits him hard (random(his max kee + kee) < our damage,
# whatever our attack power is: do_attack (7)) gives him potential, and his reset() turns it into apply/attack,
# apply/dodge and apply/damage alike - 3 of potential a point of each, 7.4k of dodge power a point at his
# level 85 (query_skill counts apply/dodge: feature/skill.c).  That is what wears a copy out: his blows that
# land double every twenty minutes (a leg 1, then 14, 38, 142) until two of three bouts are his.  So once our
# attack power is above the 204.7k of a fresh copy the copy pays nothing at first, and begins to pay when
# its dodge power has passed us: 9 of potential (3 points) at 220k, 15 at 240k, 24 at 260k - by the model of
# his powers on the fourth copy of 12-12 (763 blows of ours landed in 2.1 h, about 160 of his potential at
# the end) one of five of ours hits hard: 45 .. 120 of our blows that land, two .. eight minutes and a
# reset (400 .. 800 s).  Never watched yet (12-12): our attack power has always been below 204.7k at a copy's start.
POT_AP_MAX = 260000
# followed this far and no further: rooms that load no NPC'''),
    # 3. pot_open
    ('''    pot_spent_min hours after he was found spent - and only while our bare attack power is still
    below his dodge power, for a blow of ours pays only then (combatd.c do_attack: ap < dp)."""
    t = time.time()
    return st['exp'][0] >= c['pot_exp_min'] and lv(sk, 'sword') < c['pot_sword_stop'] \\
        and st['exp'][0] + bare_ap(sk) < POT_PARTNER['dp'] - 2000 \\
''', '''    pot_spent_min hours after he was found spent - and only while our bare attack power is below
    POT_AP_MAX: a blow of ours pays only while it is below his dodge power (combatd.c do_attack:
    ap < dp), and above the 204.7k of a fresh copy the copy has to grow past us first (POT_AP_MAX;
    patch_potwarm)."""
    t = time.time()
    return st['exp'][0] >= c['pot_exp_min'] and lv(sk, 'sword') < c['pot_sword_stop'] \\
        and st['exp'][0] + bare_ap(sk) < POT_AP_MAX \\
'''),
    # 4. two legs without potential from a copy above its fresh dodge power: spent
    ('''        else:
            blind += 1
            if blind >= 2:                        # two legs without potential: over for now
                result = 'none'
                break
''', '''        else:
            blind += 1
            if blind >= 2:                        # two legs without potential: over for now
                result = 'none'
                if kind == 'pot' and exp0 + bare_ap(sk) >= POT_PARTNER['dp']:
                    # (patch_potwarm) above the dodge power of a fresh copy: two stretches and not a
                    # point of potential - this copy did not grow past us.  Spent, as a worn one is:
                    # pot_spent_min off, the room is made anew meanwhile, the next copy gets its two.
                    R['pot_spent_t'] = time.time()
                break
'''),
]

for old, new in EDITS:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

if DRY:
    import difflib
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    old_text = io.open(PATH, encoding='utf-8').read()
    sys.stdout.writelines(difflib.unified_diff(old_text.splitlines(True), s.splitlines(True), 'tx_run.py', 'tx_run.py (patch_potwarm)', n=1))
    raise SystemExit(0)

with io.open(PATH + '.potwarm.tmp', 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH + '.potwarm.tmp', doraise=True)
os.replace(PATH + '.potwarm.tmp', PATH)          # whole at once: a session that starts now gets the old or the new
print('patched tx_run.py (%d -> %d); it compiles' % (n0, len(s)))
