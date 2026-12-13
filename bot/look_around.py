"""look_around.py - one short visit to check what a player sees after logging in.

Logs in like any player, runs a few read-only information commands, records what
the MUD answers (so the login guide can quote real output), and leaves with `quit`.
Nothing is changed on the character.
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
        out.append('--- after login ---')
        out.append(p.cmd0('look', 3.0).strip())
        for cmd in ('hp', 'score', 'skills', 'uptime', 'who', 'i', 'id', 'help'):
            t = p.cmd(cmd, 4.0)
            out.append('')
            out.append('> ' + cmd)
            out.append(t.strip()[:3000])
            if len(t) > 2900 or '请按' in t or '继续' in t[-40:]:
                p.c.send('')                      # leave a pager, if one opened
                p.c.drain(quiet=0.4, max_wait=2)
        p.cmd('set wimpy 25', 2.0)
        t = p.cmd('quit', 4.0)
        out.append('')
        out.append('> quit')
        out.append(t.strip()[-200:])
    finally:
        p.c.close()
    text = '\n'.join(ANSI.sub('', l) for l in out)
    with open(os.path.join(EV, '登录演示.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text + '\n')
    print(text[:6000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
