#!/usr/bin/env python3
"""publish_export.py - builds the copy of the project that goes onto GitHub (2026-12-13).

    python3 -X utf8 bot/tools/publish_export.py <new or empty directory> [--game-commit 9271cfd]
    python3 -X utf8 bot/tools/publish_export.py <the copy made earlier> --refresh     # once the records changed

What the copy holds, and what was done to it (the originals in this tree are not touched):
  * the game: MUD-ES2/ is `git archive` of zhtxiii/MUD-ES2 at the given commit - the very files the server ran
    during the training (git -C MUD-ES2 diff 9271cfd: only a run-time log differs);
  * everything else of this tree, minus _downloads/ (third-party downloads: the driver, ICU data), MUD-ES2-push/,
    __pycache__, pid files and the report's intermediates (converted fonts, page pictures, trial builds, digests);
  * every raw session log xz-compressed - byte for byte the same again after bot/tools/unpack_logs.sh;
  * the secrets taken out (SCRUB below): the Bark device key, the game passwords, the duel lab's passwords, the
    e-mail address, and the salted password hash in the evidence copies of the game's login files.  The published code reads them from bot/secrets.json and bot/tools/bark.key, which are not
    published (the *.example files are).  A last pass replaces any occurrence the specific edits left, so that
    the copy is clean whoever wrote the file - except in the texts of the tools named in TOOLS_SELF, which
    name the hash's shape and would be spoiled by it (the first copy published had one line spoiled that way).
  * --refresh: dest is the copy made earlier, with its .git.  The copy is made anew beside it and every file
    that differs is put in place of the old one (what the tree does not have any more is deleted); .git stays,
    so `git status` of the copy shows what changed and that alone is committed.
The last check (verify) looks into the .xz logs decompressed.  publish_scan.py does the same for any directory
(--list names the files that hold a value); publish_remote_check.py compares what GitHub holds with the copy
without downloading it.  A full clone of the published repository did not get through here (HTTPS, 2026-12-13).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
ROOT = os.path.dirname(BOT)
SKIP_TOP = {'_downloads', 'MUD-ES2', 'MUD-ES2-push', '.git'}
SKIP_REPORT_BUILD = re.compile(r'^(fonts|pages|skel|fonttest|digest-|report-cover\.pdf$|report-body\.pdf$)')
TOOLS_SELF = ('publish_export.py', 'publish_scan.py', 'publish_remote_check.py')     # in bot/tools: their text names the hash's shape


def game_commit_files(dest, commit):
    """MUD-ES2/ in the copy: the tracked files of the game at that commit"""
    os.makedirs(os.path.join(dest, 'MUD-ES2'))
    archive = subprocess.Popen(['git', '-C', os.path.join(ROOT, 'MUD-ES2'), 'archive', '--format=tar', commit],
                               stdout=subprocess.PIPE)
    subprocess.run(['tar', '-x', '-C', os.path.join(dest, 'MUD-ES2')], stdin=archive.stdout, check=True)
    archive.stdout.close()
    if archive.wait() != 0:
        raise SystemExit('git archive failed')


def ignore(directory, names):
    """what shutil.copytree leaves out"""
    rel = os.path.relpath(directory, ROOT)
    out = []
    for n in names:
        p = os.path.join(directory, n)
        if rel == '.' and n in SKIP_TOP:
            out.append(n)
        elif n == '__pycache__' or n.endswith(('.pyc', '.pid')):
            out.append(n)
        elif rel == os.path.join('report-20261213', 'build') and SKIP_REPORT_BUILD.match(n):
            out.append(n)
        elif os.path.isdir(p) and not os.listdir(p) and n.endswith('.lock'):
            out.append(n)                        # a lock directory a watcher has left
    return out


def secrets():
    """the values that must not be published, read from where the originals keep them (never printed)"""
    s = {}
    text = open(os.path.join(BOT, 'tools', 'bark.sh'), encoding='utf-8').read()
    s['bark key'] = [re.search(r"^KEY=(\S+)$", text, re.M).group(1)]
    for name, path in (('game password', 'txlib.py'), ('game password', 'bot.py')):
        code = open(os.path.join(BOT, path), encoding='utf-8').read()
        s.setdefault(name, []).append(re.search(r"^(?:CID, PW, CNAME|CID, PW) = '[a-z]+', '([^']+)'", code, re.M).group(1))
    acc = json.load(open(os.path.join(BOT, 'logs', 'duel-lab', 'accounts.json'), encoding='utf-8'))
    s['lab password'] = sorted({v['password'] for v in acc.values() if isinstance(v, dict) and v.get('password')})
    s['lab shared'] = acc['shiyana']['password']            # the six stand-ins' one; the refresher's is its own
    assert s['lab shared'] in s['lab password'] and len(s['lab shared']) >= 8
    login = open(os.path.join(BOT, 'login.py'), encoding='utf-8').read()
    s['e-mail'] = [re.search(r"email='([^']+@[^']+)'", login).group(1)]
    return s


def replace_once(path, old, new):
    text = open(path, encoding='utf-8').read()
    if text.count(old) != 1:
        raise SystemExit('%s: expected exactly one %r' % (path, old[:50]))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text.replace(old, new))


def scrub(dest, sec):
    """the published code gets its secrets from files that are not published"""
    b = lambda *a: os.path.join(dest, *a)
    lab_pw = sec['lab shared']
    replace_once(b('bot', 'tools', 'bark.sh'), 'KEY=%s\n' % sec['bark key'][0],
                 '# The device key: bot/tools/bark.key (one line, not published; see bark.key.example) or $BARK_KEY.\n'
                 'KEY="${BARK_KEY:-$(cat "$(dirname "$0")/bark.key" 2>/dev/null)}"\n'
                 '[ -n "$KEY" ] || { echo "bark.sh: no device key - put it in bot/tools/bark.key, or export BARK_KEY" >&2; exit 2; }\n')
    with open(b('bot', 'tools', 'bark.key.example'), 'w', encoding='utf-8') as f:
        f.write('你的 Bark 设备密钥（Bark App 里那个 URL 的最后一段），一行\n')
    replace_once(b('bot', 'txlib.py'), "CID, PW, CNAME = 'xingchen', '%s', '顾星尘'\n" % sec['game password'][0],
                 "CID, PW, CNAME = 'xingchen', secret('xingchen'), '顾星尘'      # the password: bot/secrets.json (not published)\n")
    replace_once(b('bot', 'txlib.py'), 'from login import enter, LoginError\n',
                 'from login import enter, LoginError\nfrom secret import secret\n')
    replace_once(b('bot', 'bot.py'), "CID, PW = 'yunwuxin', '%s'\n" % sec['game password'][1],
                 "CID, PW = 'yunwuxin', secret('yunwuxin')          # the password: bot/secrets.json (not published)\n")
    replace_once(b('bot', 'bot.py'), 'from login import enter, LoginError\n', 'from login import enter, LoginError\nfrom secret import secret\n')
    replace_once(b('bot', 'tools', 'duel_lab.py'), "argv[3] if len(argv) > 3 else '%s')" % lab_pw,
                 "argv[3] if len(argv) > 3 else secret(cid))       # the lab's password: bot/secrets.json (not published)")
    text = open(b('bot', 'tools', 'duel_lab.py'), encoding='utf-8').read()
    if not re.search(r'^from secret import secret$', text, re.M):
        replace_once(b('bot', 'tools', 'duel_lab.py'), 'sys.path.insert(0, BOT)\n',
                     'sys.path.insert(0, BOT)\nfrom secret import secret                 # noqa: E402\n')
    with open(b('bot', 'secret.py'), 'w', encoding='utf-8') as f:
        f.write('''"""secret.py - the one place the bot's passwords come from: bot/secrets.json, {"<id>": "<password>"}.
