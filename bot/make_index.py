# -*- coding: utf-8 -*-
"""make_index.py - build evidence/INDEX.md and evidence/INDEX.html.

Collects the milestone transcripts, the read-only copies of the save file the
game wrote, the final verification and environment facts into one document.
Reads only (apart from writing INDEX.md / INDEX.html).
"""
import glob
import hashlib
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
EV = r'C:\Users\project\mud\evidence'
REPO = r'C:\Users\project\mud\MUD-ES2'
SAVE = os.path.join(REPO, 'mudlib', 'data', 'user', 'y', 'yunwuxin.o')
FINAL_SNAPS = sorted(glob.glob(os.path.join(EV, 'save-snapshots', 'FINAL_QUIT_*_yunwuxin.o')))
SESSIONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
ANSI = re.compile(chr(27) + re.escape('[') + '[0-9;?]*[ -/]*[@-~]')
INCIDENTS = [
    ('11-25 08:02', '角色第一次也是唯一一次死亡（当时经验 1）。保留下来的最早一份会话日志（08:02 重连后）显示武馆弟子一见面就'
                 '大叫「我宰了你」并下杀手；按机器人当时的设计，起因是此前对武馆弟子用致命的 `kill` 代替了切磋，'
                 '而 08:02 之前的会话日志没有保留。此后机器人只用非致命的 `fight` 切磋，并避开会主动下杀手的房间。'),
    ('11-25 09:40', '被游戏自带的反机器人检查踢下线（同一条指令连续输入超过 30 次，当时是在重复 `get coin`）。'
                 '被踢时游戏会让角色退出并把随身物品丢在原地，两个水袋、竹剑和包子落在「福林酒楼2」，10:22 走回去捡回。'),
    ('11-25 10:23', '去晚月庄「小花池」灌水时中了火玫瑰毒（通往水池的更衣室禁止男性进入）。毒素每拍扣 20 点有效神，'
                 '有效神最低降到 5 点后毒自行解除，差一拍就会死亡。此后只在南门广场和晚月庄傍厅取水。'),
    ('11-25 12:21', '唯一一次主动致命攻击：`kill` 击杀福林酒楼的汤掌柜（战斗经验 1000），从尸体上取银 15 两，'
                 '在兵器屋花 5 两买了单刀，并向师父学了 blade 基本技能。记录见 Q1。'),
    ('11-25 14:59 / 16:06', '两次快速穿过卧龙岗（强盗会威胁下杀手）。强盗手持的刀没有映射技能，在这个 mudlib 里攻击是空的，'
                        '两次都只收到威胁、没有挨打。'),
    ('11-25 19:49 / 21:18 / 11-26 00:15', '非致命切磋中被三个伙计的连击打昏三次，每次 30–100 秒后自动苏醒，'
                                      '有效气保持 100、经验没有损失。此后 bot 在气血低于 50% 时主动 `surrender` 结束切磋。'),
    ('11-26 01:06 之后', '目标达成后，为了核对状态和整理文档，角色又有过几次普通登录，只用查看类指令、`save` 和在绮云镇里走动'
                       '（逃跑比例重新设过一次，数值没变），没有战斗。'
                       '04:22 一次 `quit` 被帮助信息的分页吞掉，角色以断线状态停留了不到一分钟，重新连线后正常退出。'),
    ('11-26 04:48 / 11-27 08:00–08:12', '04:48:11 有一次不是机器人做的登录（服务器登录日志有记录，应该是用户本人用 `play.cmd` 进去看）。'
                                   '11-27 08:00–08:12 为了验证一处代码修复和调查玄智和尚的收徒流程，启动过服务器，'
                                   '并新建了一个一次性测试角色 `shiseng` 走路、做拜师流程（记录见 `调查-*.txt`）；云无心没有登录。'
                                   '测试角色的存档随后被手工删除。这些都发生在目标达成之后，见第 1 节“达标之后”。'),
]
# Changes made after the goal was reached, at the user's request (not part of the run).
LATER_CODE = {
    'mudlib/d/waterfog/guildhall.c': '2026-11-27 应用户要求修复：水烟阁正厅引用三个 NPC 的路径少了斜杠'
                                     '（`CLASS_D("fighter") + "champion"` 应为 `CLASS_D("fighter") + "/champion"`，共 3 行）。'
                                     '修复前连在世界里的那个房间放不出任何 NPC；修复后进游戏确认三个 NPC 都在，见 `调查-水烟阁修复.txt`',
}
LATER_NOTES = [
    '2026-11-27 08:00–08:12 为验证上述修复并调查玄智和尚的收徒流程，另建过一次性测试角色 `shiseng`（测试僧），'
    '只走了路和做了拜师流程，没有碰云无心。测完后它的两个存档文件（`data/user/s/shiseng.o`、`data/login/s/shiseng.o`）'
    '是手工删除的，因为游戏自带的 `suicide -f` 在这个版本里不生效（角色会永久停在忙碌状态，不会被删除）。'
    '除此之外没有任何存档被手工改过。',
]


