#!/usr/bin/env python3
"""fontscan.py - list every font face on this system that can draw Chinese, and what ReportLab can embed.

ReportLab's TTFont embeds only TrueType outlines (a 'glyf' table); the Noto CJK .ttc files on this
machine are OpenType/CFF, which it cannot read.  PIL reads both, so the check goes through PIL.
usage: python3 -X utf8 tools/fontscan.py
"""
import os
import struct
import sys

from PIL import ImageFont

ROOTS = sys.argv[1:] or ['/usr/share/fonts', os.path.expanduser('~/.local/share/fonts'),
                         os.path.expanduser('~/.fonts')]


def tables(path):
    """sfnt table tags of the first face (a plain sfnt, a TTC or a font with a wrapper)."""
    with open(path, 'rb') as f:
        head = f.read(4096)
    tag = head[:4]
    if tag == b'ttcf':
        off = struct.unpack('>I', head[12:16])[0]
    elif tag == b'wOFF':
        return {'woff'}
    else:
        off = 0
    if head[off:off + 4] not in (b'\x00\x01\x00\x00', b'true', b'OTTO', b'true\x00\x00'[:4]):
        return set()
    n = struct.unpack('>H', head[off + 4:off + 6])[0]
    out = set()
    for i in range(min(n, 60)):
        out.add(head[off + 12 + 16 * i:off + 16 + 16 * i].decode('latin1'))
    return out


def has(font, ch):
    return font.getlength(ch) > 0 or font.getbbox(ch)[2] > 0


for root in ROOTS:
    for d, _, files in sorted(os.walk(root)):
        for fn in sorted(files):
            if not fn.lower().endswith(('.ttf', '.ttc', '.otf')):
                continue
            p = os.path.join(d, fn)
            try:
                t = tables(p)
                for i in range(12):
                    try:
                        f = ImageFont.truetype(p, 20, index=i)
                    except Exception:
                        break
                    zh = sum(has(f, c) for c in '顾星尘於兰天武剑法经验潜能')
                    latin = sum(has(f, c) for c in 'Aa1')
                    if zh >= 5:
                        name = ' '.join(f.getname())
                        print('%-58s %2d zh %d/%d latin %d/3 %s %s' % (
                            p.replace('/usr/share/fonts/', ''), i, zh, 14, latin,
                            'GLYF' if 'glyf' in t else ('CFF' if 'CFF ' in t else '?'),
                            name))
            except Exception as e:
                print('ERR', p, e)
