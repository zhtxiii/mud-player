"""look_around2.py - second short visit: where the gear was left, and the command list.

Logs in like any player, walks to the coffin shop, looks (read-only), asks the game
for `help cmds`, records the answers and leaves with `quit`.  Nothing is picked up.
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
        p.cmd('set wimpy 25', 2.0)
        ok = p.navigate('棺材铺')
        out.append('walked to 棺材铺: %s' % ok)
        out.append('> look')
        out.append(p.cmd0('look', 3.0).strip())
        out.append('')
        out.append('> help cmds')
        t = p.cmd('help cmds', 5.0)
        out.append(t.strip()[:12000])
        p.c.drain(quiet=0.5, max_wait=2)
        t = p.cmd('quit', 4.0)
        out.append('')
        out.append('> quit')
        out.append(t.strip()[-120:])
    finally:
        p.c.close()
    text = '\n'.join(ANSI.sub('', l) for l in out)
    with open(os.path.join(EV, '登录演示-指令一览.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text + '\n')
    print(text[:9000])
    return 0


if __name__ == '__main__':
    sys.exit(main())
