#!/usr/bin/env python3
"""wiz_update_room.py - the lab's helper (the wizard abc) makes ONE room anew by hand, so that a change of the room's file is
live in the running game.  A one-off, no lab request and no loop, nothing destroyed at home (unlike the helper's service,
whose clean_home is NOT run here).  First use 2026-12-23: the user asked to repair the way to 骆云舟 (“修复去往骆云舟的路”)
- the east exit of /d/choyin/entrance.c was restored in the file and the room had to be loaded again.

    cd bot && python3 -X utf8 tools/wiz_update_room.py <room file> [<room file> ...]

What it sends: hp; ulist; where <id> of every user; for each room: goto, look (who and what is in it), update, goto, look;
at the end goto /d/snow/temple and quit.  A room is not made anew while one of duel_lab.HOLDERS stands in it (试剑…,
顾星尘, a corpse) nor while another user does - the script says so and leaves it as it is.  Every answer is printed and kept
in the helper's log directory (logs/duel-lab/abc/).  Exit status 0 all went well, 2 otherwise.
"""
import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duel_lab as L                                          # noqa: E402  (bind, accounts, lock_file, room_holds, HOLDERS)


def main(argv):
    rooms = [a for a in argv if not a.startswith('--')]
    if not rooms:
        print(__doc__)
        return 2
    cid = L.REFRESHER
    acc = L.accounts()[cid]
    txlib, tx_boot, T, X, D = L.bind(cid, acc['password'], acc['name'])
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    lock = L.lock_file(cid)
    if os.path.exists(lock):                                  # one connection to a character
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
    out = ['记录：刷新员 %s（%s）手工重载房间 %s' % (acc['name'], cid, ' '.join(rooms)), '记录时间：%s' % txlib.now(),
           '原始日志：%s' % p.session_log, '']
    code = 0

    def say(cmd, quiet=0.4, limit=2.5):
        t = X.ANSI.sub('', X.ask(p, cmd, quiet, limit))
        line = '> %s\n%s' % (cmd, ' '.join(t.split()))
        out.append(line)
        print(line[:900])
        return t

    try:
        say('hp', 0.5, 3.0)
        room0 = p.room()
        out.append('登录在：%s' % (room0 or '?'))
        print('登录在：%s' % (room0 or '?'))
        if room0 == X.DEATH_ROOM:
            out.append('刷新员是鬼魂，停。')
            print('刷新员是鬼魂，停。')
            code = 2
            raise SystemExit(code)
        say('ulist', 0.5, 3.0)
        for room in rooms:
            target = room if room.startswith('/') else '/' + room
            if not target.endswith('.c'):
                target += '.c'
            say('goto ' + target, 0.6, 3.0)
            t = say('look', 0.4, 2.5)
            title = ' '.join(t.split()[:1]) if t else ''
            holders = [h for h in L.HOLDERS if any(h in l for l in t.split('\n'))]
            others = L.users_in(X, p, cid, target)
            if holders or others:
                out.append('%s 里有 %s，没有重载。' % (target, '、'.join(holders + others)))
                print('%s 里有 %s，没有重载。' % (target, '、'.join(holders + others)))
                code = 2
                continue
            u = say('update ' + target, 0.6, 4.0)
            ok = ('成功' in u) and ('发生错误' not in u)
            say('goto ' + target, 0.6, 3.0)
            t2 = say('look', 0.4, 2.5)
            out.append('结果：%s %s' % (target, '重新编译成功' if ok else '没有成功'))
            print('结果：%s %s' % (target, '重新编译成功' if ok else '没有成功'))
            if not ok:
                code = 2
        say('goto /d/snow/temple', 0.6, 3.0)
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 2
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
        name = os.path.join(txlib.MYLOG, 'update-%s.txt' % time.strftime('%Y%m%d-%H%M%S'))
        with io.open(name, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(out) + '\n')
        os.remove(lock)
        print('记录：%s' % name)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
