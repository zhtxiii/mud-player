#!/usr/bin/env python3
"""report_lib.py - fonts, palette, styles, page templates and flowable helpers of the report's PDF
(2026-12-13).  build_report.py imports it; run build_report.py, not this file.

Typography follows the pdf skill's Report brief (briefs/report.md): ReportLab, the palette from
`pdf.py palette.cascade`, a cover from scripts/cover_render.py merged as page 1, an auto-generated
table of contents, and the five-zone page numbering of typesetting/pagination.md (cover hidden,
front matter in Roman numerals, body counting from 1).

Fonts: this machine's Chinese fonts are Noto Sans CJK (.ttc, CFF outlines), which ReportLab cannot
embed.  tools/cjk_ttf.py keeps the glyphs the report uses and converts them to TrueType outlines;
nothing is installed, the copies live in build/fonts/ and are only for embedding.  They are registered
under the names the skill's scripts expect (SimHei = the CJK sans, NotoBold = its bold face,
SarasaMonoSC = the monospace face).
"""
import datetime
import os
import re
import sys
import unicodedata

ROOT = '/home/user/project/mud_player/mud-migration-20261130'
REPORT = os.path.join(ROOT, 'report-20261213')
BUILD = os.path.join(REPORT, 'build')
SHOTS = os.path.join(REPORT, 'shots')
PDF_SKILL_DIR = '/home/user/.zcode/cli/plugins/cache/zcode-plugins-official/pdf/0.2.11/skills/pdf'
sys.path.insert(0, os.path.join(PDF_SKILL_DIR, 'scripts'))
sys.path.insert(0, os.path.join(ROOT, 'bot', 'tools'))

import cjk_ttf                                    # noqa: E402
from reportlab.lib import colors                  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_LEFT # noqa: E402
from reportlab.lib.pagesizes import A4             # noqa: E402
from reportlab.lib.styles import ParagraphStyle    # noqa: E402
from reportlab.lib.units import cm, mm             # noqa: E402
from reportlab.pdfbase import pdfmetrics           # noqa: E402
from reportlab.pdfbase.pdfmetrics import registerFontFamily   # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont       # noqa: E402
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, HRFlowable, Image,   # noqa: E402
                                KeepTogether, NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle, XPreformatted)
from reportlab.platypus.tableofcontents import TableOfContents   # noqa: E402

# ━━ Colour palette (from `pdf.py palette.cascade --mode minimal`; nothing here is picked by hand) ━━
PAGE_BG = colors.HexColor('#f5f4f4')
SECTION_BG = colors.HexColor('#efefed')
CARD_BG = colors.HexColor('#ebeae8')
TABLE_STRIPE = colors.HexColor('#efefec')
HEADER_FILL = colors.HexColor('#645b42')
COVER_BLOCK = colors.HexColor('#7f7453')
BORDER = colors.HexColor('#cfcbbe')
ICON = colors.HexColor('#8a7534')
ACCENT = colors.HexColor('#2792b5')
ACCENT_2 = colors.HexColor('#54cf54')
TEXT_PRIMARY = colors.HexColor('#242320')
TEXT_MUTED = colors.HexColor('#86847c')
SEM_SUCCESS = colors.HexColor('#3d8a56')
SEM_WARNING = colors.HexColor('#9b814e')
SEM_ERROR = colors.HexColor('#95453e')
SEM_INFO = colors.HexColor('#4d6d8c')
COVER_PALETTE = {'primary': '#645b42', 'secondary': '#7f7453', 'text': '#242320',
                 'muted': '#86847c', 'bg': '#f5f4f4'}

CJK, CJK_BOLD, MONO = 'SimHei', 'NotoBold', 'SarasaMonoSC'
FONT_SOURCES = {CJK: (cjk_ttf.REGULAR_TTC, cjk_ttf.SANS_SC),
                CJK_BOLD: (cjk_ttf.BOLD_TTC, cjk_ttf.SANS_SC),
                MONO: (cjk_ttf.MONO_REGULAR_TTC, cjk_ttf.MONO_SC)}

