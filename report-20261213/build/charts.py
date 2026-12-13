#!/usr/bin/env python3
"""charts.py - the two line charts of the report (2026-12-13), drawn as vector graphics with
reportlab.graphics so they stay sharp at any zoom.  They follow typesetting/charts.md of the pdf skill:
no frame but a thin baseline, dashed horizontal grid at 20% opacity, 2–2.5pt lines with a light area
under them, markers and labels on the start, the end and a few named points only, a de-boxed legend,
bold title left-aligned with a lighter subtitle under it.

exp_curve()    experience against time, 2026-11-27 09:28 (the character was made) to 2026-12-13 15:18 (the win);
               data: evidence/於兰天武/train/milestones.log, every dated line that carries exp=…
skill_curve()  the levels of the three skills that decide a bout, 2026-12-05 to the win; data: the dated
               model lines of the running log and the after-win snapshot (bot/tools/skill_series.py).
"""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'bot', 'tools'))
import report_lib as L                                            # noqa: E402
import skill_series                                               # noqa: E402
from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, PolyLine, Rect, String   # noqa: E402

TEXT, MUTED, GRID, BASE = L.TEXT_PRIMARY, L.TEXT_MUTED, L.BORDER, L.TEXT_MUTED
SERIES = [L.ACCENT, L.HEADER_FILL, L.ICON, L.SEM_INFO]
T0 = datetime.datetime(2026, 11, 27, 9, 28, 33)
T1 = datetime.datetime(2026, 12, 13, 15, 18, 50)
MILESTONES = os.path.join(L.ROOT, 'evidence', '於兰天武', 'train', 'milestones.log')


def exp_points():
    """(time, exp) of every dated milestone line; a repeated value is kept once"""
    seen, out = set(), []
    import re
    for line in open(MILESTONES, encoding='utf-8'):
        m = re.match(r'(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\t\S+\t.*\texp=(\d+)', line.rstrip('\n'))
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            out.append((datetime.datetime.strptime(m.group(1), '%Y-%m-%d %H:%M:%S'), int(m.group(2))))
    return sorted(out)


def _fmt_date(t):
    return '%d-%02d' % (t.month, t.day)


class Plane:
    """one chart: a titled drawing with an x axis in time and a y axis in plain numbers"""

    def __init__(self, t0, t1, ymax, height=270, mr=14, legend=False):
        self.w, self.h = L.CONTENT_W, height
        self.ml, self.mr, self.mt, self.mb = 46, mr, (76 if legend else 58), 30
        self.t0, self.t1, self.ymax = t0, t1, ymax
        self.d = Drawing(self.w, self.h)

    def x(self, t):
        return self.ml + (self.w - self.ml - self.mr) * (t - self.t0).total_seconds() / (self.t1 - self.t0).total_seconds()

    def y(self, v):
        return self.mb + (self.h - self.mt - self.mb) * v / self.ymax

    def title(self, text, sub):
        self.d.add(String(self.ml, self.h - 18, text, fontName=L.CJK_BOLD, fontSize=13.5, fillColor=TEXT))
        self.d.add(String(self.ml, self.h - 34, sub, fontName=L.CJK, fontSize=9, fillColor=MUTED))

    def grid(self, ystep, yfmt=lambda v: '{:,}'.format(int(v)), xdays=2, x0=None):
        t = x0 or datetime.datetime(2026, 11, 28)
        while t < self.t1:
            x = self.x(t)
            self.d.add(Line(x, self.mb, x, self.h - self.mt, strokeColor=GRID, strokeWidth=0.4,
                            strokeDashArray=[2, 4], fillColor=None))
            self.d.add(String(x, self.mb - 13, _fmt_date(t), fontName=L.CJK, fontSize=8.2, fillColor=MUTED,
                              textAnchor='middle'))
            t += datetime.timedelta(days=xdays)
        v = 0
        while v <= self.ymax + 1:
            y = self.y(v)
            self.d.add(Line(self.ml, y, self.w - self.mr, y, strokeColor=GRID, strokeWidth=0.5,
                            strokeDashArray=[3, 3], fillColor=None))
            self.d.add(String(self.ml - 7, y - 3, yfmt(v), fontName=L.CJK, fontSize=8.2, fillColor=MUTED,
                              textAnchor='end'))
            v += ystep
        self.d.add(Line(self.ml, self.mb, self.w - self.mr, self.mb, strokeColor=BASE, strokeWidth=0.6))

    def area(self, pts, color):
        if len(pts) < 2:
            return
        poly = [self.x(pts[0][0]), self.mb] + [c for p in pts for c in (self.x(p[0]), self.y(p[1]))] + \
               [self.x(pts[-1][0]), self.mb]
        self.d.add(Polygon(poly, fillColor=color.clone(alpha=0.10) if hasattr(color, 'clone') else color,
                           strokeColor=None))

    def line(self, pts, color, width=2.3):
        flat = [c for p in pts for c in (self.x(p[0]), self.y(p[1]))]
        self.d.add(PolyLine(flat, strokeColor=color, strokeWidth=width, fillColor=None, strokeLineJoin=1,
                            strokeLineCap=1))

    def mark(self, t, v, color, r=3.4):
        self.d.add(Circle(self.x(t), self.y(v), r, fillColor=color, strokeColor=L.PAGE_BG, strokeWidth=1.2))

    def note(self, t, v, text, dx, dy, color, anchor='start', width=None):
        """a small box with words in it, joined to its point by a hairline; dx, dy say where the box goes"""
        x, y = self.x(t), self.y(v)
        size = 8.6
        lines = text.split('\n')
        tw = width or max(L.pdfmetrics.stringWidth(s, L.CJK, size) for s in lines) + 10
        th = 5 + 12 * len(lines)
        bx = x + dx if anchor == 'start' else x + dx - tw
        by = y + dy
        self.d.add(Line(x, y, bx + (4 if anchor == 'start' else tw - 4), by + th / 2, strokeColor=color,
                        strokeWidth=0.6, strokeDashArray=[2, 2]))
        self.d.add(Rect(bx, by, tw, th, fillColor=L.PAGE_BG, strokeColor=color, strokeWidth=0.6, rx=3, ry=3))
        for i, s in enumerate(lines):
            self.d.add(String(bx + 5, by + th - 7.5 - 12 * i - (12 - size) / 2 + 1.5, s, fontName=L.CJK,
                              fontSize=size, fillColor=TEXT))

    def legend(self, names, colors):
        """one row between the subtitle and the plot, so that it never touches the data"""
        x = self.ml + 4
        y = self.h - self.mt + 12
        for name, color in zip(names, colors):
            self.d.add(Circle(x, y + 3.2, 3.3, fillColor=color, strokeColor=None))
            self.d.add(String(x + 9, y, name, fontName=L.CJK, fontSize=9, fillColor=TEXT))
            x += 9 + L.pdfmetrics.stringWidth(name, L.CJK, 9) + 26


