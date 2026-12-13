#!/usr/bin/env python3
"""skill_series.py - the character's skill levels over time, for the report's chart (2026-12-13).

model_points()  every dated reading of the scheduler's own model line in bot/logs/xingchen/long.out
                ("HH:MM:SS model (tx_duel.py, ...): exp N, 剑法 a, 封山剑法 b, 招架 c, ..."): the levels the
                game showed at that login.  The line carries only the time of day; the date is the last dated
                supervisor line above it in the same file.
win_point()     the levels after the winning bout, read from the game's own `skills` answer in
                evidence/於兰天武/duel/transcripts/D-win_20261213-151850.txt.

usage: python3 -X utf8 tools/skill_series.py
"""
import datetime
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
LONG = os.path.join(ROOT, 'bot', 'logs', 'xingchen', 'long.out')
WIN = os.path.join(ROOT, 'evidence', '於兰天武', 'duel', 'transcripts', 'D-win_20261213-151850.txt')
DATED = re.compile(r'^(\d{4}-\d\d-\d\d) (\d\d:\d\d:\d\d) supervisor')
MODEL = re.compile(r'^\d\d:\d\d:\d\d model \(tx_duel\.py[^)]*\): exp (\d+), 剑法 (\d+), 封山剑法 (\d+), 招架 (\d+)')
HEAD = re.compile(r'^记录时间（本机时钟）：(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)')
LEVEL = re.compile(r'^\s*(?:□)?(sword|fonxansword|parry|dodge) \(\w+\)\s+-\s+\S+ (\d+)/')   # □: a mapped skill


def _time(text):
    return datetime.datetime.strptime(text, '%Y-%m-%d %H:%M:%S')


def model_points():
    """[(time, exp, {skill: level})], in order of time"""
    date, out = None, []
    for line in open(LONG, encoding='utf-8', errors='replace'):
        m = DATED.match(line)
        if m:
            date = m.group(1)
            continue
        m = MODEL.match(line)
        if m and date:
            out.append((_time(date + ' ' + line[:8]), int(m.group(1)),
                        {'sword': int(m.group(2)), 'fonxansword': int(m.group(3)), 'parry': int(m.group(4))}))
    return sorted(out)


def win_point():
    """(time, {skill: level}) after the win, from the transcript's `skills` answer"""
    when, cur, in_skills = None, {}, False
    for line in open(WIN, encoding='utf-8', errors='replace'):
        line = line.rstrip('\r\n')
        m = HEAD.match(line)
        if m:
            when = _time(m.group(1))
        if line.strip() == '> skills':
            in_skills, cur = True, {}
        elif in_skills:
            m = LEVEL.match(line)
            if m:
                cur[m.group(1)] = int(m.group(2))
            elif cur and not line.strip():
                break
    return when, cur


if __name__ == '__main__':
    rows = model_points()
    print('time\texp\tsword\tfonxansword\tparry')
    for t, exp, cur in rows:
        print(t.strftime('%Y-%m-%d %H:%M:%S'), exp, cur['sword'], cur['fonxansword'], cur['parry'], sep='\t')
    t, cur = win_point()
    print(t.strftime('%Y-%m-%d %H:%M:%S'), 190772, cur, sep='\t')
