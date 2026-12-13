"""evidence.py - record proof at key milestones of the character.

Everything here is produced by ordinary in-game commands typed through the
telnet connection (`hp`, `skills`, `uptime`, `save`, ...).  The only file
operation is *copying* the save file the game itself wrote, so it can be
shown later; nothing in the mudlib or the save is ever edited.
"""
import hashlib
import os
import re
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# the project root (MUD-ES2, bot, evidence) is the parent of this directory
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVE_FILE = os.path.join(ROOT, 'MUD-ES2', 'mudlib', 'data', 'user', 'y', 'yunwuxin.o')
LOGIN_FILE = os.path.join(ROOT, 'MUD-ES2', 'mudlib', 'data', 'login', 'y', 'yunwuxin.o')
EXP_RE = re.compile(r'经验：\s*(\d+)')


def now():
    return time.strftime('%Y-%m-%d %H:%M:%S')


def _ask(c, cmd, quiet=0.5):
    """Type one command and return the ANSI-free text the MUD answers."""
    c.consume()
    c.send(cmd)
    c.drain(quiet=quiet, max_wait=20)
    return c.unread().strip('\n')


def save_fields(path):
    """Pull a few fields out of an LPC save file (read only)."""
    try:
        d = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return None, None
    one = re.compile(r'"(%s)":(-?\d+)' % '|'.join(
        ['combat_exp', 'potential', 'learned_points', 'score', 'MKS', 'PKS', 'bellicosity', 'age', 'max_kee']))
    f = dict((k, int(v)) for k, v in one.findall(d))
    for key in ('skills', 'learned', 'skill_map', 'family'):
        m = re.search(r'"%s":\s*(\(\[[\s\S]*?\]\)|0|"\S*")\s*[,)]' % key, d)
        if m:
            f[key] = ' '.join(m.group(1).split())
    return f, hashlib.sha256(d.encode('utf-8')).hexdigest()


def snapshot(c, label, title, extra_cmds=(), ev_dir=r'C:\Users\project\mud\evidence', do_save=True):
    """Record one milestone. Returns the exp value seen in the `hp` output."""
    os.makedirs(os.path.join(ev_dir, 'save-snapshots'), exist_ok=True)
    os.makedirs(os.path.join(ev_dir, 'transcripts'), exist_ok=True)
    stamp = time.strftime('%Y%m%d-%H%M%S')
    base = '%s_%s' % (label, stamp)
    lines = []
    exp = None

    def run(cmd):
        out = _ask(c, cmd)
        lines.append('> ' + cmd)
        lines.append(out)
        return out

    head = ['里程碑 %s：%s' % (label, title),
            '记录时间（本机时钟）：%s' % now(),
            '服务器：127.0.0.1:4000（本机 FluffOS driver，MUD-ES2 mudlib）',
            '角色：云无心（id: yunwuxin）', '']
    run('uptime')
    hp = run('hp')
    m = EXP_RE.search(hp)
    if m:
        exp = int(m.group(1))
    run('skills')
    for cmd in extra_cmds:
        run(cmd)
    if do_save:
        run('save')
    snap = None
    if do_save:
        time.sleep(1.0)                      # let the driver flush the file
        snap = os.path.join(ev_dir, 'save-snapshots', base + '_yunwuxin.o')
        shutil.copyfile(SAVE_FILE, snap)
        fields, sha = save_fields(SAVE_FILE)
        if fields is not None and 'combat_exp' in fields and exp is None:
            exp = fields['combat_exp']
        lines.append('')
        lines.append('---- 存档快照（游戏 save 指令写出后的只读副本）----')
        lines.append('源文件：%s' % SAVE_FILE)
        lines.append('副本：%s' % snap)
        lines.append('SHA-256：%s' % sha)
        lines.append('关键字段：%s' % fields)
    text = '\n'.join(head + lines) + '\n'
    with open(os.path.join(ev_dir, 'transcripts', base + '.txt'), 'w', encoding='utf-8') as fh:
        fh.write(text)
    with open(os.path.join(ev_dir, 'milestones.log'), 'a', encoding='utf-8') as fh:
        fh.write('%s\t%s\t%s\texp=%s\n' % (now(), label, title, exp))
    return exp


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(save_fields(SAVE_FILE))
    print(save_fields(LOGIN_FILE))