def exp_curve():
    pts = exp_points()
    p = Plane(T0 - datetime.timedelta(hours=6), T1, 200000, mr=132)
    p.title('十六天里的经验', '数据：每一次存盘时记下的经验（evidence/於兰天武/train/milestones.log，共 %d 个点）' % len(pts))
    p.grid(50000)
    p.area(pts, L.ACCENT)
    p.line(pts, L.ACCENT, 2.4)
    for t, v in pts:
        p.mark(t, v, L.ACCENT, 2.2)
    p.note(pts[0][0], pts[0][1], '11-27 09:28 建号\n经验 0', 26, 12, L.ICON)
    m = dict(pts)
    t = datetime.datetime(2026, 12, 5, 14, 35, 39)
    p.note(t, m[t], '12-05 14:35 迁移到 Linux\n经验 2,861', -150, 62, L.SEM_WARNING, anchor='start')
    t = datetime.datetime(2026, 12, 7, 8, 33, 27)
    p.note(t, m[t], '12-07 08:33\n过 3 万', -14, 58, L.ACCENT)
    t = datetime.datetime(2026, 12, 10, 16, 31, 37)
    p.note(t, m[t], '12-10 16:31\n118,784', -104, 40, L.ACCENT)
    p.note(pts[-1][0], pts[-1][1], '12-13 15:18 打赢\n经验 190,772', 22, -14, L.SEM_SUCCESS)
    return p.d


def skill_curve():
    rows = skill_series.model_points()
    end_t, end = skill_series.win_point()
    names = ['封山剑法', '剑法（基本剑法）', '招架']
    keys = ['fonxansword', 'sword', 'parry']
    p = Plane(datetime.datetime(2026, 12, 5, 12), datetime.datetime(2026, 12, 13, 18), 130, height=292,
              mr=40, legend=True)
    p.title('决定比试胜负的三项技能', '数据：每次登录时记下的等级（bot/logs/xingchen/long.out 的 model 行，%d 次）与打赢时的快照' % len(rows))
    p.grid(20, x0=datetime.datetime(2026, 12, 6))
    p.legend(names, SERIES)
    for i, (name, key) in enumerate(zip(names, keys)):
        pts = [(t, cur[key]) for t, _, cur in rows] + [(end_t, end[key])]
        p.line(pts, SERIES[i], 2.2 if i < 2 else 1.7)
        p.mark(pts[-1][0], pts[-1][1], SERIES[i], 3.2)
        p.d.add(String(p.x(pts[-1][0]) + 7, p.y(pts[-1][1]) - 3.4, str(pts[-1][1]), fontName=L.CJK_BOLD,
                       fontSize=9.5, fillColor=SERIES[i]))
    by = dict((t, cur) for t, _, cur in rows)
    t = datetime.datetime(2026, 12, 10, 0, 25, 52)
    p.note(t, by[t]['fonxansword'], '12-09 → 12-10 往返循环\n封山剑法 46 → 78', 8, -60, L.ACCENT)
    t = datetime.datetime(2026, 12, 12, 16, 37, 55)
    p.note(t, by[t]['fonxansword'], '12-12 采药老者：78 → 104\n当天夜里到 115', -178, 14, L.ACCENT)
    t = datetime.datetime(2026, 12, 13, 8, 38, 47)
    p.note(t, by[t]['sword'], '12-13 对练与补课：剑法 62 → 91', -152, -70, L.HEADER_FILL)
    return p.d


if __name__ == '__main__':
    from reportlab.graphics import renderPDF
    os.makedirs(os.path.join(L.BUILD, 'charts'), exist_ok=True)
    for name, fn in (('exp', exp_curve), ('skill', skill_curve)):
        d = fn()
        renderPDF.drawToFile(d, os.path.join(L.BUILD, 'charts', name + '.pdf'))
        print(name, 'ok', d.width, d.height)
