#!/usr/bin/env python3
"""check_cfg_keys.py - every configuration key the code reads is one DEFAULT_CFG has.

    python3 -X utf8 bot/tools/check_cfg_keys.py [tx_run.py] [an older tx_run.py to compare with]

Why (2026-12-09 23:15): patch_cycle9c wrote its new line in place of `mix=(0.5, 0.5)` - a key of
DEFAULT_CFG was gone, and the first turn of routine() would have raised KeyError in the training
unit.  The code reads its configuration as c['key'] in a thousand places; this reads the file as
text (nothing is imported, no state is written - safe while the unit runs) and lists
  * every key read with c['key'] / c.get('key') / cfg()['key'] / mc['key'] / cs['key'], where the
    name is one of the usual holders of the configuration, and whether DEFAULT_CFG has it;
  * with a second file: the keys the older DEFAULT_CFG had and the newer does not (and the reverse).
Exit code 1 when a key read without a default is missing, or a key was lost.
"""
import ast
import io
import re
import sys

HOLDERS = {'c', 'cs', 'mc', 'cfg'}


def default_cfg(tree):
    """DEFAULT_CFG = dict(key=value, ...) (or a dictionary literal): {key: value node} and the node."""
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'DEFAULT_CFG' for t in node.targets)):
            continue
        if isinstance(node.value, ast.Dict):
            return {k.value: node.value.values[i] for i, k in enumerate(node.value.keys) if isinstance(k, ast.Constant)}, node
        if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'dict':
            return {kw.arg: kw.value for kw in node.value.keywords if kw.arg}, node
    raise SystemExit('DEFAULT_CFG not found')


def reads(tree):
    out = {}
    for node in ast.walk(tree):
        key, default = None, None
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in HOLDERS \
                and isinstance(node.slice, ast.Constant):
            key = node.slice.value
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'get' \
                and isinstance(node.func.value, ast.Name) and node.func.value.id in HOLDERS and node.args \
                and isinstance(node.args[0], ast.Constant):
            key, default = node.args[0].value, (node.args[1] if len(node.args) > 1 else None)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'cfg' \
                and isinstance(node.parent if hasattr(node, 'parent') else None, ast.Attribute):
            key = None
        if isinstance(key, str):
            out.setdefault(key, []).append((default is not None, node.lineno))
    return out


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    path = argv[0] if argv else 'tx_run.py'
    text = io.open(path, encoding='utf-8').read()
    tree = ast.parse(text)
    keys, node = default_cfg(tree)
    found = reads(tree)
    missing = sorted(k for k, v in found.items() if k not in keys)
    bad = [k for k in missing if not all(has_default for has_default, _ in found[k])]
    print('%s: DEFAULT_CFG has %d keys (lines %d-%d); %d keys are read by name' % (path, len(keys), node.lineno,
                                                                                    node.end_lineno, len(found)))
    if missing:
        print('  read but not in DEFAULT_CFG: %s' % ', '.join(
            '%s (line %s%s)' % (k, found[k][0][1], '; always with a default' if all(d for d, _ in found[k]) else '')
            for k in missing))
    # cfg()['key'] and c['key'] spelled out in the text as well (the tree covers them; this is for the f-strings)
    for m in sorted(set(re.findall(r"\bcfg\(\)\[['\"]([a-z_0-9]+)['\"]\]", text))):
        if m not in keys:
            bad.append(m)
            print("  cfg()['%s'] is read, but not in DEFAULT_CFG" % m)
    ok = not bad
    if bad:
        print('  MISSING WITHOUT A DEFAULT: %s' % ', '.join(sorted(set(bad))))
        ok = False
    if len(argv) > 1:
        old_keys, _ = default_cfg(ast.parse(io.open(argv[1], encoding='utf-8').read()))
        lost = sorted(set(old_keys) - set(keys))
        gained = sorted(set(keys) - set(old_keys))
        print('  against %s: lost %s; new %s' % (argv[1], lost or 'nothing', gained or 'nothing'))
        if lost:
            ok = False
    print('OK' if ok else 'NOT OK')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
