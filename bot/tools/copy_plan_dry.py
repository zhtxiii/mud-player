#!/usr/bin/env python3
"""copy_plan_dry.py - the order of copy_run.next_goal walked through on paper (2026-12-22): no connection, no
game; the copy's skills of today and the state of the plan are varied, and every goal the trainer would take is
printed until there is none.  `python3 -X utf8 tools/copy_plan_dry.py`"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import copy_run as R                                     # noqa: E402  (binds txlib to the copy; nothing is read or written)
import tx_run as X                                       # noqa: E402

TODAY = dict(force=855, serpentforce=855, dodge=75, sword=91, fonxansword=123, parry=79, unarmed=46, spicyclaw=46,
             literate=1, fonxanforce=40, spring_blade=13)


def run(title, skills, joined, exp=200100, pot=50, refused=()):
    sk = {k: [v, 0] for k, v in skills.items()}
    st = dict(exp=[exp, 0], pot=[pot, 0], force=[11110, 11110])
    R.S['joined'] = 1 if joined else 0
    R.S['refused'] = list(refused)
    R.S['capped'] = {}
    out, seen = [], set()
    for _ in range(400):
        g = R.next_goal(sk, st)
        if g is None or g == ('join', None, 0):
            out.append('join' if g else 'plan done')
            break
        kind, skill, cap = g
        if (kind, skill) not in seen:
            out.append('%s %s -> %d' % (kind, skill, cap) if kind != 'lesson' or skill not in R.PRACTISED or sk.get(skill, [0])[0] else 'lesson %s (one)' % skill)
            seen.add((kind, skill))
        # do it
        if kind == 'lesson':
            sk[skill] = [max(sk.get(skill, [0, 0])[0] + 1, 1), 0]
            if sk[skill][0] >= cap:
                sk[skill][0] = cap
            if skill in R.PRACTISED:
                sk[skill] = [1, 0]
        elif kind == 'practice':
            sk[skill] = [min(sk['dodge'][0] if skill == R.STEPS else sk['unarmed'][0], R.cap_level(st)), 0]
        else:
            sk[skill] = [cap, 0]
    print('%s (joined %d, exp %d, pot %d%s):\n   %s' % (title, joined, exp, pot, ', refused %s' % list(refused) if refused else '', '\n   '.join(out)))


for s in (TODAY, dict(TODAY, dodge=100), dict(TODAY, dodge=100, blade=40, staff=40, throwing=60),
          dict(TODAY, dodge=100, blade=40, staff=40, throwing=60, parry=101, sword=128, fonxansword=127)):
    run('not joined', s, 0)
J = dict(TODAY, dodge=100, blade=40, staff=40, throwing=60)
for s in (J, dict(J, chaos_steps=0), dict(J, parry=101, sword=128, fonxansword=127), dict(J, parry=101, sword=128, fonxansword=127, dodge=127)):
    d = {k: v for k, v in s.items() if k != 'chaos_steps'}
    if 'chaos_steps' in s:
        d[R.STEPS] = s['chaos_steps']
    run('joined', d, 1)
run('joined, fonxansword refused', J, 1, refused=('lesson:fonxansword',))
run('joined, parry and sword lessons refused', J, 1, refused=('lesson:parry', 'lesson:sword'))
run('joined, no potential worth a lesson (pot 0)', J, 1, pot=0)
run('joined at 252k exp', dict(J, parry=127, sword=127, fonxansword=127, dodge=127), 1, exp=252000)
