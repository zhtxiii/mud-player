#!/usr/bin/env python3
r"""patch_cycle10.py - 读书识字, the jade of 青石村 and `study` (2026-12-10 10:30).

    python3 -X utf8 bot/tools/patch_cycle10.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_cycle10.py           # writes bot/tx_run.py (a backup first)

Why (E record 十八.qq): the cap of the inner strength's maximum is (基本内功 + (基本内功/2 + 封山内功)/5) x 10
(cmds/std/exercise.c) - 360 with the base skill at 26, 520 at 40 - and a quarter of that maximum is the
effective kee, which is what decides whether a blow of 於兰天武 kills.  The master teaches a betrayer the
base skill only to 20 and it grows by itself no faster than a level in eighteen hours.  青石村's 玉佩 teaches
it by `study` up to 40: 21 sen a study for 读书识字/5 + 1 points (cmds/std/study.c), about 80 studies an hour
out of the sen's own recovery - in the waits, beside everything else.  读书识字 comes from 魏无极 of
雪亭镇书院 for five silver once (d/snow/npc/teacher.c): 11 gin and 1 potential a lesson, 40 about 350
lessons, 45 about 480.  With the base skill at 40 the model reads 0.913 at 150k experience instead of at
230k (tx_duel.py, his inner strength 4000).

What is added, all of it off until the hot keys say so (literate_goal 0, jade false):
  * literacy_due / literacy_visit: the lessons of 魏无极 down to literate_gin of the gin bar, then back to
    the hall.  In the shuttle's hall leg they come before the hall's lessons (the bar's rest is the sword
    art's as before); in the main loop they come before lesson_due (the prey phase).  The fee is paid at the
    first refusal (learn.c: recognize_apprentice; give.c takes an amount of the coin pile).
  * jade_due / jade_quest / have_jade: the three marks that are not saved (村长 -> wine to the drunk ->
    沈万年), made again in every session; gear_up picks the jade up from the hall floor after a logout.
    The jar of 女儿红 lies in 晚月庄膳房2.  Every way out that failed keeps the quest off for a while and
    counts; six and it is given up for the session (no branch that the loop retries at once).
  * study_wanted / study_round: `study jade` where the sen is spare - the bag's readings every ten seconds
    (between two bouts), the exercise's waiting loop, the prey's stops, the shuttle's hall leg.
  * `--test jade <minutes>`: 魏无极, the quest, a few studies.
On top of patch_cycle9h (2026-12-10).  Also set right here: the module's docstring took heal_up's
"con/3 + force/10" for the skill - it is the inner strength carried (feature/damage.c:198; measured).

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
STAMP = 'before-cycle10-20261210'


def sub1(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)


BLOCK = r'''# ---- 读书识字, the jade of 青石村 and `study` (patch_cycle10, 2026-12-10) ----------------------------------
# The maximum of the inner strength is capped at (基本内功 + (基本内功 / 2 + 封山内功) / 5) x 10 (cmds/std/exercise.c):
# 360 with the base skill at 26, 520 at 40 - and a quarter of it is the effective kee, which is what decides
# whether a blow of his kills (E record 十八.qq).  柳淳风 teaches a betrayer the base skill only to 20
# (std/char/master.c prevent_learn) and by itself it grows no faster than a level in eighteen hours (every
# fourth `exert` gives a point).  青石村's 玉佩 teaches it by `study` up to 40: a study costs 21 sen
# (20 + difficulty 25 - int 24) and gives 读书识字 / 5 + 1 points (cmds/std/study.c); the sen grows back by 5
# a tick, so about 80 studies an hour, 21 .. 30 hours for 26 -> 40 - in the waits, beside everything else.
# 读书识字 is taught by 魏无极 of 雪亭镇书院 for five silver once (d/snow/npc/teacher.c; the mark is saved with
# the character), 11 gin and 1 potential a lesson (learn.c), and the skill has no cap of experience.
# The jade itself: 沈万年 gives it to whom the 村长 has told of it and who has brought wine to the drunk of
# 雪亭镇 (d/green/npc/oldman2.c, s.c; d/snow/npc/drunk.c) - three marks that are not saved, so the quest is
# made again in every session; the jade is dropped in the hall at logout and gear_up picks it up.

SCHOOL, ELDER, DRUNK, SHEN, DINING = '书院', '村长的家', '雪亭镇街道', '沈记商行', '膳房2'


def study_wanted(sk, c):
    """Whether `study jade` goes on (patch_cycle10): the key is on, the jade is carried and 基本内功 is below its goal."""
    return bool(c.get('jade') and R.get('jade') and lv(sk, 'force') < c['force_goal'])


def study_round(p, sk, st, c):
    """One `study jade` where the sen is spare (patch_cycle10, 2026-12-10): 21 sen for 读书识字 / 5 + 1 points of
    基本内功, not in a fight.  The sen is left at study_floor of its bar - the body flees from any fight below
    a quarter of kee, gin or sen.  The reading is the caller's (fresh wherever this is called: the bag's
    every ten seconds, the exercise's and the prey's stops, the shuttle's hall leg).  False when nothing was
    studied; an answer that is not a study keeps the next one off for two minutes, and one that says the
    jade is not carried does so until gear_up has it again."""
    if not study_wanted(sk, c) or time.time() < R.get('study_after', 0) \
            or not st.get('sen') or len(st['sen']) < 3 or st['sen'][2] < c['study_floor'] + 21:
        return False
    t = ask(p, 'study jade', 0.3, 2.0)
    if '有点心得' not in t:
        log('study -> %r' % t.strip()[-80:])
        if '你要读' in t or '没有这样' in t:
            R['jade'] = False                      # dropped at a logout: the hall floor has it (gear_up)
        R['study_after'] = time.time() + 120
        return False
    R['studies'] = R.get('studies', 0) + 1
    if '进步了' in t:
        sk['force'] = (lv(sk, 'force') + 1, 0)
        log('study: 基本内功 %d (%d studies; the cap of the inner strength %d)' % (
            lv(sk, 'force'), R['studies'], exercise_cap(sk)))
    return True


def have_jade(p):
    """Whether the jade is carried (one `i`); keeps R['jade']."""
    R['jade'] = '玉佩' in carried(p)
    return R['jade']


def jade_due(sk, c):
    """Whether the quest for the jade is to be made now: the key is on, it is not carried, 读书识字 is known
    (the study needs it) and 基本内功 below its goal; a step that did not succeed keeps it off until
    jade_after, and after six the quest is given up for this session."""
    return (bool(c.get('jade')) and not R.get('jade') and lv(sk, 'literate') >= 1 and lv(sk, 'force') < c['force_goal']
            and time.time() >= R.get('jade_after', 0) and R.get('jade_fail', 0) < 6)


def jade_quest(p, sk, st, c, out):
    """The jade of 青石村 (patch_cycle10, 2026-12-10).  The jar of 女儿红 that lies in 晚月庄's 膳房2 (an
    object of the room, like the coins of the inn the user allowed; 30 sips of alcohol, weight 20,000 of
    the 120,000 this body may carry); the 村长, asked for the jade, remembers the young man who drinks
    away his days; the drunk of 雪亭镇 takes the jar - only once his own bag is empty, he drinks a sip
    every few minutes, so "我还有酒" is not a fault but a wait - and tells of 沈记商行; 沈万年 hands the
    jade over.  Every way that fails keeps the quest off for a while and counts (jade_due).
    Returns whether the jade is carried."""
    def again(wait, text):
        log('jade: %s' % text)
        R['jade_after'] = time.time() + wait
        R['jade_fail'] = R.get('jade_fail', 0) + 1
        save_state()
        return False

    t0 = time.time()
    if not R.get('jar'):
        if p.room() != DINING and not go_to(p, DINING):
            return again(1800, 'no way to %s (in %s)' % (DINING, p.room()))
        ask(p, 'get wine', 0.3, 1.5)
        if '女儿红' not in carried(p):
            return again(1800, 'no jar of wine to be had in %s' % p.room())
        R['jar'] = True
    if p.room() != ELDER and not go_to(p, ELDER):
        return again(1800, 'no way to %s (in %s)' % (ELDER, p.room()))
    t = ask(p, 'ask elder about 玉佩', 1.5, 10.0)
    out.extend(['', '> ask elder about 玉佩', t.strip()])
    if '古墓' not in t:
        return again(900, 'the elder (in %s): %r' % (p.room(), t.strip()[-80:]))
    if p.room() != DRUNK and not go_to(p, DRUNK):
        return again(1800, 'no way to %s (in %s)' % (DRUNK, p.room()))
    t = ask(p, 'give wine to drunk', 0.5, 3.0)
    out.extend(['', '> give wine to drunk', t.strip()])
    if '玉佩的事' not in t:
        if '我还有酒' in t:                       # his own bag is not empty yet: a sip every few minutes
            return again(c['jade_again_min'] * 60, 'the drunk still has wine of his own - again in %d min' % c['jade_again_min'])
        if '多谢' in t:                           # taken without the elder's mark: the elder again, and a new jar
            R['jar'] = False
            return again(600, 'the drunk took the wine without the elder\'s mark: %r' % t.strip()[-80:])
        return again(1200, 'the drunk (in %s): %r' % (p.room(), t.strip()[-80:]))
    R['jar'] = False
    if p.room() != SHEN and not go_to(p, SHEN):
        return again(1800, 'no way to %s (in %s)' % (SHEN, p.room()))
    t = ask(p, 'ask shen about 玉佩', 0.5, 3.0)
    if not have_jade(p):
        return again(1800, '沈万年 (in %s): %r' % (p.room(), t.strip()[-80:]))
    R['jade_fail'] = 0
    event('jade', 'the jade is carried (%.1f min, in %s)' % ((time.time() - t0) / 60.0, p.room()))
    save_state()
    return True


def literacy_due(sk, st, c):
    """Whether the potential goes to 读书识字 now (patch_cycle10): its goal is not reached, and a visit would
    be made for the hall's lessons as well (lesson_pot of potential, no pause)."""
    goal = c.get('literate_goal', 0)
    return (goal > lv(sk, 'literate') and st['pot'][0] >= c['lesson_pot'] and time.time() >= R.get('literacy_after', 0)
            and time.time() >= R.get('lesson_pause', 0))


