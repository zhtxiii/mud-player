# one-off patch (2026-12-21 21:1x): reading and the hermits' books; the engine's client scans only what is new.
# Run once from bot/:  python3 -X utf8 logs/xingchener/patch_books.py   -> writes copy_run.py.new (compile it, then move it over)
src, dst = 'copy_run.py', 'copy_run.py.new'
s = open(src, encoding='utf-8').read()


def sub(old, new, count=1):
    global s
    assert s.count(old) == count, (s.count(old), old[:90])
    s = s.replace(old, new)


# ---- A. engine_send: count the prompts of the new text only ------------------------------------------------------------------
a = s.index('def engine_send(p, lines, limit=60.0):')
b = s.index('def read_hp(t):')
s = s[:a] + '''def engine_send(p, lines, limit=60.0):
    """The lines and one `hp`, in a single write.  (The answer; whether every prompt came back; how long the
    game took.)  The game prints a prompt after every line, so the answer is complete when they have all
    come back - and it is taken as complete when the game has been silent for a moment with at most one
    prompt missing.  Only the text that arrived since the last look is searched: with the whole answer
    searched again and again the client, not the game, was the slow one (2026-12-21 21:05: python at
    100 % of a core, the game at 8 %).  The lines themselves do not go through the event buffer.
    Raises when the connection is gone."""
    p.c.consume()
    need, seen, end, quiet, off, tail = len(lines) + 1, 0, time.time() + limit, 0.0, len(p.c.text), ''
    t0 = time.time()
    try:
        p.c.sock.sendall(('\\n'.join(lines + ['hp']) + '\\n').encode('utf-8'))
    except OSError:
        raise ConnectionError('send failed')
    while True:
        n = len(p.c.text)
        if n > off:
            u = tail + strip_ansi(p.c.text[off:n])      # the tail of what was counted: a prompt may be cut in two
            c = sum(1 for m in PROMPT.finditer(u) if m.end() > len(tail))
            off, tail = n, u[-4:]
            if c:
                seen, quiet = seen + c, 0.0
        if seen >= need or p.c.closed or time.time() >= end:
            break
        if not p.c._pump():
            time.sleep(0.001)
            quiet += 0.003                # _pump waited for the socket before it came back empty
            if seen >= need - 1 and quiet >= K['engine_quiet']:
                break
    t = p.c.unread()
    p.c.consume()
    X.EV.check()
    X.EV.take()
    p.scan(t)
    if p.c.closed:
        raise ConnectionError('closed')
    return t, seen >= need - 1, time.time() - t0


''' + s[b:]

sub("import bot\nimport bot2 as b\n", "import bot\nimport bot2 as b\nfrom mudclient import strip_ansi\n")

# ---- B. reading and the books ----------------------------------------------------------------------------------------------
sub("LAST = ('unarmed', 80)                                 # 基本拳脚: by lessons to 80 (his level), then by self-study\n",
    "LAST = ('unarmed', 80)                                 # 基本拳脚: by the hermits' book to 80, then by self-study - each\n"
    "                                                       # of its levels raises the bare attack power: the old man's end\n"
    "LAST_LESSON = ('stealing', 40)                         # begun last of all: the 15th skill halves every gain from then on\n"
    "BOOKS = {'dodge': 80, 'unarmed': 80}                   # what the hermits' books teach (d/choyin/npc/obj/book2.c, book1.c)\n"
    "SCHOOL, HUT, YARD = '书院', '草堂', '庭院'                  # 魏无极's school (d/snow/school.c); the hermits' hall and its yard\n")

sub("    done = [m_ for m_ in S['done'] if m_.startswith(('lesson:', 'self:'))]\n",
    "    done = [m_ for m_ in S['done'] if m_.startswith(('lesson:', 'self:', 'book:'))]\n")

