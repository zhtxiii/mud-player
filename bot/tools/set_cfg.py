#!/usr/bin/env python3
"""set_cfg.py - change keys of the hot configuration bot/logs/xingchen/run_cfg.json, safely.

    python3 -X utf8 bot/tools/set_cfg.py --dry shuttle=true duel_his_force=4000
    python3 -X utf8 bot/tools/set_cfg.py shuttle=true duel_his_force=4000
    python3 -X utf8 bot/tools/set_cfg.py --unset bag

run_cfg.json is read HOT by the running program (cfg(): DEFAULT_CFG updated with the file, every
turn) - a key's TYPE must never change under running code (2026-12-06 03:40: a list where an int was
expected ended the session).  So: the file is read as text and DEFAULT_CFG as text too (nothing is
imported, no state is written - safe while the unit runs); every new value is parsed as JSON and its
type must be the type DEFAULT_CFG gives that key (a key DEFAULT_CFG does not have is refused); the
file is rewritten with the format it has (indent 1, keys unsorted, new keys at the end), a backup
bot/backups/run_cfg.json.<stamp> written first.  Exit code 1 and nothing written on any error.
"""
import ast
import datetime
import io
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
CFG = os.path.join(BOT, 'logs', 'xingchen', 'run_cfg.json')
SRC = os.path.join(BOT, 'tx_run.py')


def default_types():
    tree = ast.parse(io.open(SRC, encoding='utf-8').read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'DEFAULT_CFG' for t in node.targets) \
                and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name) and node.value.func.id == 'dict':
            out = {}
            for kw in node.value.keywords:
                try:
                    out[kw.arg] = type(ast.literal_eval(kw.value))
                except Exception:
                    out[kw.arg] = None                     # a default that is not a literal (a call): any JSON type
            return out
    raise SystemExit('DEFAULT_CFG not found in tx_run.py')


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    dry, unset = '--dry' in argv, '--unset' in argv
    args = [a for a in argv if not a.startswith('--')]
    types = default_types()
    text = io.open(CFG, encoding='utf-8').read()
    cfg = json.loads(text)
    new = dict(cfg)
    for a in args:
        if unset:
            if a not in new:
                raise SystemExit('%s is not in the file' % a)
            del new[a]
            print('%s: removed (was %r)' % (a, cfg[a]))
            continue
        key, _, raw = a.partition('=')
        if '=' not in a:
            raise SystemExit('%r is not key=value' % a)
        try:
            value = json.loads(raw)
        except ValueError as e:
            raise SystemExit('%r is not JSON (%s) - refused' % (raw, e))
        if key not in types or types[key] is None:
            raise SystemExit('%s is not a key of DEFAULT_CFG (or its default is not a literal) - refused' % key)
        want = list if types[key] in (list, tuple) else types[key]        # a tuple default is a list in the file
        if not isinstance(value, want) or isinstance(value, bool) != (types[key] is bool):
            raise SystemExit('%s must be %s, %r is %s - refused' % (key, want.__name__, value, type(value).__name__))
        if key in new and new[key] != value:
            print('%s: %r -> %r' % (key, new[key], value))
        elif key not in new:
            print('%s: set to %r (was the default)' % (key, value))
        new[key] = value
    if not args:
        raise SystemExit('nothing to do')
    out = json.dumps(new, ensure_ascii=False, indent=1) + '\n'
    if dry:
        print('--dry: nothing written; the file would be:')
        print(out)
        return 0
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    os.makedirs(os.path.join(BOT, 'backups'), exist_ok=True)
    shutil.copy2(CFG, os.path.join(BOT, 'backups', 'run_cfg.json.%s' % stamp))
    tmp = CFG + '.tmp'
    io.open(tmp, 'w', encoding='utf-8').write(out)
    os.replace(tmp, CFG)
    print('written %s (%d keys); backup backups/run_cfg.json.%s' % (CFG, len(new), stamp))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
