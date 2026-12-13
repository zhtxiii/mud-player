#!/usr/bin/env python3
r"""patch_shield1.py - the 牛皮盾 (leather shield) for 顾星尘: bought and put on once at the start of a session,
then carried like the boots and the helmet (gear_up, salvage).

    python3 -I bot/tools/patch_shield1.py [bot directory]          (run once; --dry prints the diff and writes nothing)
    python3 -I bot/tools/patch_shield1.py bot --from backups/tx_run.py.before-shield1-20261211 [--dry]
        ... the same from the backup's text (to apply the patch again in its final form)

Why (2026-12-11, the duel lab, E record 十八.qq (18) o).  The shield is sold by 万晓生 of 京师武器店, the shop of
the helmet (`buy leather shield from weaponor`, 340 wen).  What it is (obj/weapon/shield.c, std/armor/shield.c):
armor 5, weight 7000, and by the armor base's setup() apply/dodge -weight/3000 = -2; armor_prop/defense 3.
combatd.c skill_power() adds apply/defense to the level of every defensive power, so in a fight the shield is:
apply/armor 46 -> 51, 轻功 17 -> 18 (15 as query_skill reads it, + 3), 招架 171 -> 174 - all three read by the
wizard helper in the lab (08:45: dodge 15, defense 3, armor 51, the bamboo sword wielded beside it; a one-handed
sword takes the other hand, feature/equip.c).  The corrected model with these three: a bout won 0.634 -> 0.640,
deadly 0.062 -> 0.053, won of the decided 0.912 -> 0.923 (tools/duel_model2.py).  A death costs every skill a
level (feature/skill.c skill_death_penalty) and duel_pause_hours of training, so it is worth having - and it
costs no training time.

What it changes in tx_run.py:
  * WORN has the shield (5): R['armor'] is 51 with it on.  Every test of the armor is `< PREY_ARMOR` (46), so
    nothing of the prey fights changes; the duel model keeps counting duel_armor (46): the shield is not in
    it - the gate opens as it would without the shield, what the shield adds is not spent on going earlier.
  * gear_up takes a shield up from the floor of the hall (a logout drops it there, as the boots) and puts it on;
    SALVAGE brings it back from a corpse and puts it on again.
  * shield_trip(): what is carried is only put on; otherwise bought and put on.  can_afford (feature/finance.c)
    wants the coins themselves for the wen of a price (顾星尘 had 12 coins and the shield costs 340): when they
    are not enough, one silver is changed at the bank (std/room/bank.c convert, any direction).
  * The main loop asks for the trip once at the start of a session, when the armor is whole and the shield is
    not on; a trip that did not get it is not asked for again for six hours (R['shield_after']).
  * Configuration key `shield` (hot), False by default: nothing changes until it is set.

Applied to tx_run.py as it stood on 2026-12-11 08:55 (md5 daf06ff3e6eb6744cd70f98fa9a51bb6, the file of
patch_death2); backup backups/tx_run.py.before-shield1-20261211.  Checked by tools/test_shield_sim.py and by the
lab (tools/duel_lab.py run ... --shield runs this very shield_trip(), gear_up() and salvage()).
"""
import io
import os
import py_compile
import sys

BOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
DRY = '--dry' in sys.argv
PATH = os.path.join(BOT, 'tx_run.py')
# --from <file>: the text to patch is read there (the backup of before the patch) - to apply the patch again
# in its final form while tx_run.py already carries an earlier form of it
SRC = PATH
if '--from' in sys.argv:
    SRC = sys.argv.pop(sys.argv.index('--from') + 1)
    sys.argv.remove('--from')
s = io.open(SRC if os.path.isabs(SRC) else os.path.join(BOT, SRC), encoding='utf-8').read()
n0 = len(s)