TITLE = '不作弊打败於兰天武：顾星尘攻略全记录'
RUNNING = '顾星尘攻略全记录 · 2026-11-27 至 2026-12-13'
SUBJECT = ('文字 MUD（东方故事Ⅱ，ES2 mudlib）里不作弊打败於兰天武的全过程：任务、探索、攻略的形成、困难与意外、'
           '反思、游戏截图证据，以及 GLM-5.4 在其中的表现')
PAGE_W, PAGE_H = A4
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 2.2 * cm, 2.5 * cm, 2.3 * cm
CONTENT_W = PAGE_W - 2 * MARGIN_X
CONTENT_H = PAGE_H - MARGIN_TOP - MARGIN_BOTTOM


# ───────────────────────────── fonts ─────────────────────────────
FONTS_READY = False


def font_path(name):
    return os.path.join(BUILD, 'fonts', name + '.ttf')


def ensure_fonts():
    """register the three faces; each was converted once from the system font (cjk_ttf.convert_all)
    and is cached in build/fonts/.  ReportLab embeds only the glyphs a document actually uses, so the
    whole face can be registered and the report's text need not be known in advance."""
    global FONTS_READY
    if FONTS_READY:
        return
    os.makedirs(os.path.join(BUILD, 'fonts'), exist_ok=True)
    for name, (src, index) in FONT_SOURCES.items():
        if not os.path.exists(font_path(name)):
            cjk_ttf.convert_all(src, index, font_path(name))
        pdfmetrics.registerFont(TTFont(name, font_path(name)))
    for family, normal, bold in ((CJK, CJK, CJK_BOLD), (CJK_BOLD, CJK_BOLD, CJK_BOLD), (MONO, MONO, MONO)):
        registerFontFamily(family, normal=normal, bold=bold, italic=normal, boldItalic=bold)
    FONTS_READY = True


def missing_glyphs(text):
    """characters the report prints that the CJK face does not have (they would print as blanks)"""
    from fontTools.ttLib import TTFont as FTFont
    have = set(FTFont(font_path(CJK), lazy=True).getBestCmap())
    return sorted(c for c in set(text) if ord(c) >= 0x20 and ord(c) not in have)


_TAG = re.compile(r'</?[a-zA-Z][^>]*>')


def plain(markup):
    """the characters of a Paragraph's markup"""
    t = _TAG.sub('', markup)
    for a, b in (('&amp;', '&'), ('&lt;', '<'), ('&gt;', '>'), ('&quot;', '"'), ('&apos;', "'"),
                 ('&nbsp;', ' ')):
        t = t.replace(a, b)
    return t


def collect_text(flowables):
    """every character that will be printed by these flowables (tables are walked cell by cell)"""
    out = []

    def walk(f):
        if isinstance(f, str):
            out.append(plain(f))
        elif isinstance(f, (Paragraph, XPreformatted)):
            out.append(plain(f.text))
            if getattr(f, 'bulletText', None):
                out.append(f.bulletText)
        elif isinstance(f, Table):
            for row in f._cellvalues:
                for cell in row:
                    walk(cell)
        elif isinstance(f, (list, tuple)):
            for x in f:
                walk(x)

    for f in flowables:
        walk(f)
    return ''.join(out)


# ───────────────────────────── styles ─────────────────────────────
S = {}
S['body'] = ParagraphStyle('body', fontName=CJK, fontSize=11, leading=18.5, alignment=TA_LEFT,
                           wordWrap='CJK', textColor=TEXT_PRIMARY, firstLineIndent=22, spaceAfter=7)
S['body0'] = ParagraphStyle('body0', parent=S['body'], firstLineIndent=0)
S['lead'] = ParagraphStyle('lead', parent=S['body0'], fontSize=11.5, leading=20, textColor=TEXT_PRIMARY,
                           spaceAfter=10)
