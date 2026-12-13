#!/usr/bin/env python3
r"""patch_death1.py - tx_run.py / tx_duel.py: what a death leaves is taken back from the corpse.

    python3 -X utf8 bot/tools/patch_death1.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_death1.py           # writes bot/tx_run.py and bot/tx_duel.py (backups first)

Why (2026-12-10 16:00, E record 十八.qq (16)).  after_death() - never run live, deaths being 0 since the
migration - waited for the ghost, set armor to 1 and walked home.  But feature/damage.c die() puts
everything we carried into a corpse and the corpse into the room we fell in: the sword, the dagger,
the water bag, the buns, the helmet and the boots - and the purse, with which buns and armor are
bought.  Nothing took it back, so one death in the hall of 水烟阁 would have left the loop without
sword, water and money until somebody looked.

The rules, from the source:
  * obj/corpse.c: the corpse is a corpse for 120 s, then rots (still "corpse"), is a skeleton
    ("skeleton") from 240 s, and at 300 s it is gone with whatever is left in it;
  * feature/move.c move(): what is equipped is taken off first, and feature/equip.c unequip()
    needs an owner that is a character - the corpse is one only while it is not rotten
    (is_character(): decayed < 1).  So what the corpse wears must be taken within two minutes,
    and salvage() runs before the snapshot;
  * the dead come back in 城隍庙 (REVIVE_ROOM) with kee 1, eff full (reincarnate), led by 白无常 in
    25 s (d/death/npc/wgargoyle.c); 18 steps from the hall of 水烟阁;
  * cmds/std/get.c: `get all from corpse` takes everything not no_get; `get <id>` from the floor.

So: DIED_IN - (room, the listing before the fight), kept by tx_duel.visit() and prey_fight();
after_death() calls the new salvage() as soon as the body is back: walk there, `get all from
corpse` (the skeleton when the corpse is gone), what is still missing picked up from the floor by
name, once, and logged when it is not there; then the cloth, the boots and the helmet put on
again and R['armor'] read from the listing.  `--test salvage` walks it without a death: the
dagger is left on the floor of the hall and brought back from 城隍庙.

On top of tx_run.py of 2026-12-10 12:58 (5351bc43, cycle10e) and tx_duel.py of 15:02 (fcd93cfc,
duel1).  Tested by tools/test_death_sim.py.  Every replacement asserts that its old text is in
the file exactly once; a failed assert leaves both files untouched (all is done in memory first).
"""
import difflib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
STAMP = 'before-death1-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