def git(*args):
    try:
        return subprocess.run(['git', '-C', REPO] + list(args), capture_output=True, text=True,
                              encoding='utf-8', errors='replace').stdout.strip()
    except OSError as e:
        return '(git unavailable: %s)' % e


def fields(path):
    try:
        d = open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return None, None
    one = re.compile(r'"(combat_exp|potential|learned_points|score|MKS|PKS|bellicosity|age|max_kee)":(-?\d+)')
    f = dict((k, int(v)) for k, v in one.findall(d))
    m = re.search(r'"skills":\s*(\(\[[\s\S]*?\]\))', d)
    if m:
        f['skills'] = ' '.join(m.group(1).split())
    m = re.search(r'"family_name":"([^"]+)"', d)
    if m:
        f['family'] = m.group(1)
    return f, hashlib.sha256(d.encode('utf-8')).hexdigest()


def created():
    """When the game created the character (the save's `birthday`)."""
    import datetime
    try:
        m = re.search('"birthday":([0-9]+)', open(SAVE, encoding='utf-8', errors='replace').read())
    except OSError:
        return None
    return datetime.datetime.fromtimestamp(int(m.group(1))).strftime('%Y-%m-%d %H:%M:%S') if m else None


def after_goal():
    """Sessions logged in after the final `quit` of the run: (count, exps shown, sessions with combat)."""
    if not FINAL_SNAPS or not os.path.isdir(SESSIONS):
        return 0, set(), 0
    t0 = os.path.getmtime(FINAL_SNAPS[-1])
    n, exps, fights = 0, set(), 0
    for f in sorted(glob.glob(os.path.join(SESSIONS, 'session-*.raw.log')) + glob.glob(os.path.join(SESSIONS, 'manual-*.raw.log'))):
        if os.path.getmtime(f) <= t0:
            continue
        t = ANSI.sub('', open(f, encoding='utf-8', errors='replace').read())
        n += 1
        exps.update(int(x) for x in re.findall('经验：[ ]*([0-9]+)', t))
        fights += int(bool(re.search('切磋|承让|加油|看招|奉陪|攻击', t)))
    return n, exps, fights


def later_changes():
    """Tracked files modified in the working tree and described in LATER_CODE:
    {path: (added, removed, why)}."""
    out = {}
    for l in git('diff', '--numstat').splitlines():
        parts = l.split('\t')
        if len(parts) == 3 and parts[2] in LATER_CODE:
            out[parts[2]] = (int(parts[0]), int(parts[1]), LATER_CODE[parts[2]])
    return out