S['h1'] = ParagraphStyle('h1', fontName=CJK_BOLD, fontSize=20, leading=28, wordWrap='CJK',
                         textColor=TEXT_PRIMARY, spaceBefore=4, spaceAfter=2)
S['h2'] = ParagraphStyle('h2', fontName=CJK_BOLD, fontSize=14, leading=21, wordWrap='CJK',
                         textColor=TEXT_PRIMARY, spaceBefore=14, spaceAfter=5, keepWithNext=0)
S['h3'] = ParagraphStyle('h3', fontName=CJK_BOLD, fontSize=11.8, leading=18, wordWrap='CJK',
                         textColor=ACCENT, spaceBefore=10, spaceAfter=3)
S['bullet'] = ParagraphStyle('bullet', parent=S['body0'], leftIndent=15, bulletIndent=2, spaceAfter=3)
S['caption'] = ParagraphStyle('caption', fontName=CJK, fontSize=9, leading=14, alignment=TA_CENTER,
                              wordWrap='CJK', textColor=TEXT_MUTED, spaceBefore=5)
S['th'] = ParagraphStyle('th', fontName=CJK_BOLD, fontSize=9.2, leading=13.5, wordWrap='CJK',
                         textColor=colors.white)
S['td'] = ParagraphStyle('td', fontName=CJK, fontSize=9.2, leading=14, wordWrap='CJK', textColor=TEXT_PRIMARY)
S['tdc'] = ParagraphStyle('tdc', parent=S['td'], alignment=TA_CENTER)
S['code'] = ParagraphStyle('code', fontName=MONO, fontSize=8.2, leading=12.2, textColor=TEXT_PRIMARY)
S['callout'] = ParagraphStyle('callout', fontName=CJK, fontSize=10.5, leading=17.5, wordWrap='CJK',
                              textColor=TEXT_PRIMARY, spaceAfter=4)
S['stat'] = ParagraphStyle('stat', fontName=CJK_BOLD, fontSize=19, leading=24, alignment=TA_CENTER,
                           wordWrap='CJK', textColor=ACCENT)
S['statlabel'] = ParagraphStyle('statlabel', fontName=CJK, fontSize=8.8, leading=13, alignment=TA_CENTER,
                                wordWrap='CJK', textColor=TEXT_MUTED)
S['toc0'] = ParagraphStyle('toc0', fontName=CJK_BOLD, fontSize=11.5, leading=19.5, wordWrap='CJK',
                           textColor=TEXT_PRIMARY, leftIndent=0)
S['toc1'] = ParagraphStyle('toc1', fontName=CJK, fontSize=10.3, leading=14.6, wordWrap='CJK',
                           textColor=TEXT_PRIMARY, leftIndent=18)
S['toctitle'] = ParagraphStyle('toctitle', fontName=CJK_BOLD, fontSize=20, leading=28, textColor=TEXT_PRIMARY)


def P(text, style='body'):
    return Paragraph(text, S[style] if isinstance(style, str) else style)


def flat(*items):
    """a flat list of flowables out of whatever the helpers return (some give lists, some a single
    flowable), so that `story += flat(a, b, c)` always works"""
    out = []
    for it in items:
        if isinstance(it, (list, tuple)):
            out += flat(*it)
        else:
            out.append(it)
    return out


def _heading(text, style, level):
    key = 'h_' + re.sub(r'[^0-9A-Za-z]+', '', str(abs(hash(text)) % 10 ** 10))
    p = Paragraph('<a name="%s"/>%s' % (key, text), S[style])
    p.bookmark_name, p.bookmark_level, p.bookmark_key = plain(text), level, key
    return p


def H1(text):
    """a major heading: never in the bottom quarter of a page (typesetting/pagination.md)"""
    return [CondPageBreak(CONTENT_H * 0.25), _heading(text, 'h1', 0),
            HRFlowable(width='100%', thickness=1.4, color=ACCENT, spaceBefore=1, spaceAfter=11)]


