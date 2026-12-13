# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 13:40): in the spar block a refusal ("并不想跟你较量", the
partner's kee is below 90 %) marked the copy with a FULL wound (0.1 * kee_p = 100 points,
about five minutes of lock-out).  In reality the partner is only slightly wounded - by MY
dagger hits - and heals one point per 10.5 s tick; eight slightly-wounded copies then all
sat at the 90 % line refusing, and the whole 25-minute block did nothing (measured three
times).  Now: a refusal only delays that copy by 30 s; a real wound is booked when MY blow
lands (the win branch), 15 points per dagger hit.  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


rep("""            if '承让' in l or '佩服，佩服' in l or '果然高明' in l:
                j = active.pop(0) if active else 0
                if ('承让' in l) == l.startswith('你'):      # the winner says 承让
                    hits += 1
                    if m['sword']:
                        wound[j] += 27
                else:
                    losses += 1
                    kee_spend(dmg)""",
    """            if '承让' in l or '佩服，佩服' in l or '果然高明' in l:
                j = active.pop(0) if active else 0
                if ('承让' in l) == l.startswith('你'):      # the winner says 承让
                    hits += 1
                    wound[j] += 15          # my dagger hit wounds the partner: 15 eff_kee
                else:
                    losses += 1
                    kee_spend(dmg)""")

rep("""            elif '并不想' in r:
                refused += 1
                wound[i] = max(wound[i], 0.1 * kee_p)
                rest[i] = now_ + 12""",
    """            elif '并不想' in r:
                refused += 1                # his kee is under 90 %: healing, not a wound of ours
                rest[i] = now_ + 30         # probe again in half a minute""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
