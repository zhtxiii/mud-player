#!/usr/bin/env python3
"""term_shot.py - make a terminal picture out of a window of a raw session log (2026-12-13, for the report).

The game is text over telnet.  bot/*.py keep every byte the game sent in session-*.raw.log, ANSI colour
codes included (they hold nothing else but those codes and line feeds: tools/escstat.py).  This replays
such a window on a small terminal model and draws the screen: the characters are the log's, in the
colours the game asked for; nothing is retyped, reordered or shortened.  The picture itself says where
it came from (file, line numbers, a digest of the window) and prints the same on stdout, so it can be
checked against the log.

usage: python3 -X utf8 tools/term_shot.py <raw log> <first line> <last line> <out.png> [--title TEXT]
       [--cols N] [--font S]
The line numbers are those of tools/rawview.py (1-based, over the whole file); blank lines at both ends
of the window are dropped, and a line longer than the window is wrapped where a terminal would.
"""
import hashlib
import os
import re
import sys
import unicodedata

from PIL import Image, ImageDraw, ImageFont

SGR = re.compile(r'\x1b\[([0-9;]*)m')
FONT_DIR = '/usr/share/fonts/opentype/noto'
MONO_SC = 7                         # face index of "Noto Sans Mono CJK SC" in both .ttc files
XTERM = ['#000000', '#cd0000', '#00cd00', '#cdcd00', '#0000ee', '#cd00cd', '#00cdcd', '#e5e5e5']
XTERM_BRIGHT = ['#7f7f7f', '#ff0000', '#00ff00', '#ffff00', '#5c5cff', '#ff00ff', '#00ffff', '#ffffff']
BG, FG, BAR_BG, BAR_FG, FOOT_FG = '#16181d', '#d6d6d6', '#2b3038', '#c9ced6', '#8a9099'
DEFAULT = (None, None, 0, 0, 0, 0)  # fg, bg, bold, dim, underline, inverse


def sgr(params, st):
    ps = [int(p) if p else 0 for p in params.split(';')] if params else [0]
    fg, bg, bold, dim, ul, inv = st
    for p in ps:
        if p == 0:
            fg, bg, bold, dim, ul, inv = DEFAULT
        elif p == 1:
            bold = 1
        elif p == 2:
            dim = 1
        elif p == 4:
            ul = 1
        elif p == 7:
            inv = 1
        elif p == 22:
            bold = dim = 0
        elif p == 24:
            ul = 0
        elif p == 27:
            inv = 0
        elif 30 <= p <= 37:
            fg = p - 30
        elif p == 39:
            fg = None
        elif 40 <= p <= 47:
            bg = p - 40
        elif p == 49:
            bg = None
        elif 90 <= p <= 97:
            fg = p - 90 + 8
        elif 100 <= p <= 107:
            bg = p - 100 + 8
    return fg, bg, bold, dim, ul, inv


def cells_of(text, widths):
    """(column, char, state) of one line - without the colour codes."""
    out, col, st = [], 0, DEFAULT
    for part in re.split(r'(\x1b\[[0-9;]*m)', text):
        if part.startswith('\x1b'):
            st = sgr(part[2:-1], st)
            continue
        for ch in part:
            if ch == '\r':
                col = 0
            elif ch == '\b':
                col = max(0, col - 1)
                while out and out[-1][0] >= col:
                    out.pop()
            elif ch == '\x07' or ord(ch) < 32:
                continue
            else:
                out.append((col, ch, st))
                col += widths(ch)
    return out, st


