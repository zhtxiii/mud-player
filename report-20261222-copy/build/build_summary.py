#!/usr/bin/env python3
"""build_summary.py - the summary document of the copy 顾星尘二 (2026-12-22): Markdown and PDF from one content.

    ~/.venvs/zcode-pdf/bin/python -X utf8 -W ignore build_summary.py

content.py is the document as blocks, facts.py reads every figure from the project's files (bouts.tsv, DUEL_READY,
DUEL_DONE, status.txt, the simulator).  Markdown: report-20261222-copy/顾星尘二-培养与比试总结-<date>.md.
PDF: the same name with .pdf - cover (page 1, no number), contents (Roman), body (Arabic from 1); built with the
layout library of the report of 2026-12-13 (report-20261213/build/report_lib.py: fonts, palette, styles, Chinese
line breaking), whose paths and title are pointed at this report here.  Page pictures: build/pages/.
"""
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(REPORT), 'report-20261213', 'build'))
import report_lib as L                                         # noqa: E402
import content as C                                            # noqa: E402
import facts as F                                              # noqa: E402
from reportlab.platypus import NextPageTemplate, PageBreak     # noqa: E402

L.REPORT, L.BUILD = REPORT, HERE                               # the library's paths: fonts are copied into build/fonts
L.TITLE, L.RUNNING, L.SUBJECT = C.TITLE, C.RUNNING, C.SUBJECT
L.FIXED_TEXT = C.RUNNING + C.TITLE + '目录' + ''.join(r for _, r in L.ROMAN) + '0123456789'
DATE = time.strftime('%Y%m%d')
BASE = os.path.join(REPORT, '顾星尘二-培养与比试总结-' + DATE)


def esc(t):
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def pdf_text(t):
    """**bold** -> <b>"""
    return re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', esc(t).replace('`', ''))


# ---- Markdown ---------------------------------------------------------------------------------------------------------
def to_markdown(doc):
    out = ['# ' + C.TITLE, '', '*生成于 %s。数字都从项目的文件里现读（facts.py）。*' % time.strftime('%Y-%m-%d %H:%M'), '',
           C.COVER['summary'], '']
    n_tab = 0
    i = 0
    while i < len(doc):
        b = doc[i]
        k = b[0]
        if k == 'h1':
            out += ['', '## ' + b[1], '']
        elif k == 'h2':
            out += ['', '### ' + b[1], '']
        elif k in ('p', 'lead'):
            out += [b[1], '']
        elif k == 'stats':
            out += ['| ' + ' | '.join(v for v, _ in b[1]) + ' |', '|' + '---|' * len(b[1]),
                    '| ' + ' | '.join(lb for _, lb in b[1]) + ' |', '']
        elif k == 'table':
            header, rows, ratios, cap, centre = b[1], b[2], b[3], b[4], b[5]
            n_tab += 1
            out += ['| ' + ' | '.join(header) + ' |', '|' + '|'.join(':---:' if c in centre else '---' for c in range(len(header))) + '|']
            out += ['| ' + ' | '.join(r) + ' |' for r in rows]
            out += ['', '*表 %d  %s*' % (n_tab, cap), '']
        elif k == 'bullets':
            out += ['- ' + t for t in b[1]] + ['']
        elif k == 'numbered':
            out += ['%d. %s' % (n + 1, t) for n, t in enumerate(b[1])] + ['']
        elif k == 'code':
            out += ['```', b[1], '```', '']
        elif k == 'callout':
            out += ['> ' + t for t in b[1]] + ['']
        elif k == 'quote':
            out += ['> “%s”' % b[1], '>', '> —— %s' % b[2], '']
        i += 1
    return '\n'.join(out).rstrip() + '\n'


# ---- PDF --------------------------------------------------------------------------------------------------------------
def to_story(doc):
    """the blocks as flowables; a heading carries the block after it (kept together by the library) and
    that block is not made a second time."""
    story = list(L.contents()) + [NextPageTemplate('body'), PageBreak()]
    i = 0
    while i < len(doc):
        b = doc[i]
        if b[0] in ('h1', 'h2'):
            attach = i + 1 < len(doc) and doc[i + 1][0] not in ('h1', 'h2')
            nxt = L.flat(pdf_flow(doc[i + 1])) if attach else [L.Spacer(1, 1)]
            story += (L.section if b[0] == 'h1' else L.sub)(b[1], *nxt)
            i += 2 if attach else 1
            continue
        story += L.flat(pdf_flow(b))
        i += 1
    return L.flat(*story)


def pdf_flow(b):
    k = b[0]
    if k == 'p':
        return L.P(pdf_text(b[1]), 'body')
    if k == 'lead':
        return L.P(pdf_text(b[1]), 'lead')
    if k == 'stats':
        return L.stats(b[1])
    if k == 'table':
        header, rows = [pdf_text(h) for h in b[1]], [[pdf_text(c) for c in r] for r in b[2]]
        return [L.table(header, rows, b[3], b[5]), L.tabcap(pdf_text(b[4])), L.Spacer(1, 8)]
    if k == 'bullets':
        return L.bullets([pdf_text(t) for t in b[1]])
    if k == 'numbered':
        return L.numbered([pdf_text(t) for t in b[1]])
    if k == 'code':
        return L.code(b[1])
    if k == 'callout':
        return L.callout([pdf_text(t) for t in b[1]])
    if k == 'quote':
        return L.ruling(b[1], b[2])
    if k == 'pagebreak':
        return PageBreak()
    raise ValueError(k)


def build(doc):
    L._NUM.update(fig=0, tab=0)
    story = to_story(doc)
    chars = L.collect_text(story) + L.FIXED_TEXT + ''.join(C.COVER.values())
    lost = L.missing_glyphs(chars)
    assert not lost, 'missing glyphs: ' + ''.join(lost)
    cover = os.path.join(HERE, 'summary-cover.pdf')
    body = os.path.join(HERE, 'summary-body.pdf')
    L.render_cover(C.COVER, cover)
    L.ReportDoc(body).multiBuild(story)
    out = BASE + '.pdf'
    n = L.merge(cover, body, out)
    with open(BASE + '.md', 'w', encoding='utf-8') as fh:
        fh.write(to_markdown(doc))
    return out, n


def pictures(pdf):
    import pymupdf
    pages = os.path.join(HERE, 'pages')
    shutil.rmtree(pages, ignore_errors=True)
    os.makedirs(pages)
    d = pymupdf.open(pdf)
    for i in range(len(d)):
        d[i].get_pixmap(dpi=70).save(os.path.join(pages, 'p%02d.png' % (i + 1)))
    return len(d), d.get_toc()


if __name__ == '__main__':
    doc = C.document()
    out, n = build(doc)
    pages, toc = pictures(out)
    print(out, os.path.getsize(out), 'bytes', pages, 'pages;', BASE + '.md', os.path.getsize(BASE + '.md'), 'bytes')
    for row in toc:
        print(row)
