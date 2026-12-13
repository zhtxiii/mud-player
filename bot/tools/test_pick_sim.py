#!/usr/bin/env python3
"""test_pick_sim.py - pick_partner() and measured_cor() of tx_run.py: the partner is chosen by the composure
of its present body, counted from its blows, and a body not counted yet is tried first.

    cd bot && python3 -X utf8 tools/test_pick_sim.py

State file: the test points STATE_FILE at its own copy (logs/xingchen/test_pick_state.json), never at the
one of the training unit.  Written 2026-12-07.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tx_run as X

SK = {'sword': (45, 0), 'fonxansword': (38, 0), 'parry': (32, 0), 'dodge': (30, 0), 'unarmed': (21, 0), 'liuh-ken': (9, 0),
      'force': (21, 0), 'fonxanforce': (20, 0)}
ST = {'exp': (29500,), 'pot': (80,), 'force': (61, 61, 0)}
BUTCHER = next(pt for pt in X.PARTNERS if pt['name'] == '郑屠夫')
BOATER = next(pt for pt in X.PARTNERS if pt['name'] == '船夫')


def case(name, ok):
    print('%s %s' % ('OK  ' if ok else 'FAIL', name))
    return ok


def main():
    good = True
    c = dict(X.DEFAULT_CFG)
    X.R['armor'] = 46
    X.R['bad_rooms'] = []

    class P:
        def room(self):
            return None

    p = P()
    m_b, m_f = X.spar_plan(BUTCHER, SK, ST, c)[0], X.spar_plan(BOATER, SK, ST, c)[0]
    print('the model: 郑屠夫 %.0f/h, 船夫 %.0f/h (cor 20 both)' % (m_b, m_f))
    r_b, r_f = X.spar_plan(dict(BUTCHER, cor=13), SK, ST, c)[0], X.spar_plan(dict(BOATER, cor=30), SK, ST, c)[0]
    print('         郑屠夫 at cor 13: %.0f/h; 船夫 at cor 30: %.0f/h' % (r_b, r_f))
    X.R.pop('spar_meas', None)
    model_best = max((pt for pt in X.PARTNERS), key=lambda pt: X.spar_plan(pt, SK, ST, c)[0])
    chosen = X.pick_partner(p, SK, ST, c)
    good &= case('nothing counted yet: the model decides', chosen is not None and chosen['name'] == model_best['name']
                 and X.measured_cor(BUTCHER) is None)
    # measured: 郑屠夫 slow (13 of 66: 0.20 blows a second), 船夫 not counted yet -> tried
    X.R['spar_meas'] = {BUTCHER['room']: [13.0, 60.0, time.time()]}          # 13 blows in a minute: cor 14
    good &= case('the counted composure is used', abs(X.measured_cor(BUTCHER) - 14.3) < 0.1)
    chosen = X.pick_partner(p, SK, ST, c)
    good &= case('a slow body is left for one not counted yet', chosen['name'] == '船夫')
    # 船夫 counted too: fast -> stays; slow -> the other one (the model's order otherwise)
    X.R['spar_meas'][BOATER['room']] = [27.0, 60.0, time.time()]            # cor 30
    good &= case('the fast one is taken', X.pick_partner(p, SK, ST, c)['name'] == '船夫')
    X.R['spar_meas'][BUTCHER['room']] = [30.0, 60.0, time.time()]           # cor 33
    good &= case('... until the other is found faster', X.pick_partner(p, SK, ST, c)['name'] == '郑屠夫')
    X.R['spar_meas'][BOATER['room']] = [20.0, 30.0, time.time()]            # half a minute only: not yet
    good &= case('half a minute of bouts is no count yet', X.measured_cor(BOATER) is None)
    # twenty-five minutes without a bout in the room: the body may be another one - the count is dropped
    X.R['spar_meas'][BUTCHER['room']] = [30.0, 60.0, time.time() - 25 * 60]
    good &= case('a count older than twenty minutes is dropped', X.measured_cor(BUTCHER) is None and BUTCHER['room'] not in X.R['spar_meas'])
    X.R['spar_meas'] = {BUTCHER['room']: [13.0, 60.0, time.time()], BOATER['room']: [27.0, 60.0, time.time()]}
    p.room = lambda: BUTCHER['room']
    good &= case('standing in the room of the slow one does not keep us there (its bonus is a quarter, the difference is half)',
                 X.pick_partner(p, SK, ST, c, here=BUTCHER['room'])['name'] == '船夫')
    p.room = lambda: None
    # the count survives a restart
    was = X.STATE_FILE
    test_file = os.path.join(os.path.dirname(was), 'test_pick_state.json')
    X.STATE_FILE = test_file
    try:
        X.save_state()
        X.R['spar_meas'] = {}
        X.load_state()
        good &= case('the counts are saved and read back',
                     [round(v) for v in X.R['spar_meas'].get(BUTCHER['room'], [])[:2]] == [13, 60]
                     and abs(X.measured_cor(BUTCHER) - 14.3) < 0.1)
    finally:
        X.STATE_FILE = was
        try:
            os.remove(test_file)
        except OSError:
            pass
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
