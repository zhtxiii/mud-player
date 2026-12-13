#!/usr/bin/env python3
r"""patch_duel_lab_refresh.py - the duel lab from rounds to "the hall made anew before every bout".

    python3 -I bot/tools/patch_duel_lab_refresh.py          (from anywhere; run once)

Why: on 2026-12-10 19:40 the user allowed (verbatim) “别等了，允许你在模拟测试的时候直接刷新於兰天武的状态”.
The means is the mudlib's own wizard command `update <room>` (cmds/wiz/update.c), sent by a helper character
(a wizard: the one name in adm/etc/wizlist).  Each replacement asserts that its text is there exactly once.

NOT a record of what tools/duel_lab.py is now (2026-12-10 23:00).  The script reproduces the change from
rounds to refreshing as it was made at 19:40 - 20:15.  What came after was applied in place and is in the
file's docstrings and in E record 十八.qq (18) e d:  patch_duel_lab1.py, patch_duel_lab_corpse.py (the helper
reads the room from inside before `update`; leave_spares; armor_worn; come_round; free_hall), and then without
a script: the helper leaves the storage room at once and answers a blocked request after ten seconds
(request_refresh retries, requests older than 420 s dropped), his_busy_probe (surrender before anything is put
back), clean_home (what lies at home is made small: six sets of armor, one sword, three buns), corpse_cleared
(a request with `force`: the hall made anew over an emptied corpse).  The states before each of those are in
bot/backups/duel_lab.py.before-*.  To see what the file is, read the file.
"""
import io
import py_compile
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else 'tools/duel_lab.py'
s = io.open(PATH, encoding='utf-8').read()
n0 = len(s)


def once(text, part):
    assert text.count(part) == 1, (text.count(part), part[:80])
    return text.index(part)


def between(text, a, b, new, keep_b=True):
    i, j = once(text, a), once(text, b)
    assert i < j, (a[:60], b[:60])
    return text[:i] + new + (text[j:] if keep_b else text[j + len(b):])


# (1) constants -------------------------------------------------------------------------------
i = once(s, "XINGCHEN_SAVE = os.path.join(DATA, 'user', 'x', 'xingchen.o')\n")
s = s[:i] + r'''REFRESHER = 'abc'                        # the helper: the one name in the mudlib's adm/etc/wizlist ("abc (admin)"); on this server
ROOMS = {'hall': '/d/waterfog/guildhall',       # nobody had ever logged it in before 2026-12-10 20:05 (no save file)
         'storage': '/d/snow/weapon_storage'}   # what it may make anew, and nothing else
REFRESH_REQ = os.path.join(LAB, 'refresh.request')   # JSON, what a lab character asks for: {"id": token, "room": "hall" | "storage"}
REFRESH_DONE = os.path.join(LAB, 'refresh.done')     # JSON, what the helper answers: the same id, ok, text, and for the hall probe
PROBE = (('force', 'query("force")'), ('powerup', 'query_temp("powerup")'), ('attack', 'query_temp("apply/attack")'),
         ('defense', 'query_temp("apply/defense")'), ('blade', 'query_skill("blade")'), ('dodge', 'query_skill("dodge")'),
         ('parry', 'query_skill("parry")'), ('bellicosity', 'query("bellicosity")'), ('cor', 'query("cor")'),
         ('exp', 'query("combat_exp")'), ('kee', 'query("kee")'), ('max_kee', 'query("max_kee")'))
''' + s[i:]

