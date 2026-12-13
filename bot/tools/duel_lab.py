#!/usr/bin/env python3
r"""duel_lab.py - disposable characters against 於兰天武: the model and the duel code checked before 顾星尘 goes.

    cd bot
    python3 -X utf8 tools/duel_lab.py check  <id>                       # where everything of this character would go - no connection
    python3 -X utf8 tools/duel_lab.py new    <id> <中文名>               # the character, through the game's own prompts; save, quit
    python3 -X utf8 tools/duel_lab.py make   <id> <profile> [--dry]     # its save from a read-only copy of 顾星尘's + the profile
    python3 -X utf8 tools/duel_lab.py show   <id>
    python3 -X utf8 tools/duel_lab.py run    <id> <bouts> <minutes> [--after-death] [--stop-when-wounded]
                                                                             # login, gear, then bout after bout with the REAL code, the hall
                                                                             # made anew before each; --stop-when-wounded: a wound or a death
                                                                             # ends the session (the next begins whole, from the save of make)
    python3 -X utf8 tools/duel_lab.py refresh <minutes>                  # the helper: logs in as a wizard and makes the rooms anew on request
    python3 -X utf8 tools/duel_lab.py visit  <id> <minutes> [--dry]    # the real tx_duel.visit(): bouts until the first win; --dry: no bout
    python3 -X utf8 tools/duel_lab.py stats  <id|all>                   # what came out, and what the model says of the same figures
    python3 -X utf8 tools/duel_lab.py restore <id>                      # the save of `make` back (the character must be offline)
    bash tools/duel_lab_run.sh <id> <bouts> <minutes> <sessions>        # run, in sessions one after the other

Why (2026-12-10 17:10, E record 十八.qq (18)).  The character had never fought him, so nothing of bout() had ever run live
and the gate (first >= 0.90, dead <= 0.08) rested on a model nobody had checked.  The user then allowed (verbatim):
“为保证不出问题，允许你自由创建新角色，修改他的属性、参数、技能，然后和於兰天武实际对战，从而判断你练的角色到时候靠谱。”
So a character is created the ordinary way, its save is replaced by a copy of 顾星尘's save with other numbers in it (the
user's permission: attributes, parameters, skills of the NEW character), and it fights the champion with the same
tx_duel.bout(), wait_whole(), pause(), keep() and after_death() that 顾星尘 will use.

What stays untouched: 顾星尘's save and skills, the mudlib, and everything that is 顾星尘's.  A lab character lives in
its own directories (bind(): txlib's constants are pointed at it BEFORE tx_boot / tx_run / tx_duel are imported - they copy
them at import), logs in in 城隍庙 (startroom of its save; never in 淳风武馆大厅, where 顾星尘's gear lies between two
sessions and gear_up would hand it to whoever logs in) and quits there.

The save (data/user/<letter>/<id>.o) is FluffOS's own text: a dbase line, then skills, learned, skill_map, autoload.
Numbers are changed in place; the structure is the game's.  obj/user.c setup() recomputes max_kee from max_force at every
login (CHAR_D->setup_char: 220 + max_force / 4), so only max_force is set.  Only money is autoload (std/money.c): the gear is
bought and fetched by gear_up / armor_trip at the start of a session, with the coins of the save.

Every session begins with the save of `make` put back (cmd_run, before the login), whatever the one before made of it - a
death costs exp and skill levels (killer_reward), a bout an experience point a blow (combatd.c (7)) - so the figures are
those of the profile throughout.  A death ends the session after after_death() has run for real.

Made anew before every bout (since 2026-12-10 20:10).  He is made with 4000 of inner strength and spends it: 100 a
power-up, 30 a blow of ours that lands, 20 a recover; heal_up fills him up to his maximum of 2200 only.  So he is
most dangerous as he is made - which is what tx_run's gate assumes (duel_his_force 4000) and what 顾星尘 will meet:
the hall is without a player for days before.  To measure THAT, the hall is made anew before every bout.  The user
allowed it (verbatim, 2026-12-10 19:40: “别等了，允许你在模拟测试的时候直接刷新於兰天武的状态。”); the means is the
mudlib's own: a wizard's `update <room>` (cmds/wiz/update.c) clears the room object and loads the file again, so the
champion is made again as he is in the file - what the driver's clean-up does when nobody came for twenty to forty
minutes (feature/clean_up.c; "time to clean up 1200"), only when the lab asks.  The asking goes through the helper
(`refresh`, REFRESHER: a character of its own, a wizard because its name is the one in adm/etc/wizlist - the list is
read when the server boots, so no other name would do without a restart of the server, which would cut 顾星尘 off;
the name had never been logged in on this server).  A lab character holds HALL_LOCK (one bout at a time, and nobody
in the hall while it is made anew), leaves a request file in logs/duel-lab/refresh/ (REFRESH_DIR) and waits for its
answer; the helper sees that nobody is in
the room (`ulist`, then `where <id>` of every user: 顾星尘 included), sends `update`, reads the champion (`goto` the
hall, `call champion->query("force")` and the like, written to the log of every bout) and answers.  兵器储藏室 is
made anew the same way for the one bamboo sword a lab character lacks (fetch_sword).
A session ends as soon as the character is wounded or dead (--stop-when-wounded): the next begins with the save of
`make` put back, whole - no wait of three quarters of an hour for the wound to heal.

What stood here before, the rounds (2026-12-10 19:00 .. 19:58): the lab characters waited at home until the hall
had been made anew by the driver's own clean-up - every forty minutes (made_anew_at: the first clean-up pass a whole
period after the last presence), a round lasting while bouts followed within ROUND_WINDOW seconds; the first of a
round looked for a marker coin (marker_coins), and his inner strength was carried through a round in the hall's
record.  Those three functions are kept for the record of it; run no longer calls them.

What a bout can end in (tx_duel.bout): 'win' (a blow of ours landed: the game declares us the winner), 'hit' (one of his
landed: lost), 'window' (his power-up came, the three sure strikes were surrendered before), 'refused' (he was not whole
yet: std/char/npc.c accept_fight wants 90 percent of his gin, kee and sen), 'none', or the character's death.
He keeps nothing of a bout (daemon/class/fighter/champion.c: no state at all), so the bouts of a lab character change
nothing of what 顾星尘 will meet.

To stop a run: write its STOP file (logs/duel-lab/<id>/STOP) - the paths print `check`.  A new run removes the file first
(a won `visit` leaves it there).
"""
import collections
import glob
import io
import json
import os
import re
import shutil
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BOT = os.path.dirname(HERE)
ROOT = os.path.dirname(BOT)
sys.path.insert(0, BOT)
from secret import secret                 # noqa: E402

DATA = os.path.join(ROOT, 'MUD-ES2', 'mudlib', 'data')
LAB = os.path.join(BOT, 'logs', 'duel-lab')
ACCOUNTS = os.path.join(LAB, 'accounts.json')
EV = os.path.join(ROOT, 'evidence', '於兰天武', 'duel-lab')
TEMPLATE = os.path.join(ROOT, 'evidence', '於兰天武', 'train', 'save-snapshots', '*_xingchen.o')
LAB_HOME = '城隍庙'                      # where a lab character starts and quits: no_fight, and never on 顾星尘's ways
DUEL_HALL = '水烟阁正厅'
HALL_LOCK = os.path.join(LAB, 'hall.lock')             # the record of the hall, locked while a bout is on (hall_take)
PASS = 1200.0                           # the driver's "time to clean up" (run/config.linux): every so many seconds it goes
PASS_PHASE = time.mktime(time.strptime('2026-12-10 19:07:40', '%Y-%m-%d %H:%M:%S')) % PASS   # through the objects and calls
PASS_MARGIN = 75.0                       # clean_up() in those not referenced in the whole period before: measured 2026-12-10 -
LEAVE_SLACK = 45.0                       # the hall, last referenced 18:47:05, was remade by 19:08:32; the storage room, referenced
                                         # 18:48:00, was not by 19:09:11: the pass runs about xx:x7:20 .. xx:x8:00, and a room is made
                                         # anew at the first pass that comes a whole period after its last reference


