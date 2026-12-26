#!/usr/bin/env python3
"""help_test.py - try the in-game help with an ordinary character (default shikui) and keep what the game answered.

The game's help is 《玩家攻略》 since 2026-12-26 (cmds/usr/help.c reads doc/guide/).  This logs a character in, reads
its body first, sends the commands below one after the other and prints every answer as it came; the whole thing is
written to evidence/於兰天武/help/ as well.  An empty command is a bare ENTER: what a player presses to turn the page.

    cd bot && python3 -X utf8 tools/help_test.py [角色]
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import school_lab as S                                       # noqa: E402
import help_show as V                                        # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'evidence', '於兰天武', 'help')

# (command, how many seconds to wait for the answer)
STEPS = [
    ('help', 2.0),                                   # the table of contents
    ('help 新手上路', 2.0), ('', 1.0), ('', 1.0), ('b', 1.0), ('q', 1.0),   # a chapter: three pages, back one, leave
    ('help 2', 1.5), ('q', 1.0),
    ('help 战斗 5', 2.0),                            # one section
    ('help newbie', 1.5), ('q', 1.0),                # the old topic names
    ('help combat 7', 2.0),
    ('help kill', 1.5),                              # a command: the guide's entry, then the command's own old text
    ('help WIMPY', 1.5),
    ('help attach', 1.5),                            # a command that has no help() of its own
    ('help fonxansword', 1.5),                       # a skill
    ('help necromancy', 1.5),
    ('help rules', 1.5), ('q', 1.0),                 # not in the guide: the old document, as before
    ('help goto', 1.5),                              # a wizard's command: a player has no such command
    ('help xyzzy', 1.0),
    ('help 战斗 99', 1.0),
    ('help topics', 1.5),
]


def main(argv):
    cid = argv[0] if argv else 'shikui'
    os.makedirs(OUT, exist_ok=True)
    name = '游戏内help-普通角色-%s-%s.txt' % (cid, time.strftime('%Y%m%d-%H%M%S'))
    out = ['《玩家攻略》进游戏以后，一个普通角色打 help 看到的东西（%s，角色 %s）' % (time.strftime('%Y-%m-%d %H:%M'), cid),
           '（> 开头是打进去的命令；> 后面什么都没有的是回车，用来翻页；分页时 q 离开、b 上一页）', '']
    with S.session(cid) as (p, X, txlib):
        state, st, here = S.body(p, X, txlib)
        print('登录在：%s（%s）' % (here, state))
        if state != 'ok':
            print('身体不对，不试了')
            return 2
        for cmd, wait in STEPS:
            off0 = os.path.getsize(p.session_log)       # what the game sends for this one line, in order
            X.ask(p, cmd, 0.6, wait)
            with open(p.session_log, 'rb') as fh:        # (the client's own reading mixes late pages into the next answer)
                fh.seek(off0)
                lines = [x.rstrip() for x in V.clean(fh.read()).split('\n') if x.strip()]
            out.append('> ' + cmd)
            out.extend(lines)
            out.append('')
            print('> %s\n%s\n' % (cmd, '\n'.join(lines)))
    path = os.path.join(OUT, name)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(out) + '\n')
    print('记录：%s' % os.path.relpath(path, ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