def section(title, *first):
    """a major heading and the first block after it: not in the bottom quarter of a page, and never
    left alone at the foot of one"""
    br, head, rule = H1(title)
    return [br] + keep(head, rule, *first)


def sub(text, *first):
    """a sub-heading with the first block after it"""
    return keep(_heading(text, 'h2', 1), *first)


def H2(text):
    return _heading(text, 'h2', 1)


def H3(text):
    return _heading(text, 'h3', 2)


def bullets(items, mark='•'):
    return [Paragraph(t, S['bullet'], bulletText=mark) for t in items]


def numbered(items):
    return [Paragraph(t, S['bullet'], bulletText='%d.' % (i + 1)) for i, t in enumerate(items)]


def keep(*flowables):
    """heading + what follows it, unless together they are taller than 40% of the page"""
    h = 0
    for f in flowables:
        try:
            h += f.wrap(CONTENT_W, CONTENT_H)[1]
        except Exception:
            h += CONTENT_H
    return [KeepTogether(list(flowables))] if h <= CONTENT_H * 0.4 else list(flowables)


# ───────────────────────────── blocks ─────────────────────────────
def table(header, rows, ratios, center_cols=(), size=None, repeat=True):
    """a centred table: Paragraph cells only, header in HEADER_FILL, striped rows, no inner grid"""
    assert abs(sum(ratios) - 1) < 1e-6 and min(ratios) > 0, ratios
    widths = [r * CONTENT_W for r in ratios]
    th, td = S['th'], S['td']
    data = [[Paragraph(h, th) for h in header]] if header else []
    for r in rows:
        data.append([Paragraph(c, S['tdc'] if i in center_cols else td) for i, c in enumerate(r)])
    t = Table(data, colWidths=widths, repeatRows=1 if (repeat and header) else 0, hAlign='CENTER')
    style = [('BACKGROUND', (0, 0), (-1, 0), HEADER_FILL),
             ('VALIGN', (0, 0), (-1, -1), 'TOP'),
             ('LEFTPADDING', (0, 0), (-1, -1), 7), ('RIGHTPADDING', (0, 0), (-1, -1), 7),
             ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
             ('LINEBELOW', (0, 0), (-1, 0), 0.8, HEADER_FILL),
             ('LINEBELOW', (0, 1), (-1, -2), 0.4, BORDER),
             ('LINEBELOW', (0, -1), (-1, -1), 0.8, BORDER),
             ('TOPPADDING', (0, 0), (-1, 0), 6), ('BOTTOMPADDING', (0, 0), (-1, 0), 6)]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(('BACKGROUND', (0, i), (-1, i), TABLE_STRIPE))
    t.setStyle(TableStyle(style))
    return t


def caption(text):
    return Paragraph(text, S['caption'])


_NUM = {'fig': 0, 'tab': 0}


def figcap(text):
    """the caption of the next picture (they are numbered in the order they are made)"""
    _NUM['fig'] += 1
    return caption('图 %d  %s' % (_NUM['fig'], text))


def tabcap(text):
    _NUM['tab'] += 1
    return caption('表 %d  %s' % (_NUM['tab'], text))


def figure(path, cap, max_h=None, cols=None, pitch=4.9):
    """a picture as wide as the text (or, given its columns, pitch a column: a terminal picture at the
    size of the text), with its caption; never stretched"""
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    width = CONTENT_W
    if cols:
        width = min(width, cols * pitch)
    height = width * h / w
    if max_h and height > max_h:
        width, height = width * max_h / height, max_h
    img = Image(path, width=width, height=height)
    if width < CONTENT_W:                      # a narrower picture keeps to the left edge, like its caption
        img.hAlign = 'LEFT'
    inner = [img, figcap(cap)]
    if height + 30 <= CONTENT_H * 0.8:
        inner = [KeepTogether(inner)]
    return [Spacer(1, 10)] + inner + [Spacer(1, 14)]


