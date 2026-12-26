#!/usr/bin/env python3
"""help_show.py - print a raw session log of the MUD as readable text (UTF-8, without the terminal control codes and the
room description of 城隍庙 that the wizard helper logs in to), from the first line matching a pattern on.

    cd bot && python3 -X utf8 tools/help_show.py <raw.log> [从头开始打印的标记] [最多打印多少字]
"""
import re
import sys


def clean(b):
    t = b.decode('utf-8', 'replace')
    t = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]|\x1b[()][A-Z0-9]|\x1b[=>]', '', t)
    t = re.sub(r'[\ufff0-\uffff]', '', t)                 # telnet negotiation bytes shown as replacement characters
    t = t.replace('\r\n', '\n').replace('\r', '')
    # the long list of things on the floor of 城隍庙
    t = re.sub(r'(  (包子|山药蛋)\((Dumpling|Tomatoo)\)\n)+', '  （地上的包子和山药蛋略）\n', t)
    t = re.sub(r'▼ 【[^\n]*\n(?:[^\n]*\n)*? 饮水：[^\n]*\n', '', t)   # the `hp` block a test client asks for by itself
    return t


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    t = clean(open(argv[0], 'rb').read())
    mark = argv[1] if len(argv) > 1 else '> '
    limit = int(argv[2]) if len(argv) > 2 else 20000
    i = t.find(mark)
    print(t[i if i >= 0 else 0:][:limit])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
