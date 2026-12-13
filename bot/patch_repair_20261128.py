# -*- coding: utf-8 -*-
"""Repair (2026-11-28 14:10): patch_armed_20261127.py located `PARTNERS = [` as a substring of
`EXTRA_PARTNERS = [` and cut out EXTRA_PARTNERS, load_state, save_state and lv (up to the `[0]`
of lv's return line).  This puts them back and moves the new partner table to the real one.
Run once from bot/.  Every anchor is at a line start and asserted unique."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def once(anchor):
    assert s.count(anchor) == 1, (anchor, s.count(anchor))
    return s.index(anchor)


# 1) the real partner table -> the new one (昭仪 is out: she wields a blade)
a = once("\nPARTNERS = [")
b = s.index("\n]\n", a) + len("\n]\n")
s = s[:a] + r'''
PARTNERS = [
    # verified from the sources: no wield() in the file, so their blows leave no wound.  昭仪
    # (后院书房) looked bare-handed in the old bot's table but wields a 柳玉刀: never again.
    ('棺材铺', 'waiter', '伙计', 8, 10000, 15200, 22.5, 0.39, 1000),     # unarmed 60, parry 60, dodge 70, str 30, cor 35
    ('天井2', 'shyuan', '玄和', 1, 1300, 1300, 19.0, 0.08, 350),        # cor low: 0.08 attacks a heartbeat (measured)
    ('镇北肉铺', 'butcher', '郑屠夫', 1, 44166, 44100, 21.5, 0.33, 220),   # unarmed 100 (not mapped), str 29
    ('江北渡口', 'boater', '船夫', 1, 43100, 43100, 20.0, 0.22, 220),    # unarmed 100 (not mapped), str 27
    ('张百万家2', 'guard', '保镖', 5, 343300, 453600, 21.5, 0.62, 800),   # unarmed 200 (not mapped), str 29, cor 56
]
''' + s[b:]

# 2) the cut-out block
a = once("# further sparring partners for the old model")
b = once("def cap_raw(E):")
s = s[:a] + r'''# further sparring partners for the old model (bot3.Partner: room, id, copies, attack power, exp,
# bare damage, attacks per heartbeat, dodge power, parry power, kee)
EXTRA_PARTNERS = [
    ('碎石小径', 'girl', 2, 42666, 1000, 13.5, 0.20, 73000, 1300, 220),      # 彩衣少女 x2, whip mapped (weak)
    ('镇北肉铺', 'butcher', 1, 44166, 2500, 21.5, 0.33, 44166, 44166, 220),  # 郑屠夫, bare hands
    ('张百万家2', 'guard', 5, 343300, 10000, 21.5, 0.62, 453600, 343300, 800),  # 保镖 x5, bare hands
]   # (衙役 x4 in 县府衙门 would be as good as the body-guards, but no route leads there)


def load_state():
    try:
        S.update(json.load(open(STATE_FILE, encoding='utf-8')))
    except (OSError, ValueError):
        pass


def save_state():
    json.dump(S, open(STATE_FILE, 'w', encoding='utf-8'))


def lv(sk, name):
    return sk.get(name, (0, 0))[0]


''' + s[b:]

io.open(p, 'w', encoding='utf-8').write(s)
print('repaired')
