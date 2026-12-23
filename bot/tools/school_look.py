#!/usr/bin/env python3
"""school_look.py - log a lab character in, walk to a room, print what `look` shows there, then leave as always
(back to 城隍庙, save, quit).  For a look at the running game with an ordinary character's eyes - who is in a room,
what lies there, whether last week's fight left anybody lying on the ground.

    cd bot && python3 -X utf8 tools/school_look.py <角色> <房间的中文名>
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import school_demo as D                                  # noqa: E402
S, T = D.S, D.T                                           # noqa: E402


def look(cid, room):
    with S.session(cid) as (p, X, txlib):
        state, st, here = S.body(p, X, txlib)
        print('登录在：%s（%s）' % (here, state))
        if state != 'ok':
            return 2
        B = T.Train(p, X, txlib, cid)
        if p.room() != room and not B.go(room):
            print('没走到 %s（在 %s）' % (room, p.room()))
            return 2
        t = D.AN.sub('', S.say(p, X, 'look', 0.8, 2.5))
        print('> look（%s）' % room)
        print('\n'.join(x.strip() for x in t.split(' > > ')[0].splitlines() if x.strip()))
        B.go(D.HOME)
        print('> save: %s' % ' '.join(S.say(p, X, 'save', 0.6, 2.5).split())[:80])
        B.save_log('look')
    return 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    return look(argv[0], ' '.join(argv[1:]))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
