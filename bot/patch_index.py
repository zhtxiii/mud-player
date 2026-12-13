# -*- coding: utf-8 -*-
"""One-off patch of make_index.py: dedupe by the label in the file name, Chinese conclusion
bullets, elapsed time."""
p = 'make_index.py'
s = open(p, encoding='utf-8').read()


def rep(a, b):
    global s
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)


rep("""    main, dups, seen = [], {}, set()
    for r in rows:
        lab = r.get('label', '')
        if re.fullmatch(r'M\\d+', lab):
            if lab in seen:
                dups[lab] = dups.get(lab, 0) + 1
                continue
            seen.add(lab)
        main.append(r)
""", """    main, dups, seen = [], {}, set()
    for r in rows:
        lab = r['file'].split('_')[0]                 # M500, S486, T2600, Q1, J1, FINAL ...
        if not r.get('label'):
            r['label'] = '' if lab in ('S', 'FINAL') or re.fullmatch(r'S\\d+', lab) else lab
        if re.fullmatch(r'M\\d+', lab):
            if lab in seen:
                dups[lab] = dups.get(lab, 0) + 1
                continue
            seen.add(lab)
        main.append(r)
""")

rep("""    L.append('- 存档 SHA-256：`%s`' % cur_sha)
    if final_txt:
        for l in final_txt.split('\\n')[1:]:
            L.append('- %s' % l)
""", """    L.append('- 最终存档（01:06 用正常的 `quit` 指令退出后游戏写出）SHA-256：`%s`' % cur_sha)
    if cur:
        L.append('- 存档关键字段：实战经验 `%s`、潜能 `%s`（其中 `%s` 已用于向师父请教）、评价 `%s`、杀气 `%s`、击杀 NPC 次数 `%s`' % (
            cur.get('combat_exp'), cur.get('potential'), cur.get('learned_points'), cur.get('score'),
            cur.get('bellicosity'), cur.get('MKS')))
        m = re.search(r'"family_name":"([^"]+)"', cur.get('family', ''))
        if m:
            L.append('- 门派：`%s`' % m.group(1))
    if final_txt:
        for l in final_txt.split('\\n')[1:]:
            if l.startswith('exp shown'):
                L.append('- 退出前用一次独立连接读取 `hp`，显示实战经验：%s' % l.split(':', 1)[1].strip())
            elif l.startswith('copy:'):
                L.append('- 退出后存档的只读副本：`%s`' % l.split(':', 1)[1].strip())
    if len(main) > 1:
        L.append('- 耗时：角色创建 %s → 到达 10000 经验 %s（含中途排查和修改机器人的时间）' % (
            main[0]['time'], next((r['time'] for r in main if r['file'].startswith('M10000_')), '?')))
""")

open(p, 'w', encoding='utf-8').write(s)
import ast
ast.parse(s)
print('patched')