def figure_pair(path_a, cap_a, path_b, cap_b):
    """two pictures side by side, each in its own column of equal width"""
    from PIL import Image as PILImage
    col = (CONTENT_W - 16) / 2
    cells = []
    for path in (path_a, path_b):
        w, h = PILImage.open(path).size
        height = col * h / w
        cells.append(Image(path, width=col, height=height))
    top = max(cells[0].drawHeight, cells[1].drawHeight)
    grid = Table([[cells[0], '', cells[1]]], colWidths=[col, 16, col], hAlign='CENTER')
    grid.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                              ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                              ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
    caps = Table([[Paragraph(cap_a, S['caption']), '', Paragraph(cap_b, S['caption'])]],
                 colWidths=[col, 16, col], hAlign='CENTER')
    caps.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                              ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                              ('TOPPADDING', (0, 0), (-1, -1), 5), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
    both = [grid, caps]
    if top + 50 <= CONTENT_H * 0.8:
        both = [KeepTogether(both)]
    return [Spacer(1, 10)] + both + [Spacer(1, 14)]


def box(flowables, edge=ACCENT, fill=CARD_BG, edge_w=3, pad=11):
    """callout: a coloured bar on the left, a light fill, the flowables inside"""
    t = Table([[flowables]], colWidths=[CONTENT_W], hAlign='CENTER')
    t.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), fill),
                           ('LINEBEFORE', (0, 0), (0, -1), edge_w, edge),
                           ('LEFTPADDING', (0, 0), (-1, -1), pad + 4),
                           ('RIGHTPADDING', (0, 0), (-1, -1), pad),
                           ('TOPPADDING', (0, 0), (-1, -1), pad - 3),
                           ('BOTTOMPADDING', (0, 0), (-1, -1), pad - 4)]))
    return [Spacer(1, 6), t, Spacer(1, 12)]


def callout(paragraphs):
    """accent bar + light fill: for what must stand out (at most one a section)"""
    return box([P(p, 'callout') for p in paragraphs])


def ruling(quote, who):
    """the user's own words: a quoted block, kept verbatim"""
    style = ParagraphStyle('quote', parent=S['body0'], fontSize=10.5, leading=18, textColor=TEXT_PRIMARY)
    src = ParagraphStyle('src', parent=S['body0'], fontSize=9, leading=14, textColor=TEXT_MUTED,
                         spaceBefore=2)
    return box([Paragraph('“%s”' % quote, style), Paragraph(who, src)], edge=ICON, fill=SECTION_BG)


