#!/usr/bin/env python3
"""build_report.py - assembles the report of 2026-12-13 (顾星尘攻略全记录) out of the chapter modules.

    ~/.venvs/zcode-pdf/bin/python -X utf8 -W ignore build_report.py

Order: cover (cover_render, page 1, no number) → contents (Roman) → chapters 零 to 九 and the appendices
(Arabic, from 1).  Output: report-20261213/顾星尘攻略全记录-20261213.pdf; page pictures in build/pages/.
Every number in the text is in the files that 附录 B lists; nothing here is filled in from memory.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import report_lib as L                                        # noqa: E402
import charts                                                 # noqa: E402
import content_a                                              # noqa: E402
import content_b                                              # noqa: E402
import content_c                                              # noqa: E402
import content_d                                              # noqa: E402
import content_lab                                            # noqa: E402
import facts_route                                            # noqa: E402
from reportlab.platypus import NextPageTemplate, PageBreak, Spacer   # noqa: E402

OUT_NAME = '顾星尘攻略全记录-20261213.pdf'

# The user's own words where the rules left room (evidence/INDEX.md §1, E 记录 十八.qq (18) j, l).
RULINGS = [
    ('客栈地上铜钱可以get，不算做弊。', '用户，2026-12-06 08:50'),
    ('有什么 NPC 可以 kill、持续对战、又基本打不死', '用户，2026-12-06 —— 这一问引出了“猎物对打”'),
    ('为保证不出问题，允许你自由创建新角色，修改他的属性、参数、技能，然后和於兰天武实际对战，从而判断你练的角色到时候靠谱。',
     '用户，2026-12-10 约 17:05'),
    ('别等了，允许你在模拟测试的时候直接刷新於兰天武的状态', '用户，2026-12-10 约 19:40'),
    ('门槛0.90够了。', '用户，2026-12-11 约 07:00'),
    ('不改了。其实要学基本内功，可以继续叛师找个内功高的师父。不过暂时没必要了。', '用户，2026-12-11 约 07:20 —— ask.c 不修'),
]

COVER = {
    'kicker': '文字 MUD 攻略全记录 · 2026-11-27 至 2026-12-13',
    'hero': '不作弊打败於兰天武',
    'summary': '东方故事Ⅱ里，一个只发普通游戏指令的机器人带着角色顾星尘从零练了十六天：不改存档、不动源码，'
               '在水烟阁正厅的第一场比试里打赢了传功使「大天邪」於兰天武。这是全程的任务、探索、打法、意外与反思。',
    'meta': '经验 190,772 · 封山剑法 123 · 死亡 0 次 · 智能体模型 GLM-5.4（12-05 起）',
}


def drawing_text(d):
    """every String in a reportlab drawing, for the glyph check"""
    out = []
    for s in getattr(d, 'contents', []):
        if hasattr(s, 'text'):
            out.append(s.text)
        elif hasattr(s, 'contents'):
            out += drawing_text(s)
    return out


def chart_block(d, caption):
    return [d, L.figcap(caption), Spacer(1, 14)]


def build():
    L._NUM.update(fig=0, tab=0)
    story = list(L.contents()) + [NextPageTemplate('body'), PageBreak()]
    fig = L.figure
    exp_chart = charts.exp_curve()
    skill_chart = charts.skill_curve()
    story += content_a.summary(fig)
    story += content_a.task(RULINGS)
    story += content_a.rules()
    story += content_d.route_chapter(chart_block(exp_chart, '十六天里的经验（向量图；数据是训练记录里每一次存盘时的经验）'),
                                     chart_block(skill_chart, '决定比试胜负的三项技能（向量图；数据是每次登录时记下的等级和打赢那一刻的快照）'))
    story += content_b.play()
    story += content_c.evidence(fig)
    story += content_d.incidents()
    story += content_lab.lab()
    story += content_c.reflections()
    story += content_d.glm()
    story += content_d.appendix(facts_route.TIMELINE)

    story = L.flat(*story)
    chars = L.collect_text(story) + L.FIXED_TEXT + ''.join(COVER.values()) + ''.join(drawing_text(exp_chart)) \
        + ''.join(drawing_text(skill_chart))
    lost = L.missing_glyphs(chars)
    assert not lost, 'missing glyphs: ' + ''.join(lost)

    L.render_cover(COVER, os.path.join(L.BUILD, 'report-cover.pdf'))
    doc = L.ReportDoc(os.path.join(L.BUILD, 'report-body.pdf'))
    doc.multiBuild(story)
    out = os.path.join(L.REPORT, OUT_NAME)
    n = L.merge(os.path.join(L.BUILD, 'report-cover.pdf'), os.path.join(L.BUILD, 'report-body.pdf'), out)
    return out, n


def pictures(pdf):
    import pymupdf
    pages = os.path.join(L.BUILD, 'pages')
    shutil.rmtree(pages, ignore_errors=True)
    os.makedirs(pages)
    d = pymupdf.open(pdf)
    for i in range(len(d)):
        d[i].get_pixmap(dpi=62).save(os.path.join(pages, 'p%02d.png' % (i + 1)))
    toc = d.get_toc()
    with open(os.path.join(pages, 'toc.txt'), 'w', encoding='utf-8') as f:
        for row in toc:
            f.write('\t'.join(str(x) for x in row) + '\n')
    return len(d), toc


if __name__ == '__main__':
    out, n = build()
    pages, toc = pictures(out)
    print(out, os.path.getsize(out), 'bytes', pages, 'pages')
    for row in toc:
        print(row)