def literacy_visit(p, sk, st, c, out):
    """魏无极's lessons in 书院 while the goal, the potential and literate_gin of the gin allow, then back to
    the hall (patch_cycle10, 2026-12-10).  The fee of five silver is paid at the first refusal (learn.c:
    recognize_apprentice - the mark is saved with the character; give.c takes an amount of the coin pile).
    A lesson costs 11 gin (150 / his int 26 + 150 / ours) and 1 potential and is worth one level at the
    most, whatever the points (improve_skill drops what is left of them).
    The number of lessons; None when he cannot be reached (literacy_after) or the hall cannot (lesson_pause)."""
    if p.room() != SCHOOL and not go_to(p, SCHOOL):
        R['literacy_after'] = time.time() + 600
        log('literacy: no way to %s (in %s) - ten minutes' % (SCHOOL, p.room()))
        save_state()
        return None
    deadline = time.time() + c['lesson_minutes'] * 60
    n0, t0, n = R['lessons'], time.time(), 0
    while time.time() < deadline and not stopped():
        if not p.alive():
            raise ConnectionError('closed')
        st = hp(p)
        T.kee_now(st)
        if lv(sk, 'literate') >= c['literate_goal'] or st['pot'][0] < 1 or st['gin'][2] < c['literate_gin']:
            break
        t = ask(p, 'learn literate from teacher', 0.3, 1.5)
        if '不记得收过' in t:
            # the fee, once: five silver (learn.c asked recognize_apprentice; the mark stays with the character)
            t = ask(p, 'give 5 silver to teacher', 0.4, 2.0)
            if '从今天起' not in t:
                log('literacy: the fee was not taken: %r' % t.strip()[-90:])
                R['literacy_after'] = time.time() + 1800      # not asked again at once (a pause for every way out)
                save_state()
                break
            log('literacy: 魏无极 has taken the fee of five silver')
            continue
        if '有些心得' not in t:
            log('literacy not taught: %r' % t.strip()[-90:])
            R['literacy_after'] = time.time() + 1800
            save_state()
            break
        n += 1
        R['lessons'] += 1
        if n % 10 == 1:
            out.extend(['', '> learn literate from teacher', t.strip()])
        if '进步了' in t:
            sk['literate'] = (lv(sk, 'literate') + 1, 0)
    st = hp(p)
    if p.room() != HALL and not go_to(p, HALL):
        R['lesson_pause'] = time.time() + 600
        log('literacy: no way back to %s (in %s) - ten minutes' % (HALL, p.room()))
        save_state()
        return None
    event('lesson', '%d lessons in %.1f min (pot %d left, gin %d) | 读书识字 %d' % (
        n, (time.time() - t0) / 60.0, st['pot'][0], st['gin'][0], lv(sk, 'literate')))
    return n


