#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""loop_test.py - the "positive loop" of 气 and 内力, measured in the game (2026-12-21; the user's question
“气可以转化为内力，内力恢复气，一圈下来还多了点，反复就可以无限多……有没有可能？”).

    cd bot
    python3 -X utf8 tools/loop_test.py [--keep] [--id shixun] [--name 试循]

A throw-away character (never 顾星尘) is made through the game's own prompts; then its save is replaced by a
copy of 顾星尘's with the numbers of two cases - what the user allowed for test characters on 2026-12-10
(“允许你自由创建新角色，修改他的属性、参数、技能”, verbatim in tools/duel_lab.py):
    now : 基本内功 27, 封山内功 40, 根骨 17          what 顾星尘 has
    high: 基本内功 150, 封山内功 150, 根骨 30         a body the loop might work on
For each case it logs in in 城隍庙 (no_fight) and sends one command after the other, reading `hp` before and
after each, so that every step is one exact delta.  What the code says of each command (the "expected" column):
    exercise k               气 -k, 内力 +k ×（基本内功 + 根骨）/ 300            cmds/std/exercise.c
    exert recover            内力 -20, 气 +min(缺的气, 有效内功/3 + 10)           d/force/recover.c
    practice unarmed         气 -30（柳家拳法），不加忙碌                        daemon/skill/liuh-ken.c, cmds/std/practice.c
    meditate n               神 -n                                           cmds/std/meditate.c
    exert refresh            内力 -20, 神 +min(缺的神, 有效内功/3 + 10)          d/force/refresh.c
有效内功 = 基本内功/2 + 所用心法（feature/skill.c query_skill）.  Then the loop itself, in rounds of
    practice, exercise 50, recover          one practice for nothing if the two conversions give back what they take
and, where the 气 is low to begin with, rounds of  practice, exercise 30, recover, exercise 30, recover.
The game's own healing (std/char.c: heal_up every 6-15 heartbeats, +根骨/3 + 内力/10 of 气) goes on meanwhile:
it shows as the difference between the delta read and the delta the code says, and is written beside the step
("其间游戏自己回了") and counted apart in the totals.

