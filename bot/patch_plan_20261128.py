# -*- coding: utf-8 -*-
"""One-off patch (2026-11-28 20:40): the lesson plan lets the sword base lead 封山剑法 by five
levels so that `practice` (kee only, no potential, no experience cap) lifts the art for free,
and the farm block switches to the sword when the sword attack beats the fists.  Run once."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


# ---- lesson plan: the base leads, the art follows by practice --------------------------------------
rep("""    if F < min(cap, c['f_target']):
        return 'fonxansword', min(cap, c['f_target'])
    if fist:
        return fist
    if S_ < min(cap, c['sword_target']):
        return 'sword', min(cap, c['sword_target'])
    if fo < min(20, cap):
        return 'force', min(20, cap)
    if P < min(cap, c['parry_target']):
        return 'parry', min(cap, c['parry_target'])
    return None""",
    """    if fist:
        return fist
    # the sword base leads the art by five levels: `practice sword` lifts 封山剑法 towards
    # the base for kee only (base/5 + 1 points per 30 kee and 3 force, NO potential and NO
    # experience cap), so the potential pays for the base and the art follows for free.
    # 封山剑法 gets its own lesson only when the practice cannot close the gap (F >= base).
    if S_ < min(cap, c['sword_target']) and S_ <= F + 4:
        return 'sword', min(cap, c['sword_target'])
    if F < min(cap, c['f_target']) and F >= S_:
        return 'fonxansword', min(cap, c['f_target'])
    if fo < min(20, cap):
        return 'force', min(20, cap)
    if P < min(cap, c['parry_target']):
        return 'parry', min(cap, c['parry_target'])
    return None""")

# ---- the farm: sword or fists, whichever lands more -------------------------------------------------
rep("""    sk = skills(p)
    st = hp(p)
    b_ = best_punch(sk, st['exp'][0], c)
    if b_ is None:
        return 'no target'
    chance, t = b_
    room, tid, name, copies = t[0], t[1], t[2], t[5]
    if p.room() != room and not go_to(p, room):
        BAD_ROOMS.add(room)
        log('farm: cannot reach %s' % room)
        return 'unreachable'
    fist_stance(p, sk)""",
    """    sk = skills(p)
    st = hp(p)
    b_ = best_punch(sk, st['exp'][0], c)
    w_ = best_target(sk, st['exp'][0], c)          # the sword lands on the big rungs (官兵, 武官...)
    if b_ is None and w_ is None:
        return 'no target'
    if b_ is None or (w_ is not None and w_[0] > b_[0]):
        chance, t, mode = w_[0], w_[1], 'sword'
    else:
        chance, t, mode = b_[0], b_[1], 'fist'
    room, tid, name, copies = t[0], t[1], t[2], t[5]
    if p.room() != room and not go_to(p, room):
        BAD_ROOMS.add(room)
        log('farm: cannot reach %s' % room)
        return 'unreachable'
    if mode == 'sword':
        sword_stance(p, sk)
    else:
        fist_stance(p, sk)""")

# the farm's strike lines: also count sword blows when in sword mode
rep("""        text = read(p, 1.0)
        for line in text.split('\\n'):
            l = line.strip()
            if my_strike(l):
                strikes += 1
            elif '眼前一黑' in l or '慌里慌张' in l:
                down = True
                buf = ''""",
    """        text = read(p, 1.0)
        for line in text.split('\\n'):
            l = line.strip()
            if my_strike(l) or (mode == 'sword' and l.startswith('你') and any(w in l for w in SWORD_BLOWS)):
                strikes += 1
            elif '眼前一黑' in l or '慌里慌张' in l:
                down = True
                buf = ''""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