'''


def patch(s):
    # 1. the module's docstring: heal_up's force is the pool carried; the new test
    s = sub1(s, r'''  limits      potential that is not spent stops at 100; gin limits the lessons (12 each,
              con/3 per heal tick); kee limits the sparring (con/3 + force/10 per tick,
              `exert recover`: 20 inner strength for force-skill/3 + 10 kee).
''', r'''  limits      potential that is not spent stops at 100; gin limits the lessons (12 each,
              con/3 per heal tick); kee limits the sparring (con/3 + INNER STRENGTH/10 per tick - the
              pool carried, not the skill: feature/damage.c heal_up, read right on 2026-12-10; so the
              kee comes back the faster the more inner strength is carried; `exert recover`: 20 inner
              strength for force-skill/3 + 10 kee).
''')
    s = sub1(s, r'''        python -X utf8 tx_run.py --test gear|spar|quest|lesson|exercise|duel|vermin|pot [minutes]
''', r'''        python -X utf8 tx_run.py --test gear|spar|quest|lesson|exercise|duel|vermin|pot [minutes]
        python -X utf8 tx_run.py --test bag|shuttle|prey|jade [minutes]
''')
    # 2. the keys (the rooms of the jade are named at the head of the new block, 3)
    s = sub1(s, r'''    duel_pause_hours=6,      # training again after a death in the hall before the next visit
