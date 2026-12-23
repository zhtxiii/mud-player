#!/usr/bin/env python3
"""school_train.py - one character per school raised to the level its master teaches, fed by the inner-strength loop.

Why (2026-12-23, the user: “之后允许使用修炼傀儡，各个门派角色都修炼一个到顶级，然后把各个功夫和特殊招式都演示一下，最后
获得资料添加到攻略里面。”):  the exp comes from the training dummy (school_lab.py dummy); the skill levels come from
lessons with the master (`learn <skill> from <id>`), and a lesson costs 精 (cmds/std/learn.c: 150/师父悟性 + 150/自己悟性,
twice for the first level) and 1 potential.  精 recovers by itself (根骨÷3 a regen tick, feature/damage.c), but 内力
is turned into 精 (`exert regenerate`: 20 内力 → 有效内功÷3 + 10, only up to the gap), 气 into 内力 (`exercise <气>`:
气 × (基本内功 + 根骨) ÷ 300, needs 精 and 神 ≥ 70 %), and with a strong enough 心法 内力 into 气 (`exert recover`, same
figure as regenerate) faster than exercise spends it.  So every round the engine does whichever of these is possible:

    exercise           气 → 内力
    exert recover      内力 → 气   (only when the loop gains: the 气 it gives yields more than the 20 内力 it costs)
    exert regenerate   内力 → 精
    learn              精 → skill points
    meditate           神 → 法力   (when a mana target is given: needs 精 and 气 ≥ 70 %)

and sleeps only when nothing is.  精 spent on lessons is kept above a reserve so that exercise (70 %) stays possible.
Everything is ordinary play: no wizard command, no save touched.

    cd bot && python3 -X utf8 tools/school_train.py plan <id> [--from N]      # the school's whole plan (below)
    cd bot && python3 -X utf8 tools/school_train.py step <id> <step> ...       # one step, e.g. learn sword 40
    cd bot && python3 -X utf8 tools/school_train.py skills <id>

A step is  walk <room> | cmd "<command>" ["<text that must be in the answer>"] | provision | apprentice
           | learn <skill> <level> [<teacher>] | enable <kind> <art> | push <内力上限> | mana <法力上限> | home
"""
import collections
import io
import math
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import school_lab as S                                    # noqa: E402
import lab_scholar_test as LS                              # noqa: E402  (the peach-grove verses)
from school_lab import Body, burst, session, say          # noqa: E402  (nosec - local module)

OK_LEARN = '有些心得'
FORCE_ARTS = ('fonxanforce', 'serpentforce', 'gouyee', 'iceforce', 'lotusforce', 'celestial', 'juechen-force', 'mystforce')
SPELL_ARTS = ('necromancy', 'magic-array')
MASTER_INT = {'master swordsman': 24, 'beggarhead': 24, 'master taolord': 30, 'master dancer': 28, 'eelon': 28,
              'master bonze': 30, 'master fighter': 24, 'master outer': 30, 'master scholar': 28, 'master guardman': 23}
AT_MASTER = '不输你师父'
REFUSALS = ('缺乏实战经验', '太累了', '没有办法再成长', '只能教你这些', '不愿意教', '师父能教你的都教了')
NOTE_EVERY = 300                                          # seconds between two progress lines
STUCK = 1200                                              # seconds without a lesson or a raised limit: stop