def parse_transcript(path):
    t = open(path, encoding='utf-8', errors='replace').read()
    r = {'file': os.path.basename(path), 'text': t}
    m = re.search(r'里程碑 (\S+)：(.*)', t)
    if m:
        r['label'], r['title'] = m.group(1), m.group(2).strip()
    m = re.search(r'记录时间（本机时钟）：(.*)', t)
    r['time'] = m.group(1).strip() if m else ''
    m = re.search(r'经验：\s*(\d+)', t)
    r['exp'] = int(m.group(1)) if m else None
    m = re.search(r'潜能：\s*(\d+)', t)
    r['pot'] = int(m.group(1)) if m else None
    m = re.search(r'气：\s*(\d+)/\s*(\d+)', t)
    r['kee'] = '%s/%s' % (m.group(1), m.group(2)) if m else ''
    m = re.search(r'东方故事Ⅱ已经执行了(.+?)\n', t)
    r['uptime'] = m.group(1).strip() if m else ''
    m = re.search(r'SHA-256：([0-9a-f]{64})', t)
    r['sha'] = m.group(1) if m else ''
    sk = re.findall(r'^\s*(□?)\s*(\S+) \(([^)]+)\)\s*-\s*(\S+) (\d+)/(\d+)\s*$', t, re.M)
    r['skills'] = ['%s%s(%s) %s/%s' % ('[启用]' if x[0] else '', x[1], x[2], x[3], x[4]) for x in sk]
    return r