The file is not published (copy secrets.example.json); without it the bot does not log in."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'secrets.json')


def secret(name, default=''):
    try:
        with open(PATH, encoding='utf-8') as f:
            return json.load(f).get(name, default)
    except (OSError, ValueError):
        return default
''')
    with open(b('bot', 'secrets.example.json'), 'w', encoding='utf-8') as f:
        json.dump({'xingchen': '顾星尘的密码', 'yunwuxin': '云无心的密码', 'shiyana': '试剑甲到试剑己共用的密码',
                   'abc': '刷新员（巫师号）的密码'}, f, ensure_ascii=False, indent=2)
        f.write('\n')
    with open(b('bot', 'tools', 'unpack_logs.sh'), 'w', encoding='utf-8') as f:
        f.write('''#!/bin/bash
# unpack_logs.sh - restores the raw session logs (bot/logs/**/session-*.raw.log) out of the .xz copies the
# repository holds; the report cites these files by line number.  Byte for byte what was logged.
# Run from the project root:   bash bot/tools/unpack_logs.sh
# (the .xz files are consumed; in a clone `git checkout -- bot/logs` brings them back)
cd "$(dirname "$0")/../.." || exit 2
find bot/logs -name '*.raw.log.xz' -print0 | xargs -0 -r -P "$(nproc)" xz -d -T1
echo "$(find bot/logs -name '*.raw.log' | wc -l) raw logs restored"
''')
    os.chmod(b('bot', 'tools', 'unpack_logs.sh'), 0o755)
    # the last pass: whatever still holds a secret gets a placeholder in its place
    marks = [(v, '<PASSWORD-%s>' % n.replace(' ', '-')) for n, vs in sec.items() if n not in ('e-mail', 'lab shared')
             for v in vs]
    marks += [(v, 'you@example.com') for v in sec['e-mail']]
    files, hashed = 0, []
    for dp, dns, fns in os.walk(dest):
        if os.path.relpath(dp, dest).split(os.sep)[0] == 'MUD-ES2':
            dns[:] = []
            continue
        for fn in fns:
            p = os.path.join(dp, fn)
            if fn.endswith('.xz'):
                continue
            own = os.path.relpath(dp, dest) == os.path.join('bot', 'tools') and fn in TOOLS_SELF
            data = open(p, 'rb').read()
            new = data
            for v, m in marks:
                new = new.replace(v.encode('utf-8'), m.encode('utf-8'))
            if not own and b'"password":"$' in new:   # the salted hash in copies of the game's login files
                new = re.sub(rb'("password":")[^"]+"', rb'\1<PASSWORD-HASH-REDACTED>"', new)
                hashed.append(os.path.relpath(p, dest))
            if new != data:
                with open(p, 'wb') as f:
                    f.write(new)
                files += 1
    for h in hashed:                                     # the sums on record no longer match these
        d = os.path.dirname(os.path.join(dest, h))
        for _ in range(4):
            if os.path.exists(os.path.join(d, 'SHA256SUMS.txt')):
                with open(os.path.join(d, 'PUBLISHED-COPY.txt'), 'w', encoding='utf-8') as f:
                    f.write('公开副本说明：%s 的 password（游戏存的是加盐的哈希）在公开副本里换成了占位符，\n'
                            '所以它们的 SHA-256 与本目录的 SHA256SUMS.txt 对不上；其余文件与记录一致。原件只在本机。\n'
                            % '、'.join(sorted(x[len(os.path.relpath(d, dest)) + 1:] for x in hashed
                                               if x.startswith(os.path.relpath(d, dest) + os.sep))))
                break
            d = os.path.dirname(d)
    return files


def verify(dest):
    """no secret value anywhere in the copy, the .xz logs decompressed in memory (publish_scan does the looking):
    how many were found, and how many files were read - none read is not a pass"""
    from publish_scan import scan, values                 # it takes secrets() from this file: imported here, not above
    found, hashed, _, files, _, _, errors = scan(dest, values())
    return sum(found.values()) + hashed + errors, files


README = '''# 东方故事Ⅱ（ES2 mudlib）：不作弊打败於兰天武的全过程

