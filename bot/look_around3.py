"""look_around3.py - the commands the login guide lists, with their real output.

Logs in like any player, runs read-only information commands (plus one `save`), records
what the MUD answers so the guide can quote it, and leaves with `quit`.
Nothing is fought, bought or dropped.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bot2 import Player2

EV = r'C:\Users\project\mud\evidence'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')


def main():
    p = Player2()
    if not p.connect():
        print('connect failed')
        return 1
    out = []
    try:
        for cmd in ('hp', 'skills', 'enable', 'set', 'time', 'uptime', 'who',
                    'look', 'l sign', 'here', 'id', 'i'):
            t = p.cmd(cmd, 4.0)
            out.append('')
            out.append('> ' + cmd)
            out.append(t.strip()[:4000])
        # a long text opens the pager: show the first two pages, then leave it with q
        out.append('')
        out.append('> help start')
        t = p.cmd('help start', 5.0)
        out.append(t.strip()[:6000])
        pages = 0
        while '未完继续' in t[-60:] and pages < 2:
            t = p.cmd('', 4.0)
            out.append('> (回车，下一页)')
            out.append(t.strip()[:6000])
            pages += 1
        if '未完继续' in t[-60:]:
            t = p.cmd('q', 4.0)
            out.append('> q')
            out.append(t.strip()[-300:])
        out.append('')
        out.append('> save')
        out.append(p.cmd('save', 4.0).strip()[:500])
        t = p.cmd('quit', 4.0)
        out.append('')
        out.append('> quit')
        out.append(t.strip()[-200:])
    finally:
        p.c.close()
    text = '\n'.join(ANSI.sub('', l) for l in out)
    with open(os.path.join(EV, '登录演示-常用指令.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text + '\n')
    print(text[:12000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