def parse_hp(txlib, txt):
    """The figures of the `hp` that ends a burst (txlib.hp sends its own command; this reads what is already there)."""
    st = {}
    for k, rx in txlib.HP_RE.items():
        ms = rx.findall(txt)
        if ms:
            m = ms[-1]
            vals = tuple(int(x) for x in (m if isinstance(m, tuple) else (m,)))
            if k in ('gin', 'kee', 'sen') and len(vals) == 3:
                cur, eff, pct = vals
                vals = (cur, eff, (cur * 100 // eff) if eff else 0, pct)
            st[k] = vals
    return st if all(k in st for k in ('gin', 'kee', 'sen')) else None


def full(st, k):
    """How full 精 / 气 / 神 is, in % of its effective value."""
    return st[k][0] * 100 // max(1, st[k][1])


class Train(Body):
    def __init__(self, p, X, txlib, cid):
        Body.__init__(self, p, X, txlib, cid)
        self.g = None                     # what one recover / regenerate gives (有效内功 ÷ 3 + 10), measured
        self.cost = {}                    # the 精 a lesson costs, by skill (last computed)
        self._int = None                  # own 悟性, read from `score` once
        self.art = None                   # the enabled force art
        self.spells_art = None            # the enabled spells art
        self.magic_art = None             # the enabled magic art
        self.stat = collections.Counter()
        self.levels = {}
        self.teacher = None          # the school's own master, from SCHOOLS
        self.push_goal = 0           # the 内力上限 its arts need: below it overflow is welcome while learning
        self.room = None             # where its master stands: a lesson with him is taken there
        self.mana_goal = 0           # a 法力上限 pushed alongside the lessons (None when the school needs none)

    # ---- readings -----------------------------------------------------------------------------------------
    def skill_level(self, skill):
        return self.skills().get(skill, (0, 0, 0))[0]

    def own_int(self):
        """悟性 as `score` prints it (膂力:[ 24] 胆识:[ 32] 悟性:[ 24] …): it rises with 读书识字 past 124."""
        if self._int is None:
            m = re.search(r'悟性:\[\s*(\d+)\]', self.cmd('score', 0.6, 3.0))
            self._int = int(m.group(1)) if m else 30
        return self._int

    def restore(self):
        """The arts this character has enabled (the `skills` list marks them with □), kept across sessions."""
        lv = self.skills()
        self.art = next((a for a in FORCE_ARTS if lv.get(a, (0, 0, 0))[2]), None)
        self.spells_art = next((a for a in SPELL_ARTS if lv.get(a, (0, 0, 0))[2]), None)
        self.magic_art = next((a for a in MAGIC_ARTS if lv.get(a, (0, 0, 0))[2]), None)
        self.note('配着：%s；咒文配着：%s；法术配着：%s；内力上限 %d' % (
            self.art, self.spells_art, self.magic_art, self.hp().get('force', (0, 0))[1]))

    def burst_hp(self, lines, tag):
        """A burst that ends with `hp`; returns (answer, figures)."""
        txt = burst(self.p, self.X, list(lines) + ['hp'], chunk=21)
        st = parse_hp(self.tx, txt)
        if st is None:
            st = self.hp()
        self.stat[tag] += len(lines)
        return txt, st

    @staticmethod
    def fit(cap, numer):
        """The biggest exercise / meditate with at most `cap` 气 (神): (气 spent, whole points gained) - the least 气
        that gains as much as `cap` would (the gain is spent × numer ÷ 300, cut off; numer = 基本内功 + 根骨 or
        有效咒文 + 灵性).  (0, 0) when even one whole point is out of reach."""
        gain = cap * numer // 300
        while gain > 0:
            k = -(-gain * 300 // numer)
            if k <= cap:
                return k, gain
            gain -= 1
        return 0, 0

    # ---- the engine ---------------------------------------------------------------------------------------
    def engine(self, learn=None, push=None, mana=None, force_to=0, mana_to=0, minutes=600):
        """learn = (teacher, skill, level), push = 内力上限 wanted, mana = 法力上限 wanted; any of them may be None.
        force_to / mana_to: the current 内力 / 法力 to build up first.  Returns 'done' or the reason it stopped.
        One round reads hp and skills, then does up to six conversions in this order:
            exercise      气 → 内力     (精 and 神 ≥ 70 %); below the school's 内力上限 goal the overflow that raises
                                          the limit is welcome (it costs about the limit in stored 内力, far less
                                          than a dedicated push would), above it exercise stays short of it
            exert recover 内力 → 气     (only when the loop gains: the 气 it gives comes back as more than the 20 内力)
            learn         精 → skill points, leaving 精 above a reserve from which regenerates lift it over 70 %
            meditate      神 → 法力     (精 and 气 ≥ 70 %), leaving 神 over 70 % while exercise is wanted
            exert regenerate 内力 → 精  into the gap that is left
        and sleeps only when none fits."""
        t0, lessons, rounds, last = time.time(), 0, 0, time.time()
        teacher = skill = target = cost = None
        refused = []
        last_progress = [time.time()]          # lessons, a raised limit: the watchdog (STUCK seconds without any)
        absent = [False]
        got_levelup = [False]                 # a「…进步了」in the last lessons: the level is read again

        def why(txt):
            ws = [w for w in REFUSALS if w in txt]
            return ' '.join(ws) if ws else ' '.join(txt.split())[:160]

        def progress():
            last_progress[0] = time.time()

        if learn:
            teacher, skill, target = learn
            if self.skill_level(skill) >= target:
                return 'done'

        def lesson_cost(teacher, skill):
            """The 精 a lesson costs: 150 ÷ 师父悟性 + 150 ÷ 自己悟性, twice while the skill is at level 0 (learn.c).
            Computed, not measured: 精 gains 10 a tick meanwhile, which would blur the reading."""
            base = 150 // MASTER_INT[teacher] + 150 // max(1, self.own_int())
            return base * 2 if self.levels.get(skill, (0,))[0] == 0 else base

        goal = push or self.push_goal or 0     # the 内力上限 up to which overflow is welcome
        while time.time() - t0 < minutes * 60:
            rounds += 1
            if os.path.exists(S.stop_file(self.cid)):
                os.remove(S.stop_file(self.cid))
                return 'stopped'            # `touch logs/duel-lab/<id>/STOP`: the round ends the usual way
            st = self.hp()
            if st['water'][0] < 120 or st['food'][0] < 100:
                st = self.upkeep()
            if self.p.room() == self.X.DEATH_ROOM:
                return 'dead'
            lv = self.skills() if (rounds % 5 == 1 or got_levelup[0]) else self.levels
            got_levelup[0] = False          # the level was read afresh
            self.levels = lv
            if learn and lv.get(skill, (0,))[0] >= target:
                self.note('%s 到 %d 级：%d 课，%d 轮，用时 %d 秒' % (skill, target, lessons, rounds, time.time() - t0))
                return 'done'
            if learn:
                cost = lesson_cost(teacher, skill)
                self.cost[skill] = cost
            if push and st['force'][1] >= push:
                self.note('内力上限到 %d：%d 轮，用时 %d 秒' % (push, rounds, time.time() - t0))
                return 'done'
            if mana and st.get('mana', (0, 0))[1] >= mana:
                self.note('法力上限到 %d：%d 轮，用时 %d 秒' % (mana, rounds, time.time() - t0))
                return 'done'
            if force_to and st['force'][0] >= force_to:
                return 'done'
            if mana_to and st.get('mana', (0, 0))[0] >= mana_to:
                return 'done'
            if learn and st['pot'][0] <= 0:
                return 'no potential'
            absent[0] = False
            if learn and time.time() - last_progress[0] > STUCK:
                return 'stuck: %d 秒没有进展（%s）' % (STUCK, refused[-1] if refused else '')
            F = lv.get('force', (0,))[0]
            rate = (F + 30) / 300.0                 # 内力 per point of 气 by exercise
            if self.art:
                self.g = (F // 2 + lv.get(self.art, (0,))[0]) // 3 + 10
            # lessons leave 精 over 70 %: so exercise (and meditate) can always run and the 气 channel is not lost
            reserve = st['gin'][1] * 7 // 10 if self.art else 0
            want_exercise = bool(self.art) and bool(learn or force_to or (push and st['force'][1] < push))
            want_mana = bool(self.spells_art) and bool((mana and st.get('mana', (0, 0))[1] < mana) or (mana_to and st.get('mana', (0, 0))[0] < mana_to))
            sen_keep = (st['sen'][1] * 7 // 10 - st['sen'][1] // 10) if want_exercise else 0     # 神 to keep for exercise
            acted = False

            def act(st):
                """One conversion; the figures afterwards, or None when nothing fits."""
                nonlocal lessons
                gin, gmax = st['gin'][0], st['gin'][1]
                kee, kmax = st['kee'][0], st['kee'][1]
                sen, smax = st['sen'][0], st['sen'][1]
                force, fmax = st['force'][0], st['force'][1]
                # 1. exercise: 气 → 内力
                if want_exercise and kee >= 10 and full(st, 'gin') >= 70 and full(st, 'sen') >= 70:
                    cap = min(kee - 5, 90)
                    if fmax >= goal and (2 * fmax - force) * 300 // (F + 30) < cap:
                        cap = max(0, (2 * fmax - force) * 300 // (F + 30))   # the limit is where it should be: no overflow
                    k, gain = self.fit(cap, F + 30)
                    if k >= 10:
                        j = min(20, max(1, int(kee - 5) // k))
                        txt, st2 = self.burst_hp(['exercise %d' % k] * j, 'exercise')
                        self.stat['内力增强了'] += txt.count('内力增强了')
                        progress()
                        return st2
                # 2. recover: 内力 → 气, only when the loop gains (what it gives comes back as more than 20 内力)
                if (want_exercise and self.g and self.g * rate >= 20 and force >= 20 and full(st, 'gin') >= 70
                        and full(st, 'sen') >= 70 and kee + self.g <= kmax):
                    n = min(20, int(force // 20), int((kmax - kee) // self.g))
                    if n >= 1:
                        return self.burst_hp(['exert recover'] * n, 'recover')[1]
                # 3. learn: 精 → skill points
                if learn and st['pot'][0] > 0 and not absent[0]:
                    n = min(20, int((gin - reserve - 1) // cost))       # 精 must be more than the cost, or it is all lost
                    if n >= 1:
                        txt, st2 = self.burst_hp(['learn %s from %s' % (skill, teacher)] * n, 'learn')
                        got = txt.count(OK_LEARN)
                        lessons += got
                        got_levelup[0] = '进步了' in txt
                        if got and AT_MASTER in txt:
                            return 'master'                   # the rest of the burst was refused: the master's level is reached
                        if not got:
                            if '这里没有' in txt:
                                absent[0] = True          # he wandered off: the next round asks again
                                return st2
                            refused.append(why(txt))
                            if '太累了' in txt or ('魔力不够' in txt and mana):
                                return st2                # 精 ran out, or the mana is still being pushed for
                            return 'stop'
                        progress()
                        return st2
                # 4. meditate: 神 → 法力 (精 and 气 ≥ 70 %)
                if want_mana and full(st, 'gin') >= 70 and full(st, 'kee') >= 70 and sen - 5 - sen_keep >= 10:
                    m_now, m_max = st.get('mana', (0, 0))
                    if m_now < 2 * m_max or not learn:
                        eff = lv.get('spells', (0,))[0] // 2 + lv.get(self.spells_art, (0,))[0]
                        cap = min(sen - 5 - sen_keep, 90)
                        if learn and m_max and m_now < 2 * m_max and (2 * m_max - m_now) * 300 // (eff + 30) < cap:
                            cap = max(0, (2 * m_max - m_now) * 300 // (eff + 30))
                        k, gain = self.fit(cap, eff + 30)
                        if k >= 10:
                            j = min(20, max(1, int(sen - 5 - sen_keep) // k))
                            txt, st2 = self.burst_hp(['meditate %d' % k] * j, 'meditate')
                            self.stat['魔力提高了'] += txt.count('魔力提高了')
                            progress()
                            return st2
                # 5. regenerate: 内力 → 精, into the gap that is left (while pushing: only up from under 70 %)
                if self.art and self.g and force >= 20:
                    n = min(20, int(force // 20), int((gmax - gin) // self.g))
                    if n >= 1 and ((not learn and full(st, 'gin') < 70) or (learn and gin - reserve < cost)):
                        return self.burst_hp(['exert regenerate'] * n, 'regenerate')[1]
                return None

            for _ in range(6):
                st2 = act(st)
                if st2 is None:
                    break
                if st2 == 'stop':
                    return 'refused: %s' % refused[-1]
                if st2 == 'master':
                    lv = self.skills()                       # the level is read again before the round goes on
                    if lv.get(skill, (0,))[0] >= target:
                        return 'done'
                    continue
                st = st2
                acted = True
            now = time.time()
            if now - last >= NOTE_EVERY:
                last = now
                el = now - t0
                self.note('%d 分：%s %s 级  课 %d（%.0f/分）  气 %d  内力 %d/%d  精 %d  神 %d  法力 %s  %s' % (
                    el // 60, skill or '-', lv.get(skill, (0,))[0] if skill else '-', lessons, lessons * 60 / max(1, el),
                    st['kee'][0], st['force'][0], st['force'][1], st['gin'][0], st['sen'][0],
                    '%d/%d' % st.get('mana', (0, 0))[:2], ' '.join('%s %d' % kv for kv in sorted(self.stat.items()))))
            if not acted:
                time.sleep(4)
        return 'time'

    def respirate_to(self, level):
        lv = self.skills()
        eff = lv.get('magic', (0,))[0] // 2 + lv.get(self.magic_art, (0,))[0]
        for _ in range(400):
            st = self.hp()
            if st.get('atman', (0, 0))[0] >= level:
                return True
            if st['gin'][0] < 40 or full(st, 'kee') < 70 or full(st, 'sen') < 70:
                time.sleep(8)
                continue
            k, gain = self.fit(min(st['gin'][0] - 10, 90), eff + 30)
            if k < 10:
                return False
            self.cmd('respirate %d' % k, 0.6, 2.0)
        return False

    # ---- steps ---------------------------------------------------------------------------------------------
    def do(self, step):
        kind, args = step[0], tuple(step[1:])
        if kind == 'walk':
            return self.go(args[0])
        if kind == 'cmd':
            t = self.cmd(args[0], 0.6, 3.0)
            return all(a in t for a in args[1:]) if args[1:] else ('什么？' not in t)
        if kind == 'until':                  # until "<command>" "<text of the answer>" [tries]: asked again until then
            for i in range(args[2] if len(args) > 2 else 60):
                t = self.cmd(args[0], 0.8, 3.0)
                if args[1] in t or (args[0].startswith('apprentice ') and '磕头请安' in t):
                    return True                  # recruited, or already a disciple ("恭恭敬敬地向…磕头请安")
                time.sleep(1.5)
            return False
        if kind == 'provision':              # provision [nobuy]: what earlier sessions left at 城隍庙, bought up to the stock
            return S.provision(self, buy=not args)
        if kind == 'taolin':                 # 骆云舟 has the peach grove walked first (daemon/class/scholar/taolin.c)
            if self.p.room() != TAOLIN_FROM and not self.go(TAOLIN_FROM):
                return False
            t = self.cmd('apprentice master scholar', 1.0, 4.0)
            if '代弟子' in t or '磕头请安' in t:       # recruited, or already a disciple
                return True
            if '桃林' not in t:
                return False
            self.cmd('east', 0.8, 3.0)
            for i in range(20):
                t = self.cmd('read note', 0.4, 2.0)
                m = re.search(r'看见[:：]\s*(.+)', t)
                d = LS.answer(m.group(1).strip()) if m else None
                if not d:
                    self.note('字条看不懂：%s' % ' '.join(t.split())[:120])
                    return False
                self.cmd('go ' + d, 0.8, 3.0)
                if self.p.room() == TAOLIN_FROM:
                    return '代弟子' in self.cmd('apprentice master scholar', 1.0, 4.5)
            return False
        if kind == 'maze':                   # the way into 绝尘子's hall the first time: 山路尽头 (经验 ≥ 10 万) east into the 八卦迷阵
            if self.p.room() != MAZE[0][1] and not self.go(MAZE[0][1]):
                return False
            for d, room in MAZE[1:]:
                ok, r = S.steps(self.p, [d], room)
                if not ok:
                    self.note('迷阵里走 %s 没到 %s（%s）' % (d, room, r))
                    return False
            return True
        if kind == 'learn':
            teacher = args[2] if len(args) > 2 else self.teacher
            if self.room and (len(args) <= 2 or args[2] == self.teacher) and self.p.room() != self.room:
                if not self.go(self.room):       # a resumed plan starts at the inn: back to the master first
                    return False
            r = self.engine(learn=(teacher, args[0], args[1]), mana=self.mana_goal or None,
                            minutes=args[3] if len(args) > 3 else 43200)
            self.note('%s → %d 级：%s' % (args[0], args[1], r))
            return r == 'done'
        if kind == 'learn+mana':             # learn <skill> <level> <teacher> <法力上限>: lessons while the mana is pushed
            r = self.engine(learn=(args[2], args[0], args[1]), mana=args[3], minutes=args[4] if len(args) > 4 else 43200)
            self.note('%s → %d 级（法力上限 %d）：%s' % (args[0], args[1], args[3], r))
            return r == 'done'
        if kind == 'enable':
            t = self.cmd('enable %s %s' % args, 0.6, 3.0)
            if '什么？' in t:
                return False
            if args[0] == 'force':
                self.art = args[1]
            elif args[0] == 'spells':
                self.spells_art = args[1]
            elif args[0] == 'magic':
                self.magic_art = args[1]
            return True
        if kind == 'push':                   # push <内力上限>: the school's mana target, if any, is pushed alongside
            r = self.engine(push=args[0], mana=self.mana_goal or None, minutes=args[1] if len(args) > 1 else 43200)
            self.note('内力上限 → %d：%s' % (args[0], r))
            return r == 'done'
        if kind == 'mana':
            r = self.engine(mana=args[0], minutes=args[1] if len(args) > 1 else 43200)
            self.note('法力上限 → %d：%s' % (args[0], r))
            return r == 'done'
        if kind == 'earn':                   # earn <文>
            return self.earn(args[0])
        if kind == 'buy':                    # buy <item> from <vendor>: the room and price come from GOODS
            item, vendor, room, price = GOODS[(args[0], args[1])]
            if self.p.room() != room and not self.go(room):
                return False
            t = self.cmd('buy %s from %s' % (args[0], args[1]), 0.6, 3.0)
            return '买下' in t or args[0] in self.tx.ANSI.sub('', self.cmd('inventory', 0.4, 2.0))
        if kind == 'get':
            return '附近没有' not in self.cmd('get %s' % args[0], 0.6, 2.0)
        if kind in ('wield', 'unwield'):
            t = self.cmd('%s %s' % (kind, args[0] if args else ''), 0.6, 2.0)
            return '什么？' not in t
        if kind == 'force_to':               # the current 内力 up to this (at most twice the limit)
            return self.engine(force_to=args[0], minutes=args[1] if len(args) > 1 else 3600) == 'done'
        if kind == 'mana_to':                # the current 法力 up to this
            return self.engine(mana_to=args[0], minutes=args[1] if len(args) > 1 else 3600) == 'done'
        if kind == 'atman_to':               # the current 灵力 up to this, by respirate (精 → 灵力; 气 and 神 ≥ 70 %)
            return self.respirate_to(args[0])
        if kind == 'fight':                  # fight <秒>: `kill dummy` where one stands, for that long, then one room north
            t = self.cmd('kill dummy', 1.0, 3.0)
            time.sleep(args[0])
            self.cmd('north', 0.8, 2.5)
            return '想杀死你' in t or '出手' in t or len(t) > 20
        if kind == 'wait':
            time.sleep(args[0])
            return True
        if kind == 'goal':                 # goal <内力上限> [<法力上限>]: what overflow is welcome below, in tests
            self.push_goal = args[0]
            self.mana_goal = args[1] if len(args) > 1 else 0
            return True
        if kind == 'home':
            return self.go(S.HOME)
        raise ValueError(step)


# ---- each school: how to join and in which order to learn ------------------------------------------------
# The orders follow what each art needs before it can be learnt (valid_learn of daemon/skill/*.c) and what makes the
# loop strongest first.  Levels are the master's (daemon/class/*/master.c set_skill), which is as far as lessons go.

TAOLIN_FROM = '曼雩台2'
GOODS = {('sword', 'weaponor'): ('sword', 'weaponor', '兵器屋', 400), ('blade', 'weaponor'): ('blade', 'weaponor', '兵器屋', 500),
         ('whip', 'weaponor'): ('whip', 'weaponor', '兵器屋', 500), ('thin sword', 'weaponor'): ('thin sword', 'weaponor', '兵器屋', 400)}
MAZE = [('east', '迷阵7'), ('east', '迷阵'), ('north', '迷阵3'), ('west', '迷阵5'), ('east', '迷阵8'), ('north', '迷阵2'),
        ('west', '迷阵4'), ('north', '迷阵6'), ('south', '石室'), ('west', '石室大厅')]

T = object()              # the school's own master


def L(skill, level, minutes=None):
    return ('learn', skill, level) + ((minutes,) if minutes else ())


SCHOOLS = {
    'fengshan': dict(school='封山剑派', teacher='master swordsman', push_goal=50, room='淳风武馆大厅', steps=[
        ('provision',), ('walk', '淳风武馆大厅'),
        ('until', 'apprentice master swordsman', '代弟子'),
        L('force', 40), L('fonxanforce', 60), ('enable', 'force', 'fonxanforce'),
        L('literate', 60), L('unarmed', 40), L('liuh-ken', 60), L('dodge', 80), L('parry', 120),
        ('push', 50),                                    # 封山剑法 and 倒乱七星步 want 内力上限 ≥ 50
        L('chaos-steps', 100), L('sword', 150), L('fonxansword', 150),
        ('home',)]),
    'huazi': dict(school='花紫会', teacher='beggarhead', push_goal=80, room='福林大街', steps=[
        ('provision', 'nobuy'), ('walk', '福林大街'),            # 陆得财 takes only the poor: under 100 文 in all (master.c:73)
        ('until', 'apprentice beggarhead', '代弟子', 200),
        L('force', 100), L('serpentforce', 100), ('enable', 'force', 'serpentforce'),
        L('unarmed', 80), L('dodge', 100), L('staff', 90), L('blade', 70), L('parry', 60), L('throwing', 60),
        L('perception', 80), L('stealing', 40),
        ('push', 80),                                    # 油流麻香手 wants 内力上限 ≥ 80
        L('spicyclaw', 100),
        ('home',)]),
    'maoshan': dict(school='茅山派', teacher='master taolord', push_goal=80, mana_goal=300, room='灵心观大殿', stock=(12, 32), steps=[
        ('provision',), ('walk', '灵心观大殿'),
        ('until', 'apprentice master taolord', '代弟子'),
        L('force', 30), L('gouyee', 1), ('enable', 'force', 'gouyee'),
        L('taoism', 20), L('spells', 20), L('necromancy', 20), ('enable', 'spells', 'necromancy'),
        # 谷衣心法 wants 法力上限 ≥ 5 × its level (gouyee.c), 天师剑法 内力上限 ≥ 80: both pushed alongside the
        # lessons (the engine keeps 精 and 神 over 70 % for meditate and exercise); a lesson refused for either goes on
        L('taoism', 100), L('spells', 100), L('necromancy', 100), L('literate', 70), L('magic', 40),
        L('sword', 40), L('parry', 40), L('dodge', 40), L('unarmed', 30),
        L('gouyee', 60), L('scratching', 100),
        ('home',)]),
    'wanyue': dict(school='晚月庄', teacher='master dancer', push_goal=150, room='晚月庄大厅', stock=(12, 32), steps=[
        ('provision',), ('walk', '晚月庄大厅'),
        ('until', 'apprentice master dancer', '代弟子'),
        L('force', 30), L('iceforce', 100), ('enable', 'force', 'iceforce'),
        ('walk', '东厢房'), ('learn', 'force', 50, 'eelon'), ('walk', '晚月庄大厅'),     # 瑷伦, same school: a third of her 150
        L('literate', 100), L('perception', 100), L('throwing', 100), L('dodge', 100), L('unarmed', 40), L('whip', 100),
        L('parry', 70), L('sword', 70), L('stormdance', 100), L('tenderzhi', 100),
        ('push', 150),                                   # 寒雪鞭法 wants 内力上限 ≥ 150
        L('snowwhip', 90),
        ('home',)]),
    'shanyan': dict(school='山烟寺', teacher='master bonze', push_goal=200, room='大雄宝殿', steps=[
        ('provision',), ('walk', '大雄宝殿'),
        ('cmd', 'ask master bonze about 剃度', '跪下'), ('cmd', 'kneel', '剃'),
        ('until', 'apprentice master bonze', '代弟子'),
        L('force', 30), L('buddhism', 30), L('lotusforce', 30), ('enable', 'force', 'lotusforce'),   # 莲华心法 wants 佛法 ≥ its level
        L('force', 100), L('buddhism', 100), L('lotusforce', 100),
        L('literate', 60), L('staff', 100), L('magic', 100), L('unarmed', 80), L('parry', 50), L('dodge', 30),
        L('essencemagic', 100), L('chanting', 100),
        ('push', 200),                                   # the staff art wants 膂力 + 内力上限 ÷ 10 ≥ 50
        L('cloudstaff', 100),
        ('home',)]),
    'tianxie': dict(school='天邪派', teacher='master fighter', push_goal=100, room='水烟阁正厅', steps=[
        ('provision',), ('walk', '水烟阁正厅'),
        ('cmd', 'apprentice master fighter', '誓'), ('until', 'swear 守门规', '代弟子', 3),
        L('force', 30), L('celestial', 1), ('enable', 'force', 'celestial'),     # 天邪神功 wants 杀气 ≥ 50 × its level
        L('force', 100), L('literate', 60), L('perception', 80), L('sword', 60), L('parry', 60), L('dodge', 60),
        L('blade', 40), L('throwing', 40),
        ('push', 100),                                   # 六阴追魂剑 and 天邪掌法 want 内力上限 ≥ 100
        L('six-chaos-sword', 80),                        # a level of it is 100 杀气, which unlocks 天邪神功
        L('celestial', 100), L('unarmed', 100), L('celestrike', 100), L('pyrobat-steps', 50),
        ('home',)]),
    'juechen': dict(school='绝尘派', teacher='master outer', push_goal=200, mana_goal=150, room='石室大厅', steps=[
        ('provision',), ('maze',),
        ('until', 'apprentice master outer', '代弟子'),
        L('force', 30), L('juechen-force', 30), ('enable', 'force', 'juechen-force'),
        L('force', 120), L('juechen-force', 120), L('tao-mystery', 120), L('magic', 150), L('spells', 150),
        L('literate', 120), L('dodge', 100), L('parry', 120), L('sword', 100), L('staff', 100), L('unarmed', 80),
        L('perception', 100), L('magic-array', 120),     # 奇门遁甲 wants 小天魔道 above it
        ('push', 200),                                   # 金刚杖法 wants 内力上限 ≥ 200
        L('jingang-staff', 100),
        ('home',)]),
    'buxuan': dict(school='步玄派', teacher='master scholar', push_goal=100, room='曼雩台2', steps=[
        ('provision',), ('taolin',),
        L('force', 30), L('mystforce', 30), ('enable', 'force', 'mystforce'),
        L('force', 80), L('mystforce', 100), L('literate', 150), L('music', 100), L('instruments', 70), L('dodge', 100),
        L('move', 100), L('perception', 80), L('parry', 90), L('sword', 100), L('unarmed', 60), L('mysterrier', 120),
        ('push', 100),                                   # 小步玄剑 wants 内力上限 ≥ 100
        L('mystsword', 100),
        ('home',)]),
    'zhenyuan': dict(school='振远镖局', teacher='master guardman', push_goal=0, room='镖局', stock=(12, 32), steps=[      # no 心法 here: lessons at the body's own pace
        ('provision',), ('walk', '镖局'),
        ('until', 'apprentice master guardman', '代弟子'),
        L('blade', 100), L('spring-blade', 120), L('parry', 100), L('dodge', 60), L('unarmed', 60), L('literate', 40),
        L('force', 20),
        ('home',)]),
}


MAGIC_ARTS = ('essencemagic',)          # the one 法术 art the game has files for (八识神通)


def run_steps(cid, steps, title='train', evidence=None, cls=None, stock=None, stop_on_fail=True):
    """One session for `steps`; ends at 城隍庙 (the stock stays on its floor for the next session).

    stock: None - the school's stock is picked up before the steps (a plan resumed later: its stock was left at
    城隍庙); (酒袋, 包子) - that stock; False - nothing (a demonstration that picks up its own when it wants it).
    stop_on_fail: a step that fails ends the session (False: the demonstration goes on, the refusal is a result)."""
    code = 0
    if stock is None and steps and steps[0][0] != 'provision':
        stock = SCHOOLS.get(cid, {}).get('stock', (8, 24))
    with session(cid) as (p, X, txlib):
        state, st, room = S.body(p, X, txlib)
        print('登录在：%s（%s）' % (room, state))
        if state != 'ok':
            return 2
        B = (cls or Train)(p, X, txlib, cid)
        B.teacher = SCHOOLS.get(cid, {}).get('teacher') or B.teacher
        B.push_goal = SCHOOLS.get(cid, {}).get('push_goal', 0)
        B.room = SCHOOLS.get(cid, {}).get('room')
        B.mana_goal = SCHOOLS.get(cid, {}).get('mana_goal', 0)
        B.restore()
        try:
            if stock:
                ok = S.provision(B, stock[0], stock[1])
                B.note('备粮：成' if ok else '备粮：没成')
                if not ok and stop_on_fail:
                    code = 2
                    raise KeyboardInterrupt
            for i, step in enumerate(steps):
                t = time.time()
                ok = B.do(step)
                B.note('第 %d 步 %s：%s（%d 秒）' % (i + 1, ' '.join(str(x) for x in step), '成' if ok else '没成', time.time() - t))
                if not ok:
                    code = 2 if stop_on_fail else code
                    if stop_on_fail:
                        break
        except KeyboardInterrupt:
            B.note('收到停止信号')
        finally:
            try:
                lv = B.skills()
                B.note('技能：' + ' '.join('%s %d%s' % (k, v[0], '*' if v[2] else '') for k, v in sorted(lv.items())))
                st = B.hp()
                B.note('精 %d/%d  气 %d/%d  神 %d/%d  内力 %d/%d  法力 %d/%d  经验 %d  潜能 %d' % (
                    st['gin'][0], st['gin'][1], st['kee'][0], st['kee'][1], st['sen'][0], st['sen'][1],
                    st['force'][0], st['force'][1], st.get('mana', (0, 0))[0], st.get('mana', (0, 0))[1],
                    st['exp'][0], st['pot'][0]))
                B.go(S.HOME)
                print('> save: %s' % ' '.join(say(p, X, 'save', 0.6, 2.5).split())[:80])
                B.save_log(title)
                if evidence:
                    B.save_evidence(evidence)
            except Exception as e:
                print('收尾出错：%r' % (e,))
    return code


def parse_steps(args):
    """Command-line steps after the id: kind arguments | kind arguments …"""
    out, cur = [], []
    kinds = ('walk', 'cmd', 'until', 'provision', 'taolin', 'maze', 'learn', 'learn+mana', 'enable', 'push', 'mana', 'goal', 'home',
             'earn', 'buy', 'get', 'wield', 'unwield', 'force_to', 'mana_to', 'atman_to', 'fight', 'wait')
    for a in args:
        if a in kinds and cur:
            out.append(cur)
            cur = []
        cur.append(a)
    if cur:
        out.append(cur)
    steps = []
    for st in out:
        kind, rest = st[0], st[1:]
        if kind == 'walk':
            steps.append(('walk', rest[0]))
        elif kind == 'cmd':
            steps.append(('cmd',) + tuple(rest))
        elif kind == 'until':
            steps.append(('until', rest[0], rest[1], int(rest[2]) if len(rest) > 2 else 60))
        elif kind == 'provision':
            steps.append(('provision',) + tuple(rest))
        elif kind in ('taolin', 'maze', 'home'):
            steps.append((kind,))
        elif kind == 'enable':
            steps.append(('enable', rest[0], rest[1]))
        elif kind == 'learn':
            steps.append(('learn', rest[0], int(rest[1])) + tuple(rest[2:3]))
        elif kind == 'learn+mana':
            steps.append(('learn+mana', rest[0], int(rest[1]), rest[2], int(rest[3])))
        elif kind in ('push', 'mana', 'goal', 'earn', 'get'):
            steps.append((kind,) + tuple(int(x) if x.isdigit() else x for x in rest))
        elif kind in ('buy', 'wield', 'force_to', 'mana_to', 'atman_to', 'fight', 'wait'):
            steps.append((kind,) + tuple(int(x) if x.isdigit() else x for x in rest))
        elif kind == 'unwield':
            steps.append(('unwield',))
    return steps


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    cmd, cid = argv[0], argv[1]
    if cmd == 'plan':
        frm = int(argv[argv.index('--from') + 1]) if '--from' in argv else 0
        steps = SCHOOLS[cid]['steps']
        for i, st in enumerate(steps[frm:], frm):
            print('%2d %s' % (i, ' '.join(str(x) for x in st)))
        if '--list' in argv:
            return 0
        return run_steps(cid, steps[frm:], title='plan-%s-%d' % (SCHOOLS[cid]['school'], frm))
    if cmd == 'step':
        return run_steps(cid, parse_steps(argv[2:]), title='step')
    if cmd == 'skills':
        with session(cid) as (p, X, txlib):
            print(say(p, X, 'skills', 0.6, 3.0))
            print(say(p, X, 'hp', 0.6, 3.0))
        return 0
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