# (2) fetch_sword -> the helper's part --------------------------------------------------------------------------
NEW_HELPER = r'''# ---- the helper: the rooms made anew on request ----------------------------------------------------------------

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


def request_refresh(room, until, stopped):
    """The helper is asked to make `room` anew (REFRESH_REQ); waited for its answer with the same id until
    `until`.  The answer (ok, text, and for the hall what it read of him), or None when none came."""
    token = '%.6f-%d' % (time.time(), os.getpid())
    _write_json(REFRESH_REQ, dict(id=token, room=room, at=time.time()))
    while time.time() < until and not stopped():
        d = _read_json(REFRESH_DONE)
        if d and d.get('id') == token:
            return d
        time.sleep(0.2)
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
                r = request_refresh('storage', min(until, time.time() + 300), stopped)
                if r is None or not r.get('ok'):
                    X.log('lab: the storage room was not made anew: %r' % (
                        r.get('text') if r else 'the helper did not answer'))
                    return False
        ok = got
        if not ok and X.go_to(p, '兵器储藏室'):
            for _ in range(2):
                X.ask(p, 'get sword', 0.3, 1.5)
            ok = any('剑' in l for l in X.carried(p).splitlines())
            X.log('lab: %s in 兵器储藏室' % ('the bamboo sword is had' if ok else 'NO bamboo sword in 兵器储藏室'))
        return ok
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
    found = []
    for uid in re.findall(r'(?m)^\s*(\w+)\s*:\s*\S+\s*$', t):
        if uid == cid:
            continue
        if target in X.ANSI.sub('', X.ask(p, 'where ' + uid, 0.3, 1.5)):
            found.append(uid)
    return found


def probe_champion(X, p):
    """What the helper reads of the champion once the hall is made anew: it goes there (`goto` the room, never
    `goto champion`: a stale one of him would be found first, and goto goes INTO what has no room), asks him
    (`call champion->...`, cmds/wiz/call.c: obj->func(args) = result), and goes home.  {what it asked: the
    answer as a number, or the text when it was none}."""
    got = {}
    X.ask(p, 'goto ' + ROOMS['hall'], 0.5, 2.5)
    try:
        for key, call in PROBE:
            t = X.ANSI.sub('', X.ask(p, 'call champion->' + call, 0.2, 1.5))
            m = re.search(r'->' + re.escape(call) + r'\s*=\s*(-?\w+)', t)
            got[key] = int(m.group(1)) if m and m.group(1).lstrip('-').isdigit() else ' '.join(t.split())[-80:]
    finally:
        X.ask(p, 'goto /d/snow/temple', 0.5, 2.5)
    return got


def do_refresh(X, p, req, cid):
    """One request: the room made anew, nobody in it; for the hall then what he is."""
    room, target = req.get('room'), ROOMS.get(req.get('room'))
    d = dict(id=req.get('id'), room=room, at=time.time(), ok=False, text='no such room')
    if not target:
        return d
    t_stop, inside = time.time() + 240, None
    while time.time() < t_stop and not X.stopped():
        inside = users_in(X, p, cid, target)
        if not inside:
            break
        time.sleep(5)
    if inside:
        d['text'] = 'somebody is in the room: %s' % ', '.join(inside)
        return d
    t = X.ANSI.sub('', X.ask(p, 'update ' + target, 0.5, 3.0))
    d['ok'] = '成功' in t and '发生错误' not in t
    d['text'] = ' '.join(t.split())[-300:]
    if d['ok'] and room == 'hall':
        try:
            d['probe'] = probe_champion(X, p)
        except Exception as e:
            d['probe'] = {'error': repr(e)}
    return d


def serve_refresh(X, p, cid, until):
    """The helper at work: REFRESH_REQ is looked at four times a second and answered (REFRESH_DONE); `hp`
    every five minutes against the idle timeout (IDLE_TIMEOUT 1200, include/user.h)."""
    seen = (_read_json(REFRESH_REQ) or {}).get('id')     # what was asked before the service began is not answered
    t_hp, served = 0.0, 0
    while time.time() < until and not X.stopped() and p.alive():
        req = _read_json(REFRESH_REQ)
        if req and req.get('id') != seen:
            seen = req['id']
            d = do_refresh(X, p, req, cid)
            served += 1
            _write_json(REFRESH_DONE, d)
            X.log('refresh #%d: %s %s %s%s' % (served, d['room'], 'made anew' if d['ok'] else 'NOT made anew',
                                               d['text'][-120:], ('  he: %s' % d['probe']) if d.get('probe') else ''))
        if time.time() >= t_hp:
            X.hp(p)
            t_hp = time.time() + 5 * 60
        time.sleep(0.25)
    X.log('refresh: %d requests served' % served)


'''
s = between(s, "def fetch_sword(X, p, until, stopped):", "# ---- the hall, shared by the lab characters", NEW_HELPER)