def stats(items):
    """a row of numbers: [(value, label), ...] in bordered boxes on the surface colour"""
    gap, n = 10, len(items)
    box_w = (CONTENT_W - gap * (n - 1)) / n
    cells, widths = [], []
    for value, label in items:
        inner = Table([[Paragraph(value, S['stat'])], [Paragraph(label, S['statlabel'])]],
                      colWidths=[box_w - 16])
        inner.setStyle(TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                                   ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 6)]))
        cells.append(inner)
    row = []
    for i, c in enumerate(cells):
        if i:
            row.append('')
            widths.append(gap)
        row.append(c)
        widths.append(box_w)
    t = Table([row], colWidths=widths, hAlign='CENTER')
    st = [('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
          ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
          ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]
    for i in range(0, len(row), 2):
        st += [('BOX', (i, 0), (i, 0), 0.8, ACCENT), ('BACKGROUND', (i, 0), (i, 0), CARD_BG),
               ('TOPPADDING', (i, 0), (i, 0), 10), ('BOTTOMPADDING', (i, 0), (i, 0), 8)]
    t.setStyle(TableStyle(st))
    return [Spacer(1, 8), t, Spacer(1, 16)]


def code(text):
    """a listing: monospace on the surface colour, a thin accent bar on the left"""
    lines = text.strip('\n').split('\n')
    widest = max(sum(2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in l) for l in lines)
    assert widest * S['code'].fontSize * 0.5 <= CONTENT_W - 34, 'code line too long (%d columns)' % widest
    return box([XPreformatted(text.strip('\n'), S['code'])], edge=ACCENT, fill=SECTION_BG, edge_w=2.5, pad=9)


# ───────────────────────────── pages ─────────────────────────────
ROMAN = [(1000, 'm'), (900, 'cm'), (500, 'd'), (400, 'cd'), (100, 'c'), (90, 'xc'), (50, 'l'), (40, 'xl'),
         (10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]


def roman(n):
    out = ''
    for v, s in ROMAN:
        while n >= v:
            out, n = out + s, n - v
    return out


def _frame():
    return Frame(MARGIN_X, MARGIN_BOTTOM, CONTENT_W, CONTENT_H, id='main',
                 leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)


def _footer(canv, doc, label):
    canv.saveState()
    canv.setFont(CJK, 9)
    canv.setFillColor(TEXT_MUTED)
    canv.drawCentredString(PAGE_W / 2, MARGIN_BOTTOM / 2, label)
    canv.restoreState()


def on_front(canv, doc):
    doc.body_offset = None                       # a new pass of the build starts here
    canv.saveState()
    canv.setFillColor(PAGE_BG)
    canv.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    canv.restoreState()
    _footer(canv, doc, roman(doc.page))


def on_body(canv, doc):
    if doc.body_offset is None:
        doc.body_offset = doc.page - 1           # the first body page is printed as page 1
    canv.saveState()
    canv.setFillColor(PAGE_BG)
    canv.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    canv.setFillColor(TEXT_MUTED)
    canv.setFont(CJK, 8)
    canv.drawString(MARGIN_X, PAGE_H - MARGIN_TOP + 20, RUNNING)
    canv.setStrokeColor(ACCENT)
    canv.setLineWidth(1.2)
    canv.line(MARGIN_X, PAGE_H - MARGIN_TOP + 13, PAGE_W - MARGIN_X, PAGE_H - MARGIN_TOP + 13)
    canv.restoreState()
    _footer(canv, doc, str(doc.page - doc.body_offset))


class ReportDoc(BaseDocTemplate):
    """multiBuild document: headings feed the table of contents and the PDF outline; page numbers in
    the contents are those of the body (the table of contents page is not counted)"""

    def __init__(self, filename):
        BaseDocTemplate.__init__(self, filename, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                                 topMargin=MARGIN_TOP, bottomMargin=MARGIN_BOTTOM,
                                 title=TITLE, author='Z.ai', creator='Z.ai',
                                 subject=SUBJECT,
                                 initialFontName=CJK, initialFontSize=11)
        self.body_offset = None
        self.addPageTemplates([PageTemplate(id='front', frames=[_frame()], onPage=on_front),
                               PageTemplate(id='body', frames=[_frame()], onPage=on_body)])

    def afterFlowable(self, flowable):
        if hasattr(flowable, 'bookmark_name'):
            page = self.page - (self.body_offset or 0)
            self.notify('TOCEntry', (flowable.bookmark_level, flowable.bookmark_name, page,
                                     flowable.bookmark_key))
            self.canv.addOutlineEntry(flowable.bookmark_name, flowable.bookmark_key,
                                      level=flowable.bookmark_level, closed=False)


def contents():
    toc = TableOfContents()
    toc.levelStyles = [S['toc0'], S['toc1']]
    toc.tableStyle = TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),            # one page for the 35 entries
                                ('TOPPADDING', (0, 0), (-1, -1), 0.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 0.5)])
    toc.dotsMinLevel = 0
    return [Paragraph('目录', S['toctitle']), Spacer(1, 6),
            HRFlowable(width='100%', thickness=1.4, color=ACCENT, spaceBefore=1, spaceAfter=14), toc]


FIXED_TEXT = RUNNING + TITLE + '目录' + ''.join(r for _, r in ROMAN) + '0123456789'


# ───────────────────────────── cover ─────────────────────────────
def render_cover(content, out_pdf, template='01'):
    from cover_render import render_cover as rc
    fonts = {'sans': CJK_BOLD, 'serif': CJK_BOLD, 'kai': CJK_BOLD, 'latin': CJK_BOLD}
    return rc(template, content, out_pdf, palette=COVER_PALETTE, fonts=fonts)


