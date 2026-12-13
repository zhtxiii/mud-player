# -*- coding: utf-8 -*-
"""One-off patch of make_index.py.

* tell the save as it was at 01:06 (read-only copy) apart from the current save;
* record the logins made after the goal and whether they changed anything;
* take the creation time from the save's `birthday` (07:31:01) instead of the
  first transcript (07:47, whose label reads "角色创建完成");
* list the login guide and its demo transcripts among the files.
"""
import ast

p = 'make_index.py'
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'


def rep(old, new):
    global s
    old, new = old.replace('\n', nl), new.replace('\n', nl)
    assert s.count(old) == 1, (s.count(old), old[:70])
    s = s.replace(old, new)


# ---- constants -------------------------------------------------------------
rep("SAVE = os.path.join(REPO, 'mudlib', 'data', 'user', 'y', 'yunwuxin.o')\n",
    "SAVE = os.path.join(REPO, 'mudlib', 'data', 'user', 'y', 'yunwuxin.o')\n"
    "FINAL_SNAPS = sorted(glob.glob(os.path.join(EV, 'save-snapshots', 'FINAL_QUIT_*_yunwuxin.o')))\n"
    "SESSIONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')\n"
    "ANSI = re.compile(chr(27) + re.escape('[') + '[0-9;?]*[ -/]*[@-~]')\n")

# ---- incidents after the goal ---------------------------------------------
rep("主动 `surrender` 结束切磋。'),\n",
    "主动 `surrender` 结束切磋。'),\n"
    "    ('11-26 01:06 之后', '目标达成后，为了核对状态和整理文档，角色又有过几次普通登录，只用 `hp`、`look`、`who`、`i`、`help` 等查看类指令和 `save`，'\n"
    "                       '没有战斗。04:22 一次 `quit` 被帮助信息的分页吞掉，角色以断线状态停留了不到一分钟，重新连线后正常退出。'),\n")

# ---- helpers ---------------------------------------------------------------
rep("def parse_transcript(path):\n",
    "def created():\n"
    "    \"\"\"When the game created the character (the save's `birthday`).\"\"\"\n"
    "    import datetime\n"
    "    try:\n"
    "        m = re.search('\"birthday\":([0-9]+)', open(SAVE, encoding='utf-8', errors='replace').read())\n"
    "    except OSError:\n"
    "        return None\n"
    "    return datetime.datetime.fromtimestamp(int(m.group(1))).strftime('%Y-%m-%d %H:%M:%S') if m else None\n"
    "\n"
    "\n"
    "def after_goal():\n"
    "    \"\"\"Sessions logged in after the final `quit` of the run: (count, exps shown, sessions with combat).\"\"\"\n"
    "    if not FINAL_SNAPS or not os.path.isdir(SESSIONS):\n"
    "        return 0, set(), 0\n"
    "    t0 = os.path.getmtime(FINAL_SNAPS[-1])\n"
    "    n, exps, fights = 0, set(), 0\n"
    "    for f in sorted(glob.glob(os.path.join(SESSIONS, 'session-*.raw.log')) + glob.glob(os.path.join(SESSIONS, 'manual-*.raw.log'))):\n"
    "        if os.path.getmtime(f) <= t0:\n"
    "            continue\n"
    "        t = ANSI.sub('', open(f, encoding='utf-8', errors='replace').read())\n"
    "        n += 1\n"
    "        exps.update(int(x) for x in re.findall('经验：[ ]*([0-9]+)', t))\n"
    "        fights += int(bool(re.search('切磋|承让|加油|看招|奉陪|攻击', t)))\n"
    "    return n, exps, fights\n"
    "\n"
    "\n"
    "def parse_transcript(path):\n")

# ---- section 1: the 01:06 save vs the current one --------------------------
rep("    L.append('- 最终存档（01:06 用正常的 `quit` 指令退出后游戏写出）SHA-256：`%s`' % cur_sha)\n",
    "    fin, fin_sha = fields(FINAL_SNAPS[-1]) if FINAL_SNAPS else (None, None)\n"
    "    L.append('- 到达目标后用正常的 `quit` 指令退出，游戏在 01:06 写出的存档 SHA-256：`%s`（只读副本 `save-snapshots/%s`）' % (\n"
    "        fin_sha, os.path.basename(FINAL_SNAPS[-1]) if FINAL_SNAPS else '?'))\n"
    "    L.append('- 当前存档 `%s`：实战经验 `%s`，SHA-256 `%s`。' % (os.path.basename(SAVE), (cur or {}).get('combat_exp'), cur_sha))\n"
    "    n, exps, fights = after_goal()\n"
    "    if n:\n"
    "        L.append('- 01:06 之后的登录（目标已达成）：`bot/logs/` 里留有 %d 份会话记录（`session-*.raw.log`、`manual-*.raw.log`），%s，%s。'\n"
    "                 '登录和退出会让游戏重写存档，所以当前存档的哈希与 01:06 那份不同；实战经验%s。' % (\n"
    "                     n,\n"
    "                     ('每份记录里游戏显示的实战经验都是 %s' % '、'.join(map(str, sorted(exps)))) if exps else '这些记录里没有查看过经验',\n"
    "                     '其中没有任何战斗' if not fights else '注意：其中 %d 份含战斗记录' % fights,\n"
    "                     '没有变化' if cur and fin and cur.get('combat_exp') == fin.get('combat_exp') else '有变化'))\n")

# ---- section 1: creation time ----------------------------------------------
rep("            main[0]['time'], next((r['time'] for r in main if r['file'].startswith('M10000_')), '?')))\n",
    "            created() or main[0]['time'], next((r['time'] for r in main if r['file'].startswith('M10000_')), '?')))\n"
    "        m0 = sorted(glob.glob(os.path.join(EV, 'save-snapshots', 'M0_*_yunwuxin.o')))\n"
    "        if created() and m0:\n"
    "            f0, _ = fields(m0[0])\n"
    "            a0 = re.search('\"mud_age\":([0-9]+)', open(m0[0], encoding='utf-8', errors='replace').read())\n"
    "            L.append('- 创建时间取自存档的 `birthday` 字段（与服务器登录日志一致）。最早一份记录 %s 的标题是“角色创建完成”，'\n"
    "                     '那是机器人第一次运行时贴的标签，不是建号的时刻：它附带的存档副本里实战经验是 %s，在线累计 %s 秒。' % (\n"
    "                         main[0]['time'], (f0 or {}).get('combat_exp'), a0.group(1) if a0 else '?'))\n")

# ---- section 7: files ------------------------------------------------------
rep("    L.append('- `打法与心得.md`：到达 10000 的打法、依据的规则和经验总结')\n",
    "    L.append('- `打法与心得.md`：到达 10000 的打法、依据的规则和经验总结')\n"
    "    L.append('- `登录指南.md`：怎样用这个角色登录进去看（账号、启动服务器、常用指令、退出规则、路线、注意事项）')\n"
    "    L.append('- `登录演示.txt`、`登录演示-指令一览.txt`、`登录演示-常用指令.txt`：登录后几条查看类指令的真实游戏输出')\n")
rep("*.raw.log`；状态采样：",
    "*.raw.log`，目标达成后手工登录的会话 `manual-*.raw.log`；状态采样：")

ast.parse(s)
open(p, 'w', encoding='utf-8', newline='').write(s)
print('patched make_index.py')