def patch_run(s):
    # 1. where the fight is that is on
    s = sub1(s, r'''class Dead(Exception):
    """The game declared the character dead (你死了)."""
''', r'''class Dead(Exception):
    """The game declared the character dead (你死了)."""


DIED_IN = [None]           # (room, inventory listing before the fight) of the fight that is on - tx_duel.visit,
                          # prey_fight; cleared at the top of a turn of the loop.  A death leaves all we carried
                          # in a corpse in that room (after_death -> salvage)
''')
    # 2. the prey: where a death would leave us
    s = sub1(s, r'''    was = p.rushing
    p.rushing = True                 # the prey attacks to kill by design: "想杀死你" must not raise Danger
''', r'''    was = p.rushing
    p.rushing = True                 # the prey attacks to kill by design: "想杀死你" must not raise Danger
    DIED_IN[0] = (pt['room'], carried(p))     # where a death would leave all we carry (after_death, patch_death1)
''')
    # 3. after_death(): the salvage
    s = sub1(s, r'''def after_death(p, out):
    """What death leaves: the ghost is led back by 白无常 within half a minute (d/death),
    the mappings are gone, exp -10 %, each skill a level.  Recorded, then on."""
    R['deaths'] += 1
    event('death', '顾星尘 died')
    for _ in range(30):
        time.sleep(5)
        st = hp(p)
        if st['kee'][0] > 2:
            break
    try:
        snapshot(p.c, 'R-death%d' % R['deaths'], '死亡：经验 %s' % st.get('exp', '?'), phase='train')
    except Exception as e:
        log('after_death: snapshot %r' % (e,))
    T.S['stance'] = T.S['sword_mapped'] = T.S['parry_mapped'] = T.S['fist_mapped'] = None
    read_force_map(p)
    R['armor'] = 1                   # what was worn lies in the corpse where we fell
    go_to(p, HALL)
    save_state()
''', r'''SALVAGE = (('sword', 'Bamboo sword'), ('dagger', 'Dagger'), ('wineskin', 'Wineskin'), ('cloth', '布衣'),
            ('boots', '战靴'), ('armor', '战盔'), ('gold', 'Gold'), ('silver', 'Silver'), ('coin', 'Coin'),
            ('dumpling', '包子'))   # (the id it is got by, what the inventory lists): what has to come back from a corpse


def salvage(p, where, carried_before, out):
    """After a death: everything we carried lies in the corpse in the room we fell in (feature/
    damage.c die: CHAR_D->make_corpse puts the whole inventory into the corpse, the corpse into
    the room), and the loop needs it: the sword, the dagger, the water bag, the buns, the money
    the buns and the armor are bought with.  obj/corpse.c: a corpse for two minutes, a skeleton
    for one more, then it is gone.  What it wears comes off only while it is an unrotten corpse
    (feature/equip.c unequip: its owner must be a character) - later it is lost whatever is
    done, which is why this runs before anything else is recorded.  So: back to the room and
    everything taken out of the corpse (of the skeleton when the corpse is gone); what is still
    missing after that is picked up from the floor by name, once, and logged when it is not
    there.  `carried_before` (the listing before the fight) says what has to come back; None:
    everything in SALVAGE.  Then the cloth, the boots and the helmet are put on again and
    R['armor'] read from the listing.  True when all of it is back.
    (patch_death1, 2026-12-10: the character has not died since the migration - run by
    tools/test_death_sim.py and by `--test salvage` only.)"""
    if not where:
        log('salvage: the room of the death is not known - what we carried stays with the corpse')
        return False
    if p.room() != where and not go_to(p, where):
        log('salvage: cannot reach %s (in %s)' % (where, p.room()))
        return False
    need = [key for _cmd, key in SALVAGE if carried_before is None or key in carried_before]
    for attempt in range(4):
        r = ask(p, 'get all from corpse', 0.4, 2.0)      # the id "corpse" stays while the corpse rots
        out.extend(['', '> get all from corpse', r.strip()])
        if '你找不到' in r:
            r = ask(p, 'get all from skeleton', 0.4, 2.0)
            out.extend(['', '> get all from skeleton', r.strip()])
        have = carried(p)
        miss = [key for key in need if key not in have]
        if not miss or '还没有完成' not in r or attempt == 3:
            break
        time.sleep(3)                                    # busy ("你上一个动作还没有完成"): nothing was taken, ask again
    if miss:
        # no corpse any more (obj/corpse.c: five minutes), or held fast by a rotten one: the floor by name, once
        for cmd, key in SALVAGE:
            if key in miss:
                r = ask(p, 'get %s' % cmd, 0.3, 1.2)
                out.extend(['', '> get %s' % cmd, r.strip()])
        have = carried(p)
        miss = [key for key in need if key not in have]
        if miss:
            log('salvage: not to be had in %s: %s' % (where, miss))
    for name, cmd in (('布衣', 'wear cloth'), ('战靴', 'wear boots'), ('战盔', 'wear armor')):
        if any(name in l and not l.strip().startswith('□') for l in have.splitlines()):
            ask(p, cmd, 0.3, 1.0)
    have = carried(p)
    # the cloth is the 1 the duel model counts, the boots and the helmet the rest (as gear_up reads it)
    R['armor'] = sum(pts for name, pts in (('布衣', 1),) + WORN
                     if any(name in l and l.strip().startswith('□') for l in have.splitlines()))
    left = [key for key in need if key not in have]
    text = 'all of it back' if not left else 'missing %s' % left
    log('salvage: %s in %s; armor %d' % (text, where, R['armor']))
    event('salvage', '%s: %s; armor %d' % (where, text, R['armor']))
    return not left


def after_death(p, out):
    """What death leaves: the ghost is led back by 白无常 within half a minute (d/death),
    the mappings are gone, exp -10 %, each skill a level.  Everything we carried lies in the
    corpse where we fell: taken back first (salvage, patch_death1).  Recorded, then on."""
    R['deaths'] += 1
    # the record of the fight that was on - trusted only where it was made, else the room of the last walk
    where = DIED_IN[0] if DIED_IN[0] and p.cur in (None, DIED_IN[0][0]) else (p.cur, None)
    DIED_IN[0] = None
    event('death', '顾星尘 died in %s' % (where[0],))
    for _ in range(100):               # 白无常 takes 25 s; then one heal_up tick (5 .. 14 s) - the corpse
        time.sleep(3)                  # that wears our helmet and boots is only a character for two minutes
        st = hp(p)
        if st['kee'][0] > 2:
            break
    T.S['stance'] = T.S['sword_mapped'] = T.S['parry_mapped'] = T.S['fist_mapped'] = None
    R['armor'] = 1                   # what was worn came off with the corpse: read afresh by salvage
    salvage(p, where[0], where[1], out)
    go_to(p, HALL)
    try:
        snapshot(p.c, 'R-death%d' % R['deaths'], '死亡：经验 %s' % st.get('exp', '?'), phase='train')
    except Exception as e:
        log('after_death: snapshot %r' % (e,))
    read_force_map(p)
    save_state()
''')
    # 4. the main loop: no fight is on at the top of a turn
    s = sub1(s, r'''        while time.time() < t_end and not stopped():
            c = cfg()
            if not p.alive():
                raise ConnectionError('closed')
''', r'''        while time.time() < t_end and not stopped():
            c = cfg()
            DIED_IN[0] = None               # no fight is on at the top of a turn; one that is taken up records its room anew
            if not p.alive():
                raise ConnectionError('closed')
''')
    # 5. `--test salvage`
    s = sub1(s, r'''        if test == 'pot':                           # `--test pot 6`: bare-handed with the old man
''', r'''        if test == 'salvage':                         # the way back from the dead, without a death
            import tx_duel
            # the dagger is left on the floor of the hall of 水烟阁; from 城隍庙, where the dead come
            # back, salvage() fetches it as it would once no corpse is left (the floor, by name)
            T.bare_stance(p)
            before = None
            if go_to(p, tx_duel.HALL):
                before = carried(p)                   # the listing before the "fight"
                log('salvage test: the dagger left in the hall: %r' % ask(p, 'drop dagger', 0.3, 1.5).strip()[-60:])
            if not go_to(p, '城隍庙'):
                log('salvage test: cannot reach 城隍庙 (in %s)' % p.room())
            r = salvage(p, tx_duel.HALL, before, out)
            if 'Dagger' in (before or '') and 'Dagger' not in carried(p) and go_to(p, tx_duel.HALL):
                ask(p, 'get dagger', 0.3, 1.5)        # the test failed: the dagger must not stay here
            log('salvage test: %r; armor %r; in %s' % (r, R.get('armor'), p.room()))
            go_to(p, HALL)
            log('salvage test: home in %s; gear %s' % (p.room(), [
                l.strip() for l in carried(p).splitlines() if l.strip() and l.strip() != '>']))
            return 0
        if test == 'pot':                           # `--test pot 6`: bare-handed with the old man
''')
    return s