def merge(cover_pdf, body_pdf, out_pdf):
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter()
    w.append(cover_pdf)                          # page 1, no visible number
    w.append(body_pdf)                           # the Roman-numbered contents, then the body
    # the branding of the skill's meta.brand (Author, Creator, Producer); done here because that tool,
    # run on the finished file, drops the outline
    w.add_metadata({'/Title': TITLE, '/Author': 'Z.ai', '/Creator': 'Z.ai', '/Producer': 'http://z.ai',
                    '/Subject': SUBJECT})
    with open(out_pdf, 'wb') as f:
        w.write(f)
    return len(PdfReader(out_pdf).pages)



# ───────────────────────────── Chinese line breaking ─────────────────────────────
def _install_kinsoku():
    """ReportLab's CJK wrap knows only part of the rule that a mark may not begin a line, and nothing
    of the rule that an opening bracket may not end one.  Its way with a mark that may not begin a
    line is to let it hang past the right edge, so the first part is had by lengthening its lists;
    the rest is done here after its two splits (a paragraph of one piece, one of several): nothing
    hangs - what does not fit goes down -, an opening bracket or quote at the end of a line is
    carried down to the next one, and a short word of Latin letters is not cut.  The bullet marks
    take the text font too (they were set in Helvetica)."""
    import reportlab.lib.textsplit as TS
    import reportlab.platypus.paragraph as PP
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.rl_config import _FUZZ
    TS.ALL_CANNOT_START = PP.ALL_CANNOT_START = TS.ALL_CANNOT_START + '，；：？！”’》〉」』】…—～·'
    TS.ALL_CANNOT_END = PP.ALL_CANNOT_END = TS.ALL_CANNOT_END + '〈《「『【﹙﹚'
    orig_split, orig_words = PP.cjkFragSplit, PP.wordSplit

    def carry_down(bounds, width, n):
        """bounds: [[start, end)] over the characters, line by line; each line is cut so that it fits
        and that the next one may begin where it does"""
        nmax = len(bounds) - 1

        def bad_start(b):                      # may the character at b begin a line?
            c = str(width.ch(b))
            if c in TS.ALL_CANNOT_START:
                return True
            return c in '”’' and b + 1 < n and str(width.ch(b + 1)) in TS.ALL_CANNOT_START

        def latin(b, a):                       # a short word of Latin letters is not cut
            k = b
            while k > a and str(width.ch(k - 1)) != ' ' and ord(str(width.ch(k - 1))) < 0x3000:
                k -= 1
            return k if 0 < b - k <= 8 else b

        def cut(a, b, j, has_next, end):
            """where the line that begins at a has to end; end: where its text ends for good (the
            line that is cut last begins with what is carried down from the one before)"""
            mw = width.mw(j)
            while b - a > 1:
                if has_next and str(width.ch(b - 1)) in TS.ALL_CANNOT_END:
                    b -= 1                     # the opening bracket goes down to what it opens ...
                elif width.of(a, b, j) > mw + _FUZZ or (b < end and bad_start(b)):
                    b = latin(b - 1, a)        # ... and what no longer fits, on to the next line
                else:
                    break
            return b

        for j in range(nmax):
            a, b = bounds[j]
            c = cut(a, b, j, True, n)
            if c != b:                         # a line that was not cut keeps its end, and the next its beginning
                bounds[j][1] = c
                while c < n and str(width.ch(c)) == ' ':
                    c += 1                      # a space the line ended with is not carried down
                bounds[j + 1][0] = c
        a, b = bounds[-1]                      # what was carried down may be more than the last line holds
        c = cut(a, b, len(bounds) - 1, False, b)
        if c != b:
            bounds[-1][1] = c
            bounds.append([c, b])
        return bounds

    class CharWidths:
        def __init__(self, U, widths):
            self.U, self.widths = U, widths
            self.mw = lambda j: widths[min(j, len(widths) - 1)]
        def ch(self, k):
            return self.U[k]
        def of(self, a, b, j):
            mw = self.mw(j)
            used = 0.0
            for u in self.U[a:b]:
                w = u.width
                if hasattr(w, 'normalizedValue'):
                    w._normalizer = mw
                    w = w.normalizedValue(mw)
                used += w
            return used

    def split(frags, maxWidths, calcBounds, encoding='utf8'):
        res = orig_split(frags, maxWidths, calcBounds, encoding)
        if getattr(res, 'kind', None) != 1:
            return res
        if not isinstance(maxWidths, (list, tuple)):
            maxWidths = [maxWidths]
        lines, U = res.lines, []
        for f in frags:
            text = f.text.decode(encoding) if isinstance(f.text, bytes) else f.text
            if text:
                U.extend([PP.cjkU(t, f, encoding) for t in text])
        bounds, pos, plain = [], 0, True
        for ln in lines:
            n = 0
            for w in ln.words:
                if not w.text:
                    plain = False                # a hard line break: such a paragraph is left alone
                n += len(w.text)
            bounds.append([pos, pos + n])
            pos += n
        if not plain or pos != len(U):
            return res
        before = [tuple(x) for x in bounds]
        cw = CharWidths(U, maxWidths)
        bounds = carry_down(bounds, cw, len(U))
        if [tuple(x) for x in bounds] == before:
            return res
        out, same = [], True
        for k, (a, b) in enumerate(bounds):
            if same and k < len(before) and (a, b) == before[k]:
                out.append(lines[k])
                continue
            same = False                          # from the first line that changed on, all are made anew
            mw = cw.mw(k)
            used = cw.of(a, b, k)
            out.append(PP.makeCJKParaLine(U[a:b], mw, used, mw - used, False, calcBounds))
        return PP.ParaLines(kind=1, lines=out)

    class TextWidths:
        def __init__(self, text, widths, font, size):
            self.text, self.widths, self.font, self.size = text, widths, font, size
            self.mw = lambda j: widths[min(j, len(widths) - 1)]
        def ch(self, k):
            return self.text[k]
        def of(self, a, b, j):
            return stringWidth(self.text[a:b], self.font, self.size)

    def words(text, maxWidths, fontName, fontSize, encoding='utf8'):
        lines = [[sp, t] for sp, t in orig_words(text, maxWidths, fontName, fontSize, encoding)]
        if not isinstance(maxWidths, (list, tuple)):
            maxWidths = [maxWidths]
        if len(lines) < 2 or not isinstance(text, str):
            return lines
        keep = [k for k, ch in enumerate(text) if ch != ' ']      # a space at the end of a line is dropped by the split
        if ''.join(t for _, t in lines).replace(' ', '') != ''.join(text[k] for k in keep):
            return lines
        ends, pos = [], 0
        for _, t in lines:
            pos += len(t.replace(' ', ''))
            ends.append(pos)
        starts = [0] + ends[:-1]
        bounds = [[keep[s], keep[e - 1] + 1] for s, e in zip(starts, ends)]
        before = [tuple(x) for x in bounds]
        bounds = carry_down(bounds, TextWidths(text, maxWidths, fontName, fontSize), len(text))
        out, same = [], True
        for k, (a, b) in enumerate(bounds):
            if same and k < len(before) and (a, b) == before[k]:
                out.append(lines[k])
                continue
            same = False                          # from the first line that changed on, all are made anew
            piece = text[a:b].rstrip(' ')
            out.append([maxWidths[min(k, len(maxWidths) - 1)] - stringWidth(piece, fontName, fontSize), piece])
        return out

    PP.cjkFragSplit, PP.wordSplit = split, words
    for st in S.values():
        if getattr(st, 'bulletFontName', 'Helvetica') == 'Helvetica':
            st.bulletFontName = CJK


_install_kinsoku()


ensure_fonts()            # the fonts must be registered before the first Paragraph is made
