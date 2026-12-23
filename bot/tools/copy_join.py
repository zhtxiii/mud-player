#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""copy_join.py - the copy of 顾星尘 is made and joins 花紫会 (2026-12-21).  Once.

    cd bot
    python3 -X utf8 tools/copy_join.py --dry      # the save it would write, beside 顾星尘's: no connection
    python3 -X utf8 tools/copy_join.py             # all of it; refuses to run twice

What it does, in order (copylib.py says why):
 1. the character through the game's own prompts (id xingchener, 顾星尘二, a made-up e-mail address); its password
    goes to logs/duel-lab/accounts.json - the one file of passwords the publish tools know how to take out;
 2. its save is replaced by a copy of 顾星尘's (read only) with the id, the name and the start room changed - and the
    ONE thing the user allowed: the betrayal mark cleared the way the game itself clears it (adm/daemons/combatd.c,
    one who kills his own master): betrayer - 1, family 0, title 普通百姓.  Nothing else differs;
 3. supplies with the copy's own money (coins at 安记钱庄, a water bag and buns at 饮风客栈, water at
    南门广场); the gold, the silver and all but 32 coins LEFT IN 城隍庙 (陆得财 takes only those who
    cannot afford 100 wen, and money on the floor of his room counts: F_FINANCE can_afford); 打坐 to an
    inner strength of 698 (the copy's 杀气 is 749: whoever looks at it may be attacked - start_berserk
    gives up above (random(杀气) + 杀气) / 2 - see join()); then `apprentice beggarhead` in one write with
    the line that leaves the room - the game must say that he takes a disciple, NOT that we betray a
    school; lessons of 伏蛟功 to its first level; `enable force serpentforce`;
 4. 南门广场 (water): `exercise` and `practice force`, each between two `hp`; home; the money back;
    save; quit.