def patch_duel(s):
    return sub1(s, r'''            if n == 0:
                snapshot(p.c, 'D%d' % st['exp'][0], '挑战於兰天武之前：经验 %d' % st['exp'][0],
''', r'''            if n == 0:
                X.DIED_IN[0] = (HALL, X.carried(p))      # where a death would leave all we carry (X.after_death)
                snapshot(p.c, 'D%d' % st['exp'][0], '挑战於兰天武之前：经验 %d' % st['exp'][0],
''')


def main(argv):
    dry = '--dry' in argv
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    jobs = (('tx_run.py', patch_run), ('tx_duel.py', patch_duel))
    done = []
    for name, patch in jobs:
        path = os.path.join(BOT, name)
        old = io.open(path, encoding='utf-8').read()
        new = patch(old)
        backup = os.path.join(BOT, 'backups', '%s.%s' % (name, STAMP))
        done.append((path, old, new, backup))
    for path, old, new, backup in done:
        if dry:
            sys.stdout.writelines(difflib.unified_diff(old.splitlines(True), new.splitlines(True), path, path + ' (patched)', n=1))
    if dry:
        return 0
    for path, old, new, backup in done:
        assert os.path.exists(backup) is False or io.open(backup, encoding='utf-8').read() == old, 'the backup is not this version'
    for path, old, new, backup in done:
        if not os.path.exists(backup):
            shutil.copy2(path, backup)
        io.open(path, 'w', encoding='utf-8').write(new)
        print('patched %s (%d -> %d lines); backup %s' % (path, old.count('\n'), new.count('\n'), backup))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
