# one-off patch of bot/copy_run.py (2026-12-21 21:3x), after the sessions of 21:24 .. 21:26 ended at their first
# report: the notice of 基本内功 200 had one value too many in its format, and the milestone was not saved before
# the notice, so every new session met it again.
#   A. the notice; the state saved before every notice
#   B. 伏蛟功 practised without a cap by the experience (practice.c and improve_skill have none: the base skill is
#      the limit) - the plan had held it at the cap of the experience
#   C. the client's text is let go of after every batch of the engine (drop_text): MudClient keeps all it received
#      in one string and appends to it, and with millions of lines that was the pace-maker
# Run once from bot/:  python3 -X utf8 logs/xingchener/patch_compact.py   -> writes copy_run.py.new
src, dst = 'copy_run.py', 'copy_run.py.new'
s = open(src, encoding='utf-8').read()


def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ---- A. notices -----------------------------------------------------------------------------------------------------
sub("""            X.lv(sk, 'force'), X.lv(sk, 'force'), X.lv(sk, C.ART), st['force'][0], st['force'][1], st['exp'][0]))
""", """            X.lv(sk, 'force'), X.lv(sk, C.ART), st['force'][0], st['force'][1], st['exp'][0]))
""")
sub("""        S['force_at'] = X.lv(sk, 'force')        # again when the target is raised (the experience, copy_cfg.json)
        keep_save(p, 'force')
""", """        S['force_at'] = X.lv(sk, 'force')        # again when the target is raised (the experience, copy_cfg.json)
        save()                                   # the state first: a notice that fails must not make every
        keep_save(p, 'force')                    # session end at its first report (2026-12-21 21:24 .. 21:26)
""")
sub("""        S['force_done'] = st['force'][1]         # the maximum reached: again when a higher level allows more
        keep_save(p, 'maxforce')
""", """        S['force_done'] = st['force'][1]         # the maximum reached: again when a higher level allows more
        save()
        keep_save(p, 'maxforce')
""")
sub("""    if not S.get('art_done') and X.lv(sk, C.ART) >= cap_level(st):
        S['art_done'] = time.time()
        keep_save(p, 'serpentforce')
        X.event('milestone', '%s practised to %d (the cap of the experience)' % (C.ART, X.lv(sk, C.ART)))
        bark('副本：伏蛟功练到 %d' % X.lv(sk, C.ART), '顾星尘二 伏蛟功 %d（练习到经验允许的最高等级）；内力 %d/%d；经验 %d' % (
            X.lv(sk, C.ART), st['force'][0], st['force'][1], st['exp'][0]))
""", """    mark = X.lv(sk, C.ART) // 100 * 100           # the art follows 基本内功 by practice, with no cap by the
    if mark > S.get('art_at', 0):                 # experience: told of at every hundred (125 was told of on 12-21)
        S['art_at'] = mark
        save()
        keep_save(p, 'serpentforce')
        X.event('milestone', '%s practised to %d (基本内功 %d)' % (C.ART, X.lv(sk, C.ART), X.lv(sk, 'force')))
        bark('副本：伏蛟功练到 %d' % mark, '顾星尘二 伏蛟功 %d（练习跟上基本内功 %d，没花潜能）；内力 %d/%d；经验 %d' % (
            X.lv(sk, C.ART), X.lv(sk, 'force'), st['force'][0], st['force'][1], st['exp'][0]))
""")

# ---- B. the art follows the base skill, the experience not being asked -----------------------------------------------
sub("""    if a < min(F, cap):
        return 'practice', C.ART, min(F, cap)
""", """    if a < F:                                     # practice has no cap by the experience (cmds/std/practice.c,
        return 'practice', C.ART, F               # feature/skill.c improve_skill): the base skill is the limit
""")
sub("def engine_batches(p, sk, st, art, base, cost, points, line):\n",
    "def engine_batches(p, sk, st, art, base, cost, points, line, target=None):\n")
sub("""    limit = min(X.lv(sk, base), cap_level(st))
    a = X.lv(sk, art)
""", """    limit = X.lv(sk, base) if base == 'force' else min(X.lv(sk, base), cap_level(st))   # what the game allows
    if isinstance(target, int):                   # and what the plan asks for (a test passes other things here)
        limit = min(limit, target)
    a = X.lv(sk, art)
""")
sub("        return engine_run(p, sk, st, art)\n", "        return engine_run(p, sk, st, art, c)\n")
sub("def engine_run(p, sk, st, art):\n", "def engine_run(p, sk, st, art, target=None):\n")
sub("        return engine_batches(p, sk, st, art, base, cost, points, 'practice ' + base)\n",
    "        return engine_batches(p, sk, st, art, base, cost, points, 'practice ' + base, target)\n")
sub(" 0. 伏蛟功 serpentforce follows 基本内功 at once by practice (engine_practice): lines only;\n",
    " 0. 伏蛟功 serpentforce follows 基本内功 at once by practice (engine_practice): lines only, and no cap by\n"
    "    the experience - practice.c has none, the base skill is the limit (2026-12-21 21:3x: it had been held at\n"
    "    the cap of the experience, 125, for nothing);\n")

# ---- C. the client's text is let go of -------------------------------------------------------------------------------
sub("""    p.scan(t)
    if p.c.closed:
        raise ConnectionError('closed')
    return t, seen >= need - 1, time.time() - t0
""", """    p.scan(t)
    drop_text(p)
    if p.c.closed:
        raise ConnectionError('closed')
    return t, seen >= need - 1, time.time() - t0


def drop_text(p):
    \"\"\"What the client has received so far is let go of.  MudClient keeps the whole text of the session in one
    string and appends to it (mudclient.py), which is cheap while it is small: with the engine's millions of
    lines it was not (2026-12-21 21:17 .. 21:24: 4,032,000 lines took 450 s of the game's time, python at 100 %
    of a core and the game at 9 %, slower every minute; tools/client_bench.py replays it: 0.3 MB a second once
    16 MB had gathered).  Everything pumped has been read by now - the answer, the event buffer, scan - and
    Events keeps a place in the same text (seen), so that is put back to the start with it.\"\"\"
    p.c.text, p.c.pos = '', 0
    if X.EV.c is p.c:
        X.EV.seen = 0
""")
sub("""    100 % of a core, the game at 8 %).  The lines themselves do not go through the event buffer.
""", """    100 % of a core, the game at 8 %).  The lines themselves do not go through the event buffer.  What has
    been read is let go of after every batch (drop_text): the client's one growing string was the slower part.
""")
open(dst, 'w', encoding='utf-8').write(s)
print('written', dst)
