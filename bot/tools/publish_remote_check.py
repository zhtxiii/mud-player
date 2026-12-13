#!/usr/bin/env python3
"""publish_remote_check.py - what GitHub holds for the published copy, compared with the local copy, without
downloading the repository (a full clone over HTTPS was cut off after 15 minutes on 2026-12-13).

    python3 -I -X utf8 bot/tools/publish_remote_check.py <local copy> [--file <path>] ...

  * the head of the main branch: /repos/<owner>/<repo>/commits/main gives its commit hash - the same commit
    hash as the local HEAD means the same tree, blob for blob (a commit hash covers its tree);
  * every entry of the tree: /git/trees/<sha>?recursive=1 gives path and blob hash of each; compared with
    `git ls-tree -r -z HEAD` of the local copy;
  * the bytes of the files given with --file: /git/blobs/<sha> gives them base64-coded; they are hashed
    again here (must give the same blob hash), and publish_scan's values are looked for in them (.xz
    decompressed in memory).
Prints counts and paths only.  Without a login the API allows 60 calls an hour: two, plus one per --file.
"""
import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, __file__.rsplit('/', 1)[0])               # our own tools: -I leaves them out of the path
from publish_export import TOOLS_SELF  # noqa: E402
from publish_scan import count, values  # noqa: E402

API = 'https://api.github.com'


def get(url):
    """one call of the API, answered as JSON"""
    req = urllib.request.Request(url, headers={'User-Agent': 'mud-player-publish-check', 'Accept': 'application/vnd.github+json'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode('utf-8'))


def local_tree(dest):
    out = subprocess.run(['git', '-C', dest, 'ls-tree', '-r', '-z', 'HEAD'], check=True, stdout=subprocess.PIPE).stdout
    tree = {}
    for item in out.split(b'\0'):
        if item:
            head, path = item.split(b'\t', 1)
            mode, kind, sha = head.decode().split(' ')
            tree[path.decode('utf-8')] = (mode, kind, sha)
    return tree


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--file', action='append', default=[], help='a path of the copy whose bytes are fetched')
    a = ap.parse_args()
    dest = a.dir.rstrip('/')

    remote = subprocess.run(['git', '-C', dest, 'remote', 'get-url', 'origin'], check=True, stdout=subprocess.PIPE).stdout.decode().strip()
    m = re.match(r'(?:git@github\.com:|https://github\.com/)([^/]+/[^/#]+?)(?:\.git)?/?$', remote)
    if not m:
        raise SystemExit('not a GitHub remote: %s' % remote)
    slug = m.group(1)
    local_head = subprocess.run(['git', '-C', dest, 'rev-parse', 'HEAD'], check=True, stdout=subprocess.PIPE).stdout.decode().strip()

    repo = get('%s/repos/%s' % (API, slug))
    head = get('%s/repos/%s/commits/%%s' % (API, slug) % urllib.parse.quote(repo['default_branch']))
    print('repository: %s | %s | default branch %s | pushed_at %s' % (slug, repo['visibility'], repo['default_branch'], repo['pushed_at']))
    print('head of %s: %s | %s <%s> | %s' % (repo['default_branch'], head['sha'], head['commit']['author']['name'],
                                          head['commit']['author']['email'], head['commit']['message'].split('\n')[0][:60]))
    print('local HEAD: %s | %s' % (local_head, 'the same commit' if head['sha'] == local_head else 'DIFFERENT'))

    t = get('%s/repos/%s/git/trees/%s?recursive=1' % (API, slug, head['sha']))
    theirs = {e['path']: (e['mode'], e['type'], e['sha']) for e in t['tree'] if e['type'] != 'tree'}
    ours = local_tree(dest)
    print('tree: GitHub %d entries (truncated: %s) | local %d | differing entries: %d' % (
        len(theirs), t.get('truncated'), len(ours), sum(1 for p in set(theirs) | set(ours) if theirs.get(p) != ours.get(p))))
    for p in sorted(set(theirs) | set(ours)):
        if theirs.get(p) != ours.get(p):
            print('   %s: GitHub %s | local %s' % (p, theirs.get(p), ours.get(p)))
    ok = head['sha'] == local_head and theirs == ours and not t.get('truncated')

    vals = values()
    for p in a.file:
        if p not in ours:
            print('%s: not in the copy' % p)
            ok = False
            continue
        blob = get('%s/repos/%s/git/blobs/%s' % (API, slug, ours[p][2]))
        data = base64.b64decode(blob['content']) if blob.get('content') else b''
        sha = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
        shown = data
        if p.endswith('.xz'):
            import lzma
            shown = lzma.decompress(data)
        own = p.startswith('bot/tools/') and p[len('bot/tools/'):] in TOOLS_SELF   # their text names the hash's shape
        found, hashed = count(shown, vals, own)
        print('fetched %s: %d bytes | blob hash %s | secret values %d | salted hashes %d' % (
            p, len(data), 'the same' if sha == ours[p][2] and len(data) == blob['size'] else 'DIFFERENT', sum(found.values()), hashed))
        ok = ok and sha == ours[p][2] and not found and not hashed
    print('result: %s' % ('the same on both sides, nothing found' if ok else 'NOT the same / something found'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