def main():
    rows = []
    for f in sorted(glob.glob(os.path.join(EV, 'transcripts', '*.txt'))):
        rows.append(parse_transcript(f))
    rows.sort(key=lambda r: r['time'])
    # the bot re-recorded a milestone after every restart during the first hour: keep the
    # first recording of each milestone label in the timeline, count the others
    main, dups, seen = [], {}, set()
    for r in rows:
        lab = r['file'].split('_')[0]                 # M500, S486, T2600, Q1, J1, FINAL ...
        if not r.get('label'):
            r['label'] = '' if lab in ('S', 'FINAL') or re.fullmatch(r'S\d+', lab) else lab
        if re.fullmatch(r'M\d+', lab):
            if lab in seen:
                dups[lab] = dups.get(lab, 0) + 1
                continue
            seen.add(lab)
        main.append(r)
    cur, cur_sha = fields(SAVE)
    final_txt = ''
    try:
        final_txt = open(os.path.join(EV, 'final_verify.txt'), encoding='utf-8').read().strip()
    except OSError:
        pass
    status = git('status', '--short')
    head = git('log', '-1', '--format=%H %ad %s', '--date=iso')

    L = []
    L.append('# 证据索引：角色「云无心」(yunwuxin) 练到 10000 实战经验')
    L.append('')
    L.append('## 1. 结论')
    L.append('')
    L.append('角色 **云无心**（id `yunwuxin`）的实战经验：**%s**（游戏存档 `%s` 中的 `combat_exp`）。' % (
        (cur or {}).get('combat_exp'), os.path.basename(SAVE)))
    L.append('')
    fin, fin_sha = fields(FINAL_SNAPS[-1]) if FINAL_SNAPS else (None, None)
    L.append('- 到达目标后用正常的 `quit` 指令退出，游戏在 01:06 写出的存档 SHA-256：`%s`（只读副本 `save-snapshots/%s`）' % (
        fin_sha, os.path.basename(FINAL_SNAPS[-1]) if FINAL_SNAPS else '?'))
    L.append('- 当前存档 `%s`：实战经验 `%s`，SHA-256 `%s`。' % (os.path.basename(SAVE), (cur or {}).get('combat_exp'), cur_sha))
    n, exps, fights = after_goal()
    if n:
        L.append('- 01:06 之后的登录（目标已达成）：`bot/logs/` 里留有 %d 份会话记录（`session-*.raw.log`、`manual-*.raw.log`），%s，%s。'
                 '登录和退出会让游戏重写存档，所以当前存档的哈希与 01:06 那份不同；实战经验%s。' % (
                     n,
                     ('记录里游戏每次显示的实战经验都是 %s' % '、'.join(map(str, sorted(exps)))) if exps else '这些记录里没有查看过经验',
                     '其中没有任何战斗' if not fights else '注意：其中 %d 份含战斗记录' % fights,
                     '没有变化' if cur and fin and cur.get('combat_exp') == fin.get('combat_exp') else '有变化'))
    if cur:
        L.append('- 存档关键字段：实战经验 `%s`、潜能 `%s`（其中 `%s` 已用于向师父请教）、评价 `%s`、杀气 `%s`、击杀 NPC 次数 `%s`' % (
            cur.get('combat_exp'), cur.get('potential'), cur.get('learned_points'), cur.get('score'),
            cur.get('bellicosity'), cur.get('MKS')))
        m = re.search(r'"family_name":"([^"]+)"', cur.get('family', ''))
        if m:
            L.append('- 门派：`%s`' % m.group(1))
    if final_txt:
        for l in final_txt.split('\n')[1:]:
            if l.startswith('exp shown'):
                L.append('- 退出前用一次独立连接读取 `hp`，显示实战经验：%s' % l.split(':', 1)[1].strip())
            elif l.startswith('copy:'):
                L.append('- 退出后存档的只读副本：`%s`' % l.split(':', 1)[1].strip())
    if len(main) > 1:
        L.append('- 耗时：角色创建 %s → 到达 10000 经验 %s（含中途排查和修改机器人的时间）' % (
            created() or main[0]['time'], next((r['time'] for r in main if r['file'].startswith('M10000_')), '?')))
        m0 = sorted(glob.glob(os.path.join(EV, 'save-snapshots', 'M0_*_yunwuxin.o')))
        if created() and m0:
            f0, _ = fields(m0[0])
            e0 = (f0 or {}).get('combat_exp')
            a0 = re.search('"mud_age":([0-9]+)', open(m0[0], encoding='utf-8', errors='replace').read())
            L.append('- 创建时间取自存档的 `birthday` 字段（与服务器登录日志一致）。最早一份记录 %s 的标题是“角色创建完成”，'
                     '那是机器人第一次运行时贴的标签，不是建号的时刻：它附带的存档副本里%s，在线累计 %s 秒。' % (
                         main[0]['time'],
                         ('实战经验是 %d' % e0) if e0 is not None else '还没有实战经验这一项（游戏里显示为 0）',
                         a0.group(1) if a0 else '?'))
    L.append('- 全程只通过普通 telnet 客户端发游戏指令（机器人“打字”），存档快照是游戏自己的 `save` / `quit` 写出后的**只读副本**。')
    L.append('- 达到 10000 的过程中未修改 mudlib 代码，未编辑存档，未使用巫师指令（登录时权限显示为 `(player)`）。')
    L.append('- **达标之后**（应用户要求）做过的事，不属于冲 10000 的过程：')
    later = later_changes()
    for f, why in LATER_CODE.items():
        if f in later:
            L.append('    - 改过 `%s`（+%d −%d 行）：%s' % (f, later[f][0], later[f][1], why))
        else:
            L.append('    - 曾改过 `%s`（当前工作区里已看不到这处差异）：%s' % (f, why))
    L.append('    - 修改代码之前生成的索引副本：`INDEX.before-code-fix-20261127.md`（2026-11-26 04:45），'
             '其中记录的仓库状态只有那两条 `D`。')
    for n in LATER_NOTES:
        L.append('    - %s' % n)
    L.append('')
    L.append('## 2. 环境')
    L.append('')
    L.append('- 代码仓库：https://github.com/zhtxiii/MUD-ES2 ，提交 `%s`' % head)
    L.append('- 驱动：FluffOS 官方 Release v2026.1101.0 (windows-x86_64)，监听 127.0.0.1:4000')
    L.append('- 启动脚本：`C:\\Users\\project\\mud\\run\\start-mud.ps1`（仓库外；由仓库的 bin/config.ES2.in 生成运行配置）')
    L.append('- 仓库工作区状态（`git status --short`）：')
    for l in (status.splitlines() or ['(clean)']):
        L.append('    - `%s`' % l.replace('`', ''))
    L.append('  （两条 `D` 是 Windows 不允许的文件名：一个是 `torn_pink_cloth.c` 的完全相同副本，一个是空文件，均未检出，不影响游戏。')
    if [l for l in status.splitlines() if not l.startswith('D ')]:
        L.append('  其余条目是达标之后应用户要求做的改动，见第 1 节“达标之后”；'
                 '游戏运行时写出的存档和日志在被忽略的 `data/`、`log/` 目录里，不在这份清单中）')
    else:
        L.append('  已跟踪的文件没有任何改动（`git diff` 为空）；'
                 '游戏运行时写出的存档和日志在被忽略的 `data/`、`log/` 目录里，不在这份清单中）')
    L.append('- 仓库在 Windows 上遇到的已知问题（都没有改代码，只在运行方式上绕开）：`score` 等用到 localtime 的指令在本机报错，'
             '所以证据一律用 `hp`；断线超时后的 `user_dump` 会报一条错误；角色持武器但没有映射对应技能时攻击动作是空的。')
    L.append('')
    L.append('## 3. 角色时间线')
    L.append('')
    L.append('| 本机时间 | 里程碑 | 实战经验 | 潜能 | 气(当前/上限) | 服务器已运行 | 存档 SHA-256(前16位) | 记录文件 |')
    L.append('|---|---|---:|---:|---|---|---|---|')
    for r in main:
        L.append('| %s | %s %s | %s | %s | %s | %s | `%s` | [%s](transcripts/%s) |' % (
            r['time'], r.get('label', ''), r.get('title', ''), r['exp'], r['pot'], r['kee'], r['uptime'],
            (r['sha'] or '')[:16], r['file'], r['file']))
    L.append('')
    L.append('说明：`M*` 是各经验节点第一次到达时的记录；`S*` 是每次机器人正常停下存盘时的记录（经验值连续递增，可以看到全程没有跳跃）；'
             '`J1` 拜师、`Q1` 击杀买刀、`T*` 更换练习地点；`FINAL` 是到达目标后的独立复核。')
    L.append('')
    if dups:
        L.append('第一小时里机器人每次重启都会把已到过的节点重新记录一遍，这些重复快照（%d 份）仍保留在 `transcripts/` 里，未列入上表：%s。' % (
            sum(dups.values()), '、'.join('%s×%d' % (k, v) for k, v in sorted(dups.items(), key=lambda x: int(x[0][1:])))))
        L.append('')
    L.append('## 4. 过程中的意外')
    L.append('')
    for when, what in INCIDENTS:
        L.append('- **%s**：%s' % (when, what))
    L.append('')
    L.append('## 5. 机器人用到的游戏指令')
    L.append('')
    L.append('`hp` `skills` `uptime` `look` `i` `score`(报错) `save` `quit`；移动 `go`/方向与 `open`（门）；'
             '`apprentice`（拜师）`learn`（向师父请教）`enable` `abandon` `wield` `unwield`；'
             '切磋 `fight` `surrender` `set wimpy`；饮水 `drink` `fill` `get` `drop`；`buy`；致命的 `kill` 只用过两次：'
             '开局对武馆弟子（见第 4 节第一条）和 12:21 对汤掌柜。')
    L.append('')
    L.append('## 6. 各节点技能')
    L.append('')
    for r in main:
        if re.fullmatch(r'M\d+', r.get('label', '')) or r.get('label', '').startswith('FINAL'):
            L.append('- **%s %s**（%s，经验 %s）：%s' % (r.get('label', ''), r.get('title', ''), r['time'], r['exp'],
                                                     '、'.join(r['skills']) or '(无技能)'))
    L.append('')
    L.append('## 7. 文件说明')
    L.append('')
    L.append('- `transcripts/*.txt`：各节点的完整游戏内输出（`uptime` / `hp` / `skills` / `save` 等）')
    L.append('- `save-snapshots/*_yunwuxin.o`：对应时刻存档文件的只读副本（SHA-256 见各记录文件）')
    L.append('- `final_verify.txt`：到达目标后独立复核并用 `quit` 正常退出后的存档哈希')
    L.append('- `milestones.log`：节点流水（一行一个）')
    L.append('- `打法与心得.md`：到达 10000 的打法、依据的规则和经验总结')
    L.append('- `登录指南.md`：怎样用这个角色登录进去看（账号、启动服务器、常用指令、退出规则、路线、注意事项）')
    L.append('- `登录演示.txt`、`登录演示-指令一览.txt`、`登录演示-常用指令.txt`：登录后几条查看类指令的真实游戏输出')
    L.append('- `调查-水烟阁修复.txt`、`调查-玄智和尚.txt`、`调查-玄智和尚-出家后拜师.txt`：2026-11-27 达标之后的调查记录'
             '（一处代码修复的验证、玄智和尚的收徒流程），用一次性测试角色做的，不是冲 10000 的证据')
    L.append('- `INDEX.before-code-fix-20261127.md` / `.html`：修改仓库代码之前（2026-11-26 04:45）生成的索引副本')
    L.append('- 完整会话原始日志：`C:\\Users\\project\\mud\\bot\\logs\\session-*.raw.log`，目标达成后手工登录的会话 `manual-*.raw.log`；状态采样：`bot\\logs\\stats.csv`；'
             '机器人程序：`bot\\bot3.py`（及它复用的 `bot.py` / `bot2.py` / `sim.py`）')
    open(os.path.join(EV, 'INDEX.md'), 'w', encoding='utf-8').write(chr(10).join(L) + chr(10))

    import html
    H = ['<!doctype html><html lang="zh"><head><meta charset="utf-8"><title>证据索引 - 云无心</title>',
         '<style>body{font-family:Consolas,"Microsoft YaHei",monospace;margin:24px;background:#111;color:#ddd}',
         'table{border-collapse:collapse}td,th{border:1px solid #555;padding:4px 8px;font-size:13px}',
         'pre{background:#000;color:#bbb;padding:10px;border:1px solid #444;white-space:pre-wrap;max-height:460px;overflow:auto}',
         'h2{border-bottom:1px solid #555}', '</style></head><body>']
    in_table = False
    for l in L:
        if l.startswith('|---'):
            continue
        if l.startswith('| '):
            if not in_table:
                H.append('<table>')
                in_table = True
            cells = [c.strip() for c in l.strip().strip('|').split('|')]
            H.append('<tr>' + ''.join('<td>%s</td>' % html.escape(re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1', c)) for c in cells)
                     + '</tr>')
            continue
        if in_table:
            H.append('</table>')
            in_table = False
        if l.startswith('# '):
            H.append('<h1>%s</h1>' % html.escape(l[2:]))
        elif l.startswith('## '):
            H.append('<h2>%s</h2>' % html.escape(l[3:]))
        elif l.startswith('- '):
            H.append('<p>• %s</p>' % html.escape(l[2:]))
        elif l:
            H.append('<p>%s</p>' % html.escape(l))
    if in_table:
        H.append('</table>')
    H.append('<h2>8. 节点原始记录</h2>')
    for r in main:
        H.append('<h3>%s %s（%s，经验 %s）</h3><pre>%s</pre>' % (
            html.escape(r.get('label', '')), html.escape(r.get('title', '')), r['time'], r['exp'],
            html.escape(r['text'])))
    H.append('</body></html>')
    open(os.path.join(EV, 'INDEX.html'), 'w', encoding='utf-8').write(chr(10).join(H) + chr(10))
    print('wrote INDEX.md / INDEX.html: %d transcripts (%d in the timeline, %d duplicate milestone snapshots); current exp in save: %s' % (
        len(rows), len(main), sum(dups.values()), (cur or {}).get('combat_exp')))


if __name__ == '__main__':
    main()
