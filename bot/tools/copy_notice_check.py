#!/usr/bin/env python3
"""Every notice of the copy's trainer must be formable (2026-12-21 21:24 .. 21:26: four sessions ended at their
first report because one bark() body had five placeholders and six values, and the milestone was saved only
after the notice, so each new session met it again).

    python3 -X utf8 tools/copy_notice_check.py [path to copy_run.py]

For every call of bark(...) in the file: when a constant format string is applied to a tuple, the number of
placeholders must equal the number of values.  Exit status 1 on the first mismatch.  Run it after adding or
changing a notice (other files with bark(...) calls can be given by path).
"""
import ast
import re
import sys

PLACEHOLDER = re.compile(r'%(?!%)[#0-9 +.]*[dsfg]|%(?!%)[#0-9 +.]*l*[diouxXeEfgGcs]')


def check(path):
    tree = ast.parse(open(path, encoding='utf-8').read())
    bad = seen = 0
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'bark'):
            continue
        for arg in node.args[:2]:
            if not (isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Mod)
                    and isinstance(arg.left, ast.Constant) and isinstance(arg.right, ast.Tuple)):
                continue                                   # built some other way
            seen += 1
            n, m = len(PLACEHOLDER.findall(arg.left.value)), len(arg.right.elts)
            if n != m:
                bad += 1
                print('%s:%d: %d placeholders, %d values: %s' % (path, node.lineno, n, m, arg.left.value[:70]))
    print('%s: %d constant notice formats checked, %d wrong' % (path, seen, bad))
    return bad


def main():
    paths = sys.argv[1:] or [__file__.rsplit('/tools/', 1)[0] + '/copy_run.py']
    sys.exit(1 if sum(check(p) for p in paths) else 0)


if __name__ == '__main__':
    main()