def made_anew_at(last):
    """When a room last referenced at `last` has been destructed and made anew: the first clean-up pass a whole
    period after it, and a margin.  (The pass runs every PASS seconds at PASS_PHASE; that is between twenty and
    forty minutes after the last reference - not twenty minutes sharp, as was written here first.  `last` is what
    the records hold: the end of the visit plus LEAVE_SLACK, the visitor being out of the room by then.)"""
    k = -(-(last + PASS - PASS_PHASE) // PASS)                   # ceil
    return PASS_PHASE + k * PASS + PASS_MARGIN
ROUND_WINDOW = 150.0                      # a round: bouts begun this close after the round's last bout
STORAGE_LOCK = os.path.join(LAB, 'storage.lock')   # 兵器储藏室: when the last lab character came for its one bamboo sword
REFRESHER = 'abc'                        # the helper: the one name in the mudlib's adm/etc/wizlist ("abc (admin)"); on this server
ROOMS = {'hall': '/d/waterfog/guildhall',       # nobody had ever logged it in before 2026-12-10 20:05 (no save file)
         'storage': '/d/snow/weapon_storage'}   # what it may make anew, and nothing else
REFRESH_DIR = os.path.join(LAB, 'refresh')            # a request: one file in it (JSON: id, room, at, who), named by
                                                      # its id; the helper's answer: the same name and ".done"
PROBE = (('force', 'query("force")'), ('powerup', 'query_temp("powerup")'), ('attack', 'query_temp("apply/attack")'),
         ('defense', 'query_temp("apply/defense")'), ('blade', 'query_skill("blade")'), ('dodge', 'query_skill("dodge")'),
         ('parry', 'query_skill("parry")'), ('bellicosity', 'query("bellicosity")'), ('cor', 'query("cor")'),
         ('exp', 'query("combat_exp")'), ('kee', 'query("kee")'), ('max_kee', 'query("max_kee")'),
         ('sen', 'query("sen")'), ('max_sen', 'query("max_sen")'), ('str', 'query("str")'), ('cps', 'query("cps")'))
OUR_PROBE = (('busy', 'is_busy()'), ('sword', 'query_skill("sword")'), ('parry', 'query_skill("parry")'),
             ('dodge', 'query_skill("dodge")'), ('attack', 'query_temp("apply/attack")'), ('defense', 'query_temp("apply/defense")'),
             ('weapon', 'query_temp("weapon")'), ('bellicosity', 'query("bellicosity")'), ('cor', 'query("cor")'),
             ('cps', 'query("cps")'), ('exp', 'query("combat_exp")'), ('kee', 'query("kee")'), ('eff_kee', 'query("eff_kee")'),
             ('max_sen', 'query("max_sen")'), ('sen', 'query("sen")'), ('armor', 'query_temp("apply/armor")'))
BUSY_PROBE = (('busy', 'is_busy()'), ('parry', 'query_skill("parry")'))   # read again and again while a bout is on
TITLES = {'hall': '水烟阁正厅', 'storage': '兵器储藏室'}   # as `look` names the two rooms
HOLDERS = ('试剑', '顾星尘', '尸体', '骸骨', 'corpse', 'skeleton')   # what keeps the helper from making a room anew: a
                                           # lab character, the character being trained (a body whose connection is gone
                                           # too - `look` shows it where users() does not), a corpse or skeleton with what
                                           # the dead one is coming back for (2026-12-10 22:00)
WATCHED = ('xingchen',)                     # users() leaves out a body whose connection is gone (ulist does not show it:
                                           # 2026-12-10 21:32 a body knocked out in the hall was not seen, the room was made
                                           # anew over it and it stood in the VOID); so the lab's names are asked by name
XINGCHEN_SAVE = os.path.join(DATA, 'user', 'x', 'xingchen.o')

PROFILES = {                             # what is changed in the copy; None = left as 顾星尘 has it
    'end': dict(note='the figures of the plan: exp 215k, 封山剑法 129, parry 84, max_force 350',
                exp=215000, fonxansword=129, sword=56, parry=84, dodge=52, max_force=350),
    'end_p55': dict(note='the same with the parry 顾星尘 has now',
                    exp=215000, fonxansword=129, sword=56, parry=55, dodge=52, max_force=350),
    'end_f300': dict(note='the same with max_force 300',
                     exp=215000, fonxansword=129, sword=56, parry=84, dodge=52, max_force=300),
    'mid': dict(note='half way: exp 160k, 封山剑法 115, parry 70, max_force 250',
                exp=160000, fonxansword=115, sword=56, parry=70, dodge=52, max_force=250),
    'end_child': dict(note='the figures of the plan on the body of a child of 11 (age_modify -10: max_kee 187 instead '
                           'of 307, adm/daemons/race/human.c) - to have deaths in the lab (the model: dead 0.23 a bout)',
                      exp=215000, fonxansword=129, sword=56, parry=84, dodge=52, max_force=350, age_modify=-10),
}
MONEY = {'/obj/money/gold': 2, '/obj/money/silver': 100, '/obj/money/coin': 500}
# what gear_up and armor_trip need of the purse (tx_boot.coins counts the 文钱): 115 for the dagger, the water bag and
# three buns; the boots and the helmet 22000 - armor_trip goes to the bank for small money only below 2000 of it


# ---- files ------------------------------------------------------------------------------------------

def user_file(cid):
    return os.path.join(DATA, 'user', cid[0], cid + '.o')


def login_file(cid):
    return os.path.join(DATA, 'login', cid[0], cid + '.o')


def lab_dir(cid):
    return os.path.join(LAB, cid)


def pristine(cid):
    return os.path.join(lab_dir(cid), cid + '.pristine.o')


def lock_file(cid):
    """The pid of the session that is on - one connection to a character."""
    return os.path.join(lab_dir(cid), 'session.pid')


def accounts():
    try:
        return json.load(io.open(ACCOUNTS, encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_accounts(d):
    os.makedirs(LAB, exist_ok=True)
    with io.open(ACCOUNTS, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)


# ---- the save as text --------------------------------------------------------------------------------

NAMES = ('dbase', 'skills', 'learned', 'skill_map', 'autoload')


def sections(text):
    """What is inside the five lines of a user .o after its header - the lines look like
    `dbase (["key":value,……,])` and `autoload ({"/obj/money/gold:1",})`: dbase, skills, learned, skill_map, autoload."""
    lines = text.split('\n')
    assert lines[0] == '#/obj/user.c' and len(lines) == 7 and lines[6] == '', lines[0] + ' / %d lines' % len(lines)
    out = {}
    for i, name in enumerate(NAMES, 1):
        pre, suf = (name + ' ({', ',})') if name == 'autoload' else (name + ' ([', ',])')
        assert lines[i].startswith(pre) and lines[i].endswith(suf), lines[i][:40] + ' ... ' + lines[i][-12:]
        out[name] = lines[i][len(pre):-len(suf)]
    return out


def join_sections(s):
    return '#/obj/user.c\n' + ''.join('%s ([%s,])\n' % (n, s[n]) for n in NAMES[:-1]) + 'autoload ({%s,})\n' % s['autoload']


def set_key(sec, key, value):
    """A number in the dbase line: "key":<old> -> "key":<value>."""
    pat = re.compile(r'("%s":)(-?\d+)([,}]|$)' % re.escape(key))      # the last one of the line has no comma left
    assert len(pat.findall(sec)) == 1, key
    return pat.sub(lambda m: m.group(1) + str(value) + m.group(3), sec)


def set_str(sec, key, value):
    assert '"' not in value and '\\' not in value
    pat = re.compile(r'("%s":)"([^"]*)"' % re.escape(key))
    assert len(pat.findall(sec)) == 1, key
    return pat.sub(lambda m: m.group(1) + '"' + value + '"', sec)


def pairs(sec):
    """{"force": 25, …} of a mapping body like "force":25,"dodge":52 (order kept)."""
    return [(m.group(1), int(m.group(2))) for m in re.finditer(r'"([^"]+)":(-?\d+)', sec)]


def get_key(sec, key):
    m = re.search(r'"%s":(-?\d+)' % re.escape(key), sec)
    return int(m.group(1)) if m else None


def get_str(sec, key):
    m = re.search(r'"%s":"([^"]*)"' % re.escape(key), sec)
    return m.group(1) if m else None


def figure(text):
    s = sections(text)
    d = dict(pairs(s['skills']))
    return dict(id=get_str(s['dbase'], 'id'), name=get_str(s['dbase'], 'name'), exp=get_key(s['dbase'], 'combat_exp'),
                sword=d.get('sword'), fonxansword=d.get('fonxansword'), parry=d.get('parry'), dodge=d.get('dodge'),
                force=d.get('force'), fonxanforce=d.get('fonxanforce'), max_force=get_key(s['dbase'], 'max_force'),
                bel=get_key(s['dbase'], 'bellicosity'), startroom=get_str(s['dbase'], 'startroom'), autoload=s['autoload'])


def build(template, cid, name, prof):
    """The save text of the lab character: the template with the profile's numbers in it."""
    assert re.match(r'^[a-z]+$', cid) and cid != 'xingchen'
    s = sections(template)
    d = s['dbase']
    d = set_str(d, 'id', cid)
    d = set_str(d, 'name', name)
    d = set_str(d, 'startroom', '/d/snow/temple')
    d = set_key(d, 'potential', 300)
    d = set_key(d, 'learned_points', 0)
    for k, v in prof.items():
        if k in ('note', 'age_modify') or v is None:
            continue
        if k in ('exp', 'max_force'):
            continue
        assert k in ('sword', 'fonxansword', 'parry', 'dodge', 'force', 'fonxanforce'), k
        sk = [list(x) for x in pairs(s['skills'])]
        hit = [x for x in sk if x[0] == k]
        assert len(hit) == 1, k
        hit[0][1] = v
        s['skills'] = ','.join('"%s":%d' % tuple(x) for x in sk)
    if prof.get('exp') is not None:
        d = set_key(d, 'combat_exp', prof['exp'])
    mf = prof.get('max_force')
    if mf is not None:
        d = set_key(d, 'max_force', mf)
        d = set_key(d, 'force', mf)
    if mf is not None or prof.get('age_modify') is not None:
        # The age is reckoned anew at every login (obj/user.c update_age: 14 + age_modify + mud_age / 86400; 顾星尘
        # is 21 = 14 + 7 days of play) - a saved `age` does not last.  max_kee with it (setup_human, HUMAN_RACE):
        # 100 up to 14, 100 + 20 a year up to 20, 220 after; and max_force / 4 more.  Here: a child of 11 or less
        if prof.get('age_modify') is not None:
            assert 14 + prof['age_modify'] + get_key(d, 'mud_age') // 86400 <= 14, 'not a child: the base would not be 100'
            if '"age_modify":' in d:                 # 顾星尘's save has no such key yet: put first then
                d = set_key(d, 'age_modify', prof['age_modify'])
            else:
                assert d.startswith('"')
                d = '"age_modify":%d,%s' % (prof['age_modify'], d)
        for k in ('max_kee', 'eff_kee', 'kee'):
            d = set_key(d, k, (100 if prof.get('age_modify') is not None else 220) + (mf or 0) // 4)
    for k, v in (('gin', 'max_gin'), ('eff_gin', 'max_gin'), ('sen', 'max_sen'), ('eff_sen', 'max_sen')):
        d = set_key(d, k, get_key(d, v))
    s['dbase'] = d
    s['learned'] = ','.join('"%s":0' % x[0] for x in pairs(s['learned']))
    s['autoload'] = ','.join('"%s:%d"' % (f, n) for f, n in MONEY.items())
    return join_sections(s)


def template_text():
    """The newest copy of 顾星尘's save that the scheduler made after a `save` of the game (read-only, never the live file)."""
    files = sorted(glob.glob(TEMPLATE), key=os.path.getmtime)
    assert files, TEMPLATE
    text = io.open(files[-1], encoding='utf-8').read()
    assert get_str(sections(text)['dbase'], 'id') == 'xingchen'
    return files[-1], text


# ---- binding the scheduler to a lab character --------------------------------------------------------

def bind(cid, pw, name):
    """txlib's constants are what tx_boot / tx_run / tx_duel copy at import: they are pointed at the lab character first."""
    import txlib
    txlib.CID, txlib.PW, txlib.CNAME = cid, pw, name
    txlib.MYLOG = lab_dir(cid)
    txlib.SAVE = user_file(cid)
    txlib.EV = os.path.join(EV, cid)
    os.makedirs(txlib.MYLOG, exist_ok=True)
    os.makedirs(txlib.EV, exist_ok=True)
    cfg = os.path.join(txlib.MYLOG, 'run_cfg.json')
    if not os.path.exists(cfg):
        shutil.copyfile(os.path.join(BOT, 'logs', 'xingchen', 'run_cfg.json'), cfg)      # the same settings as 顾星尘's
    import bot
    bot.LOG_DIR = txlib.MYLOG                           # bot.log
    import tx_boot
    import tx_sched
    import tx_run
    import tx_duel
    return txlib, tx_boot, tx_sched, tx_run, tx_duel


def paths(cid):
    txlib, tx_boot, tx_sched, tx_run, tx_duel = bind(cid, 'x', 'x')
    mine = [txlib.MYLOG, txlib.SAVE, txlib.EV, tx_boot.STOP_FILE, tx_boot.JOINED, tx_boot.GEAR_FILE, tx_boot.JOINED_TX,
            tx_sched.STATE_FILE, tx_sched.CFG_FILE, tx_sched.MARKS, tx_run.CFG_FILE, tx_run.STATE_FILE, tx_run.EVENTS,
            tx_duel.DUEL]
    return txlib, tx_run, tx_duel, mine


# ---- the helper: the rooms made anew on request ----------------------------------------------------------------

def _read_json(path):
    try:
        with io.open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _write_json(path, d):
    tmp = path + '.%d' % os.getpid()
    with io.open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False)
    os.replace(tmp, path)                  # whole or not there: the other side never reads half a file


def request_refresh(room, until, stopped, who=None, force=False):
    """The helper is asked to make `room` anew, or ('me', `who` a character's id) to read that
    character where it stands; waited for its answer with the same id until `until`.  The answer (ok, text,
    and what it read), or None when none came.  `force`: what the dead one came back for is taken - an empty
    corpse in the room does not keep the helper from making it anew (corpse_cleared)."""
    token = '%.6f-%d' % (time.time(), os.getpid())
    os.makedirs(REFRESH_DIR, exist_ok=True)
    _write_json(os.path.join(REFRESH_DIR, token), dict(id=token, room=room, at=time.time(), who=who, force=bool(force)))
    while time.time() < until and not stopped():
        d = _read_json(os.path.join(REFRESH_DIR, token + '.done'))
        if d and d.get('id') == token:
            os.remove(os.path.join(REFRESH_DIR, token + '.done'))   # the answer is ours alone
            return d
        time.sleep(0.2)
    try:
        os.remove(os.path.join(REFRESH_DIR, token))   # given up: the helper is not to serve it after us
    except OSError:
        pass
    return None


def fetch_sword(X, p, until, stopped):
    """The bamboo sword out of 兵器储藏室 - the only sword for the art (d/snow/weapon_storage.c has one; the
    waiter sells none).  The room does not make a second one while the first exists (std/room.c reset), so
    it is made anew, with a sword, by the helper's `update` (request_refresh); the lab characters come one
    at a time (STORAGE_LOCK), and a sword another one left on the floor at home is taken first.
    tx_boot.fetch_bamboo is not used by the lab: it is content with a dagger.  True: the sword is had."""
    import fcntl
    fh = open(STORAGE_LOCK, 'a+')
    locked, again, got = False, True, False
    try:
        while again:
            again = False
            if stopped() or time.time() >= until:
                X.log('lab: no bamboo sword within the time')
                return False
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:                          # another lab character is on the way or in the room
                time.sleep(1.0)
                again = True
                continue
            locked = True
            if p.room() == LAB_HOME:                 # gear_up takes every sword it sees: what another one left
                t = X.ANSI.sub('', X.ask(p, 'look', 0.3, 1.5))
                if '竹剑(Bamboo sword)' in t and X.ask(p, 'get sword', 0.3, 1.5) and \
                        any('剑' in l for l in X.carried(p).splitlines()):
                    X.log('lab: the bamboo sword lay on the floor at home - another one left it')
                    got = True
            if not got:                              # the room made anew, with its one sword, nobody in it
                t_ask = time.time()
                while True:                          # asked again while somebody stands in the room: the helper
                    r = request_refresh('storage', min(until, time.time() + 300), stopped)   # waits no longer than
                    if r is None or r.get('ok') or stopped() or time.time() >= until:     # ten seconds for it
                        break                        # (2026-12-10 21:15)
                    time.sleep(5)
                if r is None or not r.get('ok'):
                    X.log('lab: the storage room was not made anew (%.0f s): %r' % (
                        time.time() - t_ask, r.get('text') if r else 'the helper did not answer'))
                    return False
        ok = got
        if not ok and X.go_to(p, '兵器储藏室'):
            for _ in range(2):
                X.ask(p, 'get sword', 0.3, 1.5)
            ok = any('剑' in l for l in X.carried(p).splitlines())
            X.log('lab: %s in 兵器储藏室' % ('the bamboo sword is had' if ok else 'NO bamboo sword in 兵器储藏室'))
        X.go_to(p, LAB_HOME)                         # out at once: the next one's request would wait for this body
        return ok                                    # (20:57: one stood here through the 257 s of its own hall request - four minutes lost)
    finally:
        if locked:
            try:
                fcntl.flock(fh, fcntl.LOCK_UN)
            except OSError:
                pass
        fh.close()


def users_in(X, p, cid, target):
    """The users other than the helper that are in the room `target` now: `ulist` names them, `where <id>`
    says where each one is.  A room is never made anew with somebody in it (update.c looks after users only
    when the wizard stands among them; cmds/imm/where.c prints the room's file name)."""
    t = X.ANSI.sub('', X.ask(p, 'ulist', 0.3, 2.0))
    ids = set(re.findall(r'(?m)^\s*(\w+)\s*:\s*\S+\s*$', t))
    ids.update(accounts())                  # users() leaves a body whose connection is gone out (ulist, 2026-12-10 21:32:
    ids.update(WATCHED)                     # a body knocked out in the hall was not seen, and the room was made anew over
    found = []                              # it - it stood in the VOID 最後乐园); the character being trained: never
    for uid in sorted(ids):
        if uid == cid:
            continue
        if target in X.ANSI.sub('', X.ask(p, 'where ' + uid, 0.3, 1.5)):
            found.append(uid)
    return found


def probe(X, p, uid, calls):
    """`call <uid>-><call>` for each of `calls`: {what was asked: the answer}.  A number as a number, the
    rest as the text after the `=` (cmds/wiz/call.c prints `object->func(args) = result`)."""
    got = {}
    for key, call in calls:
        t = X.ANSI.sub('', X.ask(p, 'call %s->%s' % (uid, call), 0.2, 1.5))
        m = re.search(r'->' + re.escape(call) + r'\s*=\s*(.+)$', t, re.M)
        v = m.group(1).strip() if m else ' '.join(t.split())[-80:]
        got[key] = int(v) if re.fullmatch(r'-?\d+', v) else v
    return got


def probe_champion(X, p):
    """What the helper reads of the champion once the hall is made anew: it goes there (`goto` the room, never
    `goto champion`: a stale one of him would be found first, and goto goes INTO what has no room), asks him,
    and goes home."""
    X.ask(p, 'goto ' + ROOMS['hall'], 0.5, 2.5)
    try:
        return probe(X, p, 'champion', PROBE)
    finally:
        X.ask(p, 'goto /d/snow/temple', 0.5, 2.5)


def fight_probe(X, p, who):
    """A diagnostic (2026-12-10 20:50): the helper attacks the lab character `who`, which stands in the hall
    for it.  A wizard with env/combat "verbose" is told AP, DP and PP of his own attacks (combatd.c
    do_attack) - DP and PP being the victim's dodge and parry powers as the game uses them just then.
    The helper's combat_exp is put high for it (the blow of nobody is dodged by everybody, and then PP is
    never computed) and back to 0 after.  A player takes a fight only by answering it: the helper asks
    (`fight <who>`), waits seven seconds for the answer, and gives up (`surrender`).  What the game said."""
    got = []
    X.ask(p, 'goto ' + ROOMS['hall'], 0.5, 2.5)
    try:
        X.ask(p, 'call me->set("combat_exp",100000000)', 0.3, 1.5)
        X.ask(p, 'set combat verbose', 0.3, 1.5)
        got.append(X.ANSI.sub('', X.ask(p, 'fight ' + who, 0.3, 2.0)))
        time.sleep(7.0)
        got.append(X.ANSI.sub('', '\n'.join(X.EV.drain(0.3, 2.0))))
        X.ask(p, 'surrender', 0.5, 2.0)
        X.ask(p, 'unset combat', 0.3, 1.5)
        X.ask(p, 'call me->set("combat_exp",0)', 0.3, 1.5)
    finally:
        X.ask(p, 'goto /d/snow/temple', 0.5, 2.5)
    return '\n'.join(got)[-6000:]


def his_busy_probe(X, p):
    """A diagnostic (2026-12-10 22:00): the champion powered up and busy - his dodge and parry powers as the game
    uses them then, read by a wizard's own attack (combatd.c do_attack prints AP, DP, PP to a wizard with
    "combat verbose").  The helper fights him with no attack chance of its own (cor 0) and a dodge he cannot pass;
    his first power-up makes him busy for three heartbeats, and the helper's heartbeat in them is a strike for
    certain: the first line of its kind tells DP and PP as they counted.  He is wound by that strike: the hall is
    made anew afterwards, and what was changed in the helper is put back.  Only to be asked while no lab character
    holds the hall (the hall's lock is not taken here)."""
    old = probe(X, p, 'me', (('cor', 'query("cor")'), ('exp', 'query("combat_exp")')))
    X.ask(p, 'goto ' + ROOMS['hall'], 0.5, 2.5)
    lines, t_stop, struck = [], time.time() + 30, False
    try:
        for call in ('call me->set("cor",0)', 'call me->set("combat_exp",1000000)',
                     'call me->add_temp("apply/dodge",1000)', 'set combat verbose'):
            X.ask(p, call, 0.2, 1.0)                 # combat_exp a million: AP 500,000 - a blow of the helper's lands
        lines += [x.strip() for x in X.ANSI.sub('', X.ask(p, 'fight champion', 0.5, 4.0)).split('\n') if x.strip()]   # in one
        while time.time() < t_stop and p.alive():    # of twenty against him, and the fight goes on
            got = X.EV.drain(0.5, 4.0)
            lines += [x.strip() for x in X.ANSI.sub('', '\n'.join(got)).split('\n') if x.strip()]
            n_ap = sum('AP' in x for x in lines)
            if n_ap >= 3 or (n_ap and any('承让' in x or '佩服' in x for x in lines)):
                struck = True                 # the three strikes of his busy heartbeats, or the fight ended before
                break
            if any('既然壮士赐教' not in x and ('拒绝' in x or '不愿意' in x) for x in lines):
                break
        X.ask(p, 'surrender', 0.3, 2.0)             # the fight is over BEFORE anything is put back: with its dodge
        time.sleep(1.5)                             # gone the helper stood in the fight still, and the blow of his
    finally:                                        # that came killed it (2026-12-10 22:07: its 100 kee against 250;
        for call in ('call me->set("cor",%d)' % int(old.get('cor') or 0),   # 白无常 brought it back 25 s on)

                     'call me->set("combat_exp",%d)' % int(old.get('exp') or 0),
                     'call me->add_temp("apply/dodge",-1000)', 'unset combat'):
            X.ask(p, call, 0.2, 1.0)
        X.ask(p, 'goto /d/snow/temple', 0.5, 2.5)
    t = X.ANSI.sub('', X.ask(p, 'update ' + ROOMS['hall'], 0.5, 3.0))     # wound and powered: made anew
    keep = [x for x in lines if 'AP' in x or '运起' in x or '破绽' in x or '失误' in x or '不能' in x or '无法' in x]
    return ' | '.join(keep)[:900] + ' || ' + ' '.join(t.split())[-40:]


def room_holds(X, p, target, title, force=False):
    """What of HOLDERS stands in the room `target`: the helper goes in, `look`s, and goes home.  The room not
    read (its title missing): what users_in says, so that nothing is made anew on a reading that failed.
    `force`: a corpse or a skeleton does not count - only what lives does (its line named with 试剑 counts
    then: a fresh corpse is "试剑己的尸体")."""
    X.ask(p, 'goto ' + target, 0.5, 2.5)
    try:
        t = X.ANSI.sub('', X.ask(p, 'look', 0.3, 2.0))
    finally:
        X.ask(p, 'goto /d/snow/temple', 0.5, 2.5)
    found = [h for h in HOLDERS if any(h in l and not (force and ('尸体' in l or '骸骨' in l)) for l in t.split('\n'))]
    if title not in t:
        found += users_in(X, p, REFRESHER, target)
    return found


def do_refresh(X, p, req, cid, probe_him=True):
    """One request: the room made anew, nobody (and no corpse) in it; for the hall then what he is (probe_him)."""
    room = req.get('room')
    if room == 'me':                                 # what the helper reads of a lab character where it stands
        return dict(id=req.get('id'), room=room, at=time.time(), ok=True, text='',
                    probe=probe(X, p, req.get('who') or '', OUR_PROBE))
    if room == 'busy':                              # what the helper reads of a lab character WHILE its bout is on
        return dict(id=req.get('id'), room=room, at=time.time(), ok=True, text='',
                    probe=probe(X, p, req.get('who') or '', BUSY_PROBE))
    if room == 'fight':                              # the diagnostic above
        return dict(id=req.get('id'), room=room, at=time.time(), ok=True, text=fight_probe(X, p, req.get('who') or ''))
    if room == 'hisbusy':                            # the diagnostic of his busy heartbeats (his_busy_probe)
        d = dict(id=req.get('id'), room=room, at=time.time(), ok=False, text='')
        inside = room_holds(X, p, ROOMS['hall'], TITLES['hall'])
        if inside:
            d['text'] = 'in the room: %s' % ', '.join(sorted(set(inside)))
            return d
        d['text'] = his_busy_probe(X, p)
        d['ok'] = 'AP' in d['text']
        return d
    target = ROOMS.get(room)
    d = dict(id=req.get('id'), room=room, at=time.time(), ok=False, text='no such room')
    if not target:
        return d
    inside = room_holds(X, p, target, TITLES[room], bool(req.get('force')))   # answered at once: who wants the room asks again (2026-12-10
    if inside:                                        # 21:15: waiting for a body to leave held the helper four minutes)
        d['text'] = 'in the room: %s' % ', '.join(sorted(set(inside)))
        return d
    t = X.ANSI.sub('', X.ask(p, 'update ' + target, 0.5, 3.0))
    d['ok'] = '成功' in t and '发生错误' not in t
    d['text'] = ' '.join(t.split())[-300:]
    if d['ok'] and room == 'hall' and probe_him:   # what he is was found the same every time (4010 ..):
        try:                                           # read again in one of ten, that it stays so
            d['probe'] = probe_champion(X, p)
        except Exception as e:
            d['probe'] = {'error': repr(e)}
    return d


KEEP_AT_HOME = (('战靴', 'boots', 6), ('战盔', 'armor', 6), ('牛皮盾', 'shield', 1), ('竹剑', 'sword', 1), ('匕首', 'dagger', 0),
                ('酒袋', 'wineskin', 0), ('包子', 'dumpling', 3))   # what a login may take up (tx_run.gear_up: get <id>);
# six sets of armor: one for each lab character, that none has to buy its own again (a helmet is 42000 of the
# 100000 a lab character can carry - two at most are taken up - and the junk is small: the first helmet is always had)


def clean_home(X, p):
    """The helper, a wizard, destroys what lies at home (its startroom, 城隍庙) beyond KEEP_AT_HOME, and says what.
    Why (2026-12-10 22:20): every session of a lab character begins with the save of `make` put back - a dagger,
    a water bag, three buns - and what the last one dropped lies there still; gear_up takes up to six of each, and
    by 22:10 six swords, six daggers, six water bags and nine buns were taken up by every login: 94 percent of what
    a lab character can carry.  Nothing of 顾星尘's is ever in this room (his home is 淳风武馆大厅).  Only what
    the room lists is counted; `dest <id>` takes the first of that id in the helper's own inventory (it carries
    nothing), then in the room.  None when the room was not read; an exception is left to the caller."""
    t = X.ANSI.sub('', X.ask(p, 'look', 0.3, 2.0))
    if '▲ 城隍庙' not in t:
        return None
    items = [l.strip() for l in t.rsplit('▲ 城隍庙', 1)[1].split('\n')
             if re.match(r'^\s*\S+\([A-Za-z ]+\)\s*$', l)]    # the client strips the lines of their indentation
    gone = {}
    for key, cmd, keep in KEEP_AT_HOME:
        for _ in range(max(0, sum(key in l for l in items) - keep)):
            r = X.ANSI.sub('', X.ask(p, 'dest ' + cmd, 0.3, 1.0))
            if 'Ok' not in r:
                X.log('refresh: clean_home: dest %s -> %r' % (cmd, ' '.join(r.split())[-60:]))
                break
            gone[key] = gone.get(key, 0) + 1
    return gone


def _remove(path):
    """A request file of REFRESH_DIR, gone if it is gone already."""
    try:
        os.remove(path)
    except FileNotFoundError:
        pass


def serve_refresh(X, p, cid, until):
    """The helper at work: every file in REFRESH_DIR that is not an answer yet is a request, the oldest first;
    it is answered (the same name and ".done") and removed.  `hp` every five minutes against the idle timeout
    (IDLE_TIMEOUT 1200, include/user.h); what lies at home is made small again every five minutes (clean_home)."""
    t_hp, t_clean, served = 0.0, time.time() + 300, 0
    while time.time() < until and not X.stopped() and p.alive():
        if time.time() >= t_clean:
            t_clean = time.time() + 300
            try:
                gone = clean_home(X, p)
                if gone:
                    X.log('refresh: destroyed at home: %s' % gone)
            except Exception as e:
                X.log('refresh: clean_home failed: %r' % (e,))
        for name in sorted(os.listdir(REFRESH_DIR)):
            if not re.fullmatch(r'\d+\.\d+-\d+', name):        # an answer, or a request still being written
                if name.endswith('.done') and time.time() - os.path.getmtime(os.path.join(REFRESH_DIR, name)) > 600:
                    try:                                           # an answer nobody waits for any more (given up after 360 s)
                        os.remove(os.path.join(REFRESH_DIR, name))
                    except OSError:
                        pass
                continue
            if time.time() - os.path.getmtime(os.path.join(REFRESH_DIR, name)) > 420:   # its sender gave up (360 s):
                _remove(os.path.join(REFRESH_DIR, name))          # not served - it would hold up those that wait
                continue
            req = _read_json(os.path.join(REFRESH_DIR, name))
            if not req:
                continue
            served += 1
            d = do_refresh(X, p, req, cid, probe_him=served <= 3 or served % 10 == 0)
            _write_json(os.path.join(REFRESH_DIR, name + '.done'), d)
            # its sender may have taken the request back while it was served (it gave up: STOP, or 360 s) - 2026-12-11
            # 08:53 the whole service crashed on that (FileNotFoundError, after 42 requests)
            _remove(os.path.join(REFRESH_DIR, name))
            X.log('refresh #%d: %s %s %s%s' % (served, d['room'], 'made anew' if d['ok'] else 'NOT made anew',
                                               d['text'][-120:], ('  read: %s' % d['probe']) if d.get('probe') else ''))
        if time.time() >= t_hp:
            X.hp(p)
            t_hp = time.time() + 5 * 60
        time.sleep(0.25)
    X.log('refresh: %d requests served' % served)


# ---- the hall, shared by the lab characters -----------------------------------------------------------
# HALL_LOCK holds one line of JSON, read and written under an flock on the file:  last - when the last bout of the
# round ended (the salvage walk of a death counts too); closed_until - when his power-up of the last bout is over;
# fresh - whether the hall was made anew before this round; his_force - his inner strength for the next bout.

def _read(fh):
    fh.seek(0)
    try:
        return json.loads(fh.read() or '{}')
    except ValueError:
        return {}


def _write(fh, d):
    fh.seek(0)
    fh.truncate()
    fh.write(json.dumps(d))
    fh.flush()


def hall_peek():
    """The hall's record without waiting: None while a bout is on."""
    import fcntl
    fh = open(HALL_LOCK, 'a+')
    try:
        fcntl.flock(fh, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    d = _read(fh)
    fcntl.flock(fh, fcntl.LOCK_UN)
    fh.close()
    return d


def round_open(d, now=None):
    """'new': no bout long enough for the hall to have been made anew (made_anew_at) - a round begins; 'open': a bout
    of a round is on or was on just now, and his power-up is over; None: wait at home (the hall has to stay empty
    for him to be made anew)."""
    now = time.time() if now is None else now
    if d is None:
        return 'open'
    since = now - d.get('last', 0)
    if now >= made_anew_at(d.get('last', 0)):
        return 'new'
    if since <= ROUND_WINDOW and now >= d.get('closed_until', 0):
        return 'open'
    return None


def hall_take(until, stopped, idle=None):
    """The hall for one bout - the lock file, locked: waited for until no other lab character holds it and
    his power-up of the bout before is over (POWERED_FOR heartbeats: of the rounds; the hall is made anew
    before every bout now).  `idle`: called once a minute while it waits (a reading against the idle timeout).
    The handle, for hall_write and hall_release; None when the time ran out or STOP was written."""
    import fcntl
    fh = open(HALL_LOCK, 'a+')
    t_idle = time.time() + 60
    while True:
        if stopped() or time.time() >= until:
            fh.close()
            return None
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:                              # another lab character's bout is on
            if idle is not None and time.time() >= t_idle:
                idle()
                t_idle = time.time() + 60
            time.sleep(1.0)
            continue
        d = _read(fh)                                # read under the lock only
        if d.get('closed_until', 0) <= time.time():
            return fh
        fcntl.flock(fh, fcntl.LOCK_UN)
        time.sleep(min(5.0, max(1.0, d['closed_until'] - time.time())))


def hall_write(fh, **kw):
    d = _read(fh)
    d.update(kw)
    _write(fh, d)
    return d


def hall_release(fh):
    import fcntl
    fcntl.flock(fh, fcntl.LOCK_UN)
    fh.close()


def hall_touch(seconds=120):
    """The hall was visited outside a bout (the salvage walk of a death): the round is counted from here."""
    fh = hall_take(time.time() + seconds, lambda: False)
    if fh is not None:
        hall_write(fh, last=time.time())
        hall_release(fh)
        return True
    return False


def marker_coins(text):
    """The coins lying in the hall, counted in a `look` made there - what follows the room's title the last
    time it is in the text (the answer of a command may hold what a command before it answered late, an
    inventory with coins of its own).  None when the listing is not in the text."""
    if '▲ ' + DUEL_HALL not in text:
        return None
    return len(re.findall(r'(?m)^\s*[一二三四五六七八九十百零两]+文钱\(Coin\)\s*$', text.rsplit('▲ ' + DUEL_HALL, 1)[1]))


def undouble(lines):
    """The lines of a bout without their doubles.  tx_duel.bout takes the answer of `fight` from ask(), which
    gives it twice over: what the command returned, and then the same lines again out of the event log (the
    caller is to look at them there) - so the lines of a bout begin with a block and its copy, and counts()
    counts that block twice (seen 2026-12-10 18:46: the greeting twice).  The copy is left off here; the
    bout files keep what bout() saw."""
    s = [x for x in lines if x.strip()]
    for k in range(1, len(s) // 2 + 1):
        if s[:k] == s[k:2 * k]:
            return s[k:]
    return s


def armor_worn(X, p):
    """apply/armor as the bot reckons it: 1 and the points of what is worn (X.WORN)."""
    have = X.carried(p).splitlines()
    return 1 + sum(pts for name, pts in X.WORN if any(
        name in l and l.strip().startswith('□') for l in have))


def leave_spares(X, p):
    """After gear_up (it takes everything that lies at home): one sword, one pair of boots and one helmet are
    kept, the rest lies at home again for whoever logs in next without.  The pieces are taken off before any is
    dropped and put on again: `drop armor` dropped the one that was worn (2026-12-10 21:02 - 21:41: by the helper's
    reading of our dodge 20 bouts went in boots alone, with the helmet alone, or bare of both)."""
    have = X.carried(p).splitlines()
    for key, cmd in (('战靴', 'boots'), ('战盔', 'armor')):
        k = sum(key in l for l in have)
        if k > 1:
            X.ask(p, 'remove ' + cmd, 0.3, 1.2)
            for _ in range(k - 1):
                X.ask(p, 'drop ' + cmd, 0.3, 1.2)
            X.ask(p, 'wear ' + cmd, 0.3, 1.2)
    k = sum('竹剑' in l for l in have)                  # none is wielded at the start of a session
    for _ in range(max(0, k - 1)):
        X.ask(p, 'drop sword', 0.3, 1.2)


def corpse_cleared(X, p):
    """After after_death() took what the corpse held: the hall is made anew at once over the empty corpse, that
    the others do not wait the five minutes it lies there (2026-12-10 22:52: one death cost the hall five
    minutes).  Asked from home - the body must not be in the room - and only when the gear is back: the helper
    does not make a room anew over a corpse otherwise, there being what the dead one is coming back for."""
    if p.room() != LAB_HOME or X.R.get('armor', 1) < X.PREY_ARMOR:
        X.log('lab: the corpse stays in the hall (in %s, armor %r) - the helper waits for it to go' % (p.room(), X.R.get('armor')))
        return
    d = request_refresh('hall', time.time() + 60, X.stopped, force=True)
    X.log('lab: the hall made anew over the emptied corpse: %s' % ('yes' if d and d.get('ok') else 'no (%s)' % (
        (d or {}).get('text', 'no answer')[-80:])))


def come_round(X, p, until):
    """A body knocked out comes round by itself (feature/damage.c unconcious: revive is called 30 - 112 s on):
    waited for; the effective kee then, or None when it did not.  A session must not end over a body that is down
    in the hall: it could not quit, and with its connection gone users() does not list it, so the next `update` of
    the room put it into the VOID (2026-12-10 21:32 试剑己, 21:41 试剑甲 - the next session found it in 最後乐园)."""
    while time.time() < until and not X.stopped():
        try:
            st = X.hp(p)
        except Exception:
            st = {}
        if 'kee' in st and st['kee'][0] > 0:
            return st['kee'][1]
        time.sleep(5)
    return None


def wait_whole_home(X, p, until, c):
    """tx_duel.wait_whole outside the hall: kee, sen and gin full and the wound healed to duel_eff_min percent
    (hp every 5 s; an unconscious body revives by itself); water and food as the loop keeps them (tx_run.upkeep,
    back home).  The figures, or None when the time ran out."""
    while time.time() < until and not X.stopped():
        st = X.hp(p)
        if 'kee' not in st:
            time.sleep(6)
            continue
        if st['kee'][0] > 0 and st['kee'][3] >= c['duel_eff_min'] and st['kee'][2] >= 97 \
                and st['sen'][2] >= 97 and st['gin'][2] >= 97:
            return st
        if st.get('water') and (st['water'][0] < 60 or (st.get('food') or (999,))[0] < 60):
            st = X.upkeep(p, st, c, X.HALL)
        time.sleep(5)
    return None


def leave_hall(X, T, p):
    """Out of the hall, home - bare-handed for the way.  False when the body would not come (it wakes by itself:
    the next session finds it, gear_up fetches what it dropped at the quit).  Four tries: the lab ends the
    session when the body is down instead of waiting for it (2026-12-10 20:57: forty tries cost seven minutes
    a wound)."""
    for _ in range(4):
        T.bare_stance(p)
        if X.go_to(p, LAB_HOME):
            return True
        time.sleep(10)
    return False


# ---- the commands ------------------------------------------------------------------------------------

def cmd_new(cid, name, pw):
    from login import enter
    os.makedirs(lab_dir(cid), exist_ok=True)
    assert not os.path.exists(login_file(cid)), 'the character exists already'
    c = enter(cid, pw, newname=name, logfile=os.path.join(lab_dir(cid), 'create-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S')))
    c.send('score')
    t = c.drain(quiet=1.0, max_wait=4)
    c.send('quit')
    t += c.drain(quiet=1.5, max_wait=4)
    c.close()
    print(t[-1500:])
    acc = accounts()
    acc.setdefault(cid, dict(password=pw, name=name))
    save_accounts(acc)
    print('user file: %s (%d bytes); login file: %s' % (user_file(cid), os.path.getsize(user_file(cid)),
                                                       os.path.getsize(login_file(cid))))


def cmd_make(cid, profile, dry):
    acc = accounts()
    assert cid in acc, 'new first'
    prof = PROFILES[profile]
    src, template = template_text()
    new = build(template, cid, acc[cid]['name'], prof)
    fig = figure(new)
    print('template %s\nprofile %s: %s' % (os.path.basename(src), profile, prof['note']))
    print(json.dumps(fig, ensure_ascii=False))
    t_fig = figure(template)
    # a subset, written as one (2026-12-11 09:15: `<=` on two lists is a lexicographic comparison - it passed while
    # 顾星尘's dodge differed from the profile's 52, and failed the morning it had reached it)
    assert not [k for k in fig if fig[k] != t_fig[k] and k not in (
        'id', 'name', 'exp', 'sword', 'fonxansword', 'parry', 'dodge', 'force', 'fonxanforce', 'max_force', 'startroom',
        'autoload')], 'more changed than meant to: %s' % [k for k in fig if fig[k] != t_fig[k]]
    if dry:
        old = io.open(user_file(cid), encoding='utf-8').read() if os.path.exists(user_file(cid)) else ''
        import difflib
        for a, b in zip(old.split('\n'), new.split('\n')):
            if a != b:
                sys.stdout.writelines(difflib.unified_diff([a + '\n'], [b + '\n'], 'now', 'new', n=0))
        return
    assert os.path.exists(login_file(cid)), 'the character does not exist'
    if os.path.exists(user_file(cid)):
        shutil.copyfile(user_file(cid), os.path.join(lab_dir(cid), cid + '.before-make-%s.o' % time.strftime('%Y%m%d-%H%M%S')))
    with io.open(user_file(cid), 'w', encoding='utf-8') as fh:
        fh.write(new)
    with io.open(pristine(cid), 'w', encoding='utf-8') as fh:
        fh.write(new)
    print('written %s and %s' % (user_file(cid), pristine(cid)))


def cmd_show(cid):
    path = user_file(cid)
    if not os.path.exists(path):
        print('no such character')
        return
    text = io.open(path, encoding='utf-8').read()
    print(json.dumps(figure(text), ensure_ascii=False))
    print(sections(text)['dbase'][:2000])


def cmd_restore(cid):
    assert os.path.exists(pristine(cid)), 'make first'
    shutil.copyfile(pristine(cid), user_file(cid))
    print('restored %s' % user_file(cid))


def cmd_run(cid, bouts, minutes, mode='run', dry=False, after=False, wounded_stop=False, shield=False):
    """One session of the lab character: what main() does at the start of a session of 顾星尘 (overrides,
    the state, the robot check, the login), then gear_up and the armor; mode 'visit': the real
    tx_duel.visit() from its model line to its STOP file; mode 'run': the bouts of visit() in a loop
    that goes on after a win - the figures of the model, bout after bout, the hall made anew before each
    (request_refresh).  `wounded_stop`: the session ends as soon as the character is wounded or dead - the
    next begins with the save of `make` put back, whole.  `shield`: the REAL shield_trip of tx_run.py (patch_shield1,
    2026-12-11) - the shield on before the first bout (the first test of 08:39 - 08:55 ran the lab's own buy_shield)."""
    acc = accounts()[cid]
    txlib, tx_boot, T, X, D = bind(cid, acc['password'], acc['name'])
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    assert os.path.exists(pristine(cid)), 'make first'
    # one connection to a character: a session that is still on keeps its pid here
    lock = lock_file(cid)
    if os.path.exists(lock):                      # one connection to a character: the session that is on keeps its pid here
        old = io.open(lock).read().strip()
        assert not (old.isdigit() and os.path.exists('/proc/%s' % old)), \
            'a session of %s is still running (pid %s)' % (cid, old)
    with io.open(lock, 'w') as fh:
        fh.write(str(os.getpid()))
    # every session begins with the figures of `make`, whatever the last one made of them (a death: exp -10 %,
    # a level off every skill) or however it ended (killed: a link-dead body saves over the file when it goes)
    if io.open(user_file(cid), encoding='utf-8').read() != io.open(pristine(cid), encoding='utf-8').read():
        shutil.copyfile(pristine(cid), user_file(cid))
        print('%s lab: the save of make put back before the login' % txlib.now())
    if os.path.exists(tx_boot.STOP_FILE):          # left there by a won visit(): this session must not stop at once
        os.remove(tx_boot.STOP_FILE)
    tx_boot.overrides()
    T.load_state()
    X.load_state()
    T.lesson_plan = X.next_lesson                # as main() does
    for k in ('stance', 'sword_mapped', 'parry_mapped', 'fist_mapped', 'force_map'):
        T.S[k] = None
    X.HALL = LAB_HOME                              # where this character goes home to and quits
    import bot
    bot.Player.cmd0 = X.cmd0
    p = X.Player2()
    p.pt, p.plan = None, None
    os.makedirs(txlib.MYLOG, exist_ok=True)
    p.session_log = os.path.join(txlib.MYLOG, 'session-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = X.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out = ['记录：比武实验室——用完即弃的角色 %s，和顾星尘同一套比武代码' % acc['name'], '记录时间：%s' % txlib.now(), '']
    counts = collections.Counter()
    n = died = deaths = 0
    pending = False                                # a death whose after_death() is still to run when the loop is left
    enable_seen = False                            # the arts were read mapped anew after a death
    hall = None                                   # the hall's lock while this character holds it (freed in the end)

    def free_hall():                               # let go as soon as nothing of ours needs the lock: what still lies
        nonlocal hall                              # there - a body that is down, a corpse - the helper reads (room_holds)
        if hall is not None:
            hall_write(hall, last=time.time())
            hall_release(hall)
            hall = None

    code = 0
    c = X.cfg()
    try:
        p.cmd('set wimpy %d' % c['wimpy'], 2.0)
        X.tx_boot.fetch_bamboo = lambda _p: False    # the storage room is come to by fetch_sword alone (see there)
        X.gear_up(p, c)
        leave_spares(X, p)                            # one sword, one pair of boots, one helmet: the rest lies here again
        if not any('剑' in l for l in X.carried(p).splitlines()):   # no sword lies here: the room's one, in its turn
            X.go_to(p, LAB_HOME)
            if not fetch_sword(X, p, time.time() + 6 * 3600, X.stopped):
                raise SystemExit(3)                         # the helper's fault, not this session's: the next asks again
        X.read_force_map(p)
        st = T.sync(p)
        sk = X.skills(p)
        X.read_score(p)
        if armor_worn(X, p) < X.PREY_ARMOR:
            r = X.armor_trip(p, sk, st, c, out, time.time() + 1800)
            X.log('lab: armor trip %r; armor %d' % (r, armor_worn(X, p)))
            st = T.sync(p)
            sk = X.skills(p)
        X.R['armor'] = armor_worn(X, p)
        if mode == 'route':                           # (2026-12-11 09:40) 顾星尘's own way, with the REAL shield_trip: no
            X.ask(p, 'remove shield', 0.3, 1.0)       # shield on (one may lie at home), no coins (the bank is gone to,
            X.ask(p, 'drop shield', 0.3, 1.0)         # as with his 12 coins) - from his hall and back to it
            X.ask(p, 'drop coin', 0.3, 1.0)
            X.HALL = '淳风武馆大厅'
            t0 = time.time()
            r = X.shield_trip(p, sk, st, c, out, time.time() + 1200)
            X.log('lab: route test: shield_trip %r in %.1f min; in %s; armor %r; money %s' % (
                r, (time.time() - t0) / 60.0, p.room(), armor_worn(X, p), X.money(p)))
            X.HALL = LAB_HOME
            X.go_to(p, LAB_HOME, allow=X.GATES)
            X.log('lab: route test over: in %s' % p.room())
            raise SystemExit(0)
        if shield:                                    # (2026-12-11 09:10) the REAL shield_trip of tx_run.py (patch_shield1);
            r = X.shield_trip(p, sk, st, c, out, time.time() + 1200)   # what lay at home gear_up took up and put on
            X.R['armor'] = armor_worn(X, p)
            X.log('lab: shield trip %r; armor %r; in %s' % (r, X.R['armor'], p.room()))
            st = T.sync(p)
            sk = X.skills(p)
        st = T.sync(p)
        X.log('lab: at the start ' + X.duel_model_line(sk, st, c))
        if mode == 'visit':
            try:                                   # the real thing: model line, wimpy, walk, bouts, STOP file, after_death
                r = D.visit(p, sk, st, c, out, dry=dry)   # visit() runs after_death() itself on 'died'
            except X.Dead:                         # raised through visit(): the ghost must not be left unattended
                r, pending = 'died', True
            died = 1 if str(r).startswith('died') else 0
            counts['killed'] += died
            X.log('lab: visit -> %r' % (r,))
            if not dry:
                hall_touch(7200)                     # visit() may have stood in the hall for long: the rounds wait from here
        elif mode == 'parrytest':                  # a diagnostic (2026-12-10 20:50): the helper attacks this character
            t_end = time.time() + 900              # where it stands for a bout, and the game prints its numbers
            st = wait_whole_home(X, p, t_end, c)
            hall = hall_take(t_end, X.stopped, idle=lambda: X.hp(p))
            r = request_refresh('hall', t_end, X.stopped)
            if st is None or hall is None or r is None or not r.get('ok'):
                X.log('lab: parry test - the hall was not to be had: %r' % (r.get('text') if r else 'no answer'))
            else:
                T.bare_stance(p)
                if not X.go_to(p, DUEL_HALL) or not T.sword_stance(p, sk, force=True) \
                        or D.HIM not in X.ask(p, 'look', 0.3, 2.0):
                    X.log('lab: parry test - the hall is not reached as it is before a bout')
                else:
                    token = '%.6f-%d' % (time.time(), os.getpid())
                    _write_json(os.path.join(REFRESH_DIR, token), dict(id=token, room='fight', at=time.time(), who=cid))
                    time.sleep(5.0)                 # the helper comes, prepares, and asks for the fight
                    mine = X.ANSI.sub('', X.ask(p, 'fight ' + REFRESHER, 0.5, 8.0))   # a player takes a fight by answering it
                    X.ask(p, 'surrender', 0.5, 2.0)
                    r, t_stop = None, time.time() + 60
                    while r is None and time.time() < t_stop:
                        r = _read_json(os.path.join(REFRESH_DIR, token + '.done'))
                        time.sleep(0.2)
                    his = (r or {}).get('text', 'no answer')
                    if r:
                        os.remove(os.path.join(REFRESH_DIR, token + '.done'))
                    with open(os.path.join(txlib.MYLOG, 'parrytest-%s.txt' % time.strftime('%Y%m%d-%H%M%S')),
                              'w', encoding='utf-8') as fh:
                        fh.write('the helper attacked %s; its view:\n%s\n\nour view:\n%s\n' % (cid, his, mine))
                    X.log('lab: parry test - the helper: %s' % ' | '.join(x.strip() for x in his.split('\n') if 'AP' in x)[:600])
                if not leave_hall(X, T, p):
                    X.log('lab: parry test - cannot leave the hall')
            if hall is not None:
                hall_write(hall, last=time.time())
                hall_release(hall)
                hall = None
        else:
            t_end = time.time() + minutes * 60
            armor = ''                                    # apply/armor as the helper reads it before the first bout
            wounds = open(os.path.join(txlib.MYLOG, 'bouts.tsv'), 'a', encoding='utf-8')   # every bout: a line
            try:
                while n < bouts and time.time() < t_end and not X.stopped():
                    t_w = time.time()
                    st = wait_whole_home(X, p, t_end, c)     # whole; the bouts follow as fast as the hall is free
                    if st is None:
                        X.log('lab: not whole within the time')
                        break
                    # the hall for this bout alone: held from before it is made anew until the character is out of it
                    hall = hall_take(t_end, X.stopped, idle=lambda: X.hp(p))
                    if hall is None:
                        X.log('lab: the hall was not to be had within the time')
                        break
                    for _ in range(72):                      # somebody, or a corpse, in the hall: asked again, five seconds
                                                            # on - a corpse lies five minutes, then what it held is loose
                        r = request_refresh('hall', min(t_end, time.time() + 360), X.stopped)
                        if r is None or r.get('ok') or X.stopped() or time.time() >= t_end:
                            break
                        time.sleep(5)
                    if r is None:                            # no helper: the next session asks again (rc 3: the wrapper
                        X.log('lab: the helper did not answer - the session ends')   # goes on, and a helper started
                        time.sleep(30)                       # later is found without a relaunch, 2026-12-10 21:15)
                        raise SystemExit(3)
                    if not r.get('ok'):                      # the hall is not to be had: this session ends, the next asks
                        X.log('lab: the hall was not made anew: %r' % r.get('text'))
                        break
                    probe = r.get('probe') or {}
                    his = int(probe.get('force') or 4000)    # what the helper read of him, made anew, before we came
                    X.log('lab: the hall was made anew (%.1f s); he: %s' % (
                        time.time() - t_w, ' '.join('%s %s' % (k, probe.get(k, '?')) for k in (
                            'force', 'powerup', 'attack', 'defense', 'blade', 'dodge', 'parry', 'bellicosity', 'cor', 'exp', 'kee'))
                        if probe else 'not read this time (the helper reads him in one of ten; 4000 when he is made anew)'))
                    t_decide = time.time()
                    p.cmd('set wimpy 0', 2.0)          # as visit(): a blow ends the bout anyway
                    T.bare_stance(p)                   # the way in without a weapon in hand
                    if not X.go_to(p, DUEL_HALL):
                        X.log('lab: cannot reach %s (in %s)' % (DUEL_HALL, p.room()))
                        raise SystemExit(2)
                    if not T.sword_stance(p, sk, force=True):
                        X.log('lab: the sword art cannot be readied in the hall')
                        raise SystemExit(2)
                    if deaths and not enable_seen:  # skill_death_penalty clears every mapping: are the arts mapped anew?
                        enable_seen = (deaths, True)
                        X.log('lab: enable after the death: %s' % ' | '.join(
                            l.strip() for l in X.ANSI.sub('', X.ask(p, 'enable', 0.3, 1.5)).splitlines() if '：' in l))
                    if D.HIM not in X.ask(p, 'look', 0.3, 2.0):
                        X.log('lab: %s is not in the hall' % D.HIM)
                        raise SystemExit(2)
                    if n == 0:                             # once a session: what the helper reads of us before the first bout
                        r = request_refresh('me', min(t_end, time.time() + 90), X.stopped, who=cid)
                        X.log('lab: read of me before the bout: %s' % ((r or {}).get('probe') or 'no answer'))
                        armor = ((r or {}).get('probe') or {}).get('armor')
                        if armor is None or int(armor) < X.PREY_ARMOR:   # a bout without the armor on is not the bout the
                            X.log('lab: apply/armor is %r, not the %d 顾星尘 will have on - no bout; the session ends' % (
                                armor, X.PREY_ARMOR))
                            raise SystemExit(3)             # character being trained fights: none is counted; the
                                                            # next session gears up again (rc 3: the wrapper goes on)
                    X.DIED_IN[0] = (DUEL_HALL, X.carried(p))
                    lines = []
                    t0 = time.time()
                    during = []                                # what the helper reads of us while the bout is on:
                    def _sample():                             # busy (is_busy(): a busy body's dodge and parry
                        while time.time() - t0 < 4.0:         # count a third) and the parry level, again and again
                            time.sleep(0.3)
                            r = request_refresh('busy', time.time() + 8, lambda: False, who=cid)
                            during.append((round(time.time() - t0, 1), (r or {}).get('probe')))
                    sampler = threading.Thread(target=_sample, daemon=True)
                    sampler.start()
                    try:
                        outcome = D.bout(p, lines)
                    except X.Dead:
                        outcome = 'killed'
                    sampler.join(6.0)
                    if during:
                        X.log('lab: read of us while the bout was on: %s' % during)
                    powered = D.powered_up(lines)     # he stays powered for POWERED_FOR heartbeats after his line
                    mine, mine_w, hisn, pw = D.counts(undouble(lines))   # bout()'s first lines come twice over
                    t_bout = time.time()
                    n += 1
                    if outcome == 'killed':
                        died += 1
                        time.sleep(3)
                        lines += X.EV.drain(0.5, 3.0)
                    D.keep(out, n, outcome, st, lines)
                    eff_after = None
                    if outcome == 'killed':
                        txlib.write_record('D-阵亡-第%02d场.txt' % died, ['第 %d 场被於兰天武击中，角色死亡。%s' % (n, txlib.now()), '',
                                                                         '游戏输出见 duel/ 目录。'])
                        counts['killed'] += 1
                        X.log('lab: killed in bout %d - %s' % (n, dict(counts)))
                    else:
                        counts[outcome] += 1
                        try:                           # the wound the bout left (effective kee before -> after); None:
                            eff_after = txlib.hp(p)['kee'][1]   # not to be read (knocked out: certainly wounded)
                        except Exception as e:
                            X.log('lab: hp after the bout unreadable (%r)' % (e,))
                    wounds.write('\t'.join(str(x) for x in (
                        txlib.now(), n, outcome, 1 if powered else 0, st['exp'][0], st['kee'][1], eff_after if eff_after is not None else '',
                        mine, mine_w, hisn, pw, '%.1f' % (t_bout - t0), '%.1f' % (t0 - t_w), 1, his, 'refresh', deaths,
                        armor)) + '\n')                     # (2026-12-10 21:50) apply/armor read before the first bout
                    wounds.flush()
                    X.log('lab: bout %d %s%s (the hall made anew, his inner strength %d): %.1f s in the bout, %.1f s waiting '
                          'for it; effective kee %d -> %s - %s' % (
                              n, outcome, ' (in his power-up)' if powered else '', his, t_bout - t0, t0 - t_w,
                              st['kee'][1], eff_after, dict(counts)))
                    if outcome == 'killed':
                        if not after:
                            pending = True
                            break                     # after_death() at the end of the session, the hall still ours
                        # on, as tx_run.duel() and the loop go on after a death: the gear back, the arts mapped anew
                        free_hall()                           # the corpse lies there: the helper reads the room
                        X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; '
                              'it is %s' % acc['name'])
                        X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
                        deaths += 1
                        corpse_cleared(X, p)
                        if wounded_stop:
                            X.log('lab: dead - the session ends here')
                            break
                        sk = X.skills(p)
                        X.read_force_map(p)
                        continue
                    if eff_after is None:                    # the body is down (unconscious: nothing is answered): it
                        X.log('lab: the body is down - waiting for it to come round (30 - 112 s, feature/damage.c)')
                        free_hall()                           # the helper reads the room before `update`: the body is safe
                        eff_after = come_round(X, p, time.time() + 240)
                        if eff_after is None:                # ... did not in four minutes: the session ends where it is
                            X.log('lab: the body did not come round in four minutes - the session ends here')
                            break
                    if not leave_hall(X, T, p):
                        X.log('lab: cannot leave the hall - the session ends here')
                        break                         # the hall stays ours to the end of the session: freed there
                    free_hall()
                    if wounded_stop and outcome == 'hit' and (eff_after is None or eff_after < st['kee'][1]):
                        X.log('lab: wounded - the session ends here (the next one begins whole, from the save of make)')
                        break
            finally:
                p.cmd('set wimpy %d' % c['wimpy'], 2.0)
                wounds.close()
        code = 3 if pending else 0
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 2
    except Exception:
        import traceback
        X.log('LAB CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        X.log('lab: %d bouts, %s' % (n, dict(counts)))
        X.event('lab', '%d bouts: %s' % (n, dict(counts)))
        free_hall()                             # before the wait for the ghost: the helper reads the room
        if pending:
            X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; it is %s'
                  % acc['name'])
            try:
                X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
                corpse_cleared(X, p)
            except Exception:
                import traceback
                X.log('LAB after death: ' + traceback.format_exc().replace('\n', ' | '))
                code = 2
            hall_touch()                              # the salvage walk was a visit: the round is counted from it
        try:                                       # what the bouts made of the figures (combatd.c (7): exp by ones)
            X.log('lab: at the end ' + X.duel_model_line(X.skills(p), txlib.hp(p), c))
        except Exception as e:
            X.log('lab: the figures at the end are unreadable (%r)' % (e,))
        try:
            X.end_session(p, out)
        except Exception:
            import traceback
            X.log('LAB end_session: ' + traceback.format_exc().replace('\n', ' | '))
            try:
                p.c.close()
            except Exception:
                pass
        txlib.write_record('R-实验室.txt', out)
        free_hall()
        os.remove(lock)                             # the session is over: the next may begin
    return code


def cmd_refresh(cid, minutes):
    """The helper's session: logs in in 城隍庙 and serves refresh requests (serve_refresh) until STOP or
    `minutes`.  It sends nothing but what the helper functions send: ulist, where <id>, update <one of
    ROOMS>, goto <the hall or the temple>, call <champion or a lab character>->query..., and hp - and for
    the parry test alone (fight_probe, asked by hand): set / unset combat, call me->set("combat_exp", ...),
    fight <that lab character>, surrender."""
    assert cid == REFRESHER, 'the helper is %s, not %s' % (REFRESHER, cid)
    acc = accounts()[cid]
    txlib, tx_boot, T, X, D = bind(cid, acc['password'], acc['name'])
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    lock = lock_file(cid)
    if os.path.exists(lock):                        # one connection to a character
        old = io.open(lock).read().strip()
        assert not (old.isdigit() and os.path.exists('/proc/%s' % old)), \
            'a session of %s is still running (pid %s)' % (cid, old)
    with io.open(lock, 'w') as fh:
        fh.write(str(os.getpid()))
    path = user_file(cid)
    text = io.open(path, encoding='utf-8').read()   # a new character begins in /d/snow/inn (START_ROOM,
    changed = []                                    # include/login.h) - on 顾星尘's ways; home is 城隍庙.
    if '"startroom":"/d/snow/temple"' not in text:   # A character made by the game's own prompts has no
        text = re.sub(r'"startroom":"[^"]*",?', '', text, count=1)   # startroom at all, and its food and
        text = text.replace('dbase ([', 'dbase (["startroom":"/d/snow/temple",', 1)   # water are 0: a long
        changed.append('the startroom set to /d/snow/temple')       # service would starve (lab characters
    for key in ('food', 'water'):                   # bring 340 of each, as their save says)
        if not re.search(r'"%s":(\d+)' % key, text) or int(re.search(r'"%s":(\d+)' % key, text).group(1)) < 100:
            if re.search(r'"%s":\d+' % key, text):
                text = re.sub(r'"%s":\d+' % key, '"%s":100' % key, text, count=1)
            else:
                text = text.replace('dbase ([', 'dbase (["%s":100,' % key, 1)
            changed.append('%s set to 100' % key)
    assert text.count('dbase ([') == 1
    if changed:
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        print('%s refresh: %s' % (txlib.now(), '; '.join(changed)))
    tx_boot.overrides()
    if os.path.exists(tx_boot.STOP_FILE):          # left there by the service that ended: this one must not stop at once
        os.remove(tx_boot.STOP_FILE)
    T.load_state()
    X.load_state()
    import bot
    bot.Player.cmd0 = X.cmd0
    p = X.Player2()
    p.pt, p.plan = None, None
    os.makedirs(txlib.MYLOG, exist_ok=True)
    p.session_log = os.path.join(txlib.MYLOG, 'session-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = X.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out = ['记录：比武实验室的刷新员 %s（%s）' % (acc['name'], cid), '记录时间：%s' % txlib.now(), '']
    code = 0
    try:
        X.log('refresh: at the service in %s' % (p.room() or '?'))
        if p.room() == X.DEATH_ROOM:                 # a ghost at login (2026-12-10 22:25: the helper, killed by the
            X.log('refresh: a ghost - ghost_home() says %r' % (X.ghost_home(p, out),))   # diagnostic at 22:07, stayed one:
        try:                                         # wgargoyle.c passes wizards over, and it had left 鬼门关 by goto)
            X.log('refresh: destroyed at home: %s' % (clean_home(X, p),))
        except Exception as e:
            X.log('refresh: clean_home at the service: %r' % (e,))
        serve_refresh(X, p, cid, time.time() + minutes * 60)
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 2
    except Exception:
        import traceback
        X.log('REFRESH CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        X.log('refresh: the service ends')
        try:
            p.cmd('quit', 3.0)
            time.sleep(1.0)
        except Exception:
            pass
        try:
            p.c.close()
        except Exception:
            pass
        txlib.write_record('R-刷新员.txt', out)
        os.remove(lock)
    return code


def bout_rows():
    """Every bout of every lab character, from its bouts.tsv, in the order of time."""
    rows = []
    for path in sorted(glob.glob(os.path.join(LAB, '*', 'bouts.tsv'))):
        for line in io.open(path, encoding='utf-8'):
            f = line.rstrip('\n').split('\t')
            if len(f) < 15:                           # a line of before the rounds
                continue
            rows.append(dict(t=f[0], cid=os.path.basename(os.path.dirname(path)), n=int(f[1]), outcome=f[2],
                             powered=f[3] == '1', exp=int(f[4]), eff=int(f[5]), eff_after=int(f[6]) if f[6].isdigit() else None,
                             mine=int(f[7]), mine_w=int(f[8]), hisn=int(f[9]), pw=int(f[10]), secs=float(f[11]),
                             waited=float(f[12]), fresh=f[13] == '1', his_force=int(f[14]), why=f[15] if len(f) > 15 else '?',
                             deaths=int(f[16]) if len(f) > 16 and f[16].isdigit() else 0))
    return sorted(rows, key=lambda r: r['t'])


FIG_KEYS = ('exp', 'sword', 'fonxansword', 'parry', 'dodge', 'bel', 'max_force')


def wilson(k, n, z=1.96):
    """The 95 % interval of a share k/n (Wilson)."""
    if not n:
        return (0.0, 0.0)
    p, d = k / float(n), 1 + z * z / n
    c = (p + z * z / (2.0 * n)) / d
    h = z * (p * (1 - p) / n + z * z / (4.0 * n * n)) ** 0.5 / d
    return c - h, c + h


def cmd_stats(cid):
    """The bouts that were run (tsv), pooled by the figures of the characters and by whether he was fresh; beside
    them what the model says of the same figures."""
    ids = sorted(accounts()) if cid == 'all' else [cid]
    txlib, X, D, mine = paths(ids[0])
    rows = [r for r in bout_rows() if r['cid'] in ids]
    print('%s: %d bouts, %s .. %s' % (cid, len(rows), rows[0]['t'][5:] if rows else '-', rows[-1]['t'][5:] if rows else '-'))
    figs = {}
    for i in ids:
        try:
            figs[i] = tuple(figure(io.open(pristine(i), encoding='utf-8').read())[k] for k in FIG_KEYS)
        except (OSError, AssertionError):
            figs[i] = None
    groups = collections.OrderedDict()
    for r in rows:
        groups.setdefault((figs.get(r['cid']), 'fresh' if r['fresh'] else 'not fresh', r['deaths'] > 0), []).append(r)
    for (fig, state, after_death), part in groups.items():
        n = len(part)
        if fig and after_death:                    # killer_reward: exp -10 %, no bellicosity; skill_death_penalty: a level each
            fig = (fig[0] * 9 // 10, fig[1] - 1, fig[2] - 1, fig[3] - 1, fig[4], 0, fig[6])
        c = collections.Counter(r['outcome'] for r in part)
        w, d, lost = c['win'], c['killed'], c['hit']
        print('  %s, he %s: %d bouts, his inner strength %d .. %d' % (
            ('experience %d, 剑法 %d, 封山剑法 %d, 招架 %d, 轻功 %d, 杀气 %d, 内力上限 %d' % fig) if fig else 'figures unknown',
            state, n, min(r['his_force'] for r in part), max(r['his_force'] for r in part)))
        if after_death:
            print('    (bouts after a death in the same session: the figures taken as experience x 0.9, 剑法 / 封山剑法 / 招架 -1, 杀气 0)')
        print('    win %4d (%.3f)   lost alive %4d (%.3f)   dead %3d (%.3f)   window %3d (%.3f)   none %d   refused %d' % (
            w, w / n, lost, lost / n, d, d / n, c['window'], c['window'] / n, c['none'], c['refused']))
        wa, wb = wilson(w, n)
        da, db = wilson(d, n)
        print('    95 %% intervals: win %.3f .. %.3f, dead %.3f .. %.3f' % (wa, wb, da, db))
        if fig:
            v = D.verdict(fig[0], fig[1], fig[2], fig[3], dodge=fig[4], bel=fig[5], eff_kee=220 + fig[6] // 4, armor=46,
                          force=fig[6], his_force=round(sum(r['his_force'] for r in part) / n / 100.0) * 100)
            print('    decided: won %d of %d = %.3f   (the model of the same figures: win %.3f, lost alive %.3f, dead %.3f, '
                  'window %.3f, won of the decided %.3f)' % (w, w + d, w / float(w + d) if w + d else 0, v['win'],
                                                             1 - v['win'] - v['dead'] - v['window'], v['dead'], v['window'],
                                                             v['first']))
            # of the bouts in which he powered up: how many did we win in his window (the model: of the windows ...)
        pw = [r for r in part if r['powered']]       # the bouts in which his power-up line came
        if fig:
            print('    his power-up seen in %d bouts: won in %d, lost alive in %d, dead in %d, surrendered in %d' % (
                len(pw), sum(r['outcome'] == 'win' for r in pw), sum(r['outcome'] == 'hit' for r in pw),
                sum(r['outcome'] == 'killed' for r in pw), sum(r['outcome'] == 'window' for r in pw)))
        print('    his power-up in the bout: %d of %d (%.3f); a bout: %.2f strikes of ours, %.2f of his, %.2f power-ups; '
              'a wound after %d of the %d lost-and-alive bouts' % (
                  len(pw), n, len(pw) / n, sum(r['mine'] for r in part) / n, sum(r['hisn'] for r in part) / n,
                  sum(r['pw'] for r in part) / n, sum(r['eff_after'] is not None and r['eff_after'] < r['eff'] for r in part
                                                      if r['outcome'] == 'hit'), lost))
    # the wounds: what a blow of his that we survived took off the effective kee
    wounds = sorted((r['eff'] - r['eff_after'], r['eff']) for r in rows
                    if r['outcome'] == 'hit' and r['eff_after'] is not None and r['fresh'])
    if wounds:
        whole = [w for w, e in wounds if e >= 0.95 * 307]
        print('  wounds survived in fresh rounds, at an effective kee of 95 %% or more: %d; median %d, largest %d; '
              'of %d dead in fresh rounds' % (len(whole), sorted(whole)[len(whole) // 2] if whole else 0,
                                              max(whole) if whole else 0,
                                              sum(r['outcome'] == 'killed' and r['fresh'] for r in rows)))
        print('  (lost, effective kee before): %s' % ', '.join('%d:%d' % (w, e) for w, e in wounds))
    print('  per character: %s' % ', '.join('%s %d' % (i, sum(r['cid'] == i for r in rows)) for i in ids))


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if not argv:
        print(__doc__)
        return 0
    cmd, cid = argv[0], (argv[1] if len(argv) > 1 else '')
    assert cid != 'xingchen', 'never the character that is being trained'
    if cmd == 'stats' and cid == 'all':             # pooled: not the name of a character
        return cmd_stats('all') or 0
    if cmd == 'check':
        txlib, X, D, mine = paths(cid)
        for x in mine:
            assert 'xingchen' not in x, x
            print(x)
    elif cmd == 'new':
        cmd_new(cid, argv[2], argv[3] if len(argv) > 3 else secret(cid))       # the lab's password: bot/secrets.json (not published)
    elif cmd == 'make':
        cmd_make(cid, argv[2], '--dry' in argv)
    elif cmd == 'show':
        cmd_show(cid)
    elif cmd == 'restore':
        cmd_restore(cid)
    elif cmd == 'run':
        return cmd_run(cid, int(argv[2]), float(argv[3]), after='--after-death' in argv,
                       wounded_stop='--stop-when-wounded' in argv, shield='--shield' in argv)
    elif cmd == 'refresh':                         # `refresh <minutes>`: no character of it own to name
        return cmd_refresh(REFRESHER, float(argv[1]))
    elif cmd == 'visit':
        return cmd_run(cid, 0, float(argv[2]), mode='visit', dry='--dry' in argv, shield='--shield' in argv)
    elif cmd == 'route':                             # (2026-12-11) the real shield_trip from 顾星尘's hall and back
        return cmd_run(cid, 0, float(argv[2]), mode='route')
    elif cmd == 'parrytest':                        # the helper attacks this character once, with the game's numbers printed
        return cmd_run(cid, 0, 20.0, mode='parrytest')
    elif cmd == 'stats':
        cmd_stats(cid)                              # `stats all`: every lab character pooled
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
