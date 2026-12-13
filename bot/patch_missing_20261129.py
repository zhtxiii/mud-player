# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 10:50): a bout request whose reply matches neither the acceptance
nor a known refusal ('你想攻击谁' can be a busy moment, not a missing NPC) currently marks the
copy `missing` FOR THE WHOLE BLOCK - one bad reply idles a 25-minute spar block (measured).
Mark it only for 60 s instead: retry after that, for good.  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


rep("""                elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                    missing.add(i)""",
    """                elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                    missing.add(i)              # a busy moment reads like a missing NPC: retry
                    missing_t[i] = now_ + 60    # after a minute, not for the rest of the block""")

rep("""            elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                missing.add(i)
            else:
                rest[i] = now_ + 10""",
    """            elif any(w in r for w in ('这里没有这个人', '你想攻击谁')):
                missing.add(i)                  # same as above: a minute, not the whole block
                missing_t[i] = now_ + 60
            else:
                rest[i] = now_ + 10""")

# farm block: add the dict and the expiry next to its `free` line
rep("""        if not fighting and not down:
            now_ = time.time()
            free = [i for i in range(1, copies + 1) if i not in missing and rest.get(i, 0) <= now_]""",
    """        if not fighting and not down:
            now_ = time.time()
            for k in [k for k, t in missing_t.items() if now_ > t]:
                missing.discard(k)
                missing_t.pop(k, None)
            free = [i for i in range(1, copies + 1) if i not in missing and rest.get(i, 0) <= now_]""")

rep("""    rest, missing, fighting, down = {}, set(), False, False""",
    """    rest, missing, missing_t, fighting, down = {}, set(), {}, False, False""")

# brawl block: the dict and the expiry in its free line
rep("""    active, rest, missing, down = [], {}, set(), False""",
    """    active, rest, missing, missing_t, down = [], {}, set(), {}, False""")

rep("""            now_ = time.time()
            free = [i for i in range(1, copies + 1) if i not in missing and i not in active
                    and rest.get(i, 0) <= now_ and wound[i] <= 0.08 * kee_p]""",
    """            now_ = time.time()
            for k in [k for k, t in missing_t.items() if now_ > t]:
                missing.discard(k)
                missing_t.pop(k, None)
            free = [i for i in range(1, copies + 1) if i not in missing and i not in active
                    and rest.get(i, 0) <= now_ and wound[i] <= 0.08 * kee_p]""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
