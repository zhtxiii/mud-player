#!/usr/bin/env python3
"""npc_lookup.py - what the mudlib says about NPCs by name, and where they are.

    python3 -I npc_lookup.py <mudlib dir> 蝴蝶 大岩蛭 护寺武僧 潘若秋 ...
    python3 -I npc_lookup.py <mudlib dir> --file d/snow/npc/waiter.c

Reads the LPC sources (UTF-8) the way the earlier throw-away tools of /tmp/mud_tools did
(lost in the reboot of 2026-12-05):  set_name() finds the NPC, the set()/set_skill()/
map_skill() lines give its numbers, and the rooms whose "objects" mapping loads the file
are listed with their short name.  Nothing is executed; the files are only read.
"""
import os
import re
import sys

SKIP_DIRS = {'fluffos_src', 'webmud', '.git', 'command_analysis', 'node_modules'}


def read(path):
    try:
        return open(path, encoding='utf-8', errors='replace').read()
    except OSError:
        return ''


def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', ' ', s, flags=re.S)
    s = re.sub(r'//[^\n]*', ' ', s)
    return s


def c_files(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn.endswith('.c') or fn.endswith('.h'):
                yield os.path.join(dp, fn)


def npc_stats(src):
    """The lines of an NPC file that set its numbers, skills and gear (comments dropped)."""
    s = strip_comments(src)
    out = []
    for m in re.finditer(r'(set_name|set|set_skill|map_skill|create_family|carry_object)\s*\(([^;]*?)\)\s*'
                         r'(?:->\s*\w+\s*\([^)]*\)\s*)?;', s, re.S):
        out.append(re.sub(r'\s+', ' ', m.group(0)))
    return out


def short_of(src):
    s = strip_comments(src)
    m = re.search(r'set\s*\(\s*"short"\s*,\s*(.*?)\s*\)\s*;', s, re.S)
    if not m:
        return None
    t = re.sub(r'[A-Z_]{2,}\s*"|"\s*[A-Z_]{2,}|@LONG.*?LONG', '', m.group(1))
    return ''.join(re.findall(r'"([^"]*)"', t)) or t.strip()[:30]


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        return 2
    root = a[0]
    files = {}
    names = {}
    loaders = {}
    for path in c_files(root):
        src = read(path)
        rel = os.path.relpath(path, root)
        files[rel] = src
        s = strip_comments(src)
        for m in re.finditer(r'set_name\s*\(\s*"([^"]+)"\s*,\s*\(\s*\{\s*([^}]*)\}', s):
            ids = re.findall(r'"([^"]+)"', m.group(2))
            names.setdefault(m.group(1), []).append((rel, ids))
        for m in re.finditer(r'"(/d/[^"]+|/u/[^"]+|__DIR__[^"]*)"\s*:\s*(\d+)', s):
            loaders.setdefault(m.group(1), []).append((rel, m.group(2), short_of(src)))
    for name in a[1:]:
        if name.startswith('--file='):
            rel = name[7:]
            print('=== %s' % rel)
            for line in npc_stats(files.get(rel, '')):
                print('   ', line)
            continue
        hits = names.get(name, [])
        print('=== %s: %d NPC file(s)' % (name, len(hits)))
        for rel, ids in hits:
            print('  %s  ids %s' % (rel, ','.join(ids)))
            for line in npc_stats(files[rel]):
                print('      ', line[:150])
            stem = rel[:-2]
            for k, v in loaders.items():
                if k.endswith(stem):                 # "/d/x/npc/foo" or __DIR__"foo" as loaded
                    for room, n, short in v:
                        print('      loaded by %s x%s: %s' % (room, n, short))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