''', r'''    duel_pause_hours=6,      # training again after a death in the hall before the next visit
    literate_goal=0,         # hot (patch_cycle10, 2026-12-10): 读书识字 up to this level from 魏无极 of 雪亭镇书院 (five
                             # silver once; a lesson costs 11 gin and 1 potential and is worth at most one level) - 0: never.
                             # It is what the jade below needs: a study of it gives 读书识字/5 + 1 points of 基本内功, and
                             # the cap of the inner strength's maximum is ten more with every level of that skill
                             # (基本内功 26: 360, 40: 520).  40 is about 350 lessons, 45 about 480
    literate_gin=55,         # ... the lessons are made down to this share of the gin bar (percent); what is left of the
                             # bar goes into the lessons of the hall as before
    jade=False,              # hot: 青石村's 玉佩 - the quest for it (three marks that are not saved: again in every
                             # session) and `study jade` in the waits while 基本内功 is below force_goal.  A study
                             # costs 21 sen and the sen grows back by 5 a tick: about 80 an hour, beside everything else
    force_goal=40,           # ... the jade teaches 基本内功 up to 40 (d/green/obj/jade.c, cmds/std/study.c)
    study_floor=40,          # ... no study below this share of the sen: the body flees from any fight below a quarter of it
    jade_again_min=10,       # ... a step that did not succeed yet (the drunk still has wine of his own): the quest is
                             # tried again after this many minutes
''')
    # 3. the new block, before routine()
    s = sub1(s, r'''def routine(p, sk, st, c, out):
    """What the loop does while nothing else is due''', BLOCK + r'''def routine(p, sk, st, c, out):
    """What the loop does while nothing else is due''')
    # 4. the shuttle: the jade once, at the head of every leg; 读书识字 and a study at the hall leg
    s = sub1(s, r'''            result = 'none'                       # the hall could not be reached last time: nothing to spend with
            break
        was = st['pot'][0]
''', r'''            result = 'none'                       # the hall could not be reached last time: nothing to spend with
            break
        if jade_due(sk, c):                       # the jade of 青石村, before the next leg (patch_cycle10)
            jade_quest(p, sk, st, c, out)
            sk = skills(p)
            st = hp(p)
            T.kee_now(st)
        was = st['pot'][0]
''')
    s = sub1(s, r'''                taught = R['lessons']
                exercise_round(p, sk, st, cs)
                if lesson_visit(p, sk, st, cs, out) is None:
''', r'''                taught = R['lessons']
                exercise_round(p, sk, st, cs)
                if literacy_due(sk, st, cs):      # 读书识字 first, down to literate_gin of the bar (patch_cycle10):
                    if literacy_visit(p, sk, st, cs, out) is None:   # its rest goes into the hall's lessons as before
                        result = 'lost'
                        break
                    st = hp(p)
                    T.kee_now(st)
                study_round(p, sk, st, cs)        # a study where the sen is spare (patch_cycle10)
                if lesson_visit(p, sk, st, cs, out) is None:
''')
    # 5. the bag: a study between two bouts, at the reading every ten seconds
    s = sub1(s, r'''            status(p, 'bag %s' % v['name'], sk)
        if active:
