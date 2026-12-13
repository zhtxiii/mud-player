# -*- coding: utf-8 -*-
"""scout_tq.py - extra task: quest flow probe at 朱鸿雪 (场院前厅, u/cloud god2).

The scout is below the 1000-exp gate, so this records the exact refusal text;
the full give/kill/reward format is documented from god.c / combatd.c in the
report and the gate finding itself is a key fact for the scheduler.
"""
import io
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scoutlib import Scout, EV, CID, log, now

OUT = os.path.join(EV, 'tq_quest.json')


def main():
    s = Scout()
    try:
        rec = {'start_time': now(), 'cid': CID}
        rec['hp0'] = s.hp()
        st = s.cmd('hp', 2.0)
        import re
        m = re.search(r'经验：\s*(\d+)', st)
        rec['exp'] = int(m.group(1)) if m else None
        ok = s.go_to('场院前厅')
        rec['walk_ok'] = ok
        rec['room'] = s.room()
        log('at %r (ok=%s)' % (rec['room'], ok))
        if not ok:
            json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return
        look = s.cmd('look', 2.5)
        rec['look'] = look[:500]
        # the quest command (twice, to show repeat behaviour)
        for i in range(2):
            t = s.cmd('quest', 3.0)
            rec['quest_reply_%d' % i] = t.strip()[:400]
            log('quest -> %r' % t.strip()[:150])
            time.sleep(1.0)
        # also ask her directly (other quest givers answer 'ask x about 任务')
        t = s.cmd('ask zhu about job', 3.0)
        rec['ask_job'] = t.strip()[:300]
        t = s.cmd('ask zhu about 任务', 3.0)
        rec['ask_task'] = t.strip()[:300]
        log('ask -> %r / %r' % (rec['ask_job'][:80], rec['ask_task'][:80]))
        s.go_to('场院')
        rec['end_time'] = now()
        json.dump(rec, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    finally:
        s.close()


if __name__ == '__main__':
    main()
