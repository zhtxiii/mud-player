#!/usr/bin/env python3
"""rawview.py - print a window of a raw session log as the player saw it (2026-12-13, for the report).

The raw log is what the game sent and what the bot typed, with the ANSI colour codes; nothing in it
has a timestamp.  This prints the visible text of the lines around a marker, with line numbers, so a
passage can be cited and later rendered (tools/term_shot.py takes the same line numbers).
usage: python3 -X utf8 tools/rawview.py <raw log> grep <regex> [context]
       python3 -X utf8 tools/rawview.py <raw log> show <first line> <last line>
"""
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(\x07|\x1b\\)|\x1b[()][0-9A-Za-z]|\x1b[=>78]')
IAC = re.compile(b'\xff[\xfb-\xfe]|\xff\xfa.*?\xff\xf0', re.S)


def lines(path):
    raw = open(path, 'rb').read()
    raw = IAC.sub(b'', raw)
    raw = raw.replace(b'\xff\xff', b'\xff')
    text = raw.decode('utf-8', 'replace')
    for n, ln in enumerate(text.split('\n'), 1):
        yield n, ANSI.sub('', ln).replace('\r', '').rstrip()


def main():
    path, cmd = sys.argv[1], sys.argv[2]
    L = list(lines(path))
    if cmd == 'grep':
        pat, ctx = re.compile(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 3
        for i, (n, s) in enumerate(L):
            if pat.search(s):
                lo, hi = max(0, i - ctx), min(len(L), i + ctx + 1)
                print('== line %d' % n)
                for m, t in L[lo:hi]:
                    print('%6d%s %s' % (m, ':' if m == n else ' ', t))
    elif cmd == 'show':
        for n, s in L[int(sys.argv[3]) - 1:int(sys.argv[4])]:
            print('%6d  %s' % (n, s))
    elif cmd == 'count':
        print(len(L))


if __name__ == '__main__':
    main()