Anything unexpected stops it: the character is left where it is, saved, and the record says what the game answered.
Writes evidence/於兰天武/H-副本入花紫会-20261221.txt; the raw session logs and the save copy in copy/.
"""
import io
import json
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

import copylib as C                      # noqa: E402
import duel_lab as D                     # noqa: E402  (the save text handled as the lab handles it)

XINGCHEN = D.user_file('xingchen')       # read only, never written
EMAIL = 'xingchener@example.invalid'     # a made-up address: not the user's
RECORD = os.path.join(C.EV, 'H-副本入花紫会-20261221.txt')


def ts():
    return time.strftime('%Y%m%d-%H%M%S')


def cleared_copy(text, cid, name):
    """顾星尘's save text as the copy's: id, name, start room - and the one allowed change"""
    s = D.sections(text)
    d = s['dbase']
    assert D.get_str(d, 'id') == 'xingchen', 'not 顾星尘\'s save'
    assert D.get_key(d, 'betrayer') == 1, 'not the save of a one-time betrayer'
    fam = re.compile(r'"family":\(\[.*?,\]\)')
    assert len(fam.findall(d)) == 1 and '封山剑派' in fam.findall(d)[0], 'the family entry'
    d = fam.sub('"family":0', d)                         # combatd.c: killer->set("family", 0)
    assert D.get_str(d, 'title') == '封山剑派第十四代弟子', D.get_str(d, 'title')
    d = D.set_str(d, 'title', '普通百姓')                # killer->set("title", "普通百姓")
    d = D.set_key(d, 'betrayer', 0)                      # killer->set("betrayer", betrayer - 1)
    d = D.set_str(d, 'id', cid)
    d = D.set_str(d, 'name', name)
    d = D.set_str(d, 'startroom', '/d/snow/temple')      # 城隍庙
    s['dbase'] = d
    return D.join_sections(s)


def what_changed(before, after):
    """the dbase keys whose value differs, as 'key: old -> new'"""
    b = dict(D.pairs(D.sections(before)['dbase']))
    a = dict(D.pairs(D.sections(after)['dbase']))
    out = ['%s: %s -> %s' % (k, b.get(k), a.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    old, new = D.sections(before)['dbase'], D.sections(after)['dbase']
    for key in ('name', 'id', 'startroom', 'title', 'family'):
        x, y = D.get_str(old, key), D.get_str(new, key)
        if x != y:
            if key == 'family':                      # a mapping before, 0 after: neither reads as a string
                x, y = re.search(r'"family":\(\[(.*?)\]\)', old).group(1), '0'
            out.insert(0, '%s: %r -> %r' % (key, x, y))
    return out


def create(pw):
    from login import enter
    c = enter(C.CID, pw, newname=C.CNAME, email=EMAIL, logfile=os.path.join(C.EVCOPY, 'create-%s.raw.log' % ts()))
    c.send('score')
    t = c.drain(quiet=1.0, max_wait=4)
    c.send('quit')
    t += c.drain(quiet=1.5, max_wait=4)
    c.close()
    return t


GOAL = 690                         # the inner strength before `apprentice`: 58 x 6 = 348 over 350, so 698 at most


def join(pw, out):
    """Steps 3 and 4; every check is an assertion, so a surprise stops it.

    What the first four runs taught (record H):
    - `apprentice <对象>` takes the id alone: `apprentice beggarhead`;
    - money on the floor of his room counts as carried (F_FINANCE can_afford: present() looks in the
      room too) - the gold, the silver and all but a few coins are left in 城隍庙 until it is done;
    - 陆得财 looks at everyone who asks to be his disciple (attempt_apprentice), and a player with much
      杀气 and no 综合评价 may turn on whoever looks at him (cmds/std/look.c -> COMBAT_D start_berserk:
      杀气 749 > 评价 0 -> kill_ob) - that is what happened in the fourth run.  Two guards: the inner
      strength is raised to just under twice its maximum first (start_berserk gives up when 内力 >
      (random(杀气) + 杀气) / 2: 87 % at 700), and the line that leaves the room is sent in the SAME
      WRITE as `apprentice` - the berserk is a call_out that runs after the whole batch, and it stops
      when the two are no longer in one room.  Once he is the master nobody looks any more: `learn`
      does not.
    - 陆得财 usually stands still (his heart-beat is off: std/char.c); when it is on he random-moves
      with 30 % a second while somebody is with him.  So a room is entered and the lines for him sent
      in one write (copy_probe.py: a batch is worked off within a few milliseconds)."""
    import txlib
    from collections import deque
    from txlib import go_to, hp, rec, skills

    p = C.player()
    BANK, INN = '安记钱庄', '饮风客栈'
    LEARN = ['learn %s from %s' % (C.ART, C.TEACHER)] * 3

    def must(cond, what):
        if not cond:
            raise AssertionError(what)

    def art():
        return skills(p).get(C.ART, (None, None, None))[0]

    def burst(lines, quiet=0.9):
        """lines sent in one write; the answer"""
        p.c.consume()
        p.c.sock.sendall(('\n'.join(lines) + '\n').encode('utf-8'))
        p.c.drain(quiet=quiet, max_wait=5)
        return p.c.unread()

    def ask(cmd, quiet=0.3):
        t = p.cmd(cmd, 2.5)
        t += p.c.drain(quiet=quiet, max_wait=2)
        p.c.consume()
        return t

    def joined():
        return '花紫会' in burst(['score'], 0.5)

    def cn_int(s):
        d = dict(一=1, 二=2, 两=2, 三=3, 四=4, 五=5, 六=6, 七=7, 八=8, 九=9)
        total = cur = 0
        for ch in s:
            if ch == '十':
                total += (cur or 1) * 10
                cur = 0
            elif ch == '百':
                total += (cur or 1) * 100
                cur = 0
            elif ch != '零':
                cur = d[ch]
        return total + cur

    def carried(t, unit):
        """how many of the money `unit` (文钱 / 两银子) the inventory listing `t` shows"""
        m = re.search(r'([一二三四五六七八九十百零两]+)' + unit, t)
        return cn_int(m.group(1)) if m else 0

    def rooms_about(start, limit):
        """(title, the way there as [(direction, title), …]) in the order of a search: near rooms first,
        hazardous ones left out"""
        seen = {start: []}
        dq = deque([start])
        while dq and len(seen) < limit * 3:
            cur = dq.popleft()
            yield cur, seen[cur]
            for d, nxt in p.world.get(cur, {}).items():
                if nxt not in seen and nxt not in txlib.HAZ_ALL:
                    seen[nxt] = seen[cur] + [(d, nxt)]
                    dq.append(nxt)

    def leave_dir(title, came):
        """a way out of `title` that is not hazardous; back the way we came when there is one"""
        ex = [(d, nxt) for d, nxt in p.world.get(title, {}).items() if nxt not in txlib.HAZ_ALL]
        if not ex:
            return None
        for d, nxt in ex:
            if came is not None and nxt == came:
                return d
        return ex[0][0]

    def search(lines, done, seconds, leave=False):
        """the rooms about this one until done() is true: the title where, or None.  Each room gets the
        lines; with `leave` the way out of the room is the last line of the same write.  When he is seen
        going out of a room the search begins anew there (he stands still in the room he reached, for
        his heart-beat is off with nobody there).  Raises when he stays but it does not come off."""
        tried, t_end = [], time.time() + seconds
        while time.time() < t_end:
            anew = False
            for title, way in rooms_about(p.room(), 40):
                if time.time() > t_end:
                    break
                if way[:-1] and not go_to(p, way[-2][1]):
                    continue
                tried.append(title)
                hop = [way[-1][0]] if way else []
                out_ = [leave_dir(title, way[-2][1] if len(way) > 1 else None)] if leave else []
                out_ = [d for d in out_ if d]
                refused = False
                for i in range(3):
                    t = burst(hop + ['look'] + lines + out_)
                    there = '陆得财' in t
                    if there:
                        out.extend(['', '【%s%s之内一连发出：%s】' % (title, '（一步跨进去）' if hop else '', '、'.join(hop + lines + out_)),
                                    t.strip()])
                        if done():
                            return title
                        if leave and not ('陆得财往' in t and '离开' in t):
                            refused = True    # his words are in the record: not asked again in this room
                            break
                    elif i == 0:
                        out.append('  （%s：没有他）' % title)
                    if '陆得财往' in t and '离开' in t:
                        anew = True
                        break
                    if not there:
                        break
                    hop = []
                else:
                    raise AssertionError('陆得财 is here but it did not come off: ' + t.strip()[-300:])
                if refused:
                    raise AssertionError('陆得财 did not take a disciple: ' + t.strip()[-300:])
                if anew:
                    break
            if not anew:
                return None
        return None

    p.cmd('look', 2.5)
    t = rec(p, out, 'score', 0.6, 4)
    must('封山剑派' not in t and '柳淳风' not in t, 'score still shows the old school: ' + t.strip()[-200:])
    rec(p, out, 'skills', 0.6, 4)
    t = rec(p, out, 'i', 0.6, 4)
    st = hp(p)
    out.append('开始（%s）：气 %d/%d，内力 %d/%d，食物 %d/%d，饮水 %d/%d，潜能 %d；钱 %d 文 %d 两' % (
        p.room(), st['kee'][0], st['kee'][1], st['force'][0], st['force'][1], st['food'][0], st['food'][1],
        st['water'][0], st['water'][1], st['pot'][0], carried(t, '文钱'), carried(t, '两银子')))

    # food and water: heal_up gives nothing back without them (feature/damage.c), and the exercise needs 气
    must(go_to(p, BANK), 'no way to the bank (in %s)' % p.room())
    t = rec(p, out, 'i', 0.6, 4)
    if carried(t, '两银子') < 3:                # the silver lies on the street until the join (run 4): gold first
        t = rec(p, out, 'convert 1 gold to silver', 0.6, 4)
        must('换成' in t, 'convert -> ' + t.strip()[-120:])
    t = rec(p, out, 'convert 3 silver to coin', 0.6, 4)
    must('换成' in t, 'convert -> ' + t.strip()[-120:])
    must(go_to(p, INN), 'no way to the inn (in %s)' % p.room())
    buys = ([] if '(Wineskin)' in t else ['buy wineskin from waiter']) + ['buy dumpling from waiter'] * 4
    for cmd in buys:
        t = rec(p, out, cmd, 0.6, 4)
        must('买下' in t, cmd + ' -> ' + t.strip()[-120:])
    rec(p, out, 'eat dumpling', 0.6, 4)
    rec(p, out, 'eat dumpling', 0.6, 4)
    must(go_to(p, C.WATER_ROOM), 'no way to ' + C.WATER_ROOM + ' (in %s)' % p.room())
    rec(p, out, 'fill wineskin', 0.6, 4)
    for i in range(60):
        st = hp(p) if i % 5 == 0 else st
        if st['water'][0] >= 300:
            break
        r = ask('drink wineskin', 0.2)
        if '一滴也不剩' in r or '空的' in r:
            ask('fill wineskin', 0.4)
        elif '没有这样' in r or '什么' in r:
            raise AssertionError('no water bag: ' + r.strip()[-80:])
    st = hp(p)
    out.append('吃喝之后（%s）：食物 %d/%d，饮水 %d/%d' % (p.room(), st['food'][0], st['food'][1], st['water'][0], st['water'][1]))
    must(st['food'][0] >= 50 and st['water'][0] >= 250, 'not fed and watered')

    # the money stays here (no_fight, the keeper takes nothing): what is carried must be worth less than 100 wen
    must(go_to(p, C.HOME), 'no way to ' + C.HOME + ' (in %s)' % p.room())
    t = rec(p, out, 'i', 0.6, 4)
    n_coin = carried(t, '文钱')
    for key, cmd in (('黄金', 'drop gold'), ('银子', 'drop silver')):
        if key in t:
            rec(p, out, cmd, 0.6, 4)
    if n_coin > 32:
        rec(p, out, 'drop %d coin' % (n_coin - 32), 0.6, 4)
    t = rec(p, out, 'i', 0.6, 4)
    must('黄金' not in t and '银子' not in t and carried(t, '文钱') < 100, 'money still carried: ' + t.strip()[-200:])

    # the inner strength up to just under twice its maximum (exercise.c resets it at max_force * 2)
    t0, t_end, n = time.time(), time.time() + 25 * 60, 0
    while time.time() < t_end:
        st = hp(p)
        f = st['force'][0]
        if f >= GOAL:
            break
        k = min((GOAL + 8 - f) // 6, int((st['kee'][0] - 55) // 41))      # 41 气 give 6 (41 x (27 + 17) / 300)
        if k < 1:
            time.sleep(6)
            continue
        t = rec(p, out if n % 12 == 0 else None, 'exercise %d' % (41 * k), 0.3, 2)
        must('你坐下来' in t, 'exercise -> ' + t.strip()[-120:])
        n += 1
    st = hp(p)
    out.append('打坐 %d 次，%.1f 分钟：内力 %d/%d，气 %d/%d（%s）' % (n, (time.time() - t0) / 60.0, st['force'][0], st['force'][1],
                                                        st['kee'][0], st['kee'][1], p.room()))
    must(GOAL <= st['force'][0] <= 700, 'the inner strength is %d, not %d .. 700' % (st['force'][0], GOAL))

    must(go_to(p, C.TEACHER_ROOM), 'no way to ' + C.TEACHER_ROOM + ' (in %s)' % p.room())
    st = hp(p)
    must(GOAL <= st['force'][0] <= 700, 'the inner strength is %d on arrival, not %d .. 700' % (st['force'][0], GOAL))
    # silver lying in his room would count as ours (the fourth run left some): into the room beside
    staging = None
    t = rec(p, out, 'look', 0.6, 4)
    if '两银子(Silver)' in t:
        staging = leave_dir(C.TEACHER_ROOM, None)
        must(staging, 'no room beside ' + C.TEACHER_ROOM + ' to put the silver into')
        burst(['get silver', staging], 0.6)
        t = burst(['drop silver'], 0.6)
        must('丢下' in t, 'drop silver in %s -> %s' % (staging, t.strip()[-100:]))
        out.append('  （街上的银子先放到隔壁 %s：%s）' % (staging, t.strip().replace('\n', ' / ')[:80]))
        must(go_to(p, C.TEACHER_ROOM), 'no way back to ' + C.TEACHER_ROOM)
    t0 = time.time()
    if joined():
        found = 'already'
    else:
        found = search(['apprentice ' + C.TEACHER], joined, 1500, leave=True)
        must(found, '陆得财 was not caught in %d minutes' % ((time.time() - t0) / 60))
    out.append('  （%s 在 %s 拜成，用了 %.0f 秒；拜成后在 %s）' % (time.strftime('%H:%M:%S'), found, time.time() - t0, p.room()))
    time.sleep(2)                           # the call_out of the look has run by now (and found nobody to turn on)
    t = rec(p, out, 'score', 0.6, 4)
    must('花紫会' in t, 'not a disciple of 花紫会: ' + t.strip()[-200:])
    if (art() or 0) < 1:
        must(found != 'already' and go_to(p, found), 'no way back to ' + str(found))
        t = burst(LEARN)
        out.extend(['', '【%s之内一连发出：%s】' % (found, '、'.join(LEARN)), t.strip()])
        if (art() or 0) < 1:
            where = search(LEARN, lambda: (art() or 0) >= 1, 600)
            must(where, 'no first level of ' + C.ART)
            out.append('  （补学一级伏蛟功：在 %s）' % where)
    burst(['enable force ' + C.ART], 0.5)
    t = rec(p, out, 'skills', 0.6, 4)
    must('□' + C.ART in t, C.ART + ' is not the mapped inner art')
    t = rec(p, out, 'i', 0.6, 4)
    must('黄金' not in t and '银子' not in t or found == 'already', 'gold or silver carried while joining: ' + t.strip()[-200:])

    # 伏蛟功 where there is water: the figures before and after each command (enable force set 内力 to 0)
    must(go_to(p, C.WATER_ROOM), 'no way to ' + C.WATER_ROOM + ' (in %s)' % p.room())
    a = hp(p)
    out.extend(['', '【南门广场：先打坐七次，再练伏蛟功；每一步前后各读一次】',
                '开始：气 %d/%d，内力 %d/%d，潜能 %d' % (a['kee'][0], a['kee'][1], a['force'][0], a['force'][1], a['pot'][0])])
    for cmd in ['exercise 30'] * 7 + ['practice force'] * 3:
        b = hp(p)
        t = rec(p, out, cmd, 0.6, 4)
        c = hp(p)
        out.append('  %-14s 气 %3d→%3d  内力 %4d→%4d%s' % (cmd, b['kee'][0], c['kee'][0], b['force'][0], c['force'][0],
                                                      '' if '不够' not in t else '   （游戏没做：%s）' % t.strip().replace('\n', ' / ')[:60]))
    rec(p, out, 'skills', 0.6, 4)
    rec(p, out, 'score', 0.6, 4)

    # the money back: the silver of the street from the room beside his, the rest from home
    if staging:
        must(go_to(p, staging), 'no way to %s (in %s)' % (staging, p.room()))
        rec(p, out, 'get silver', 0.6, 4)
    must(go_to(p, C.HOME), 'no way home (in %s)' % p.room())
    for cmd in ('get gold', 'get silver', 'get coin'):
        rec(p, out, cmd, 0.6, 4)
    rec(p, out, 'i', 0.6, 4)
    rec(p, out, 'save', 0.6, 4)
    rec(p, out, 'quit', 1.0, 4)
    p.c.close()


def main():
    dry = '--dry' in sys.argv[1:]
    os.makedirs(C.EVCOPY, exist_ok=True)
    acc = D.accounts()
    exists = C.CID in acc and os.path.exists(D.login_file(C.CID))      # made by an earlier attempt that stopped on the way
    if not exists:
        assert not os.path.exists(D.login_file(C.CID)), 'the character exists already: this is done once'
    with open(XINGCHEN, encoding='utf-8') as fh:
        src = fh.read()
    new = cleared_copy(src, C.CID, C.CNAME)
    fig = D.figure(new)
    print('顾星尘\'s save: %s (%s)' % (os.path.relpath(XINGCHEN, D.ROOT), time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(XINGCHEN)))))
    print('what differs in the copy: ' + '; '.join(what_changed(src, new)))
    print('skills: %s | exp %d | max_force %d | autoload %s' % (D.pairs(D.sections(new)['skills']), fig['exp'], fig['max_force'], D.sections(new)['autoload']))
    assert D.pairs(D.sections(new)['skills']) == D.pairs(D.sections(src)['skills']), 'skills must be the same'
    assert D.sections(new)['learned'] == D.sections(src)['learned'] and D.sections(new)['skill_map'] == D.sections(src)['skill_map']
    assert D.sections(new)['autoload'] == D.sections(src)['autoload']
    for k in ('combat_exp', 'potential', 'learned_points', 'max_force', 'force', 'con', 'int', 'bellicosity', 'MKS'):
        assert D.get_key(D.sections(new)['dbase'], k) == D.get_key(D.sections(src)['dbase'], k), k
    if dry:
        return 0
    pw = secrets.token_urlsafe(12)
    out, lines = [], ([] if exists else ['记录 H：顾星尘的副本入花紫会（2026-12-21）', '记录时间（本机时钟）：' + time.strftime('%Y-%m-%d %H:%M:%S'),
                      '角色：%s（id %s）——顾星尘的副本。顾星尘本人和它的存档没有动。' % (C.CNAME, C.CID),
                      '用户的原话：“那你复制一个顾星尘的角色，给予一次清除叛师标记的机会，拜入一个高级内功可以practice 的门下，'
                      '达到正循环，然后尽可能把游戏内的各门武功学到最高，成为绝世高手。”',
                      '做法：按游戏自己的提示建立角色（电子邮箱填的是编造的 %s）；存档换成顾星尘存档的副本，改了 id、名字、'
                      '起始房间——以及用户允许的那一次：按游戏自己的规矩（adm/daemons/combatd.c，杀掉自己师父的人：叛师次数减 1、'
                      '门派清空、称号改为普通百姓）清除叛师标记。其余一切靠普通游戏指令。工具 bot/tools/copy_join.py。' % EMAIL,
                      '与顾星尘存档的差别：' + '; '.join(what_changed(src, new)),
                      '技能：' + str(D.pairs(D.sections(new)['skills'])) + '；经验 %d；内力上限 %d' % (fig['exp'], fig['max_force']),
                      '逐字节的会话日志和存档副本在 copy/。', ''])
    code = 0
    try:
        if exists:
            mine = io.open(D.user_file(C.CID), encoding='utf-8').read()
            must_already = D.get_key(D.sections(mine)['dbase'], 'betrayer') == 0 and D.get_str(D.sections(mine)['dbase'], 'id') == C.CID
            assert must_already, 'the character on disk is not the prepared copy'
            lines.extend(['', '', '=' * 90, '【续】' + time.strftime('%Y-%m-%d %H:%M:%S') + '：上一次没有做完（原因见上一段末尾“工具在这里停住”），接着做',
                          '存档（存盘后的）：叛师次数 %d，门派 %r，钱 %s' % (
                              D.get_key(D.sections(mine)['dbase'], 'betrayer'), D.get_str(D.sections(mine)['dbase'], 'family'),
                              D.sections(mine)['autoload'])])
            pw = acc[C.CID]['password']
        else:
            t = create(pw)
            out.extend(['', '【一】建立角色（游戏自己的提示；之后存盘退出）', t.strip()[-700:]])
            with open(D.user_file(C.CID), 'w', encoding='utf-8') as fh:
                fh.write(new)
            with open(os.path.join(C.EVCOPY, 'save-prepared-%s.o' % ts()), 'w', encoding='utf-8') as fh:
                fh.write(new)                          # no password in a user save (checked: 0)
            acc[C.CID] = dict(password=pw, name=C.CNAME)
            D.save_accounts(acc)
        out.extend(['', '【二】登录（城隍庙）、去福林大街拜师、学一级伏蛟功、南门广场试练、回城隍庙存盘退出  ' + time.strftime('%H:%M:%S')])
        join(pw, out)
        out.append('完成时间：' + time.strftime('%Y-%m-%d %H:%M:%S'))
    except Exception:
        out.extend(['', '！！工具在这里停住：', traceback.format_exc()])
        code = 2
        raise
    finally:
        with open(RECORD, 'a', encoding='utf-8') as fh:
            fh.write('\n'.join(txlib_ansi(l) for l in lines + out) + '\n')
        print('record: %s' % RECORD)
    return code


def txlib_ansi(line):
    import txlib
    return txlib.ANSI.sub('', line)


if __name__ == '__main__':
    sys.exit(main())
