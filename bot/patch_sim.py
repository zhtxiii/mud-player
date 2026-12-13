import io
p = 'sim.py'
s = open(p, encoding='utf-8').read()

a = "READY, FIGHT, REST = 0, 1, 2\n"
b = ("READY, FIGHT, REST = 0, 1, 2\n"
     "LAST_POT = [0.0]            # potential gained per heartbeat in the last simulate() call\n")
assert a in s; s = s.replace(a, b)

a = "    kee, eff = 100, 100\n    npcs = [[float(npc.kee), READY] for _ in range(npc.count)]\n    tm = tn = 6\n    exp = kee_lost = busy = 0\n"
b = ("    kee, eff = 100, 100\n    npcs = [[float(npc.kee), READY] for _ in range(npc.count)]\n    tm = tn = 6\n    exp = kee_lost = busy = pot = 0\n    LAST_POT[0] = 0.0\n")
assert a in s; s = s.replace(a, b)

a = "    def my_attack(target):\n        nonlocal exp\n"
b = "    def my_attack(target):\n        nonlocal exp, pot\n"
assert a in s; s = s.replace(a, b)

a = ("        if A < npc.dp and R.randrange(130) > 30:\n            exp += 1\n        if target[0] < 0.9 * npc.kee:\n"
     "            target[1] = REST                                # fight over, needs a breather\n")
b = ("        if A < npc.dp and R.randrange(130) > 30:\n            exp += 1\n"
     "        if A < npc.dp:                                      # potential only for hits we 'out-skill'\n"
     "            pot += 1\n"
     "        if target[0] < 0.9 * npc.kee:\n"
     "            target[1] = REST                                # fight over, needs a breather\n")
assert a in s; s = s.replace(a, b)

a = ("            if landed:\n                dmg = cut(npc.d, E, npc.exp)\n                kee -= dmg\n                kee_lost += dmg\n                n[1] = READY                                # non-lethal: fight over, NPC fine\n")
b = ("            if landed:\n                dmg = cut(npc.d, E, npc.exp)\n                kee -= dmg\n                kee_lost += dmg\n"
     "                if R.randrange(200) < dmg:                  # being hit hard also teaches a little\n"
     "                    pot += 1\n"
     "                n[1] = READY                                # non-lethal: fight over, NPC fine\n")
assert a in s; s = s.replace(a, b)

a = ("        if kee < 0:\n            return 0.0, 99.0, busy / (t + 1)\n    return exp / hbs, kee_lost / hbs, busy / hbs\n")
b = ("        if kee < 0:\n            LAST_POT[0] = 0.0\n            return 0.0, 99.0, busy / (t + 1)\n"
     "    LAST_POT[0] = pot / hbs\n    return exp / hbs, kee_lost / hbs, busy / hbs\n")
assert a in s; s = s.replace(a, b)

a = s[s.index("def search(E, npc, build, lo=(0, 0, 0), hbs=2000):"):s.index("LADDER = [")]
b = '''def search(E, npc, build, lo=(0, 0, 0), atts=(0,), hbs=2000, lam=0.0):
    """Best (value, att, par, ld, k) over learnable skill levels >= the current ones.

    build 'unarmed': attack and parry share one level (att == par, x1).
    build 'blade'  : parry level free (x2 against unarmed partners), attack level
                     chosen among `atts` (0 = never learnt the weapon skill).
    value = exp/hb + lam * potential/hb.
    lo = (att, par, ld) current levels.
    """
    cap = cap_raw(E)
    top = max(cap, 1)
    res = []
    ks = sorted({1, 2, 3, 4, 6, 8}) if npc.count >= 8 else list(range(1, npc.count + 1))
    for lp in grid(top // 2 + top):
        if lp < lo[1]:
            continue
        for ld in grid(cap // 2):
            if ld < lo[2]:
                continue
            for att in atts:
                if build == 'unarmed' and att != lp:
                    continue
                if att < lo[0]:
                    continue
                for k in ks:
                    if k > npc.count:
                        continue
                    e, kl, busy = simulate(E, att, lp, 2 if build == 'blade' else 1, ld, npc, k, hbs=hbs)
                    res.append((e + lam * LAST_POT[0], e, LAST_POT[0], att, lp, ld, k))
    res.sort(key=lambda x: -x[0])
    return res


'''
s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('sim patched')
