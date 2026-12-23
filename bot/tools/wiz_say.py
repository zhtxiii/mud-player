#!/usr/bin/env python3
"""wiz_say.py - the lab's helper (the wizard abc) logs in in 城隍庙, sends the commands given on the command line one after
the other, prints what the game answers, and quits.  For small questions about the running game's own words (first use
2026-12-23: are NPCs told apart by their Chinese name or only by their id?).  It sends nothing else: no goto, no update.

    cd bot && python3 -X utf8 tools/wiz_say.py "<command>" ["<command>" ...]

Exit status 0 always when the connection worked; the answers are what matters.
"""
import io
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duel_lab as L                                          # noqa: E402


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    cid = L.REFRESHER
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
    code = 0
    try:
        print('登录在：%s' % (p.room() or '?'))
        if p.room() == X.DEATH_ROOM:
            raise SystemExit(2)
        for cmd in argv:
            t = X.ANSI.sub('', X.ask(p, cmd, 0.8, 3.5))
            print('> %s\n%s\n' % (cmd, ' '.join(t.split())[:1200]))
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 2
    except Exception:
        import traceback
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
        os.remove(lock)
    return code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
