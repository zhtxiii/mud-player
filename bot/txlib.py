"""txlib.py - shared pieces for the attempt on 於兰天武 (2026-11-27).

The character is a NEW one.  It starts as a disciple of 振远镖局 (fast early
experience through the spring-blade parry, the route proven on 2026-11-25), later
joins 天邪派 through 萧辟尘's oath, is trained only through ordinary game commands,
and duels the champion in a non-lethal `fight`.  Nothing here touches mudlib code or
save files: the save file is only READ (for figures the game does not show on this
build) and copied as evidence after the game itself has written it.
"""
import hashlib
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot2
from bot2 import Player2, Danger
from bot import log
from login import enter, LoginError
from secret import secret

CID, PW, CNAME = 'xingchen', secret('xingchen'), '顾星尘'      # the password: bot/secrets.json (not published)
ROOT = os.path.dirname(HERE)                  # the project root: MUD-ES2, bot, evidence, run
EV = os.path.join(ROOT, 'evidence', '於兰天武')
SAVE = os.path.join(ROOT, 'MUD-ES2', 'mudlib', 'data', 'user', 'x', 'xingchen.o')
MYLOG = os.path.join(HERE, 'logs', CID)
ANSI = re.compile(chr(27) + r'\[[0-9;?]*[ -/]*[@-~]')
HAZ_ALL = set(bot2.HAZARD)
HP_RE = {
    'gin': re.compile(r'精：\s*(\d+)/\s*(\d+)\s*\(\s*(\d+)%\)'),      # "( 97%)": a space before two digits
    'kee': re.compile(r'气：\s*(\d+)/\s*(\d+)\s*\(\s*(\d+)%\)'),
    'sen': re.compile(r'神：\s*(\d+)/\s*(\d+)\s*\(\s*(\d+)%\)'),
    'force': re.compile(r'内力：\s*(\d+)/\s*(\d+)\s*\(\s*\+(\d+)\)'),
    'water': re.compile(r'饮水：\s*(\d+)/\s*(\d+)'),
    'food': re.compile(r'食物：\s*(\d+)/\s*(\d+)'),
    'pot': re.compile(r'潜能：\s*(\d+)'),
    'exp': re.compile(r'经验：\s*(\d+)'),
}
SK_RE = re.compile(r'^\s*(□?)\s*(\S+) \(([^)]+)\)\s*-\s*(\S+) (\d+)/(\d+)\s*$', re.M)
BUSY_WORDS = ('不能移动', '动作还没有完成')     # go.c: a busy body cannot move for a heartbeat or two


def drink(p):
    """Drink from the water bag.  'ok', 'empty' (bag needs a refill), 'none' (no bag)."""
    t = p.cmd('drink wineskin', 2.0)
    if '什么' in t or '没有这样东西' in t:
        return 'none'
    if '一滴也不剩' in t or '空的' in t:
        return 'empty'
    return 'ok'


def save_game(p):
    """Let the game write the save file (works anywhere; in a start room it also sets it)."""
    t = p.cmd0('save', 2.5)
    p.c.consume()
    return '档案储存完毕' in t


AGE_LIMIT = 24 * 3600 - 1500        # keep a margin: the gift stats go at the first login after 24 h


def mud_age():
    """Online seconds the game has counted, read from the save file it last wrote."""
    v = save_fields().get('mud_age')
    return int(v) if v is not None else 0


def may_quit():
    """False once another fresh login would re-roll the gift stats (adm/daemons/logind.c,
    enter_world: `gift_tag` and age >= 15, i.e. 24 h of online time -> every stat becomes
    10 + random(21)).  From then on the body may only be re-attached (the game's own
    reconnect path for a link-dead player, which does not run enter_world), never logged
    in afresh - so no `quit`: the socket is just closed and the next process reconnects
    within the 15 minutes the game keeps a link-dead body."""
    return mud_age() < AGE_LIMIT


def now():
    return time.strftime('%Y-%m-%d %H:%M:%S')


def connect(new=False, logfile=None):
    """Log in (creating the character on the very first call)."""
    c = enter(CID, PW, newname=CNAME if new else None, logfile=logfile)
    c.drain(quiet=0.8, max_wait=3)
    c.consume()
    return c