一个只发普通游戏指令的 telnet 机器人，带着角色**顾星尘**在《东方故事Ⅱ》里从零练了 **16 天 5 小时 51 分**
（2026-11-27 09:28 建号 → 2026-12-13 15:18:50），不改存档、不动源码，在水烟阁正厅的**第一场比试**里打败了
传功使「大天邪」**於兰天武**。打赢时经验 190,772，封山剑法 123，全程死亡 0 次。

这个仓库是整件事的全貌：游戏、机器人、每一份证据，以及一份 35 页的报告。

**报告：[`report-20261213/顾星尘攻略全记录-20261213.pdf`](report-20261213/顾星尘攻略全记录-20261213.pdf)**
——任务、探索、打法的形成、困难与意外、反思、十三张游戏截图、模型能力的说明。

## 目录

| 路径 | 是什么 |
| --- | --- |
| `MUD-ES2/` | 游戏：FluffOS 驱动的配置、ES2 mudlib（1,816 个 LPC 文件）、网页客户端。是 [zhtxiii/MUD-ES2](https://github.com/zhtxiii/MUD-ES2) 在提交 `9271cfd` 的全部 2,769 个文件，也就是训练期间服务器实际运行的那一份（仓库里的 `fluffos_src` 只是另一个仓库的子模块引用，不在其中）；游戏的提交历史在那个仓库里 |
| `bot/` | 机器人：调度器 `tx_run.py`、比武代码 `tx_duel.py`、补丁与演练 `tools/`、每个补丁之前的备份 `backups/` |
| `bot/logs/` | 运行记录：每一班会话的原始日志（逐字节，含颜色码）、`long.out`、逐项活动 `run_events.log`、比武实验室六个替身角色的记录 |
| `evidence/` | 证据：从 `INDEX.md` 进；`於兰天武/E-迁移Linux与调度器重写-20261205.txt` 是 12-05 起的工作日志（写报告时 3,126 行，更正都在原地用【】标出）；`duel/` 是打赢那一场的逐字记录与存档副本 |
| `report-20261213/` | 报告的 PDF、生成它的脚本、十三张截图及其来源清单 |
| `run/` | 启动与停止脚本、systemd 用户单元 |
| `README-迁移说明.md` | 12-05 迁移到 Linux 的详细说明（环境、调度器、问题清单） |

## 怎么读

1. 先看报告（35 页）。每一句话都能在 `evidence/` 和 `bot/logs/` 里找到出处，报告附录 B 列了入口。
2. 原始会话日志在仓库里是 xz 压缩的（485 个文件，压前 464 MB）。要看时还原，解开后与当时写下的逐字节相同：

   ```bash
   bash bot/tools/unpack_logs.sh
   python3 -X utf8 bot/tools/rawview.py bot/logs/xingchen/session-20261213-083830.raw.log show 296595 296623   # 打赢的那一场
   ```

3. 游戏的规则是从源码里读出来的，`evidence/於兰天武/` 下的各份记录都写着文件、函数、行号。

## 怎么跑

- **游戏服务器**：`run/start-mud.sh`（监听 127.0.0.1:4000）。驱动和 ICU 数据不在仓库里：把 FluffOS `2026.1101`
  的 linux-static 版和 ICU 73.2 的 `icudt73l.dat` 放到 `_downloads/fluffos-2026.1101/` 下，位置见脚本开头。
  systemd 用户单元在 `run/systemd-user/`。
- **机器人**：密码不随仓库发布。复制 `bot/secrets.example.json` 为 `bot/secrets.json` 并填上密码；Bark 推送的
  设备密钥放在 `bot/tools/bark.key`（或环境变量 `BARK_KEY`）。之后 `python3 -X utf8 bot/tx_run.py [分钟]`。
- **重新生成报告**：`~/.venvs/zcode-pdf/bin/python -X utf8 -W ignore report-20261213/build/build_report.py`
  （需要 ReportLab、pypdf、PyMuPDF、fontTools 和系统里的 Noto Sans CJK；字体由 `bot/tools/cjk_ttf.py` 现转）。
  报告脚本里的项目根目录是写死的本机路径（`report_lib.py` 的 `ROOT`），换机器要改。

## 这份公开副本和原始目录的差别

只做了四件事，原始文件一个都没有改：

1. 去掉密钥：Bark 设备密钥、两个游戏账号的密码、比武实验室替身的密码、建号时填的电子邮箱，以及证据里两份登录存档副本的密码哈希。代码改为从未发布的
   `bot/secrets.json`、`bot/tools/bark.key` 读取；文档里换成占位符。生成这份副本的脚本是 `bot/tools/publish_export.py`，
   它最后会整棵树再查一遍，确认一个密钥都不剩。
2. 不带 `_downloads/`（1.2 GB 的第三方下载）和报告的中间产物（转换出来的字体、页图、试排文件）。
3. 原始会话日志逐个 xz 压缩。
4. `MUD-ES2/` 取的是已推送的那一版（`9271cfd`），运行期日志 `mudlib/log/` 与存档 `mudlib/data/` 不在其中。

## 谁做的

练功的规则、机器人和这份报告由智能体 ZCode 完成；2026-12-05 16:48 之后的记录写明所用模型是 GLM-5.4，
更早的记录（11-25 到 11-30）没有写明。几处拿不准算不算作弊的地方由仓库主人裁定，原话收在报告第一章。
'''


def write_repo_files(dest):
    with open(os.path.join(dest, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(README)
    with open(os.path.join(dest, '.gitignore'), 'w', encoding='utf-8') as f:
        f.write('''# secrets (the *.example files are published)
bot/secrets.json
bot/tools/bark.key
# third-party downloads: the driver and its ICU data (see README)
_downloads/
# run-time
__pycache__/
*.pyc
*.pid
# the repository keeps the raw session logs xz-compressed; these are the unpacked copies
bot/logs/**/*.raw.log
# rebuilt on demand
report-20261213/build/fonts/
report-20261213/build/pages/
report-20261213/build/report-cover.pdf
report-20261213/build/report-body.pdf
''')


def compress(dest):
    logs = []
    for dp, dns, fns in os.walk(os.path.join(dest, 'bot', 'logs')):
        logs += [os.path.join(dp, f) for f in fns if f.endswith('.raw.log')]
    before = sum(os.path.getsize(p) for p in logs)

    def one(p):
        subprocess.run(['xz', '-6', p], check=True)
        return os.path.getsize(p + '.xz')
    with ThreadPoolExecutor(max_workers=max(2, (os.cpu_count() or 2) - 1)) as ex:
        after = sum(ex.map(one, logs))
    return len(logs), before, after


def sizes(dest):
    """files and bytes of the copy, .git not counted"""
    total = n = 0
    for dp, dns, fns in os.walk(dest):
        dns[:] = [d for d in dns if d != '.git']
        for f in fns:
            total += os.path.getsize(os.path.join(dp, f))
            n += 1
    return n, total


def build(dest, commit):
    """the copy, made new in dest, which is empty"""
    os.makedirs(dest)
    sec = secrets()
    game_commit_files(dest, commit)
    for name in sorted(os.listdir(ROOT)):
        if name in SKIP_TOP:
            continue
        src = os.path.join(ROOT, name)
        if os.path.isdir(src):                 # the report's intermediates are left out by ignore()
            shutil.copytree(src, os.path.join(dest, name), ignore=ignore, symlinks=True)
        else:
            shutil.copy2(src, os.path.join(dest, name))
    changed = scrub(dest, sec)
    write_repo_files(dest)
    n, before, after = compress(dest)
    return changed, n, before, after


def same(a, b):
    """two files - or two symbolic links - with the same content?"""
    if os.path.islink(a) or os.path.islink(b):
        return os.path.islink(a) and os.path.islink(b) and os.readlink(a) == os.readlink(b)
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    with open(a, 'rb') as fa, open(b, 'rb') as fb:
        while True:
            x, y = fa.read(1 << 20), fb.read(1 << 20)
            if x != y:
                return False
            if not x:
                return True


def refresh(new, dest):
    """the new copy put in place of the old one file by file; the old one's .git stays.
    Returns the paths replaced and the paths the tree does not have any more (deleted)."""
    def copy(src, dst):
        shutil.copy2(src, dst, follow_symlinks=False)

    replaced, deleted = [], []
    for dp, dns, fns in os.walk(dest):
        if dp == dest:
            dns[:] = [d for d in dns if d != '.git']
        for fn in fns:
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, dest)
            q = os.path.join(new, rel)
            if not os.path.lexists(q):
                os.remove(p)
                deleted.append(rel)
            elif not same(p, q):
                os.remove(p)                    # whatever it was - mode, link, file - the new one takes its place
                copy(q, p)
                replaced.append(rel)
    for dp, dns, fns in os.walk(new):
        for d in dns:
            os.makedirs(os.path.join(dest, os.path.relpath(os.path.join(dp, d), new)), exist_ok=True)
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), new)
            if not os.path.lexists(os.path.join(dest, rel)):
                copy(os.path.join(dp, fn), os.path.join(dest, rel))
                replaced.append(rel)
    for dp, dns, fns in os.walk(dest, topdown=False):   # directories only the old copy had
        if dp != dest and not os.listdir(dp):
            os.rmdir(dp)
    return sorted(replaced), sorted(deleted)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dest')
    ap.add_argument('--game-commit', default='9271cfd')
    ap.add_argument('--refresh', action='store_true',
                    help='dest is the copy made earlier, with its .git: its files are replaced one by one, .git stays')
    a = ap.parse_args()
    dest = os.path.abspath(a.dest)
    if a.refresh:
        if not os.path.isdir(os.path.join(dest, '.git')):
            raise SystemExit('%s is not an earlier copy with a .git' % dest)
        out = dest + '.new'
        if os.path.lexists(out):
            raise SystemExit('%s is in the way' % out)
    else:
        out = dest
        if os.path.exists(dest) and os.listdir(dest):
            raise SystemExit('%s exists and is not empty' % dest)
    try:
        changed, n, before, after = build(out, a.game_commit)
        replaced, deleted = refresh(out, dest) if a.refresh else ((), ())
    finally:
        if a.refresh and os.path.isdir(out):
            shutil.rmtree(out)
    left, files = verify(dest)
    _, total = sizes(dest)
    print('game: MUD-ES2 at %s | raw logs: %d files, %.1f MB -> %.1f MB (.xz) | last pass changed %d file(s)' % (
        a.game_commit, n, before / 1048576, after / 1048576, changed))
    if a.refresh:
        print('refreshed %s: %d file(s) replaced, %d deleted' % (dest, len(replaced), len(deleted)))
        for rel in replaced + ['(deleted) ' + r for r in deleted]:
            print('   ' + rel)
    print('secret values left in the copy: %d | files read: %d | %.1f MB' % (left, files, total / 1048576))
    return 0 if left == 0 and files else 1


if __name__ == '__main__':
    sys.exit(main())
