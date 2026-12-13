#!/usr/bin/env python3
"""dist.py - ways through the world graph (bot/logs/world_graph.json, keyed by room file).

    python3 -I dist.py <world_graph.json> <from title> <to title> [<to title> ...]
    python3 -I dist.py <world_graph.json> --from /d/x/y <to title> ...

Prints for every destination the number of steps and the titles on the shortest way, or
why there is none.  Titles collide across towns: every room of that title is tried and the
nearest one is shown (with its file), so a number here is a check of the graph and not of
the game.  (Replaces the throw-away dist.py of /tmp/mud_tools, lost on 2026-12-05.)
"""
import collections
import json
import sys


def bfs(g, starts):
    prev = {s: None for s in starts}
    q = collections.deque(starts)
    while q:
        cur = q.popleft()
        for d, nxt in sorted(g.get(cur, {}).get('exits', {}).items()):
            if nxt not in g or nxt in prev:
                continue
            prev[nxt] = (cur, d)
            q.append(nxt)
    return prev


def main():
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__)
        return 2
    g = json.load(open(a[0], encoding='utf-8'))
    by_title = collections.defaultdict(list)
    for k, v in g.items():
        by_title[v.get('short', '')].append(k)
    if a[1] == '--from':
        starts = [a[2]]
        dests = a[3:]
    else:
        starts = by_title.get(a[1], [])
        dests = a[2:]
        if not starts:
            print('not in the graph: %r' % a[1])
            return 1
    prev = bfs(g, starts)
    print('from %s (%d room(s) of that title), %d of %d rooms reachable' % (
        a[1] if a[1] != '--from' else a[2], len(starts), len(prev), len(g)))
    for dest in dests:
        rooms = by_title.get(dest, [])
        if not rooms:
            print('%-14s not in the graph' % dest)
            continue
        reach = [r for r in rooms if r in prev]
        if not reach:
            print('%-14s no way (%d room(s) of that title)' % (dest, len(rooms)))
            continue

        def length(r):
            n, cur = 0, prev[r]
            while cur is not None:
                n += 1
                cur = prev[cur[0]]
            return n
        best = min(reach, key=length)
        path, cur = [], prev[best]
        while cur is not None:
            path.append('%s(%s)' % (g[cur[0]].get('short'), cur[1]))
            cur = prev[cur[0]]
        path.reverse()
        print('%-14s %3d steps to %s%s: %s' % (
            dest, len(path), g[best].get('short'), '' if len(rooms) == 1 else ' [%s; %d of %d reachable]' % (
                g[best].get('file'), len(reach), len(rooms)), ' > '.join(path)))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