''', r'''            status(p, 'bag %s' % v['name'], sk)
            if not active and study_round(p, sk, st, c):   # the sen is spare here, between two bouts (patch_cycle10)
                continue
        if active:
''')
    # 6. the exercise's waiting loop
    s = sub1(s, r'''        st = hp(p)
        T.kee_now(st)
        if st['force'][1] >= (c.get('exercise_goal') or exercise_cap(sk)):
            break
''', r'''        st = hp(p)
        T.kee_now(st)
        study_round(p, sk, st, c)                # the sen is spare while the kee comes back (patch_cycle10)
        if st['force'][1] >= (c.get('exercise_goal') or exercise_cap(sk)):
            break
''')
    # 7. the prey's stops
    s = sub1(s, r'''        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            if pt.get('eat') and not nofood and st.get('food') and st['food'][0] < 40:
''', r'''        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            study_round(p, sk, st, c)            # the sen is spare at a stop (patch_cycle10)
            if pt.get('eat') and not nofood and st.get('food') and st['food'][0] < 40:
''')
    # 8. the main loop: the jade once, 读书识字 before the hall's lessons
    s = sub1(s, r'''            st = upkeep(p, st, c, p.room())
            if duel_ready(st, sk, c) and duel(p, sk, st, c, out) == 'win':
''', r'''            st = upkeep(p, st, c, p.room())
            if jade_due(sk, c):                  # the jade of 青石村, before anything else (patch_cycle10)
                jade_quest(p, sk, st, c, out)
                st = T.sync(p)
                sk = skills(p)
                st = upkeep(p, st, c, p.room())
            if duel_ready(st, sk, c) and duel(p, sk, st, c, out) == 'win':
''')
    s = sub1(s, r'''            elif lesson_due(st, c, sk):
                lesson_visit(p, sk, st, c, out)
                sk = skills(p)
            elif exercise_due(st, sk, c):
''', r'''            elif literacy_due(sk, st, c):         # 读书识字 before the hall's lessons (patch_cycle10)
                literacy_visit(p, sk, st, c, out)
                st = T.sync(p)
            elif lesson_due(st, c, sk):
                lesson_visit(p, sk, st, c, out)
                sk = skills(p)
            elif exercise_due(st, sk, c):
''')
    # 9. gear_up: the jade lies on the hall floor since the last logout
    s = sub1(s, r'''    for cmd, key in (('get sword', '竹剑'), ('get dagger', '匕首'), ('get wineskin', '酒袋'),
                     ('get dumpling', '包子'), ('get boots', '战靴'), ('get armor', '战盔')):
''', r'''    for cmd, key in (('get sword', '竹剑'), ('get dagger', '匕首'), ('get wineskin', '酒袋'),
                     ('get dumpling', '包子'), ('get boots', '战靴'), ('get armor', '战盔'),
                     ('get jade', '玉佩')):            # the jade since the last logout (patch_cycle10)
''')
    s = sub1(s, r'''    log('gear: armor %d' % R['armor'])
''', r'''    log('gear: armor %d' % R['armor'])
    R['jade'] = any('玉佩' in l for l in have.splitlines())      # carried or not, read once at the session's start
''')
    # 10. the test
    s = sub1(s, r'''        if test == 'prey':                            # `--test prey 8 [小兵]`: the kill fight with that prey, then home
''', r'''        if test == 'jade':                           # `--test jade 15`: 魏无极, the jade of 青石村, a few studies (patch_cycle10)
            c = dict(cfg(), literate_goal=max(3, cfg().get('literate_goal', 0)), jade=True)
            t_end = time.time() + minutes * 60
            st = hp(p)
            T.kee_now(st)
            literacy_visit(p, sk, st, c, out)
            have_jade(p)
            if not R['jade'] and jade_due(sk, c):
                jade_quest(p, sk, st, c, out)
            n = 0
            while time.time() < t_end and n < 6 and not stopped():
                st = hp(p)
                T.kee_now(st)
                if study_round(p, sk, st, c):
                    n += 1
                else:
                    time.sleep(10)
            log('jade test: %d studies, 基本内功 %d, 读书识字 %d, jade %r (in %s)' % (
                n, lv(sk, 'force'), lv(sk, 'literate'), R.get('jade'), p.room()))
            return 0
        if test == 'prey':                            # `--test prey 8 [小兵]`: the kill fight with that prey, then home
''')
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