def rec(p, out, cmd, quiet=0.6, max_wait=4.0):
    """Send one command and keep what the game answers."""
    t = p.cmd(cmd, 2.5)
    p.c.consume()
    t += p.c.drain(quiet=quiet, max_wait=max_wait)
    if out is not None:
        out.extend(['', '> ' + cmd, t.strip()])
    return t


def go_to(p, target, allow=()):
    """Walk to a room step by step, checking the last room title of each reply.

    卧龙岗 is the only hazardous room that may be crossed (its bandits threaten to
    kill but, like every NPC here whose weapon skill is not mapped, never strike).
    `allow`: other hazardous rooms this walk may pass (2026-12-06: the gate of 京师 for
    the armor trip - the guards there hold a sword without an art as well)."""
    was_rushing = p.rushing
    forgot = False
    p.rushing = True                         # stale threats must not abort the walk
    try:
        for _ in range(6):
            cur = p.room()
            p.cur = cur
            if cur == target:
                return True
            if cur is None:                  # title not readable (pager, combat text): look again
                time.sleep(1.5)
                continue
            p.c.consume()
            bot2.HAZARD = HAZ_ALL - {'卧龙岗'} - set(allow)    # planning: every other hazardous room is avoided
            steps = p.route(cur, target)
            bot2.HAZARD = HAZ_ALL
            if not steps:
                if p.bad_edges and not forgot:
                    # the blocked exits are only hints (a door, a busy moment): start over without them
                    log('go_to: no route from %s to %s - forgetting %d blocked exits' % (cur, target, len(p.bad_edges)))
                    p.bad_edges.clear()
                    forgot = True
                    continue
                log('go_to: no route from %s to %s' % (cur, target))
                return False
            real_block = False
            for d, expect in steps:
                ok, ti, tries = False, None, 0
                while tries < 8 and not ok:
                    tries += 1
                    t = p.cmd(d, 2.5)
                    if '先把' in t and '打开' in t:     # a shut door on the way: open it and go on
                        p.cmd('open door', 2.5)
                        p.cmd('open %s' % d, 2.5)
                        t = p.cmd(d, 2.5)
                    t += p.c.drain(quiet=0.15, max_wait=0.6)
                    p.c.consume()
                    titles = re.findall(r'▲\s*(\S+)', t)
                    ti = titles[-1] if titles else None
                    if ti == expect:
                        ok = True
                    elif ti is None and any(w in t for w in BUSY_WORDS):
                        time.sleep(1.2)               # "你的动作还没有完成，不能移动": wait a heartbeat
                    else:
                        break
                if ok:
                    cur = ti
                    p.cur = ti
                    continue
                log('go_to: %s from %s led to %r after %d tries (expected %s): %r' % (
                    d, cur, ti, tries, expect, t.strip()[:50]))
                # only a reply that names another room, or denies the exit, is a wrong map entry
                # ("什么？" is the driver's answer to a direction the room does not have at all)
                if (ti is not None and ti != expect) or '没有出路' in t or '什么？' in t:
                    p.bad_edges.add((cur, d))
                real_block = ti is not None and ti != expect
                break
            else:
                return True
            if not real_block:
                time.sleep(1.5)
        return p.room() == target
    finally:
        p.rushing = was_rushing
        bot2.HAZARD = HAZ_ALL