def main():
    a = sys.argv[1:]
    opts = {}
    while '--' in a or any(x.startswith('--') for x in a):
        for x in list(a):
            if x in ('--title', '--cols', '--font'):
                opts[x[2:]] = a[a.index(x) + 1]
                del a[a.index(x):a.index(x) + 2]
    path, first, last, out = a[0], int(a[1]), int(a[2]), a[3]
    size = int(opts.get('font', 24))
    text = open(path, 'rb').read().decode('utf-8', 'replace')
    lines = text.split('\n')
    assert 1 <= first <= last <= len(lines), (first, last, len(lines))

    reg = ImageFont.truetype(os.path.join(FONT_DIR, 'NotoSansCJK-Regular.ttc'), size, index=MONO_SC)
    bold = ImageFont.truetype(os.path.join(FONT_DIR, 'NotoSansCJK-Bold.ttc'), size, index=MONO_SC)
    small = ImageFont.truetype(os.path.join(FONT_DIR, 'NotoSansCJK-Regular.ttc'), max(12, size // 2), index=2)
    cw = reg.getlength('M')
    assert abs(reg.getlength('中') - 2 * cw) < 0.6, (reg.getlength('中'), cw)   # a true half/full grid

    def width(ch):
        if unicodedata.combining(ch):
            return 0
        if unicodedata.east_asian_width(ch) in ('W', 'F'):
            return 2
        return 2 if reg.getlength(ch) > 1.5 * cw else 1      # "…", "—" and the like are full width here

    # the colour state carries over from the lines before the window: read the file up to it
    st = DEFAULT
    for ln in lines[:first - 1]:
        for m in SGR.finditer(ln):
            st = sgr(m.group(1), st)
    rows, digest = [], hashlib.sha256()
    for n, ln in enumerate(lines[first - 1:last], first):
        raw = ln + '\n'
        digest.update(raw.encode('utf-8'))
        cl, st = cells_of(raw, width)
        rows.append((n, cl))
    while rows and not rows[0][1]:
        rows.pop(0)
        first += 1
    while rows and not rows[-1][1]:
        rows.pop()
        last -= 1
    need = max(max([c + width(ch) for c, ch, _ in cl] or [0]) for _, cl in rows)
    cols = min(int(opts.get('cols', 100)), max(72, need))
    lh = round(size * 1.5)
    pad = round(size * 0.75)
    bar = round(size * 1.7)
    foot = round(size * 1.5)

    screen = []                                   # (column, char, state) per screen row, wrapped
    for _, cl in rows:
        cur, base = [], cl[0][0] if cl else 0     # base: where on the log line this screen row starts
        for c, ch, s in cl:
            if cur and c - base + width(ch) > cols:    # does not fit: a terminal wraps here
                screen.append(cur)
                cur, base = [], c                 # a gap before it (an erased piece) stays blank
            cur.append((c - base, ch, s))
        screen.append(cur)
    nscreen = len(screen)
    W, H = cols * round(cw) + 2 * pad, bar + nscreen * lh + pad // 2 + foot
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, bar], fill=BAR_BG)
    title = opts.get('title', os.path.basename(path))
    d.text((pad, bar / 2), title, font=small, fill=BAR_FG, anchor='lm')
    name = os.path.basename(path)
    src = '来源 %s 第 %d–%d 行 · 窗口 sha256 %s · 由日志逐字节渲染，未改动一字' % (
        name, first, last, digest.hexdigest()[:12])
    d.text((W - pad, bar / 2), '·  ·  ·', font=small, fill=BAR_FG, anchor='rm')
    d.text((pad, bar + nscreen * lh + pad // 2 + foot / 2), src, font=small, fill=FOOT_FG, anchor='lm')

    def colour(idx, bright):
        return (XTERM_BRIGHT if bright else XTERM)[idx]

    for r, cur in enumerate(screen):
        base = bar + round(lh * 0.72) + r * lh
        for c, ch, s in cur:
            fg, bg, b, dim, ul, inv = s
            f, k = colour(fg, b) if fg is not None else ('#ffffff' if b else FG), BG
            k = colour(bg, False) if bg is not None else BG
            if inv:
                f, k = k, f
            if dim:
                f = '#%02x%02x%02x' % tuple((int(f[i:i + 2], 16) + int(k[i:i + 2], 16)) // 2 for i in (1, 3, 5))
            x, w = pad + c * cw, width(ch) * cw
            if k != BG:
                d.rectangle([x, base - round(size * 1.1), x + w - 1, base + round(size * 0.32)], fill=k)
            d.text((x, base), ch, font=bold if b else reg, fill=f, anchor='ls')
            if ul:
                d.line([x, base + 3, x + w - 1, base + 3], fill=f, width=max(1, size // 12))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    img.save(out, optimize=True)
    print('%s\t%s\t%d\t%d\t%s\t%d cols x %d rows' % (os.path.basename(out), name, first, last,
                                                     digest.hexdigest()[:12], cols, nscreen))


if __name__ == '__main__':
    main()
