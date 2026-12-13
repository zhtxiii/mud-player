"""tx_index.py - build evidence/於兰天武/INDEX.md: what is in the folder, with hashes.

Reads only (apart from writing INDEX.md).  Usage:  python -X utf8 tx_index.py
"""
import hashlib
import os
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
EV = r'C:\Users\project\mud\evidence\於兰天武'
MYLOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', 'xingchen')
REPO = r'C:\Users\project\mud\MUD-ES2'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def read(path, limit=None):
    try:
        t = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return ''
    return t if limit is None else t[:limit]


def first_lines(path, n=3, width=160):
    out = []
    for line in read(path).splitlines():
        s = line.strip()
        if s:
            out.append(s[:width])
        if len(out) >= n:
            break
    return out


def git_status():
    import subprocess
    try:
        r = subprocess.run(['git', '-C', REPO, 'status', '--short'], capture_output=True, text=True, encoding='utf-8',
                           errors='replace')
        return r.stdout.strip().splitlines()
    except OSError:
        return []


files = []
for root, ds, fs in os.walk(EV):
    for f in sorted(fs):
        if f == 'INDEX.md':
            continue
        p = os.path.join(root, f)
        st = os.stat(p)
        files.append((os.path.relpath(p, EV).replace(os.sep, '/'), st.st_size, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(st.st_mtime)), p))
files.sort()

L = []
L.append('# 於兰天武 —— 证据索引')
L.append('')
L.append('生成时间：%s（`python -X utf8 bot\\tx_index.py`，只读扫描）。' % time.strftime('%Y-%m-%d %H:%M:%S'))
L.append('')
L.append('目标（用户 2026-11-27）：打败於兰天武，不作任何作弊；用户 13:50 补充：不限 24 小时，取高胜率的办法。')
L.append('允许且仅允许：读代码；在留下记录的前提下修改关键的源代码错误。本目录中与源代码有关的只有一处，见下。')
L.append('')
L.append('## 角色与程序')
L.append('')
L.append('- 角色：顾星尘（id `xingchen`），2026-11-27 09:28 新建；12:42 改投封山剑派（背离振远镖局，游戏记为叛师一次）。')
L.append('- 程序（`C:\\Users\\project\\mud\\bot`）：`tx_sched.py` 训练调度，`tx_duel.py` 一次来访的切磋，`tx_duelrun.py` 来访/训练交替，'
         '`tx_keep.py` + `run\\start-long.ps1` 脱离会话的守护进程，`tx_watch.py` 看门；运行日志 `bot\\logs\\xingchen\\long.out`，'
         '状态 `status.txt`。全部是对 127.0.0.1:4000 的普通 telnet 客户端，只发普通游戏指令；存档文件只被读取和复制。')
L.append('- 离线检查：`tx_test_sched.py`、`tx_test_bout.py`、`tx_test_walk.py`。')
L.append('')
st = read(os.path.join(MYLOG, 'status.txt'))
L.append('## 当前状态（status.txt）')
L.append('')
L.append('```')
L.append(st.strip() or '(尚无)')
L.append('```')
L.append('')
L.append('## 源代码')
L.append('')
L.append('仓库 `C:\\Users\\project\\mud\\MUD-ES2` 当前未提交的改动（`git status --short`；两个 `D` 是稀疏检出本来就排除的 Windows 非法路径）：')
L.append('')
for line in git_status():
    L.append('- `%s`' % line)
L.append('')
L.append('- `mudlib/d/waterfog/guildhall.c`：2026-11-27 应用户要求补上三个 NPC 路径里缺的斜杠（目标达成之后、本目标之前的修改）。')
L.append('- `mudlib/adm/simul_efun/message.c`：2026-11-27 12:08 修复 `tell_room` 省略 `exclude` 时的运行期错误——断线玩家因此永远不会被自动存盘退出。'
         '只影响断线处理，对战斗没有任何影响。记录见 `B-修复-断线玩家无法自动退出.txt`，原文件与 diff 在 `bugfix-tell_room/`。')
L.append('- 其余 mudlib 代码与存档都没有改动过。')
L.append('')
L.append('## 本目录的文件')
L.append('')
L.append('| 文件 | 大小 | 修改时间 | SHA-256（前 16 位） |')
L.append('|---|---:|---|---|')
for rel, size, mt, p in files:
    digest = sha(p)[:16] if (rel.endswith('.txt') or rel.endswith('.o') or rel.endswith('.diff') or rel.endswith('.log')) and size < 3_000_000 else ''
    L.append('| `%s` | %d | %s | %s |' % (rel, size, mt, digest))
L.append('')
L.append('## 记录文件的开头')
L.append('')
for rel, size, mt, p in files:
    if rel.endswith('.txt') and '/' not in rel and not rel.startswith('INDEX'):
        L.append('### %s' % rel)
        L.append('')
        for line in first_lines(p):
            L.append('> ' + line)
        L.append('')
os.makedirs(EV, exist_ok=True)
with open(os.path.join(EV, 'INDEX.md'), 'w', encoding='utf-8') as fh:
    fh.write('\n'.join(L) + '\n')
print('INDEX.md written: %d files' % len(files))
