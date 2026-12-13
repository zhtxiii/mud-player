#!/usr/bin/env python3
"""publish_scan.py - counts the secret values in every file of a directory; prints counts and file names, never a value.

    python3 -I -X utf8 bot/tools/publish_scan.py <directory> [--list]

Unlike an inspection of the stored bytes this decompresses every .xz file in memory first (the last check of
publish_export.py, verify, is this scan).  The values come from publish_export.secrets(): the originals of this tree.
--list names the files that hold one (run on the original tree: the files the published copy had to change).
Exit status 0 only when files were read and nothing was found - an empty directory is a failure, not a pass.
Written also for a copy cloned back from GitHub: with -I Python loads nothing from that directory.
"""
import argparse
import lzma
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))    # our own tools: -I leaves them out of the path
from publish_export import secrets  # noqa: E402

TOOLS = os.path.join('bot', 'tools')
from publish_export import TOOLS_SELF  # noqa: E402
SELF = TOOLS_SELF                                    # their own text names the hash pattern


def values():
    """[(name, bytes)] of everything that must not be published"""
    sec = secrets()
    return [(name, v.encode('utf-8')) for name, vs in sec.items() for v in ((vs,) if isinstance(vs, str) else vs)]


def count(data, vals, own=False):
    """how often each value and the salted password hash occur in these bytes; `own`: this text may name the pattern"""
    found = {name: n for name, v in vals for n in (data.count(v),) if n}
    hashed = 0 if own else data.count(b'"password":"$')
    return found, hashed


def scan(dest, vals):
    found = {name: 0 for name, _ in vals}
    hashed = errors = 0
    where = []
    files = packed = size = 0
    for dp, dns, fns in os.walk(dest):
        dns[:] = sorted(d for d in dns if d != '.git')
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, dest)
            with open(p, 'rb') as f:
                data = f.read()
            try:
                if fn.endswith('.xz'):
                    data = lzma.decompress(data)
                    packed += 1
            except lzma.LZMAError:
                errors += 1
                where.append(rel + '  (not a readable .xz)')
                continue
            files += 1
            size += len(data)
            own = os.path.dirname(rel) == TOOLS and fn in SELF
            fnd, n = count(data, vals, own)
            for name, k in fnd.items():
                found[name] += k
            hashed += n
            if fnd or n:
                where.append(rel)
    return found, hashed, where, files, packed, size, errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--list', action='store_true', help='name the files that hold a value')
    a = ap.parse_args()
    dest = os.path.abspath(a.dir)
    if not os.path.isdir(dest):
        raise SystemExit('%s is not a directory' % dest)
    found, hashed, where, files, packed, size, errors = scan(dest, values())
    print('files read: %d (%d of them .xz, decompressed in memory; %.1f MB of content)' % (files, packed, size / 1048576))
    print('secret values found: %s | salted password hashes: %d | files with a finding: %d' % (
        ', '.join('%s %d' % kv for kv in sorted(found.items())), hashed, len(where) - errors))
    if a.list:
        print('\n'.join(where))
    ok = files > 0 and not any(found.values()) and not hashed and not where
    print('result: %s' % ('clean' if ok else 'NOT clean' if files else 'nothing read'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
