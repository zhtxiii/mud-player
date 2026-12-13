#!/usr/bin/env python3
"""rawlog.py - decode a raw MUD session log (UTF-8 + ANSI + CRLF) into readable text.

(Again on disk 2026-12-05 after a reboot wiped /tmp/mud_tools.)
Usage: python3 -I rawlog.py <logfile> [--from N] [--lines M] [--grep REGEX] [--context K]
"""
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')


def load(path):
    data = open(path, 'rb').read().decode('utf-8', errors='replace')
    data = data.replace('\r\n', '\n').replace('\r', '\n')
    lines = [l.rstrip() for l in ANSI.sub('', data).split('\n')]
    return [l for l in lines if l.strip()]


def main(argv):
    path = argv[1]
    opts = dict(from_=None, lines=120, grep=None, context=2)
    i = 2
    while i < len(argv):
        a = argv[i]
        if a == '--from':
            opts['from_'] = int(argv[i + 1]); i += 2
        elif a == '--lines':
            opts['lines'] = int(argv[i + 1]); i += 2
        elif a == '--grep':
            opts['grep'] = argv[i + 1]; i += 2
        elif a == '--context':
            opts['context'] = int(argv[i + 1]); i += 2
        else:
            i += 1
    lines = load(path)
    print('total non-empty lines: %d' % len(lines), file=sys.stderr)
    if opts['grep']:
        rx = re.compile(opts['grep'])
        k = opts['context']
        for i, l in enumerate(lines):
            if rx.search(l):
                for j in range(max(0, i - k), min(len(lines), i + k + 1)):
                    print('%6d%s %s' % (j, ':' if j == i else ' ', lines[j][:200]))
                print('   ...')
    else:
        start = opts['from_'] if opts['from_'] is not None else max(0, len(lines) - opts['lines'])
        for j in range(start, min(len(lines), start + opts['lines'])):
            print('%6d  %s' % (j, lines[j][:200]))


if __name__ == '__main__':
    main(sys.argv)
