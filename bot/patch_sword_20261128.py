# -*- coding: utf-8 -*-
"""One-off patch (2026-11-28 16:15): lessons in 封山剑法 need a sword in hand, and the bamboo
sword can be lost (it was on 2026-11-28: the character sat in 淳风武馆大厅 with 100 potential
doing nothing but failed `practice sword`).  Add ensure_sword and call it before lessons.
Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def once(anchor):
    assert s.count(anchor) == 1, (anchor[:60], s.count(anchor))
    return s.index(anchor)


def rep(old, new):
    global s
    once(old)
    s = s.replace(old, new, 1)


a = once("def do_lessons(p, sk, st, out, deadline):")
s = s[:a] + r'''def sword_carried(p):
    """Is a sword in the inventory (the bamboo sword of 兵器储藏室)?"""
    t = ANSI.sub('', p.cmd0('i', 2.0))
    p.c.consume()
    return '竹剑' in t or 'Bamboo sword' in t


def ensure_sword(p):
    """Fetch the free bamboo sword from 兵器储藏室 when none is carried; back to the hall."""
    if sword_carried(p):
        return True
    log('no sword carried: fetching one from %s' % STORAGE)
    if not go_to(p, STORAGE):
        log('cannot reach %s' % STORAGE)
        return False
    for _ in range(4):
        t = say(p, 'get sword', 0.5, 2.0)
        if '竹剑' in t or 'Bamboo sword' in t:
            break
    ok = sword_carried(p)
    log('fetch sword: %s' % ('ok' if ok else 'FAILED (%r)' % t.strip()[:80]))
    if p.room() != HALL_S and not go_to(p, HALL_S):
        return ok
    return ok


''' + s[a:]

rep("""        if skill == 'fonxansword':
            map_force(p, sk, 'fonxanforce')     # "封山剑法必须配合封山派内功才能练"
            p.cmd('wield sword', 2.0)           # "你必须先找一把剑才能练剑法\"""",
    """        if skill == 'fonxansword':
            map_force(p, sk, 'fonxanforce')     # "封山剑法必须配合封山派内功才能练"
            if not sword_carried(p) and not ensure_sword(p):
                break                           # no sword: the lessons are refused, fetch it first
            p.cmd('wield sword', 2.0)           # "你必须先找一把剑才能练剑法\"""")

rep("""                if p.room() != room:
                    go_to(p, room)
                base_block(p, c['base'], out, c)""",
    """                if p.room() != room:
                    go_to(p, room)
                if lesson[0] == 'fonxansword' and not sword_carried(p):
                    ensure_sword(p)             # "你必须先找一把剑才能练剑法" would stall the block
                base_block(p, c['base'], out, c)""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
