#!/usr/bin/env python3
"""shuttle_trace.py - what a shuttle run did, read off its raw session log, in order.  2026-12-09 23:40.

    python3 -I -X utf8 bot/tools/shuttle_trace.py bot/logs/xingchen/session-YYYYMMDD-HHMMSS.raw.log [--from N] [--all]

The raw log has no clock (hp_series.py prints its readings); this prints one line for everything that
tells how the shuttle (tx_run.py shuttle, patch_cycle9) is going, each with the last hp reading before
it: every `exercise` and how the game answered (done / 内力增强 = a level / the refusal), every level
gained by a lesson (the lessons themselves are counted between two lines), every `exert` (none should
come at the hall while the exercise goes on), the bouts with a bag (begun / landed), the places the
body names in the lines of arrival.  At the end the totals and, per hall leg, the lessons.
Reads the log only; touches nothing.
"""
import io
import re
import sys

ANSI = re.compile(r'\x1b\[[0-9;]*m')
SNAP = [('gin', re.compile(r'精：\s*(\d+)/\s*(\d+)')), ('kee', re.compile(r'气：\s*(\d+)/\s*(\d+)')),
        ('pool', re.compile(r'内力：\s*(\d+)/\s*(\d+)')), ('pot', re.compile(r'潜能：\s*(\d+)')),
        ('exp', re.compile(r'经验：\s*(\d+)'))]
ROOM = re.compile(r'^(?:[^\s一-龥]*)([一-龥A-Za-z0-9 ]{2,12})(?:\s*$|\s*[（(\-—])')   # a room title line: no full stop


def trace(path):
    """Yields (kind, text, snap) in the order of the log."""
    snap, out = {}, []
    lessons = {}                      # lessons since the last printed line, by skill
    fights = [0, 0]                   # bouts begun, blows landed

    def flush(kind, text, extra=''):
        nonlocal lessons, fights
        s = '%s %s' % (kind, text)
        if lessons:
            s += '  lessons ' + ' '.join('%s x%d' % kv for kv in sorted(lessons.items()))
        if fights[0]:
            s += '  bouts %d (landed %d)' % tuple(fights)
        lessons, fights = {}, [0, 0]
        out.append((s + extra, dict(snap)))

    for line in io.open(path, encoding='utf-8', errors='replace'):
        s = ANSI.sub('', line).strip()
        s = s.lstrip('> ').strip()
        if not s:
            continue
        for name, rx in SNAP:
            m = rx.search(s)
            if m:
                snap[name] = (int(m.group(1)), int(m.group(2))) if m.lastindex and m.lastindex > 1 else int(m.group(1))
        m = re.match(r'exercise (\d+)$', s)
        if m:
            flush('EXERCISE', m.group(1))
            continue
        if '你坐下来运气用功' in s:
            flush('  done', '')
            continue
        if '内力增强了' in s:
            flush('  LEVEL', 'inner strength %s' % (snap.get('pool'),))
            continue
        for why in ('你现在精力不够', '你现在精神状况太差', '你现在的气太少', '你必须先用', '没有功力提升', '战斗中不能练内功'):
            if why in s:
                flush('  REFUSED', why)
                break
        m = re.match(r'learn (\S+) from (\S+)$', s)
        if m:
            lessons[m.group(1)] = lessons.get(m.group(1), 0) + 1
            continue
        m = re.search(r'你的(\S+?)进步了', s)
        if m:
            flush('LESSON-LEVEL', m.group(1))
            continue
        m = re.match(r'exert (\S+)', s)
        if m:
            flush('EXERT', m.group(1))
            continue
        if '活力多了' in s:
            flush('  regenerated', '')
            continue
        if re.match(r'fight \S+$', s):
            fights[0] += 1
            continue
        if '结果一击命中' in s or '造成一处瘀青' in s:
            fights[1] += 1
            continue
        if '并不想跟你较量' in s or '无法战斗' in s:
            flush('  bag refuses', '')
            continue
        if '承让了' in s or '算我输了' in s or '果然高明' in s:
            flush('  bout over', s[:40])
            continue
        m = ROOM.match(s)
        if m and not re.search(r'[。，！：:;]', s):
            flush('room', m.group(1))
    flush('', '')
    return out


def main(argv):
    args = [a for a in argv if not a.startswith('-')]
    frm = 0
    if '--from' in argv:
        frm = int(argv[argv.index('--from') + 1])
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    out = trace(args[0])
    rooms = sum(1 for s, _ in out if s.startswith('room'))
    print('%s: %d lines (%d of them room titles); rooms left out unless --all' % (args[0], len(out), rooms))
    tot = {}
    for s, sn in out[frm:]:
        if s.startswith('room') and '--all' not in argv:
            continue
        if s.startswith('room'):
            continue
        for key in ('EXERCISE', '  LEVEL', '  REFUSED', 'LESSON-LEVEL', 'EXERT'):
            if s.startswith(key):
                tot[key] = tot.get(key, 0) + 1
        print('%-70s | gin %s kee %s pool %s pot %s exp %s' % (
            s[:70], sn.get('gin'), sn.get('kee'), sn.get('pool'), sn.get('pot'), sn.get('exp')))
    print('TOTALS: %s' % ', '.join('%s %d' % kv for kv in sorted(tot.items())))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
