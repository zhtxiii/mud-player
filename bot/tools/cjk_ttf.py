#!/usr/bin/env python3
"""cjk_ttf.py - make embeddable TrueType copies of the system's Noto Sans CJK SC for the report's PDF
(2026-12-13).

ReportLab embeds TrueType outlines only (a 'glyf' table).  The Noto CJK files on this machine
(/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc, faces 2 = Sans SC) are OpenType/CFF, so they cannot
be embedded as they are.  This takes a face, keeps only the glyphs asked for, and converts what is
kept to quadratic (TrueType) outlines with fontTools - the outlines come out within 1/1000 em of the
originals, and no font is installed anywhere: the copies are written next to the report and are only
for embedding (Noto is under the SIL Open Font License).

usage (from a script):   build(REGULAR_TTC, 2, chars, out_ttf)
                         build(BOLD_TTC, 2, chars, out_ttf)
       command line:     python3 -X utf8 tools/cjk_ttf.py <ttc> <face index> <out.ttf> < text-with-the-characters
"""
import io
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont, newTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen

NOTO = '/usr/share/fonts/opentype/noto'
REGULAR_TTC = NOTO + '/NotoSansCJK-Regular.ttc'
BOLD_TTC = NOTO + '/NotoSansCJK-Bold.ttc'
MONO_REGULAR_TTC = NOTO + '/NotoSansCJK-Regular.ttc'     # face 7 is "Noto Sans Mono CJK SC"
SANS_SC = 2
MONO_SC = 7


def glyphs_to_quadratic(glyphs, max_err=1.0):
    out = {}
    for name in glyphs.keys():
        pen = TTGlyphPen(glyphs)
        glyphs[name].draw(Cu2QuPen(pen, max_err, reverse_direction=True))
        out[name] = pen.glyph()
    return out


def cff_to_glyf(font):
    """the well-known fontTools otf2ttf step (fontTools/Snippets/otf2ttf.py), in place"""
    assert font.sfntVersion == 'OTTO' and 'CFF ' in font
    glyf = newTable('glyf')
    glyf.glyphs = glyphs_to_quadratic(font.getGlyphSet())
    font['loca'] = newTable('loca')
    font['glyf'] = glyf
    del font['CFF ']
    for tag in ('VORG',):
        if tag in font:
            del font[tag]
    font['maxp'] = maxp = newTable('maxp')
    maxp.tableVersion = 0x00010000
    maxp.maxZones = 1
    maxp.maxTwilightPoints = 0
    maxp.maxStorage = 0
    maxp.maxFunctionDefs = 0
    maxp.maxInstructionDefs = 0
    maxp.maxStackElements = 0
    maxp.maxSizeOfInstructions = 0
    maxp.maxComponentElements = max(
        len(getattr(g, 'components', [])) for g in font['glyf'].glyphs.values())
    font.sfntVersion = '\000\001\000\000'
    return font


def convert_all(src_ttc, index, out_ttf):
    """convert a whole face (no subsetting); ReportLab itself embeds only the glyphs a document uses,
    so this can be done once and cached"""
    from fontTools.ttLib import TTFont as FTFont
    font = FTFont(src_ttc, fontNumber=index, lazy=False)
    cff_to_glyf(font)
    for tag in ('GSUB', 'GPOS', 'GDEF', 'vhea', 'vmtx', 'VORG', 'DSIG', 'hdmx', 'VDMX', 'LTSH'):
        if tag in font:
            del font[tag]
    font.save(out_ttf)
    return len(font.getGlyphOrder()), os.path.getsize(out_ttf)


def build(src_ttc, index, chars, out_ttf):
    """keep the glyphs of `chars` (plus U+0020..U+007E and U+00A0), convert, write; returns (glyphs, bytes)"""
    text = ''.join(sorted(set(c for c in chars if ord(c) >= 0x20 and not (0x7F <= ord(c) < 0xA0)
                              or c in '\u2028\u2029') | set(chr(c) for c in range(0x20, 0x7F)) | {'\u00a0'}))
    opts = subset.Options()
    opts.font_number = index
    opts.set(layout_features=[], name_IDs=['*'], name_languages=['*'], notdef_outline=True,
             recalc_bounds=True, recalc_timestamp=False, hinting=False, legacy_kern=False)
    font = subset.load_font(src_ttc, opts)
    sub = subset.Subsetter(options=opts)
    sub.populate(text=text)
    sub.subset(font)
    cff_to_glyf(font)
    for tag in ('GSUB', 'GPOS', 'GDEF', 'vhea', 'vmtx', 'VORG', 'DSIG', 'hdmx', 'VDMX', 'LTSH'):
        if tag in font:
            del font[tag]
    buf = io.BytesIO()
    font.save(buf)
    data = buf.getvalue()
    with open(out_ttf, 'wb') as f:
        f.write(data)
    return len(font.getGlyphOrder()), len(data)


if __name__ == '__main__':
    n, size = build(sys.argv[1], int(sys.argv[2]), sys.stdin.read(), sys.argv[3])
    print('%s: %d glyphs, %d bytes' % (sys.argv[3], n, size))
