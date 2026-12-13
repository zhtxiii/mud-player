"""tx_peek.py - look into a raw session log without console mojibake.

Usage:  python -X utf8 tx_peek.py <raw log> <needle> [before=40] [after=40] [nth=last]
Prints the lines around the n-th (default: last) line containing the needle.
"""
import sys

ANSI = __import__('re').compile(r'\x1b\[[0-9;]*[A-Za-z]')


def main():
    path, needle = sys.argv[1], sys.argv[2]
    before = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    after = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    raw = open(path, encoding='utf-8', errors='replace').read()
    raw = ANSI.sub('', raw).replace('\r', '')
    lines = raw.split('\n')
    hits = [i for i, l in enumerate(lines) if needle in l]
    if not hits:
        print('no line contains %r (%d lines)' % (needle, len(lines)))
        return 1
    nth = sys.argv[5] if len(sys.argv) > 5 else 'last'
    i = hits[-1] if nth == 'last' else hits[int(nth)]
    print('%d hits; showing hit at line %d of %d' % (len(hits), i, len(lines)))
    for k in range(max(0, i - before), min(len(lines), i + after + 1)):
        print('%c%6d  %s' % ('>' if k == i else ' ', k, lines[k][:220]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
