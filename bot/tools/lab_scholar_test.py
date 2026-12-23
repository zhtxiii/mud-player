#!/usr/bin/env python3
"""lab_scholar_test.py - the way to 骆云舟 (步玄派) walked once, to see that it works in the running game.

Why (2026-12-23, the user: “推送GitHub,还有修复去往骆云舟的路，一并更新这一门派的资料。”):  the east exit of 曼雩台2
(/d/choyin/entrance.c) towards the peach grove had been commented out, so marks/桃林 could never be had and the master never
recruited; the exit is restored in the file and the room was made anew (tools/wiz_update_room.py).  A lab character (a
throw-away, duel_lab.py) walks the whole way with ordinary commands:

    apprentice master scholar     -> he says to walk the grove first (marks/书生)
    east                          -> 桃林2 (valid_leave wants marks/书生, sets taolin_steps 3)
    read note / go <the direction the missing character names>   x3 (the note changes after every go)
    apprentice master scholar     -> recruited (class scholar)
    learn literate from master scholar

    cd bot && python3 -X utf8 tools/lab_scholar_test.py <id of a lab character>

Logged in in 城隍庙, walks there and back (卧龙岗 is rushed through, as every walk of txlib.go_to does), quits at home.  The
transcript is printed and written to evidence/於兰天武/scholar/.  The character's save is NOT restored here (cmd_restore of
duel_lab.py does that): joining 步玄派 changes it.  Exit status 0 the way worked, 2 otherwise.
"""
import io
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duel_lab as L                                          # noqa: E402

TARGET, HOME = '曼雩台2', L.LAB_HOME
HIM = 'master scholar'
# taolin.c Note_Msg: what the verse on the note lacks is the direction (a distinctive piece of each verse -> the direction)
NOTE = [
    ('夜郎--', 'west'), ('春水向--流', 'east'), ('依旧只流--', 'east'), ('--朝四百八十寺', 'south'), ('孔雀--飞', 'southeast'),
    ('帘卷--风', 'west'), ('醉别--楼', 'west'), ('送君--埔', 'south'), ('射天狼', 'northwest'), ('--风卷地白草折', 'north'),
    ('青山横--郭', 'north'),
]
EV = os.path.join(L.EV, '..', 'scholar')


def answer(verse):
    v = ''.join(verse.split())
    for key, d in NOTE:
        if key in v:
            return d
    return None


def main(argv):
    cid = argv[0]
    acc = L.accounts()[cid]
    txlib, tx_boot, T, X, D = L.bind(cid, acc['password'], acc['name'])
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    lock = L.lock_file(cid)
    if os.path.exists(lock):
        old = io.open(lock).read().strip()
        assert not (old.isdigit() and os.path.exists('/proc/%s' % old)), \
            'a session of %s is still running (pid %s)' % (cid, old)
    with io.open(lock, 'w') as fh:
        fh.write(str(os.getpid()))
    tx_boot.overrides()
    T.load_state()
    X.load_state()
    import bot
    bot.Player.cmd0 = X.cmd0
    p = X.Player2()
    p.pt, p.plan = None, None
    os.makedirs(txlib.MYLOG, exist_ok=True)
    p.session_log = os.path.join(txlib.MYLOG, 'session-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = X.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out = ['记录：%s（%s）实走骆云舟之路（修复曼雩台2 东出口以后）' % (acc['name'], cid), '记录时间：%s' % txlib.now(),
           '原始日志：%s' % p.session_log, '']
    code = 0

    def say(cmd, quiet=0.5, limit=3.0):
        t = X.ANSI.sub('', X.ask(p, cmd, quiet, limit))
        line = '> %s\n%s' % (cmd, ' '.join(t.split()))
        out.append(line)
        print(line[:700])
        return t

    def walk(target):
        t0 = time.time()
        ok = txlib.go_to(p, target)
        s = '走到 %s：%s（%s，%.0f 秒）' % (target, '到了' if ok else '没到', p.room() or '?', time.time() - t0)
        out.append(s)
        print(s)
        return ok

    try:
        say('hp', 0.5, 3.0)
        room0 = p.room()
        out.append('登录在：%s' % (room0 or '?'))
        print('登录在：%s' % (room0 or '?'))
        if room0 == X.DEATH_ROOM:
            raise SystemExit('%s 是鬼魂，停。' % cid)
        say('score', 0.6, 3.0)
        if not walk(TARGET):
            code = 2
            raise SystemExit('did not reach ' + TARGET)
        t = say('apprentice ' + HIM, 0.8, 4.0)
        first = '桃林' in t
        out.append('第一次拜师：%s' % ('他让先走桃林' if first else '没有听到桃林的话'))
        print('第一次拜师：%s' % ('他让先走桃林' if first else '没有听到桃林的话'))
        say('east', 0.8, 3.0)
        r = p.room()
        out.append('east 之后在：%s' % (r or '?'))
        print('east 之后在：%s' % (r or '?'))
        if r != '桃林2':
            code = 2
            raise SystemExit('east did not lead into the grove')
        for i in range(15):
            t = say('read note', 0.4, 2.0)
            m = re.search(r'看见[:：]\s*(.+)', t)
            verse = m.group(1).strip() if m else ''
            d = answer(verse)
            if not d:
                code = 2
                raise SystemExit('note not understood: %r' % verse)
            say('go ' + d, 0.8, 3.0)
            r = p.room()
            out.append('第 %d 次：字条 %r -> go %s，之后在：%s' % (i + 1, verse, d, r or '?'))
            print('第 %d 次：字条 %r -> go %s，之后在：%s' % (i + 1, verse, d, r or '?'))
            if r == TARGET:
                break
        else:
            code = 2
            raise SystemExit('not out of the grove after 15 goes')
        t = say('apprentice ' + HIM, 1.0, 4.5)
        joined = '步玄派' in t and '代弟子' in t
        out.append('第二次拜师：%s' % ('成了' if joined else '没成'))
        print('第二次拜师：%s' % ('成了' if joined else '没成'))
        if not joined:
            code = 2
        say('score', 0.6, 3.0)
        say('skills', 0.6, 3.0)
        say('learn literate from ' + HIM, 1.0, 4.5)
        say('learn mystforce from ' + HIM, 1.0, 4.5)
        say('skills', 0.6, 3.0)
        if not walk(HOME):
            code = 2
    except SystemExit as e:
        if not isinstance(e.code, int) or e.code:
            out.append('停：%s' % (e.code,))
            print('停：%s' % (e.code,))
            code = code or 2
    except Exception:
        import traceback
        out.append('CRASH: ' + traceback.format_exc())
        print(traceback.format_exc())
        code = 2
    finally:
        try:
            p.cmd('quit', 3.0)
            time.sleep(1.0)
        except Exception:
            pass
        try:
            p.c.close()
        except Exception:
            pass
        os.makedirs(EV, exist_ok=True)
        name = os.path.join(EV, 'walk-%s.txt' % time.strftime('%Y%m%d-%H%M%S'))
        with io.open(name, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(out) + '\n')
        os.remove(lock)
        print('记录：%s' % name)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