# (3) hall_take: a reading now and then while it waits for the others' bouts ------------------------------------
OLD = r'''def hall_take(until, stopped):
    """The hall for one bout - the lock file, locked: waited for until no other lab character is fighting him and
    his power-up of the bout before is over (POWERED_FOR heartbeats: during it he attacks with 75 levels and 75
    damage points more).  The handle, for hall_write and hall_release; None when the time ran out or STOP was written."""
    import fcntl
    fh = open(HALL_LOCK, 'a+')
    while True:
        if stopped() or time.time() >= until:
            fh.close()
            return None
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:                              # another lab character's bout is on
            time.sleep(1.0)
            continue
'''
NEW = r'''def hall_take(until, stopped, idle=None):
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
'''
i = once(s, OLD)
s = s[:i] + NEW + s[i + len(OLD):]

# (4) cmd_run: the signature, the docstring, the lock variable ----------------------------------------------------
OLD = "def cmd_run(cid, bouts, minutes, mode='run', dry=False, after=False):\n"
i = once(s, OLD)
s = s[:i] + "def cmd_run(cid, bouts, minutes, mode='run', dry=False, after=False, wounded_stop=False):\n" + s[i + len(OLD):]

OLD = r'''    tx_duel.visit() from its model line to its STOP file; mode 'run': the bouts of visit() in a loop
    that goes on after a win - the figures of the model, bout after bout."""
'''
NEW = r'''    tx_duel.visit() from its model line to its STOP file; mode 'run': the bouts of visit() in a loop
    that goes on after a win - the figures of the model, bout after bout, the hall made anew before each
    (request_refresh).  `wounded_stop`: the session ends as soon as the character is wounded or dead - the
    next begins with the save of `make` put back, whole."""
'''
i = once(s, OLD)
s = s[:i] + NEW + s[i + len(OLD):]

i = once(s, "    enable_seen = False")                      # the arts were read mapped anew after a death
j = s.index('\n', i) + 1
s = s[:j] + "    hall = None                                   # the hall's lock while this character holds it (freed in the end)\n" + s[j:]

# (5) the loop --------------------------------------------------------------------------------------------------
NEW_LOOP = r'''        else:
            t_end = time.time() + minutes * 60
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
                    r = request_refresh('hall', min(t_end, time.time() + 360), X.stopped)
                    if r is None:                            # no helper: a new session would only ask again
                        X.log('lab: the helper did not answer')
                        raise SystemExit(2)
                    if not r.get('ok'):                      # somebody stands in the hall: a new session asks again
                        X.log('lab: the hall was not made anew: %r' % r.get('text'))
                        break
                    probe = r.get('probe') or {}
                    his = int(probe.get('force') or 4000)    # what the helper read of him, made anew, before we came
                    X.log('lab: the hall was made anew (%.1f s); he: %s' % (
                        time.time() - t_w, ' '.join('%s %s' % (k, probe.get(k, '?')) for k in (
                            'force', 'powerup', 'attack', 'defense', 'blade', 'dodge', 'parry', 'bellicosity', 'cor', 'exp', 'kee'))))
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
                    X.DIED_IN[0] = (DUEL_HALL, X.carried(p))
                    lines = []
                    t0 = time.time()
                    try:
                        outcome = D.bout(p, lines)
                    except X.Dead:
                        outcome = 'killed'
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
                        mine, mine_w, hisn, pw, '%.1f' % (t_bout - t0), '%.1f' % (t0 - t_w), 1, his, 'refresh', deaths)) + '\n')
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
                        X.log('lab: after_death() now - what it logs says 顾星尘, the text being fixed in tx_run.py; '
                              'it is %s' % acc['name'])
                        X.after_death(p, out)              # the real thing: wait for the ghost, salvage, home
                        deaths += 1
                        hall_write(hall, last=time.time())
                        hall_release(hall)
                        hall = None
                        if wounded_stop:
                            X.log('lab: dead - the session ends here')
                            break
                        sk = X.skills(p)
                        X.read_force_map(p)
                        continue
                    if not leave_hall(X, T, p):
                        X.log('lab: cannot leave the hall - the session ends here')
                        break                         # the hall stays ours to the end of the session: freed there
                    hall_write(hall, last=time.time())
                    hall_release(hall)
                    hall = None
                    if wounded_stop and outcome == 'hit' and (eff_after is None or eff_after < st['kee'][1]):
                        X.log('lab: wounded - the session ends here (the next one begins whole, from the save of make)')
                        break
            finally:
                p.cmd('set wimpy %d' % c['wimpy'], 2.0)
                wounds.close()
'''
s = between(s, "        else:\n            t_end = time.time() + minutes * 60\n            wounds = open(", "                        break\n            finally:\n                p.cmd('set wimpy %d' % c['wimpy'], 2.0)\n                wounds.close()\n", NEW_LOOP, keep_b=False)

