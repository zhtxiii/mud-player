"""copylib.py - the copy of 顾星尘 that is to become a master of 花紫会 (2026-12-21).

The user's words (2026-12-21, after the question about the 气/内力 loop, E record 十八.qq (18) ak):
“那你复制一个顾星尘的角色，给予一次清除叛师标记的机会，拜入一个高级内功可以practice 的门下，达到正循环，
然后尽可能把游戏内的各门武功学到最高，成为绝世高手。”

What was done to it, once, by tools/copy_join.py: the character was made the ordinary way, then its save was replaced
by a copy of 顾星尘's with the id, the name and the start room changed - and ONE thing more, the one the user allowed:
the betrayal mark cleared the way the game itself clears it (adm/daemons/combatd.c: one who kills his own master):
betrayer - 1, family 0, title 普通百姓.  Everything else is ordinary play.  顾星尘 itself is never touched.

Why 花紫会: of the twelve inner arts only 伏蛟功 (serpentforce) can be practiced (daemon/skill/*.c: every other
practice_skill refuses), and it is taught by 陆得财 (beggarhead, 福林大街 in 乔阴县: 内功 100, 伏蛟功 100, 轻功 100,
辣手拳 spicyclaw 100, 杖法 90 …), who recruits only those who cannot afford 100 wen (daemon/class/beggar/master.c).
伏蛟功 is practiced where there is water (30 气 and 10 内力 a time); 南门广场 of the same town has a well.

The password is in logs/duel-lab/accounts.json - the one file of passwords the publish tools know how to take out.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

CID, CNAME = 'xingchener', '顾星尘二'
ACCOUNTS = os.path.join(HERE, 'logs', 'duel-lab', 'accounts.json')
MYLOG = os.path.join(HERE, 'logs', CID)
EV = os.path.join(os.path.dirname(HERE), 'evidence', '於兰天武')
EVCOPY = os.path.join(EV, 'copy')                      # raw logs and save copies of the copy
HOME = '城隍庙'                                        # where its sessions start and end (no_fight)
TEACHER = 'beggarhead'                                 # 陆得财
TEACHER_ROOM = '福林大街'
WATER_ROOM = '南门广场'                                # resource/water: 伏蛟功 is practiced here
ART = 'serpentforce'                                   # 伏蛟功


def password():
    with open(ACCOUNTS, encoding='utf-8') as fh:
        return json.load(fh)[CID]['password']


def bind():
    """Point txlib at the copy before anything of tx_* is imported (the lab's bind does the same for a lab character)."""
    import txlib
    txlib.CID, txlib.PW, txlib.CNAME = CID, password(), CNAME
    txlib.MYLOG = MYLOG
    # txlib.SAVE is 顾星尘's file by its own definition: every reader of "the save it last wrote"
    # (save_fields, snapshot) must see the copy's, never 顾星尘's
    txlib.SAVE = os.path.join(os.path.dirname(txlib.SAVE), CID + '.o')
    os.makedirs(MYLOG, exist_ok=True)
    return txlib


def player(logfile=None):
    """Logged in, in its start room: a Player2 whose connection is the copy's"""
    from bot2 import Player2
    txlib = bind()
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = logfile or os.path.join(EVCOPY, 'session-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = txlib.connect(logfile=p.session_log)
    return p
