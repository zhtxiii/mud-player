# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 20:30): the quest-block fixes from the first live run.
The game's reply for a CARRIED quest is the STATUS (`你现在的任务是杀『X』。你还有Y去完成它。`),
not the assignment (`替我杀了『X』`) - parse both; an unhandled target waits out the expiry
(the parsed remaining time, Chinese numerals) instead of spinning; 化缘和尚 joins the table
(id monk, the u/cloud 斋院 copy - the 石板大道 one shares the id with 独眼头陀)."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


rep("""    '药僧': ('流云轩', 'drug bonze'),             # bare + force: fights back moderately
}""",
    """    '药僧': ('流云轩', 'drug bonze'),             # bare + force: fights back moderately
    '化缘和尚': ('斋院', 'monk'),                 # the u/cloud copy (石板大道 shares the id with 独眼头陀)
}
QUEST_CN = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9,
            '十': 10, '两': 2}""")

rep("""        m = _re.search(r'替我杀了『(.+?)』', t)
        if not m:
            skipped += 1
            time.sleep(8)                       # already carrying one? wait it out, ask again
            st = hp(p)
            st2 = say(p, 'kill %s' % 'x', 0.2, 1.0)  # a no-op probe (never matches anybody)
            continue
        name = m.group(1)
        tgt = QUEST_TARGETS.get(name)
        if tgt is None or tgt[0] in BAD_ROOMS:
            log('quest: %s not in the table - re-roll (kee/2)' % name)
            st = hp(p)
            t = say(p, 'quest', 0.6, 4.0)       # the expired one: kee halved, a new quest at once
            continue""",
    """        m = _re.search(r'(?:替我杀了|任务是杀)『(.+?)』', t)
        if not m:
            skipped += 1
            time.sleep(8)                       # neither an assignment nor a status: wait, ask again
            continue
        name = m.group(1)
        tgt = QUEST_TARGETS.get(name)
        if tgt is None or tgt[0] in BAD_ROOMS:
            # the carried quest cannot be dropped: wait out the expiry (the reply shows the
            # remaining time), then ask again - the expired revisit costs kee/2
            wait = 210
            mm = _re.search(r'你还有(.+?)去完成', t)
            if mm:
                txt = mm.group(1)
                wait = 0
                mm2 = _re.search(r'([一二两三四五六七八九十百]+)分', txt)
                if mm2:
                    txt2 = mm2.group(1)
                    if '十' in txt2:
                        parts = txt2.split('十')
                        wait += 10 * (QUEST_CN.get(parts[0], 1) if parts[0] else 1) + (QUEST_CN.get(parts[1], 0) if len(parts) > 1 and parts[1] else 0)
                    else:
                        wait += QUEST_CN.get(txt2, 0)
                    wait *= 60
                mm3 = _re.search(r'([一二两三四五六七八九十百]+)秒', txt)
                if mm3:
                    wait += QUEST_CN.get(mm3.group(1), 0)
            log('quest: %s not in the table - waiting %d s for the expiry' % (name, wait))
            time.sleep(min(wait + 10, 700))
            continue""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