# (6) the end of the session: the hall is freed even when the loop left it held ------------------------------------
OLD = r'''        txlib.write_record('R-实验室.txt', out)
        os.remove(lock)                             # the session is over: the next may begin
    return code


def bout_rows():
'''
NEW = r'''        txlib.write_record('R-实验室.txt', out)
        if hall is not None:                         # the session ended with the hall still ours (a death before
            hall_write(hall, last=time.time())       # after_death(), a body that would not come): free again
            hall_release(hall)
        os.remove(lock)                             # the session is over: the next may begin
    return code


def cmd_refresh(cid, minutes):
    """The helper's session: logs in in 城隍庙 and serves refresh requests (serve_refresh) until STOP or
    `minutes`.  It sends nothing but what the five helper functions send: ulist, where <id>, update <one of
    ROOMS>, goto <the hall or the temple>, call champion->query..., and hp."""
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
'''
i = once(s, OLD)
s = s[:i] + NEW + s[i + len(OLD):]

# (7) main ------------------------------------------------------------------------------------------------------
OLD = r'''    elif cmd == 'run':
        return cmd_run(cid, int(argv[2]), float(argv[3]), after='--after-death' in argv)
'''
NEW = r'''    elif cmd == 'run':
        return cmd_run(cid, int(argv[2]), float(argv[3]), after='--after-death' in argv,
                       wounded_stop='--stop-when-wounded' in argv)
    elif cmd == 'refresh':                         # `refresh <minutes>`: no character of its own to name
        return cmd_refresh(REFRESHER, float(argv[1]))
'''
i = once(s, OLD)
s = s[:i] + NEW + s[i + len(OLD):]

# (8) the text at the top ----------------------------------------------------------------------------------------
OLD = r'''    python3 -X utf8 tools/duel_lab.py run    <id> <bouts> <minutes>    # login, gear, then rounds to the hall: bouts with the REAL code
'''
NEW = r'''    python3 -X utf8 tools/duel_lab.py run    <id> <bouts> <minutes> [--after-death] [--stop-when-wounded]
                                                                             # login, gear, then bout after bout with the REAL code, the hall
                                                                             # made anew before each; --stop-when-wounded: a wound or a death
                                                                             # ends the session (the next begins whole, from the save of make)
    python3 -X utf8 tools/duel_lab.py refresh <minutes>                  # the helper: logs in as a wizard and makes the rooms anew on request
'''
i = once(s, OLD)
s = s[:i] + NEW + s[i + len(OLD):]

NEW_TEXT = r'''Made anew before every bout (since 2026-12-10 20:10).  He is made with 4000 of inner strength and spends it: 100 a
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
in the hall while it is made anew), writes REFRESH_REQ and waits for REFRESH_DONE; the helper sees that nobody is in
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

'''
s = between(s, "The rounds (run).  He is made with 4000", "What a bout can end in (tx_duel.bout):", NEW_TEXT)

with io.open(PATH, 'w', encoding='utf-8') as fh:
    fh.write(s)
py_compile.compile(PATH, doraise=True)
print('patched %s: %d -> %d characters; compiles' % (PATH, n0, len(s)))
