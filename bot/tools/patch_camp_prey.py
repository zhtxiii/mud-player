#!/usr/bin/env python3
"""patch_camp_prey.py - the canyon camp as a second prey (several bodies at once), 2026-12-06 evening.

    python3 -X utf8 bot/tools/patch_camp_prey.py --dry     # the diff, nothing written
    python3 -X utf8 bot/tools/patch_camp_prey.py           # writes bot/tx_run.py (a backup is made first)

Every replacement asserts that its old text is in the file exactly once; a failed assert leaves
the file untouched (all replacements are done in memory first).
"""
import difflib
import io
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(os.path.dirname(HERE), 'tx_run.py')
BACKUP = os.path.join(os.path.dirname(HERE), 'backups', 'tx_run.py.before-camp-prey-20261206')


def sub1(s, old, new, regex=False):
    if regex:
        s2, n = re.subn(old, new, s, flags=re.M)
    else:
        n = s.count(old)
        s2 = s.replace(old, new)
    assert n == 1, (n, old[:70])
    return s2


def patch(s):
    # 1. the table: the camp after the visitor
    s = sub1(s, r"(out='east', back='west'\))\]( +)# the room to recover in \(曲桥5: two 书生[,，] peaceful\) and the way back\n",
             r"""\1,       # the room to recover in (曲桥5: two 书生, peaceful) and the way back
        # 2026-12-06 evening (E record 十八): the three bare-handed soldiers of the canyon camp.  小兵营帐2 holds
        # two 小兵 (d/canyon/npc/guard1.c) and one 老兵 (guard2.c): both id "guard", str 26, unarmed 40, parry 60,
        # dodge 50, combat_exp 40,000, no art on anything, attitude peaceful - attack power 42,666, so it pays
        # from where the visitor stops (23.3k) to about 42,000 experience, at cor 20 each (a blow is str alone,
        # 26 at most: too light for a wound through armor 46).  Nothing in the mudlib caps how many may hit us
        # at once (feature/attack.c: fight_ob appends to the enemy list; MAX_OPPONENT only draws whom WE
        # attack), so all three are set on at once (k): three times the blows of a single partner.  No pursuit,
        # no chat in a fight, no helper; the room's only exit leads to 军营入口 (two 小兵 with a 军刀 no art of
        # theirs is on: they never strike) - that is where the kee is recovered.  15 rooms from the hall
        # through the chain of 碎石小路 (climb chain: gin 20, kee 30, sen 10 going down, 30/40/20 up), 营火区
        # two rooms on has a well for the bag (resource/water), the inn is two climbs away: the buns for the
        # stay are bought in town (chain).  With three of them the kee drains faster than heal_up brings it
        # back, so the room is left every minute or so for `exert recover` and a bite of a bun (eat): `stop`
        # is the share of the hour the model takes off for that; `minutes` the length of a block.
        dict(room='小兵营帐2', id='guard', name='小兵', names=('小兵', '老兵'), k=3, copies=3, A=42666, exp=40000,
             cor=20, hit=26, out='north', back='south', chain=True, eat=True, stop=0.22, minutes=30)]
""", regex=True)

    # 2. stranger(): several names are the prey
    s = sub1(s, """    "…使出「荒山虎吟」击向你胸口").\"\"\"
    for s in lines:
        s = s.lstrip('> ').strip()
        if '想杀死你' in s and name + '想杀死你' not in s:
            return s[:s.find('想杀死你')][-10:]
        if '看招' in s and not s.startswith('你') and not s.startswith(name):
            return s[:10]
        if ('往你' in s or '向你' in s) and not s.startswith('你') and not s.startswith(name):
            return s[:10]
    return None
""", """    "…使出「荒山虎吟」击向你胸口").
    `name` is the prey's name, or several: the 小兵 and the 老兵 of the camp are both the prey (2026-12-06).\"\"\"
    names = (name,) if isinstance(name, str) else tuple(name)
    for s in lines:
        s = s.lstrip('> ').strip()
        if '想杀死你' in s and not any(n + '想杀死你' in s for n in names):
            return s[:s.find('想杀死你')][-10:]
        if '看招' in s and not s.startswith('你') and not any(s.startswith(n) for n in names):
            return s[:10]
        if ('往你' in s or '向你' in s) and not s.startswith('你') and not any(s.startswith(n) for n in names):
            return s[:10]
    return None
""")

    # 3. prey_plan(): k bodies, the stops
    s = sub1(s, "    rate is cut to the share of it that does.\"\"\"\n",
             "    rate is cut to the share of it that does.  k bodies at once: their blows add up; `stop` is the share\n"
             "    of the hour the model takes off for the kee stops (the camp).\"\"\"\n")
    s = sub1(s, r"    r = min\(1\.0, pt\['cor'\] / 66\.0\)( +)# his blows a second \(cor over 3 x our cps\)\n",
             "    r = min(1.0, pt.get('k', 1) * pt['cor'] / 66.0)   # his blows a second: k bodies at once (cor over 3 x our cps)\n", regex=True)
    s = sub1(s, "    return 3600.0 * r * D * 0.59 * min(1.0, have / max(need, 1.0)), need, have\n",
             "    return (3600.0 * r * D * 0.59 * (1.0 - pt.get('stop', 0.0)) * min(1.0, have / max(need, 1.0)), need, have)\n")

    # 4. the helpers before the table
    s = sub1(s, "PREY = [dict(room='曲桥3', id='visitor', name='游客', copies=4, A=23289, exp=5000, cor=50, hit=19,\n",
             """FAR_SIDE = ('黄石隘口尾', '隘口小路', '隘口小路2', '隘口中道', '关外小路', '天驼关谷地', '天驼关谷地2',
            '军营入口', '小兵营帐', '小兵营帐2', '营火区', '小队长营帐', '小队长营帐2', '副将营帐', '将军营帐', '兵器库')


def chain_open(p):
    \"\"\"The chain of 碎石小路 in the walkable world, both ways (armor_trip adds the same two edges).\"\"\"
    for a, d, b_ in CHAIN:
        p.world.setdefault(a, {})[d] = b_
        p.world.setdefault(b_, {})[d] = a


def beyond(p, c):
    \"\"\"Before the walk to a prey beyond the chain (2026-12-06: the camp): the way is made walkable, and
    the buns for the stay are bought while still in town - the inn is two climbs away.\"\"\"
    chain_open(p)
    if buns(p) < c['food_keep'] and p.room() not in FAR_SIDE:
        restock(p, c, None)


_T_REFILL = T.refill


def refill(p, back):
    \"\"\"T.refill with the water rooms of the side of the chain we are on: the well of 营火区 beyond it
    (resource/water, two rooms from the camp), 南门广场 in town.  T.refill takes the nearest water room
    it is told of - told of both, a refill in town would go over the chain.\"\"\"
    was = b.WATER_ROOMS
    b.WATER_ROOMS = ('营火区',) if p.room() in FAR_SIDE else ('南门广场',)
    try:
        return _T_REFILL(p, back)
    finally:
        b.WATER_ROOMS = was


T.refill = refill

PREY = [dict(room='曲桥3', id='visitor', name='游客', copies=4, A=23289, exp=5000, cor=50, hit=19,
""")

    # 5. _prey_fight(): the start
    s = sub1(s, """    if p.room() != pt['room'] and not go_to(p, pt['room']):
        prey_lost(pt['room'])
        return 'lost'
    T.shield_stance(p, sk)
    st = hp(p)
    T.kee_now(st)
    eff = st['kee'][1]
    forget_events()                               # the walk is over: the bandits' threats of 卧龙岗 are not news
    active = False
""", """    k = pt.get('k', 1)                             # bodies of the prey set on us at once
    names = pt.get('names') or (pt['name'],)       # what they are called: all of them are "the prey" below
    label = pt['name'] + (' x%d' % k if k > 1 else '')
    keep = pt.get('keep', c['prey_keep'])          # percent of the kee the room is left at
    nofood = False                                 # a bite was not to be had (no bun carried): not tried again
    if pt.get('chain'):
        beyond(p, c)
    if p.room() != pt['room'] and not go_to(p, pt['room']):
        prey_lost(pt['room'])
        return 'lost'
    T.shield_stance(p, sk)
    st = hp(p)
    T.kee_now(st)
    eff = st['kee'][1]
    forget_events()                               # the walk is over: the bandits' threats of 卧龙岗 are not news
    active = False
""")

    # 6. rest(): a bite here; start_many()
    s = sub1(s, """    def rest():
        \"\"\"The kee back next door, by heal_up and `exert recover`, until prey_back or the deadline.\"\"\"
        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            if st['kee'][0] >= c['prey_back'] * eff / 100.0:
                return True
""", """    def rest():
        \"\"\"The kee back next door, by heal_up and `exert recover`, until prey_back or the deadline.  A body
        without food regenerates no inner strength (heal_up), and eating or drinking in a fight makes busy
        for two heartbeats - a busy defender's powers count a third, and every attacker strikes at once
        (do_attack, fight) - so the bite is taken here, outside the room of the prey.\"\"\"
        nonlocal nofood
        while time.time() < deadline and not stopped():
            st = hp(p)
            T.kee_now(st)
            if pt.get('eat') and not nofood and st.get('food') and st['food'][0] < 40:
                r = ask(p, 'eat dumpling', 0.3, 1.5)  # a bite: +60 food (feature/food.c); a bun has three
                if '咬了几口' not in r and '乾乾净净' not in r:
                    nofood = True
                    log('prey: eat -> %r (in %s)' % (r.strip()[-50:], p.room()))
            if st['kee'][0] >= c['prey_back'] * eff / 100.0:
                return True
""")

    s = sub1(s, """    while time.time() < deadline:
        if stopped():
            result = 'stop'
            break
        if not p.alive():
            raise ConnectionError('closed')
        lines = EV.drain(0.15, 0.5) if active else EV.drain(0.3, 1.0)
        w = watch(lines)
        if w == 'down':
            log('prey: knocked out by %s' % pt['name'])
""", """    def start_many():
        \"\"\"k bodies at once: "kill guard 1", "kill guard 2", ... - the numbers follow the order of the room.
        False when none of them answered, which the loop counts as a failed start.\"\"\"
        nonlocal active, t_act, fights, fails
        started, r = 0, ''
        for i in range(1, k + 1):
            r = ask(p, 'kill %s %d' % (pt['id'], i), 0.15, 0.6)
            if '喝道' in r:
                started += 1
            elif '这里没有这个人' in r or '看清楚' in r:
                log('prey: %s %d not in %s (%s)' % (pt['id'], i, pt['room'], r.strip()[-40:]))
        if not started:
            log('prey: kill -> %r' % r.strip()[-60:])
            return False
        fights += started
        fails = 0
        active, t_act = True, time.time()
        if started < k:
            log('prey: %d of %d %s set on us (kee %d)' % (started, k, pt['name'], T.kee_now()))
        return True

    while time.time() < deadline:
        if stopped():
            result = 'stop'
            break
        if not p.alive():
            raise ConnectionError('closed')
        lines = EV.drain(0.15, 0.5) if active else EV.drain(0.3, 1.0)
        w = watch(lines)
        if w == 'down':
            log('prey: knocked out by %s' % label)
""")

    # 7. the prey's names in the checks
    s = sub1(s, "        who = stranger(lines, pt['name'])\n", "        who = stranger(lines, names)\n")
    s = sub1(s, "        if w == 'won' or any(s.lstrip('> ').strip().startswith('( ' + pt['name']) for s in lines):\n",
             "        if w == 'won' or any(s.lstrip('> ').strip().startswith(tuple('( ' + n for n in names)) for s in lines):\n")
    s = sub1(s, "            log('prey: %s hurt by a blow of ours - out' % pt['name'])\n",
             "            log('prey: %s hurt by a blow of ours - out' % label)\n")
    s = sub1(s, "            log('prey: %s fled' % pt['name'])\n", "            log('prey: %s fled' % label)\n")

    # 8. the stop for the kee (and the bite)
    s = sub1(s, "            elif st['kee'][0] < c['prey_keep'] * eff / 100.0:      # prey_keep and prey_back are percentages\n",
             "            elif st['kee'][0] < keep * eff / 100.0 or (pt.get('eat') and not nofood and st.get('food')\n"
             "                                                       and st['food'][0] < 15):\n"
             "                # keep and prey_back are percentages; a body without food regenerates no inner strength\n"
             "                # (heal_up): the stop for the kee is where a bite is taken\n")

    # 9. the status line, the start of the fights, the event
    s = sub1(s, "            status(p, 'prey %s' % pt['name'], sk)\n", "            status(p, 'prey %s' % label, sk)\n")
    s = sub1(s, """            forget_events()                         # nothing of the way back counts as an attack
            r = ask(p, 'kill %s' % pt['id'], 0.2, 1.0)
""", """            forget_events()                         # nothing of the way back counts as an attack
            if k > 1:
                if not start_many():                # nobody answered: counted like a failed start
                    fails += 1
                    if fails >= 3:
                        result = 'lost'
                        break
                    time.sleep(3)
                continue
            r = ask(p, 'kill %s' % pt['id'], 0.2, 1.0)
""")
    s = sub1(s, "        pt['name'], fights, fought / 60.0, mins, lefts, low, practised, max(0, st['exp'][0] - exp0),\n",
             "        label, fights, fought / 60.0, mins, lefts, low, practised, max(0, st['exp'][0] - exp0),\n")

    # 10. routine(): the block of this prey may be longer
    s = sub1(s, "        until = time.time() + c['prey_minutes'] * 60\n",
             "        until = time.time() + prey.get('minutes', c['prey_minutes']) * 60\n")

    # 11. the test mode
    s = sub1(s, """        if test == 'prey':                            # `--test prey 8`: the kill fight with prey, then home
            r = prey_fight(p, sk, st, cfg(), out, time.time() + minutes * 60, PREY[0])
""", """        if test == 'prey':                            # `--test prey 8 [小兵]`: the kill fight with that prey, then home
            v = next((q for q in PREY if q['name'] == (args[1] if len(args) > 1 else None)), PREY[0])
            r = prey_fight(p, sk, st, cfg(), out, time.time() + minutes * 60, v)
""")
    return s


def main(argv):
    dry = '--dry' in argv
    old = io.open(TARGET, encoding='utf-8').read()
    new = patch(old)
    diff = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True), 'tx_run.py', 'tx_run.py (patched)', n=1))
    if dry:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.write(''.join(diff))
        return 0
    assert os.path.exists(BACKUP) is False or io.open(BACKUP, encoding='utf-8').read() == old, 'the backup is not this version'
    if not os.path.exists(BACKUP):
        shutil.copy2(TARGET, BACKUP)
    io.open(TARGET, 'w', encoding='utf-8').write(new)
    print('patched %s (%d -> %d lines); backup %s' % (TARGET, old.count('\n'), new.count('\n'), BACKUP))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