EDITS = [
    # 1. the configuration
    ('''    duel_pause_hours=6,      # training again after a death in the hall before the next visit
''', '''    duel_pause_hours=6,      # training again after a death in the hall before the next visit
    shield=False,            # hot (patch_shield1, 2026-12-11): the 牛皮盾 (leather shield, 340 wen at 京师武器店;
                             # armor 5, apply/defense 3, apply/dodge -2) - bought and put on once at the start of a
                             # session (shield_trip), taken up and put on again by gear_up and salvage like the boots
                             # and the helmet.  The duel model keeps counting duel_armor (46): the shield is not in it
'''),
    # 2. the book-keeping
    ('''         bag_bouts=0, bag_landed=0, bag_lost={}, armor=1, prey_fights=0, prey_left=0, prey_lost={})
''', '''         bag_bouts=0, bag_landed=0, bag_lost={}, armor=1, prey_fights=0, prey_left=0, prey_lost={},
         shield_after=0.0)     # (patch_shield1) when a shield trip may be asked for again
'''),
    ('''    for k in ('duel_after', 'duel_progress_t', 'exercise_end', 'pot_end_t', 'pot_spent_t'):   # moments of the book-keeping
''', '''    for k in ('duel_after', 'duel_progress_t', 'exercise_end', 'pot_end_t', 'pot_spent_t',   # moments of the book-keeping
              'shield_after'):
'''),
    # 3. what a worn shield is
    ('''WORN = (('战靴', 15), ('战盔', 30))        # armor_prop/armor of each, as the duel model counts it (R['armor'])
''', '''WORN = (('战靴', 15), ('战盔', 30), ('牛皮盾', 5))   # armor_prop/armor of each, as the duel model counts it (R['armor']);
                                                     # the 牛皮盾 since patch_shield1 (2026-12-11)
SHIELD = ('京师武器店', 'weaponor', 'leather shield', 'shield', '牛皮盾', 340)   # as a line of ARMOR: the shop, the
                                                     # seller, what `buy` is given, the id `wear` is given, the name
                                                     # the inventory lists, the price in wen
SHIELD_ARMOR = 51                                     # R['armor'] with the shield on (PREY_ARMOR and its 5)
'''),
    # 4. gear_up: taken up from the floor of the hall, put on
    ('''                     ('get dumpling', '包子'), ('get boots', '战靴'), ('get armor', '战盔'),
                     ('get jade', '玉佩')):            # the jade since the last logout (patch_cycle10)
        for _ in range(min(6, t.count(key))):
            ask(p, cmd, 0.15, 0.8)
    have = carried(p)
    for name, cmd in (('战靴', 'wear boots'), ('战盔', 'wear armor')):     # the armor lies here since the last logout
        if any(name in l and not l.strip().startswith('□') for l in have.splitlines()):
            ask(p, cmd, 0.3, 1.0)
''', '''                     ('get dumpling', '包子'), ('get boots', '战靴'), ('get armor', '战盔'),
                     ('get shield', '牛皮盾'),          # the shield since the last logout (patch_shield1)
                     ('get jade', '玉佩')):            # the jade since the last logout (patch_cycle10)
        for _ in range(min(6, t.count(key))):
            ask(p, cmd, 0.15, 0.8)
    have = carried(p)
    for name, cmd in (('战靴', 'wear boots'), ('战盔', 'wear armor'), ('牛皮盾', 'wear shield')):   # the armor lies here since the last logout
        if any(name in l and not l.strip().startswith('□') for l in have.splitlines()):
            ask(p, cmd, 0.3, 1.0)
'''),
    ('''    # what the duel model may count on: the cloth (armor 1) and what is worn of the boots (15)
    # and the helmet (30) - read here, where the listing is at hand; death sets it back to 1
''', '''    # what the duel model may count on: the cloth (armor 1) and what is worn of the boots (15),
    # the helmet (30) and the shield (5, patch_shield1) - read here, where the listing is at hand; death
    # sets it back to 1
'''),
    # 5. salvage: out of the corpse, on again
    ('''SALVAGE = (('sword', 'Bamboo sword'), ('dagger', 'Dagger'), ('wineskin', 'Wineskin'), ('cloth', '布衣'),
            ('boots', '战靴'), ('armor', '战盔'), ('gold', 'Gold'), ('silver', 'Silver'), ('coin', 'Coin'),
            ('dumpling', '包子'))   # (the id it is got by, what the inventory lists): what has to come back from a corpse
''', '''SALVAGE = (('sword', 'Bamboo sword'), ('dagger', 'Dagger'), ('wineskin', 'Wineskin'), ('cloth', '布衣'),
            ('boots', '战靴'), ('armor', '战盔'), ('shield', '牛皮盾'),     # the shield since patch_shield1
            ('gold', 'Gold'), ('silver', 'Silver'), ('coin', 'Coin'),
            ('dumpling', '包子'))   # (the id it is got by, what the inventory lists): what has to come back from a corpse
'''),
    ('''def salvage(p, where, carried_before, out):
''', '''def salvage(p, where, carried_before, out, shield=None):
'''),
    ('''    everything in SALVAGE.  Then the cloth, the boots and the helmet are put on again and
''', '''    everything in SALVAGE.  Then the cloth, the boots, the helmet and the shield (patch_shield1) are put on again and
'''),
    ('''    everything in SALVAGE.  Then the cloth, the boots, the helmet and the shield (patch_shield1) are put on again and
    R['armor'] read from the listing.  True when all of it is back.
''', '''    everything in SALVAGE.  Then the cloth, the boots, the helmet and the shield (patch_shield1) are put on again and
    R['armor'] read from the listing.  True when all of it is back.  `shield` (patch_shield1): the shield was worn
    when we died - asked for too when the listing before the fight is not known (None: everything we ever carry,
    but not a shield that was never had).
'''),
    ('''    need = [key for _cmd, key in SALVAGE if carried_before is None or key in carried_before]
''', '''    need = []
    for _cmd, key in SALVAGE:
        if carried_before is None:                 # the listing before the fight is not known: everything we ever carry
            if _cmd == 'shield' and not shield:    # - the shield only when it was worn (after_death reads the armor
                continue                           #   before it is put back to 1)
        elif key not in carried_before:
            continue
        need.append(key)
'''),
    ('''    for name, cmd in (('布衣', 'wear cloth'), ('战靴', 'wear boots'), ('战盔', 'wear armor')):
''', '''    for name, cmd in (('布衣', 'wear cloth'), ('战靴', 'wear boots'), ('战盔', 'wear armor'), ('牛皮盾', 'wear shield')):
'''),
    ('''    R['armor'] = 1                   # what was worn came off with the corpse: read afresh by salvage
    salvage(p, where[0], where[1], out)
''', '''    had_shield = R['armor'] >= SHIELD_ARMOR   # (patch_shield1) before the armor is put back to 1: the shield was worn
    R['armor'] = 1                   # what was worn came off with the corpse: read afresh by salvage
    salvage(p, where[0], where[1], out, shield=had_shield)
'''),
    # 6. the trip, and the main loop's call of it
    ('''    return 'done' if len(bought) == len(ARMOR) else ('part' if bought else 'lost')


# ---- quests ------------------------------------------------------------------------------------------
''', '''    return 'done' if len(bought) == len(ARMOR) else ('part' if bought else 'lost')


def shield_due(c, t_end):
    \"\"\"Whether the main loop asks for the shield trip at the start of a session (patch_shield1, 2026-12-11):
    switched on (shield), the armor whole, the shield not on, more than half an hour of the session left,
    and no trip that failed in the last six hours (R['shield_after']).\"\"\"
    return bool(c['shield'] and PREY_ARMOR <= R['armor'] < SHIELD_ARMOR and t_end - time.time() > 1800
                and time.time() >= R.get('shield_after', 0))


def shield_trip(p, sk, st, c, out, deadline):
    \"\"\"The 牛皮盾 (patch_shield1, 2026-12-11): worn already - nothing; carried and not on - put on; otherwise
    bought at 京师武器店 (340 wen: the shop of the helmet), put on, and we walk home.  A price is paid in
    the coins there are for its wen (feature/finance.c can_afford: the silver and the coins together for
    the part under a gold, the coins alone for the part under a silver) - when they are not enough, one
    silver is changed into coins at the bank (std/room/bank.c convert, any direction).  Returns 'worn',
    'done', 'poor' (the purse holds less than the price), 'lost' (no way), 'part' (not bought, or not put
    on), 'stop'.\"\"\"
    for a, d, b in CHAIN:
        p.world.setdefault(a, {})[d] = b
        p.world.setdefault(b, {})[d] = a
    room, seller, item, wear_id, name, price = SHIELD
    have_text = ANSI.sub('', carried(p)).splitlines()
    if any(name in l and l.strip().startswith('□') for l in have_text):
        return 'worn'
    if any(name in l for l in have_text):             # carried and not on: gear_up and salvage put it on - this is
        r = ask(p, 'wear %s' % wear_id, 0.3, 1.5)      # for when that did not take
        on = any(name in l and l.strip().startswith('□') for l in ANSI.sub('', carried(p)).splitlines())
        log('shield trip: the %s carried put on again (%s)' % (name, ANSI.sub('', r).strip()[-40:]))
        return 'worn' if on else 'part'
    st = upkeep(p, st, c, HALL)
    have = money(p)
    log('shield trip: money %s' % have)
    if have['gold'] * 10000 + have['silver'] * 100 + have['coin'] < price:
        event('gear', 'shield trip: not enough money (%s)' % have)
        return 'poor'
    if have['coin'] < price % 100 or have['silver'] * 100 + have['coin'] < price:
        if not go_to(p, BANK):
            log('shield trip: no way to %s (in %s)' % (BANK, p.room()))
            return 'lost'
        if have['silver'] < 1:
            ask(p, 'convert 1 gold to silver', 0.3, 1.5)
        ask(p, 'convert 1 silver to coin', 0.3, 1.5)
        log('shield trip: coins changed at the bank; now %s' % money(p))
    if stopped() or time.time() > deadline:
        return 'stop'
    if not go_to(p, room, allow=GATES):
        log('shield trip: no way to %s (in %s)' % (room, p.room()))
        return 'lost'
    r = ask(p, 'buy %s from %s' % (item, seller), 0.4, 2.0)
    out.extend(['> buy %s from %s' % (item, seller), ANSI.sub('', r).strip()])
    if '买下' not in r:
        log('shield trip: %s -> %r' % (item, r.strip()[-70:]))
        go_to(p, HALL, allow=GATES)
        return 'part'
    r = ask(p, 'wear %s' % wear_id, 0.3, 1.5)
    on = any(name in l and l.strip().startswith('□') for l in ANSI.sub('', carried(p)).splitlines())
    log('shield trip: bought and put on the %s (%s)' % (name, ANSI.sub('', r).strip()[-40:]))
    go_to(p, HALL, allow=GATES)
    have = money(p)
    event('gear', 'shield trip: bought and put on the %s; money left %s; in %s' % (name, have, p.room()))
    return 'done' if on else 'part'


def shield_at_start(p, sk, st, c, out, t_end):
    \"\"\"The main loop at the start of a session (patch_shield1): the shield trip when shield_due() says so.
    A fault of this code does not end the session (it goes on without the shield), a trip that did not get
    the shield is not asked for again for six hours, and what is worn is read anew whatever came of it.
    The figures after it.\"\"\"
    if not shield_due(c, t_end):
        return st, sk
    try:
        r = shield_trip(p, sk, st, c, out, time.time() + 1200)
    except (ConnectionError, Dead):
        raise
    except Exception:
        log('shield trip: %s' % traceback.format_exc().replace('\\n', ' | '))
        r = 'lost'
    R['armor'] = 1 + sum(pts for name, pts in WORN if any(
        name in l and l.strip().startswith('□') for l in carried(p).splitlines()))
    if r not in ('done', 'worn'):
        R['shield_after'] = time.time() + 6 * 3600
    log('shield trip at the session start: %r; armor %d; in %s' % (r, R['armor'], p.room()))
    save_state()
    return T.sync(p), skills(p)


# ---- quests ------------------------------------------------------------------------------------------
'''),
    # 7. the main loop: once at the start of a session
    ('''            log('armor trip at the session start: %r; armor %d; in %s' % (r, R['armor'], p.room()))
            save_state()
            st = T.sync(p)
            sk = skills(p)
        while time.time() < t_end and not stopped():
''', '''            log('armor trip at the session start: %r; armor %d; in %s' % (r, R['armor'], p.room()))
            save_state()
            st = T.sync(p)
            sk = skills(p)
        st, sk = shield_at_start(p, sk, st, c, out, t_end)   # the 牛皮盾 once a session (patch_shield1, 2026-12-11)
        while time.time() < t_end and not stopped():
'''),
]

for old, new in EDITS:
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)

if DRY:
    import difflib
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    old_text = io.open(PATH, encoding='utf-8').read()
    sys.stdout.writelines(difflib.unified_diff(old_text.splitlines(True), s.splitlines(True), 'tx_run.py', 'tx_run.py (patch_shield1)', n=1))
    raise SystemExit(0)

with io.open(PATH + '.shield1.tmp', 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH + '.shield1.tmp', doraise=True)
os.replace(PATH + '.shield1.tmp', PATH)          # whole at once: a session that starts now gets the old or the new
print('patched tx_run.py (%d -> %d); it compiles' % (n0, len(s)))
