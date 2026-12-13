"""final_check.py - independent final verification once the bot has stopped.

Connects like any player, reads `hp` / `skills` / `uptime`, records the FINAL evidence
snapshot (the snapshot routine types the ordinary `save` command and copies the file the
game wrote), then leaves the world with the ordinary `quit` command - the game saves once
more on quit - and records the hash of that last save file.  Nothing is edited.
"""
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot3
from bot import log
from bot2 import Player2
from evidence import SAVE_FILE, save_fields, snapshot

EV = r'C:\Users\project\mud\evidence'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def main():
    p = Player2()
    if not p.connect():
        print('cannot connect')
        return 1
    try:
        st = p.hp()
        p.read_skills()
        print('connected in %s: %s' % (p.room(), st))
        if p.active:
            p.cmd('surrender', 2.0)
        time.sleep(1.5)
        st = p.hp()
        exp = st['exp']
        title = '目标达成：实战经验 %d（要求 10000）' % exp if exp >= 10000 else '未达标：实战经验 %d' % exp
        snapshot(p.c, 'FINAL', title, extra_cmds=('i', 'enable'))
        t = p.cmd('quit', 3.0)
        print('quit ->', re.sub(r'\s+', ' ', t.strip())[-40:])
        time.sleep(2.0)
        fields, sha = save_fields(SAVE_FILE)
        stamp = time.strftime('%Y%m%d-%H%M%S')
        copy = os.path.join(EV, 'save-snapshots', 'FINAL_QUIT_%s_yunwuxin.o' % stamp)
        shutil.copyfile(SAVE_FILE, copy)
        lines = ['final verification %s' % time.strftime('%Y-%m-%d %H:%M:%S'),
                 'exp shown by hp before quitting: %d' % exp,
                 'save file after the ordinary quit command: %s' % SAVE_FILE,
                 'SHA-256: %s' % sha,
                 'fields: %s' % fields,
                 'copy: %s' % copy]
        with open(os.path.join(EV, 'final_verify.txt'), 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
        with open(os.path.join(EV, 'milestones.log'), 'a', encoding='utf-8') as fh:
            fh.write('%s\tFINAL_QUIT\t正常退出（quit 指令）后的存档\texp=%s sha=%s\n' % (
                time.strftime('%Y-%m-%d %H:%M:%S'), (fields or {}).get('combat_exp'), sha))
        print('\n'.join(lines))
        return 0 if exp >= 10000 and (fields or {}).get('combat_exp', 0) >= 10000 else 2
    finally:
        p.c.close()


if __name__ == '__main__':
    sys.exit(main())