Writes evidence/於兰天武/G-正循环实测-20261221.txt (appends) and the raw session logs in loop-20261221/.
The character's two files are deleted at the end unless --keep (suicide does not work in this mudlib).
顾星尘's save, the mudlib and everything that is 顾星尘's are not touched.
"""
import argparse
import os
import re
import secrets
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
sys.path.insert(0, BOT)
sys.path.insert(0, HERE)

import duel_lab as D                      # noqa: E402  (the save text handled as the lab does it)
from login import enter                   # noqa: E402
from mudclient import strip_ansi          # noqa: E402

EVDIR = os.path.join(D.ROOT, 'evidence', '於兰天武', 'loop-20261221')
RECORD = os.path.join(D.ROOT, 'evidence', '於兰天武', 'G-正循环实测-20261221.txt')
HOME = '/d/snow/temple'                    # 城隍庙: no_fight
EMAIL = 'shixun@example.invalid'           # a made-up address: not the user's
HP_RE = dict(
    gin=re.compile(r'精：\s*(\d+)/\s*(\d+)'), kee=re.compile(r'气：\s*(\d+)/\s*(\d+)'),
    sen=re.compile(r'神：\s*(\d+)/\s*(\d+)'), force=re.compile(r'内力：\s*(\d+)/\s*(\d+)'),
    water=re.compile(r'饮水：\s*(\d+)'), food=re.compile(r'食物：\s*(\d+)'))
SK_RE = re.compile(r'^\s*(□?)\s*(\S+) \(([^)]+)\)\s*-\s*(\S+) (\d+)/(\d+)\s*$', re.M)
NAME = dict(kee='气', force='内力', gin='精', sen='神')

CASES = [
    dict(key='now', title='顾星尘现在的数值：基本内功 27、封山内功 40、根骨 17',
         skills={'force': 27, 'fonxanforce': 40, 'unarmed': 42, 'liuh-ken': 9}, con=17, max_force=350,
         refresh=3, rounds2=8, control=True),
    dict(key='high', title='内功很高的一副身体：基本内功 150、封山内功 150、根骨 30',
         skills={'force': 150, 'fonxanforce': 150, 'unarmed': 100, 'liuh-ken': 10}, con=30, max_force=600,
         refresh=1, rounds2=12, control=False),
]


def make_save(cid, name, case):
    """the save text of the test character: the template with this case's numbers (duel_lab.build, a little wider)"""
    src, template = D.template_text()
    s = D.sections(template)
    d = D.set_str(s['dbase'], 'id', cid)
    d = D.set_str(d, 'name', name)
    d = D.set_str(d, 'startroom', HOME)
    d = D.set_key(d, 'potential', 300)
    d = D.set_key(d, 'learned_points', 0)
    sk = [list(x) for x in D.pairs(s['skills'])]
    for k, v in case['skills'].items():
        hit = [x for x in sk if x[0] == k]
        assert len(hit) == 1, k
        hit[0][1] = v
    s['skills'] = ','.join('"%s":%d' % tuple(x) for x in sk)
    d = D.set_key(d, 'con', case['con'])
    d = D.set_key(d, 'max_force', case['max_force'])
    d = D.set_key(d, 'force', case['max_force'])
    for k in ('max_kee', 'eff_kee', 'kee'):                 # 220 at his age, + max_force / 4 (race/human.c setup_human)
        d = D.set_key(d, k, 220 + case['max_force'] // 4)
    for a, b in (('gin', 'max_gin'), ('eff_gin', 'max_gin'), ('sen', 'max_sen'), ('eff_sen', 'max_sen')):
        d = D.set_key(d, a, D.get_key(d, b))
    s['dbase'] = d
    s['learned'] = ','.join('"%s":0' % x[0] for x in D.pairs(s['learned']))
    s['autoload'] = ','.join('"%s:%d"' % (f, n) for f, n in D.MONEY.items())
    return os.path.basename(src), D.join_sections(s)


def expect(case, cmd, a):
    """what the code says one command changes, given the figures read just before it"""
    e = dict(kee=0, force=0, gin=0, sen=0)
    S, A, con = case['skills']['force'], case['skills']['fonxanforce'], case['con']
    h = (S // 2 + A) // 3 + 10                     # 有效内功/3 + 10
    m = re.match(r'exercise (\d+)$', cmd)
    if m:
        k = int(m.group(1))
        e['kee'], e['force'] = -k, k * (S + con) // 300
    elif cmd == 'exert recover':
        e['force'], e['kee'] = -20, min(a['kee'][1] - a['kee'][0], h)
    elif cmd == 'practice unarmed':
        e['kee'] = -30
    elif re.match(r'meditate (\d+)$', cmd):
        e['sen'] = -int(re.match(r'meditate (\d+)$', cmd).group(1))
    elif cmd == 'exert refresh':
        e['force'], e['sen'] = -20, min(a['sen'][1] - a['sen'][0], h)
    else:
        raise ValueError(cmd)
    return e


def feasible(case, cmd, a):
    """would the game do it at all, with these figures?"""
    e = expect(case, cmd, a)
    if cmd.startswith('exercise') or cmd == 'practice unarmed':
        return a['kee'][0] + e['kee'] >= 0
    if cmd.startswith('meditate'):
        return a['sen'][0] + e['sen'] >= 0 and a['kee'][0] * 100 >= 70 * a['kee'][1] and a['gin'][0] * 100 >= 70 * a['gin'][1]
    if cmd in ('exert recover', 'exert refresh'):
        want = 'kee' if cmd == 'exert recover' else 'sen'
        return a['force'][0] >= 20 and e[want] > 0
    return False


class Session:
    def __init__(self, c, lines, case):
        self.c, self.lines, self.case = c, lines, case
        self.practices = 0

    def ask(self, cmd):
        self.c.consume()
        self.c.send(cmd)
        self.c.drain(quiet=0.4, max_wait=8)
        return strip_ansi(self.c.unread()).strip('\n')

    def say(self, text):
        self.lines.extend(['', text])

    def show(self, cmd):
        """a command whose whole answer goes into the record"""
        self.lines.extend(['> ' + cmd, self.ask(cmd).strip()])

    def read(self):
        """the figures of one `hp`: {'kee': (now, effective), 'force': (now, maximum), 'gin': …, 'sen': …}"""
        for _ in range(3):
            t = self.ask('hp')
            st = {}
            for k, rx in HP_RE.items():
                ms = rx.findall(t)
                if ms:
                    st[k] = tuple(int(x) for x in ms[-1])
            if all(k in st for k in ('kee', 'force', 'gin', 'sen')):
                return st
            time.sleep(0.5)
        raise RuntimeError('hp was not read: %r' % t[-300:])

    def fist(self):
        """柳家拳法: (level, points)"""
        t = self.ask('skills')
        for en, name, sid, desc, lev, pts in SK_RE.findall(t):
            if sid == 'liuh-ken':
                return int(lev), int(pts)
        return None

    def step(self, cmd):
        """one command between two `hp`: the delta read, the delta the code says, and the healing in between"""
        a = self.read()
        if not feasible(self.case, cmd, a):
            return None
        t = self.ask(cmd)
        b = self.read()
        e = expect(self.case, cmd, a)
        got = {k: b[k][0] - a[k][0] for k in ('kee', 'force', 'gin', 'sen')}
        heal = {k: got[k] - e[k] for k in got}
        refusals = [w for w in ('不够', '太累', '状况太差', '恢复到上限', '没有办法', '必须先用', '你要花') if w in t]
        odd = [NAME[k] for k, v in heal.items() if v < 0]      # healing only adds: a loss is a real difference
        self.lines.append('  %-16s 气 %4d→%4d（%+d）  内力 %4d→%4d（%+d）  神 %3d→%3d（%+d）   代码算的是 气 %+d、内力 %+d、神 %+d%s%s' % (
            cmd, a['kee'][0], b['kee'][0], got['kee'], a['force'][0], b['force'][0], got['force'],
            a['sen'][0], b['sen'][0], got['sen'], e['kee'], e['force'], e['sen'],
            '' if not any(heal.values()) else '   ［其间游戏自己回了：' + '、'.join(
                '%s %+d' % (NAME[k], v) for k, v in heal.items() if v) + '］',
            '' if not odd else '   ［与代码算的对不上：%s］' % '、'.join(odd)))
        if refusals:
            self.lines.append('       游戏的回答：%s' % t.strip().replace('\n', ' / ')[:160])
        if cmd == 'practice unarmed' and '进步了' in t:         # practice.c: "你的liuh-ken进步了！" (the id, not a Chinese name)
            self.practices += 1
        return dict(a=a, b=b, got=got, exp=e, heal=heal, text=t, refused=bool(refusals))

    def block(self, title, cmds, rounds=1, stop=None):
        """`cmds` sent one after the other, `rounds` times; stops when the game would refuse one of them"""
        self.say('【' + title + '】')
        st = self.read()
        first = st
        tot = dict(kee=0, force=0, sen=0)
        exp = dict(tot)
        heal = dict(tot)
        n = p0 = self.practices
        done = 0
        for r in range(rounds):
            for cmd in cmds:
                res = self.step(cmd)
                if res is None or res['refused']:
                    self.lines.append('  （停在这里：%s%s）' % (
                        cmd, '，游戏不做' if res is None else ''))
                    break
                for k in tot:
                    tot[k] += res['got'][k]
                    exp[k] += res['exp'][k]
                    heal[k] += res['heal'][k]
                done += 1
            else:
                if stop is None or not stop(self.read()):
                    continue
                self.lines.append('  （停在这里）')
            break
        st = self.read()
        self.lines.append('  小结：%d 条指令，其中练了 %d 次；气 %d → %d，内力 %d → %d；各步之间游戏自己回了 气 %+d、内力 %+d' % (
            done, self.practices - p0, first['kee'][0], st['kee'][0], first['force'][0], st['force'][0], heal['kee'], heal['force']))
        return first, st, dict(got=tot, exp=exp, heal=heal, n=done)

    def wait(self, want_kee, limit=300):
        """until the game's own healing has brought the 气 back to `want_kee`"""
        self.say('【等游戏自己回气】')
        t0, i = time.time(), 0
        while time.time() - t0 < limit:
            st = self.read()
            if st['kee'][0] >= want_kee:
                break
            time.sleep(4)
            i += 1
            if i % 8 == 7:
                self.ask('skills')                 # not thirty identical commands in a row
        st = self.read()
        self.lines.append('  等了 %.0f 秒：气 %d/%d，内力 %d/%d' % (
            time.time() - t0, st['kee'][0], st['kee'][1], st['force'][0], st['force'][1]))
        return st


def run_case(cid, pw, name, case, lines):
    src, text = make_save(cid, name, case)
    with open(D.user_file(cid), 'w', encoding='utf-8') as fh:
        fh.write(text)
    with open(os.path.join(EVDIR, 'save-%s-%s.o' % (case['key'], time.strftime('%Y%m%d-%H%M%S'))), 'w', encoding='utf-8') as fh:
        fh.write(text)                              # the copy the case began with (no password in a user save)
    lines.extend(['', '', '=' * 100, '【' + case['key'] + '】' + case['title'],
                  '存档：' + src + ' 的副本，改了 ' + '、'.join('%s %d' % (k, v) for k, v in case['skills'].items())
                  + '；根骨 %d；内力上限 %d（气上限随之是 %d）' % (case['con'], case['max_force'], 220 + case['max_force'] // 4),
                  '登录时间：' + time.strftime('%Y-%m-%d %H:%M:%S')])
    log = os.path.join(EVDIR, 'session-%s-%s.raw.log' % (case['key'], time.strftime('%Y%m%d-%H%M%S')))
    c = enter(cid, pw, logfile=log)
    s = Session(c, lines, case)
    try:
        c.drain(quiet=1.0, max_wait=3)
        c.consume()
        s.show('score')
        s.show('skills')
        s.show('hp')
        f_start = s.fist()
        s.say('【一】一步一步量换算率')
        s.step('meditate 90')
        for _ in range(case['refresh']):
            s.step('exert refresh')
        for _ in range(3):
            s.step('exercise 30')
        s.step('exercise 150')
        for _ in range(8):
            if s.step('exert recover') is None:
                lines.append('  （气已满，运功不再做）')
                break
        s.block('只练不转：柳家拳法，一次 30 气', ['practice unarmed'], rounds=12 if case['key'] == 'high' else 3)
        # the loop fed back: the 气 is full again (as much as the 内力 allows)
        s.block('先用运功把气补满', ['exert recover'], rounds=8)
        s.block('一圈内练一次：练、打坐 50、运功', ['practice unarmed', 'exercise 50', 'exert recover'], rounds=case['rounds2'])
        f0 = s.fist()
        p_at_f0 = s.practices
        if case['control']:
            s.wait(190)
            s.block('对照：只靠游戏自己回气，气从 %d 起一直练到练不动' % s.read()['kee'][0], ['practice unarmed'], rounds=12)
        else:
            s.block('先把气练空一部分', ['practice unarmed'], rounds=9)
            s.block('气少了之后让这个环填回来：练、打坐 30、运功、打坐 30、运功',
                    ['practice unarmed', 'exercise 30', 'exert recover', 'exercise 30', 'exert recover'], rounds=4)
        f1 = s.fist()
        s.say('柳家拳法：登录时 %s；第二段开始前 %s，那时已练了 %d 次；最后 %s，一共练了 %d 次（每一次 +基本拳脚/5 + 1 = %d 点）' % (
            f_start, '未读到' if f0 is None else '%d 级（%d/%d 点）' % (f0[0], f0[1], (f0[0] + 1) ** 2), p_at_f0,
            '未读到' if f1 is None else '%d 级（%d/%d 点）' % (f1[0], f1[1], (f1[0] + 1) ** 2), s.practices, case['skills']['unarmed'] // 5 + 1))
        s.show('skills')
        s.show('hp')
        s.lines.append('退出时间：' + time.strftime('%Y-%m-%d %H:%M:%S'))
        s.show('quit')
    finally:
        c.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', action='store_true', help='leave the test character in the game')
    ap.add_argument('--id', default='shixun')
    ap.add_argument('--name', default='试循')
    a = ap.parse_args()
    assert re.match(r'^[a-z]+$', a.id) and a.id != 'xingchen', 'a new lower-case id, never 顾星尘\'s'
    assert not os.path.exists(D.login_file(a.id)), 'the character exists already'
    os.makedirs(EVDIR, exist_ok=True)
    pw = secrets.token_urlsafe(12)                  # used in this run only: not printed, not written anywhere
    with open(RECORD, 'a', encoding='utf-8') as fh:
        fh.write('\n'.join([
            '', '', '记录 G：气与内力的“正循环”实测（2026-12-21）',
            '记录时间（本机时钟）：' + time.strftime('%Y-%m-%d %H:%M:%S'),
            '起因：用户的问题“探索游戏内的一个可能机制：正循环。就是角色内功内力到达一定程度，气可以转化为内力，内力恢复气，'
            '一圈下来还多了点，反复就可以无限多，利用这种机制，可以瞬间学完功夫，practice技能，读完书，你看看有没有可能？”',
            '做法：一次性的替身角色 %s（id %s），按游戏自己的提示建立（电子邮箱填的是编造的 %s），然后存档换成顾星尘存档的副本并改数值'
            '——用户 2026-12-10 允许对测试角色这样做（原话见 bot/tools/duel_lab.py 的说明）。顾星尘本人、它的存档、mudlib 都没有碰。' % (a.name, a.id, EMAIL),
            '工具：bot/tools/loop_test.py（每条指令前后各读一次 hp，下面记的是每一步的净变化；“代码算的是”出自游戏源码，'
            '文件见该脚本的说明）。登录和退出的地点：城隍庙。逐字节的会话日志在 loop-20261221/。',
            '']) + '\n')
    lines = []
    try:
        c = enter(a.id, pw, newname=a.name, email=EMAIL,
                  logfile=os.path.join(EVDIR, 'create-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S')))
        c.send('score')
        c.drain(quiet=1.0, max_wait=4)
        c.send('quit')
        c.drain(quiet=1.5, max_wait=4)
        c.close()
        for case in CASES:
            run_case(a.id, pw, a.name, case, lines)
    except Exception:
        lines.extend(['', '！！工具在这里出错：', traceback.format_exc()])
        raise
    finally:
        with open(RECORD, 'a', encoding='utf-8') as fh:
            fh.write('\n'.join(lines) + '\n')
        if a.keep:
            note = '替身角色 %s 留在游戏里（--keep）。' % a.id
        else:
            note = '替身角色 %s 的两个存档文件测完后手工删除（游戏自带的 suicide 在这个版本里不生效）：' % a.id
            for f in (D.user_file(a.id), D.login_file(a.id)):
                if os.path.exists(f):
                    os.remove(f)
                    note += ' %s；' % os.path.relpath(f, D.ROOT)
        with open(RECORD, 'a', encoding='utf-8') as fh:
            fh.write('\n' + note + '\n')
        print('\n'.join(lines[-60:]))
        print('record: %s' % RECORD)


if __name__ == '__main__':
    sys.exit(main())