# next_goal: reading and the book of 轻功 before the lessons; the book for 基本拳脚 instead of its lessons; 偷窃 last
sub("""    if st['force'][1] < force_cap(sk):
        return 'exercise', 'force', force_cap(sk)    # the inner strength's maximum up to what the level allows: seconds
    if source_alive(sk, st):
""", """    if st['force'][1] < force_cap(sk):
        return 'exercise', 'force', force_cap(sk)    # the inner strength's maximum up to what the level allows: seconds
    if X.lv(sk, 'literate') < 1:
        return 'literate', 'literate', 1             # one lesson: the key to the hermits's books (literate_block)
    if X.lv(sk, 'dodge') < min(BOOKS['dodge'], cap):
        return 'book', 'dodge', min(BOOKS['dodge'], cap)   # read in 草堂: 神 only (book_block)
    if source_alive(sk, st):
""")
sub("""        if 'lesson:' + LAST[0] not in S['done'] and X.lv(sk, LAST[0]) < min(LAST[1], cap):
            return 'lesson', LAST[0], min(LAST[1], cap)
        if 'self:' + LAST[0] not in S['done'] and X.lv(sk, LAST[0]) >= 40 and X.lv(sk, LAST[0]) < cap:
            return 'selflearn', LAST[0], cap
""", """        if 'lesson:' + LAST[0] not in S['done'] and X.lv(sk, LAST[0]) < min(LAST[1], cap):
            return 'book', LAST[0], min(LAST[1], cap)     # read in 草堂, not lessons: its levels end him as a source
        if 'self:' + LAST[0] not in S['done'] and X.lv(sk, LAST[0]) >= 40 and X.lv(sk, LAST[0]) < cap:
            return 'selflearn', LAST[0], cap
""")
sub("""    if st['force'][1] < force_cap(sk):
        return 'exercise', 'force', force_cap(sk)    # the inner strength's maximum (when the levels above moved it)
    return None
""", """    if st['force'][1] < force_cap(sk):
        return 'exercise', 'force', force_cap(sk)    # the inner strength's maximum (when the levels above moved it)
    if X.lv(sk, LAST_LESSON[0]) < LAST_LESSON[1] and st['pot'][0] >= 1:
        # 偷窃, the 15th skill (every gain is halved from then on), with what potential is left in hand once
        # 基本拳脚 has ended the old man: a lesson is a level down there, so forty of them are forty levels
        return 'lesson', LAST_LESSON[0], LAST_LESSON[1]
    return None
""")
sub("TEACHES = [('dodge', 100), ('perception', 80), ('staff', 90), ('blade', 70), ('throwing', 60), ('stealing', 40)]\n",
    "TEACHES = [('dodge', 100), ('perception', 80), ('staff', 90), ('blade', 70), ('throwing', 60)]\n")

sub("    for skill, level in TEACHES + [('force', 100), (C.ART, 100)] + LATE_LESSONS + [LAST]:\n",
    "    for skill, level in TEACHES + [('force', 100), (C.ART, 100)] + LATE_LESSONS + [LAST, LAST_LESSON]:\n")
sub("""    if S.get('force_at', 0) < force_target(st) and X.lv(sk, 'force') >= force_target(st):
""", """    if 'book:dodge' not in S['done'] and X.lv(sk, 'dodge') >= BOOKS['dodge']:
        S['done'].append('book:dodge')
        X.event('milestone', 'dodge at %d: read in 草堂' % X.lv(sk, 'dodge'))
        bark('副本：轻功读到 %d' % X.lv(sk, 'dodge'), '顾星尘二 轻功 %d：在草堂读隐士的书读到的，没花潜能。经验 %d' % (
            X.lv(sk, 'dodge'), st['exp'][0]))
    if S.get('force_at', 0) < force_target(st) and X.lv(sk, 'force') >= force_target(st):
""")

# turn(): the two new kinds; reading waits for one potential like a lesson does
sub("""    if kind == 'force':
        return force_block(p, sk, st, c, out)
""", """    if kind == 'force':
        return force_block(p, sk, st, c, out)
    if kind == 'book':
        return book_block(p, sk, st, c, out, skill)
    if kind == 'literate' and pot >= 1:          # a lesson: one potential - without it, on to the old man below
        return literate_block(p, sk, st, c, out)
""")

