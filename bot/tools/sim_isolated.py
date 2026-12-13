#!/usr/bin/env python3
r"""sim_isolated.py - one of the sims (tools/test_*_sim.py) with tx_run bound to a lab character.

    python3 -X utf8 tools/sim_isolated.py test_duel_sim.py [--old]

Why (2026-12-10 20:30): the sims import tx_run; imported plainly, its log and state are 顾星尘's, and the
training unit is on (the rule so far: no sim while the unit runs).  duel_lab.bind() points txlib's constants
at a lab character BEFORE tx_boot / tx_sched / tx_run / tx_duel are imported - they copy them at import - so
everything the sim makes touch goes to logs/duel-lab/simlab/ and evidence/於兰天武/duel-lab/simlab/.  The
sim is run as __main__ with the arguments after its name."""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
sys.path.insert(0, BOT)
sys.path.insert(0, HERE)

import duel_lab                                   # noqa: E402  (after sys.path: the tools directory)

SIM = 'simlab'                                    # not a character: a name for the directories of the sims
txlib = duel_lab.bind(SIM, 'x', '模拟')[0]
assert 'duel-lab' in txlib.MYLOG and 'duel-lab' in txlib.EV, (txlib.MYLOG, txlib.EV)

script, sys.argv = sys.argv[1], [sys.argv[1]] + sys.argv[2:]
runpy.run_path(script if os.path.isabs(script) else os.path.join(HERE, script), run_name='__main__')