def hp(p):
    """The figures of one `hp`.  The game prints each of 精/气/神 as
    "current/effective (effective/max %)" (cmds/usr/hp.c): the maximum itself is not
    printed, and the percentage is the wound status, NOT how full the figure is.
    So: {'gin': (cur, eff, cur %, eff %), 'kee': …, 'sen': …,
         'force': (cur,max,factor), 'water': (cur,max), 'food': (cur,max), 'pot': (n,), 'exp': (n,)}
    - [1] is the effective value (the maximum unless wounded), [2] how full it is.
    A figure the game did not print is left out."""
    st = {}
    for _ in range(3):
        t = p.cmd0('hp', 2.5)
        p.c.consume()
        for k, rx in HP_RE.items():
            ms = rx.findall(t)
            if ms:
                m = ms[-1]
                vals = tuple(int(x) for x in (m if isinstance(m, tuple) else (m,)))
                if k in ('gin', 'kee', 'sen') and len(vals) == 3:
                    cur, eff, pct = vals
                    vals = (cur, eff, (cur * 100 // eff) if eff else 0, pct)
                st[k] = vals
        if all(k in st for k in ('gin', 'kee', 'sen', 'water', 'pot', 'exp')):
            break
        time.sleep(0.5)
    return st


def skills(p):
    """{skill id: (level, points, enabled?)} of one `skills`."""
    t = p.cmd0('skills', 2.5)
    p.c.consume()
    return dict((mid, (int(lev), int(pts), bool(en)))
                for en, name, mid, desc, lev, pts in SK_RE.findall(t))


def save_fields():
    """Read-only look at what the game last wrote to the save file."""
    try:
        d = open(SAVE, encoding='utf-8', errors='replace').read()
    except OSError:
        return {}
    f = {}
    for k in ('combat_exp', 'potential', 'learned_points', 'bellicosity', 'betrayer', 'max_force',
              'force', 'max_kee', 'eff_kee', 'kee', 'sen', 'gin', 'water', 'MKS', 'score', 'mud_age', 'age'):
        m = re.search('"%s":(-?[0-9]+)' % k, d)
        if m:
            f[k] = int(m.group(1))
    m = re.search('"skills":(\\(\\[.*?\\]\\))', d)
    if m:
        f['skills'] = ' '.join(m.group(1).split())
    m = re.search('"skill_map":(\\(\\[.*?\\]\\))', d)
    if m:
        f['skill_map'] = ' '.join(m.group(1).split())
    m = re.search('"family":(\\(\\[.*?\\]\\))', d)
    if m:
        f['family'] = ' '.join(m.group(1).split())
    return f


def _ask(c, cmd, quiet=0.5):
    c.consume()
    c.send(cmd)
    c.drain(quiet=quiet, max_wait=20)
    return ANSI.sub('', c.unread()).strip('\n')


def snapshot(c, label, title, extra_cmds=(), phase='bootstrap', do_save=True):
    """Record one milestone the way the first run did: the game's answers to a few
    commands, then (after an in-game `save`) a read-only copy of the save file.
    Returns the exp value seen in the `hp` output."""
    ev = os.path.join(EV, phase)
    os.makedirs(os.path.join(ev, 'save-snapshots'), exist_ok=True)
    os.makedirs(os.path.join(ev, 'transcripts'), exist_ok=True)
    base = '%s_%s' % (label, time.strftime('%Y%m%d-%H%M%S'))
    lines, exp = [], None

    def run(cmd):
        out = _ask(c, cmd)
        lines.extend(['> ' + cmd, out])
        return out

    head = ['里程碑 %s：%s' % (label, title), '记录时间（本机时钟）：%s' % now(),
            '服务器：127.0.0.1:4000（本机 FluffOS driver，MUD-ES2 mudlib）',
            '角色：%s（id: %s）' % (CNAME, CID), '']
    run('uptime')
    m = HP_RE['exp'].search(run('hp'))
    if m:
        exp = int(m.group(1))
    run('skills')
    for cmd in extra_cmds:
        run(cmd)
    if do_save:
        run('save')
        time.sleep(1.0)
        snap = os.path.join(ev, 'save-snapshots', base + '_%s.o' % CID)
        shutil.copyfile(SAVE, snap)
        d = open(SAVE, encoding='utf-8', errors='replace').read()
        sha = hashlib.sha256(d.encode('utf-8')).hexdigest()
        f = save_fields()
        if exp is None and 'combat_exp' in f:
            exp = f['combat_exp']
        lines.extend(['', '---- 存档快照（游戏 save 指令写出后的只读副本）----', '源文件：%s' % SAVE,
                      '副本：%s' % snap, 'SHA-256：%s' % sha, '关键字段：%s' % f])
    with open(os.path.join(ev, 'transcripts', base + '.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(head + lines) + '\n')
    with open(os.path.join(ev, 'milestones.log'), 'a', encoding='utf-8') as fh:
        fh.write('%s\t%s\t%s\texp=%s\n' % (now(), label, title, exp))
    log('snapshot %s %s exp=%s' % (label, title, exp))
    return exp


def write_record(name, lines):
    os.makedirs(EV, exist_ok=True)
    path = os.path.join(EV, name)
    with open(path, 'a', encoding='utf-8') as fh:
        fh.write('\n'.join(ANSI.sub('', l) for l in lines) + '\n')
    return path