# the blocks themselves: before the old man
marker = "# ---- the old man ----"
assert s.count(marker) == 1
s = s.replace(marker, '''# ---- reading and the hermits' books --------------------------------------------------------------------

def literate_block(p, sk, st, c, out):
    """读书识字 begun with one lesson - the key to the hermits' books.  魏无极 at 书院 teaches it to whoever gave
    him five silver (d/snow/npc/teacher.c accept_object sets marks/魏无极; recognize_apprentice lets learn.c
    by); a lesson is 1 potential and some 精 (learn.c).  One level is enough: a page gives 读书识字 / 5 + 1
    points and pages are free (book_block).  This is the plan's 14th begun skill (灵性 13): 偷窃 is left for
    the very end.  Returns 'done', 'pot', 'lost'."""
    if X.lv(sk, 'literate') >= 1:
        return 'done'
    if st['pot'][0] < 1:
        return 'pot'
    if p.room() != SCHOOL and not go_to(p, SCHOOL):
        return 'lost'
    if '魏无极' not in X.ask(p, 'look', 0.3, 1.5):
        log('literate: 魏无极 is not in %s' % SCHOOL)
        return 'lost'
    if not T.S.get('teacher_paid'):
        t = X.ask(p, 'give 5 silver to teacher', 0.4, 2.0)
        if '从今天起' not in t:
            log('literate: the teacher did not take the silver: %s' % t.strip()[-90:])
            return 'lost'
        T.S['teacher_paid'] = True
        T.save_state()
    t = X.ask(p, 'learn literate from teacher', 0.4, 2.0)
    sk = skills(p)
    X.event('literate', '%s (%s)' % ('begun with one lesson of 魏无极, five silver' if X.lv(sk, 'literate') >= 1
                                     else 'NOT begun', t.strip()[-100:].replace('\\n', ' ')))
    if X.lv(sk, 'literate') >= 1:
        S['lessons'] += 1
    return 'done' if X.lv(sk, 'literate') >= 1 else 'lost'


def book_block(p, sk, st, c, out, skill):
    """A hermit's book in 草堂 read up to BOOKS[skill].  d/choyin/club.c: `scratch books` takes one (two in
    three are the book of 基本拳脚, one in three that of 轻功) and leaving the room gives it back; cmds/std/study.c:
    a page costs 神 only (26 at 悟性 24) and gives 读书识字 / 5 + 1 points, up to the book's max_skill.  神 is
    内力 by `exert refresh`, so the pages go in batches: three pages, one refresh.  顾星尘 read 拳脚 here in its
    second phase (tx_train.py).  Returns 'done', 'time', 'lost'."""
    target = min(BOOKS[skill], cap_level(st))
    t_start, n0, a0 = time.time(), 0, X.lv(sk, skill)
    if X.lv(sk, 'literate') < 1:
        return 'lost'
    if p.room() != HUT and not go_to(p, HUT):
        return 'lost'
    got = False
    for _ in range(12):                          # the right book: a wrong one is given back by leaving the room
        t = X.ask(p, 'study book', 0.3, 1.5)
        if skill + '的技巧' in t:
            got = True
            break
        if '你要读什' in t:
            X.ask(p, 'scratch books', 0.4, 2.0)  # no book in hand yet
            continue
        if not (go_to(p, YARD) and go_to(p, HUT)):
            return 'lost'
    if not got:
        X.event('book', '%s: not the right book in 草堂' % skill)
        return 'lost'
    lines, sent = [], 0
    result = 'done'
    log_off(p)
    try:
        while a0 + n0 < target and not X.stopped():
            lines = ['exert refresh', 'study book', 'study book', 'study book'] * 120
            t, complete, took = engine_send(p, lines)
            ups = t.count('「' + skill + '」进步了')
            n0 += ups
            sent += len(lines)
            if ups:
                S['progress_t'] = time.time()
            if '太浅' in t or '文盲' in t or '疲倦' in t:
                result = 'the book says: ' + [w for w in ('太浅', '文盲', '疲倦') if w in t][0]
                break
            if not complete or time.time() - t_start > 10 * 60:
                result = 'time' if complete else 'lost'
                break
    finally:
        log_on(p)
    sk = skills(p)
    X.event('book', '%s %d -> %d: %d pages (%d lines) in 草堂; 神 %d%%, 内力 %d/%d (%s)' % (
        skill, a0, X.lv(sk, skill), sent * 3 // 4, sent, hp(p)['sen'][2], st['force'][0], st['force'][1], result))
    save()
    return 'done' if X.lv(sk, skill) >= target or result == 'done' else 'lost'


''' + marker)

# ---- the module docstring: the plan --------------------------------------------------------------------------------------------
sub(""" 2. 基本内功 by exert up to force_target (force_block: free); selflearn: 基本剑法 sword and 招架 parry,
    then 轻功, up to what the experience allows
""", """ 2. 基本内功 by exert up to force_target (force_block: free); 读书识字 with one lesson (five silver to 魏无极
    at 书院) and 轻功 read to 80 in 草堂 (book_block: free); selflearn: 基本剑法 sword and 招架 parry,
    then 轻功, up to what the experience allows
""")
sub(""" 3. selflearn 基本杖法 and 基本刀法 to the cap;  基本拳脚 by lessons to 80 and by self-study to the cap -
""", """ 3. selflearn 基本杖法 and 基本刀法 to the cap;  基本拳脚 read to 80 in 草堂 and by self-study to the cap -
""")
sub(""" * 灵性 13: feature/skill.c improve_skill divides every gain by the number of skills begun over it.  The copy
   had begun 9, 10 with 伏蛟功; the plan has 14 - so 柳家拳法 (liuh-ken, 9 levels) is abandoned for 辣手拳.
""", """ * 灵性 13: feature/skill.c improve_skill divides every gain by the number of skills begun over it.  The copy
   had begun 9, 10 with 伏蛟功; the plan has 14 (柳家拳法 is abandoned for 辣手拳): 读书识字 is the 14th - it opens
   the hermits' books (book_block) - and 偷窃 is begun last of all, as the 15th.
""")
open(dst, 'w', encoding='utf-8').write(s)
print('written', dst)
