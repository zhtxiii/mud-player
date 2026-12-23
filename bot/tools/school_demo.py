#!/usr/bin/env python3
"""school_demo.py - the demonstration, in play, of every art a school's master teaches, and the transcript of what the
game said.

Why (2026-12-23, the user: “各个门派角色都修炼一个到顶级，然后把各个功夫和特殊招式都演示一下，最后获得资料添加到攻略里面。”,
and 16:03 “别练等级了，直接把master的skills copy过去设置好就开始”):  the nine school characters carry their
master's skills (tools/school_set.py); here each art is tried for real - every exert function, perform move,
cast / conjure / scribe of the school, its attack, dodge and parry messages in a fight with the training dummy, and
what `practice` says - with the body read before and after each.

    cd bot && python3 -X utf8 tools/school_demo.py <id> [a[,b…]]        # the whole demonstration, or parts a, b, …
    cd bot && python3 -X utf8 tools/school_demo.py <id> --list [a[,b…]]
    cd bot && python3 -X utf8 tools/school_demo.py <id> --stand <room> [分钟]   # just stand there (the patient, the target)

Every command and its answer goes into the transcript, the fights into it as the raw text of the session log (colour
codes removed, equal lines counted); the file is written to evidence/於兰天武/schools/.  A command that is refused is a
result too: the demonstration goes on and the transcript keeps the refusal.  Nothing here is a wizard command: the
characters walk, work for their coins, buy, wield and fight like anybody.  The dummy never wounds anybody (its blows
do 0 damage).  The three characters whose school has 运功疗伤 start wounded (tools/school_set.py) and cure themselves
first thing after login, before anything else - the wound closes by itself at 1 a tick; 茅山道, wounded the same way,
stands by as the patient of 真气疗伤.
"""
import collections
import io
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import school_lab as S                                     # noqa: E402
import school_train as T                                   # noqa: E402

DUMMY, STORAGE, HOME = '淳风武馆教练场', '兵器储藏室', S.HOME   # the dummy's room, the room north of it, where sessions end
EV = os.path.join(S.HERE, '..', '..', 'evidence', '於兰天武', 'schools')     # the project's evidence folder
WATCHED = ('exert', 'perform', 'cast', 'conjure', 'practice', 'enable', 'exercise', 'meditate', 'respirate', 'scribe', 'team', 'enforce')


PROMPT = '你要移动到哪一个人身边'          # what 游识神通 asks; a wrong name makes it ask again, and ask again …

AN = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')


def waiting(t):
    """Is the game waiting for a line of input?  (The answer of a command comes with what the event buffer holds, so
    the question counts only when it is the last thing printed.)"""
    lines = [ln.strip() for ln in AN.sub('', t).splitlines() if ln.strip()]
    return bool(lines) and lines[-1].endswith(PROMPT + '？')


def fig(st):
    g = lambda k, i: st.get(k, (0, 0))[i] if k in st else '?'
    return '精 %s/%s  气 %s/%s  神 %s/%s  内力 %s/%s  灵力 %s/%s  法力 %s/%s' % (
        g('gin', 0), g('gin', 1), g('kee', 0), g('kee', 1), g('sen', 0), g('sen', 1), g('force', 0), g('force', 1),
        g('atman', 0), g('atman', 1), g('mana', 0), g('mana', 1))


class Demo(T.Train):
    def __init__(self, p, X, txlib, cid):
        T.Train.__init__(self, p, X, txlib, cid)
        self.captures = []                 # (label, what the game printed meanwhile)
        self.expect_prompt = False         # the next command is the answer to 游识神通's question
        self.pending = []                  # labels of what was lived since `m_pending`, not written out yet
        self.m_pending = None

    def state(self, long=False):
        """The figures of one `hp` - 灵力 and 法力 too, which txlib.hp leaves out - asked again (three times at most)
        when the answer was not the body.  `long`: the read lasts two seconds (standing by: the raw log of the session
        is written only while the socket is read)."""
        st = {}
        for _ in range(3):
            t = AN.sub('', S.say(self.p, self.X, 'hp', 2.0 if long else 0.5, 3.0 if long else 2.5))
            st = T.parse_hp(self.tx, t) or {}
            for k, label in (('atman', '灵力'), ('mana', '法力')):
                ms = re.findall(label + r'：\s*(\d+)/\s*(\d+)', t)
                if ms:
                    st[k] = (int(ms[-1][0]), int(ms[-1][1]))
            if all(k in st for k in ('gin', 'kee', 'sen', 'force')):
                break
            time.sleep(1.0)
        return st

    def cmd(self, c, quiet=0.5, limit=2.5):
        t = S.Body.cmd(self, c, quiet, limit)
        if waiting(t):                      # a question is waiting for a line: only the answer may be sent, else it
            if self.expect_prompt:          # would eat every command to come, the final `save` included
                self.expect_prompt = False
            else:
                S.say(self.p, self.X, '', 0.5, 2.0)
                self.log.append('> （空行：中止了一个等输入的提问）')
        return t

    def mark(self):
        """Where the raw session log ends now; what comes after belongs to the next capture."""
        try:
            return os.path.getsize(self.p.session_log)
        except OSError:
            return 0

    def open_mark(self, label):
        """From here on what the game prints belongs to one capture, written out by `flush`."""
        if self.m_pending is None:
            self.m_pending = self.mark()
        self.pending.append(label)

    def pump(self, seconds, every=15):
        """Stand by for so long with the figures read all along, noted every `every` seconds."""
        t0, last = time.time(), time.time() - every
        while time.time() - t0 < seconds:
            st = self.state(long=True)
            if time.time() - last >= every:
                self.note('   期间：' + fig(st))
                last = time.time()
            time.sleep(0.5)

    def flush(self, last=None):
        """Keep what the game printed since the earliest mark still open (a fight goes on until one leaves the room)."""
        if self.m_pending is None:
            return
        labels = self.pending + ([last] if last else [])
        m0 = self.m_pending
        self.pending, self.m_pending = [], None
        self.state(long=True)                          # the last of it out of the socket
        time.sleep(0.5)
        self.capture(m0, ' → '.join(labels))

    def capture(self, m0, label):
        time.sleep(0.5)
        try:
            with io.open(self.p.session_log, 'rb') as fh:
                fh.seek(m0)
                raw = fh.read().decode('utf-8', 'replace')
        except OSError:
            raw = ''
        self.captures.append((label, AN.sub('', raw)))

    def do(self, step):
        kind, args = step[0], tuple(step[1:])
        if kind == 'part':                 # part <title>: a heading in the transcript
            self.note('======== %s ========' % args[0])
            return True
        if kind == 'to':                   # to <room>: the inn, 广场, or step by step from 广场 to the mill, the bank, the well
            return self.to(args[0])
        if kind == 'via':                  # via <room>: back to 广场 step by step (from the well, the mill, the bank), then there
            return self.back_to_square() and self.go(args[0])
        if kind == 'provision' and args:   # provision <酒袋> <包子>
            return S.provision(self, args[0], args[1])
        if kind == 'cmd' and args[0].split(' ')[0] in WATCHED:
            st0 = self.state()
            ask = args[0].startswith('conjure drift_sense')
            self.expect_prompt = ask
            T.Train.do(self, step)
            self.expect_prompt = False
            if ask:                        # the game waits for a name (the `name` step): an `hp` now would be taken as it
                return True
            self.note('   前后：%s → %s' % (AN.sub('', fig(st0)), AN.sub('', fig(self.state()))))
            return True                     # a refusal is a result: the demonstration goes on
        if kind == 'name':                  # name <English id>: the answer to 游识神通's question
            room0 = self.p.room()
            t = self.cmd(args[0], 1.5, 3.5)
            if self.p.room() != room0 or '耀眼的光芒' in AN.sub('', t):
                return True
            if waiting(t):                   # not found, or too weak: the question is asked again - end it
                S.say(self.p, self.X, '', 0.5, 2.0)
                self.log.append('> （空行：中止了游识神通的提问）')
            return False
        if kind == 'weapon':               # weapon <English id>: carried already, or where the last one left it, or bought
            names = {'bamboo sword': '竹剑', 'sword': '长剑', 'blade': '单刀', 'whip': '皮鞭', 'broom': '竹扫把'}
            wid = args[0]
            if names[wid] in '\n'.join(self.carried()):
                return True
            if self.p.room() != HOME and not self.go(HOME):      # what the others left lies on the floor of 城隍庙
                return False
            if '附近没有' not in self.cmd('get %s' % wid, 0.6, 2.0) and names[wid] in '\n'.join(self.carried()):
                self.note('（%s 是在地上捡的）' % names[wid])
                return True
            if wid == 'bamboo sword' and self.go(STORAGE):
                return '附近没有' not in self.cmd('get bamboo sword', 0.6, 2.0)      # the school's free rack
            if (wid, 'weaponor') not in T.GOODS:
                self.note('（%s：既没带在身上，附近也没有，兵器屋也不卖）' % names[wid])
                return False
            item, vendor, room, price = T.GOODS[(wid, 'weaponor')]
            ok = self.go(room) and self.earn(price) and self.do(('buy', item, vendor))
            self.note('（%s：%s）' % (names[wid], '兵器屋买成' if ok else '没买成'))
            return ok
        if kind == 'stepout':              # out of the dummy's room to the north: the fight is over
            self.cmd('north', 0.8, 2.5)
            self.pump(3)
            self.flush('走开以后')
            return self.p.room() != DUMMY
        if kind == 'dirs':                 # dirs <[方向…]> <房间>: step by step where the planner has no way
            ok, r = S.steps(self.p, list(args[0]), args[1])
            self.note('一步步走 %s → %s：%s（%s）' % (' '.join(args[0]), args[1], '到了' if ok else '没到', r))
            return ok
        if kind == 'rest':                 # rest: stand by until 精、气、神 are within 2 of their effective values
            for _ in range(30):
                st = self.state()
                full = all(st[k][1] - st[k][0] <= 2 for k in ('gin', 'kee', 'sen'))
                self.note('   养息：' + fig(st) + ('（足了）' if full else ''))
                if full:
                    return True
                self.pump(5, every=1000)
            return False
        if kind == 'climb':                # climb: 攀铁索 between 碎石小路 and 黄石隘口尾 (either way)
            t = self.cmd('climb chain', 1.5, 3.0)
            self.pump(4)
            return self.p.room() in ('碎石小路', '黄石隘口尾')
        if kind == 'watch':                # watch <秒> <标题>: send nothing, keep what the game prints meanwhile
            self.open_mark(args[1])
            self.pump(args[0])
            self.flush()
            return True
        if kind == 'flush':                # flush [标题]: write out what was lived since the last mark
            self.flush(args[0] if args else None)
            return True
        if kind == 'wait':                 # wait <秒>: standing by, the game read all along
            self.pump(args[0])
            return True
        if kind == 'fight':                # fight <秒>: `kill dummy` where one stands, for that long
            self.open_mark('和修炼傀儡交手 %d 秒' % args[0])
            self.cmd('kill dummy', 1.0, 3.0)
            self.pump(args[0])
            return True
        if kind == 'kill':                 # kill <English id> <秒>: an ordinary kill; what lies there is listed afterwards
            self.open_mark('杀 %s' % args[0])
            self.cmd('kill %s' % args[0], 1.0, 3.0)
            for _ in range(int(args[1]) // 4):
                self.pump(3)
                if '尸体' in self.cmd('look', 0.5, 2.0) or self.p.room() == self.X.DEATH_ROOM:
                    break
            dead = self.p.room() == self.X.DEATH_ROOM
            self.flush()
            return not dead
        if kind == 'drop':
            return '丢下' in self.cmd('drop %s' % args[0], 0.5, 2.0)
        ok = T.Train.do(self, step)
        if kind == 'cmd' and args[1:] and not ok:
            self.note('（%s：没有看到预期的话）' % args[0])
            return True
        return ok

    def save_evidence(self, path):
        """The whole demonstration: who, the figures, every command with its answer, the captured fights."""
        self.flush()
        lv = self.skills()
        st = self.state()
        out = ['%s（%s）各门功夫演示' % (S.L.accounts()[self.cid]['name'], self.cid),
               '记录时间：%s' % time.strftime('%Y-%m-%d %H:%M:%S'),
               '原始日志：%s' % getattr(self.p, 'session_log', ''),
               '技能（□ = 配着的）：%s' % ' '.join('%s %d%s' % (k, v[0], '□' if v[2] else '') for k, v in sorted(lv.items())),
               fig(st), '', '==== 指令、回答和前后数字 ====', '']
        held = None
        for x in self.log:
            x = AN.sub('', x).split(' > > ')[0].rstrip()      # the answer comes twice: the command's, the buffer's
            if re.match(r'\d\d:\d\d:\d\d\s+前后：', x):
                held = x
                continue
            out.append(x)
            if held and re.match(r'\d\d:\d\d:\d\d 第 \d+ 步 ', x):
                out.append(held)
                held = None
        if held:
            out.append(held)
        for label, text in self.captures:
            lines = []
            for ln in text.splitlines():
                ln = ln.strip()
                if not ln or ln[0] in '>▼▲' or ln[:1].isascii() and not ln[:1].isalpha():
                    continue
                if ln.startswith(('精：', '气：', '神：', '食物：', '饮水：', '你目前所学过的技能')):
                    continue
                lines.append(ln)
            out += ['', '==== %s（游戏原文，按出现的先后；相同的行并成一行，括号里是次数）====' % label, '']
            cnt = collections.Counter(lines)
            seen, order = set(), []                  # as they came
            for ln in lines:
                if ln not in seen:
                    seen.add(ln)
                    order.append(ln)
            out += ['（%d）%s' % (cnt[ln], ln) for ln in order]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(out) + '\n')
        self.note('演示记录：%s' % path)


def rep(cmd, n=1, wait=2):
    """A command tried n times, a pause after each but the last."""
    out = []
    for i in range(n):
        out.append(('cmd', cmd))
        if i < n - 1:
            out.append(('wait', int(wait)))
    return out


def FIGHT(*parts):
    """In the dummy's room, these steps, then out to the north (the fight is over).  No step here may ask a question:
    `input_to` eats whatever is sent next."""
    return list(parts) + [('stepout',)]


# ---- each school, in parts --------------------------------------------------------------------------------
# What is shown, in order: the enabled 心法 and its own exert functions, the three general ones, every perform /
# cast / conjure / scribe, the arts in play (attack, dodge and parry messages against the dummy), what practice says.
# Weapons: the school's free 竹剑 (兵器储藏室); 单刀 and 皮鞭 from the 兵器屋 of 绮云镇 (500 文 each), left at 城隍庙 for
# the next one; a staff is sold nowhere - 茅山道 takes the 竹扫把 from the sweeping monk of 塔林 (an ordinary kill,
# whose corpse serves for 驱尸) and leaves it at 城隍庙.
# Parts are run one after another where one needs what another leaves (the broom, a blade) or needs another character.

DEMOS = {
    'shikui': [                         # the tester: a short fight, to try the tool itself
        ('part', '试傀：和修炼傀儡交手 20 秒（工具自检）'),
        ('walk', DUMMY),
    ] + FIGHT(('fight', 20), ('wait', 5)) + [
        ('home',),
    ],

    'shanyan': [
        ('part', '一、登录后立刻：莲华心法运功疗伤（自己）、给茅山道真气疗伤、八识神通'),
        ('cmd', 'hp'),
        ('cmd', 'exert heal'), ('cmd', 'hp'),
        ('cmd', 'exert regenerate'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'), ('cmd', 'exert regenerate'),
        ('cmd', 'exert lifeheal maoshan'), ('cmd', 'hp'),
        ('cmd', 'conjure heart_sense on shikui'), ('wait', 8), ('cmd', 'conjure heart_sense on shikui'), ('wait', 8),
        ('cmd', 'conjure void_sense'), ('wait', 3), ('cmd', 'conjure void_sense'), ('wait', 3), ('cmd', 'conjure void_sense'),
        ('cmd', 'conjure mind_sense'), ('cmd', 'conjure light_sense'),     # named in the game's help; no file exists
        ('part', '二、游识神通：走到广场，再移回试傀身边'),
        ('walk', '广场'),
        ('cmd', 'conjure drift_sense', '移动到'), ('name', 'shikui'), ('wait', 2), ('cmd', 'look'),
        ('part', '三、持竹扫把和修炼傀儡交手（杖法配的是 cloudstaff）'),
        ('weapon', 'broom'), ('wield', 'broom'), ('cmd', 'enable staff cloudstaff'), ('cmd', 'practice staff'),
        ('walk', DUMMY), ('wield', 'broom'),
    ] + FIGHT(('fight', 90)) + [
        ('home',), ('drop', 'broom'),
    ],

    'maoshan': [
        ('part', '一、登录后立刻：谷衣心法运功疗伤（自己）；三种通用运功'),
        ('cmd', 'hp'), ('cmd', 'exert heal'), ('cmd', 'hp'),
        ('cmd', 'exert regenerate'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'), ('cmd', 'exert regenerate'),
        ('part', '二、茅山道术：阴阳眼'),
        ('cmd', 'cast astral_vision'), ('cmd', 'cast astral_vision'),      # the second: already in effect
        ('part', '三、在城隍庙拿桃符纸，画僵尸追魂符'),
        ('cmd', 'get paper seal'), ('cmd', 'get paper seal'),
        ('cmd', 'scribe haunt on paper seal for dummy'), ('cmd', 'inventory'),
        ('part', '四、塔林：杀扫地僧，从尸体里取竹扫把，对尸体驱尸，贴僵尸追魂符'),
        ('weapon', 'bamboo sword'), ('wield', 'bamboo sword'), ('cmd', 'enable sword scratching'),
        ('walk', '塔林'), ('cmd', 'look'),
        ('kill', 'work bonze', 90),
        ('get', 'broom from corpse'), ('cmd', 'look'),
        ('cmd', 'cast animate on corpse'), ('wait', 3), ('cmd', 'look'),
        ('cmd', 'attach'), ('wait', 12), ('cmd', 'look'), ('cmd', 'hp'),
        ('part', '五、画阴界传送符（只画不用：用了会丢下所有东西、落到鬼门关）'),
        ('cmd', 'scribe earth-warp on paper seal'), ('cmd', 'inventory'),
        ('part', '六、对修炼傀儡：三种咒箭、召唤天将；灵神诀'),
        ('walk', DUMMY), ('wield', 'bamboo sword'),
    ] + [
        ('cmd', 'cast netherbolt on dummy'), ('wait', 4),
        ('cmd', 'cast drainerbolt on dummy'), ('wait', 4),
        ('cmd', 'cast feeblebolt on dummy'), ('wait', 4),
        ('fight', 10),
    ] + rep('cast invocation', 6, 6) + [
        ('wait', 12), ('fight', 20), ('stepout',),
    ] + [
        ('cmd', 'exert concentrate'), ('cmd', 'exert concentrate'),       # 灵神诀: 内力 → 法力
        ('part', '七、三清归真剑法在交手里；练茅山道术'),
        ('walk', DUMMY),
    ] + FIGHT(('fight', 90)) + rep('practice spells', 3, 5) + [
        ('drop', 'sheet'),                                  # the 阴界传送符 stays here, out of everybody's way
        ('home',), ('drop', 'broom'),
        ('part', '八、补做（第一遍在客栈登录，城隍庙的桃符纸没拿到）：桃符纸、僵尸追魂符、贴符、阴界传送符'),
        ('walk', HOME), ('cmd', 'get paper seal'), ('cmd', 'get paper seal'), ('cmd', 'inventory'),
        ('cmd', 'scribe haunt on paper seal for dummy'), ('cmd', 'inventory'),
        ('walk', '塔林'), ('cmd', 'look'),
        ('kill', 'work bonze', 90),
        ('cmd', 'cast animate on corpse'), ('wait', 3), ('cmd', 'attach'), ('wait', 6), ('cmd', 'look'),
        ('cmd', 'scribe earth-warp on paper seal'), ('cmd', 'inventory'),
        ('drop', 'sheet'),                                  # never `attach` this one: it drops everything and sends one to 鬼门关
        ('home',),
        ('part', '九、补做：阴界传送符（只画不用；上一遍贴符时僵尸反过来打人，画不成）'),
        ('walk', HOME), ('cmd', 'get paper seal'),
        ('cmd', 'scribe earth-warp on paper seal'), ('cmd', 'inventory'),
        ('drop', 'sheet'),
        ('home',),
        ('part', '十、补做：阴界传送符（画符的写法必须带 for，上一遍没带）'),
        ('walk', HOME), ('cmd', 'get paper seal'),
        ('cmd', 'scribe earth-warp on paper seal for maoshan'), ('cmd', 'inventory'),
        ('drop', 'sheet'),
        ('home',),
    ],

    'juechen': [
        ('part', '一、绝尘心法的通用运功；奇门遁甲之术在战斗外'),
        ('cmd', 'exert regenerate'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'), ('cmd', 'exert regenerate'),
        ('cmd', 'cast dun on shikui'), ('cmd', 'cast saveme'),
        ('part', '二、对修炼傀儡：召唤天将、困住对方、把自己遁走'),
        ('walk', DUMMY), ('cmd', 'kill dummy'),
    ] + rep('cast saveme', 4, 9) + [
        ('wait', 12), ('fight', 25),
    ] + rep('cast dun on dummy', 2, 5) + [
        ('wait', 6),
        ('until', 'cast dun on juechen', '疾', 5), ('wait', 3), ('cmd', 'look'),      # now at 城隍庙
        ('flush', '召唤天将、困住对方、把自己遁走'),
        ('part', '三、金刚杖法（竹扫把）'),
        ('weapon', 'broom'), ('wield', 'broom'), ('cmd', 'enable staff jingang-staff'), ('cmd', 'practice staff'),
        ('walk', DUMMY), ('wield', 'broom'),
    ] + FIGHT(('fight', 90)) + [
        ('home',), ('drop', 'broom'),
    ],

    'fengshan': [
        ('part', '一、登录后立刻：封山派内功运功疗伤（自己）；通用运功；打坐；练内功'),
        ('cmd', 'hp'), ('cmd', 'exert heal'), ('cmd', 'hp'),
        ('cmd', 'exert regenerate'), ('cmd', 'exercise 20'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'),
        ('cmd', 'exert regenerate'),
        ('cmd', 'practice force'),
        ('part', '二、剑法、招架、轻功、拳法'),
        ('weapon', 'bamboo sword'), ('wield', 'bamboo sword'), ('cmd', 'enable sword fonxansword'),
        ('cmd', 'enable parry fonxansword'), ('cmd', 'enable dodge chaos-steps'), ('cmd', 'practice sword'),
        ('unwield',), ('cmd', 'practice parry'), ('cmd', 'practice dodge'),
        ('cmd', 'enable unarmed liuh-ken'), ('cmd', 'practice unarmed'),
        ('walk', DUMMY), ('wield', 'bamboo sword'),
    ] + FIGHT(
        ('fight', 90),                                      # 封山剑法, 倒乱七星步, 封山剑法 parrying
        ('cmd', 'perform sword.counterattack'), ('wait', 4), ('cmd', 'perform sword.counterattack'), ('wait', 4),
        ('cmd', 'perform sword.fakefault'), ('wait', 8), ('cmd', 'perform sword.fakefault'), ('wait', 8),
        ('cmd', 'perform sword.swordjab'), ('wait', 4), ('cmd', 'perform sword.swordjab'), ('wait', 4),
        ('cmd', 'perform sword.powerfocus'),                # named nowhere in the files: what the game says
        ('unwield', 'sword'), ('fight', 60),               # 柳家拳法
    ) + [
        ('cmd', 'team form spider-array'), ('cmd', 'team form'),
        ('home',),
        ('part', '三、补做：空手练柳家拳法（上一遍放下武器时没写武器名，剑还在手里）'),
        ('cmd', 'enable unarmed liuh-ken'), ('cmd', 'practice unarmed'),
        ('walk', DUMMY),
    ] + FIGHT(('fight', 45)) + [
        ('home',),
    ],

    'wanyue': [
        ('part', '一、意寒神功的通用运功'),
        ('cmd', 'exert regenerate'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'), ('cmd', 'exert regenerate'),
        ('part', '二、鞭法、轻功、指法'),
        ('weapon', 'whip'), ('wield', 'whip'), ('cmd', 'enable whip snowwhip'), ('cmd', 'practice whip'),
        ('unwield',), ('cmd', 'practice dodge'), ('cmd', 'practice unarmed'),
        ('walk', DUMMY), ('wield', 'whip'),
    ] + FIGHT(
        ('fight', 90),                                      # 寒雪鞭法, 七宝天岚舞 (dodging), base parry
        ('cmd', 'exert chillgaze'), ('wait', 6), ('cmd', 'exert chillgaze'), ('wait', 6),
        ('cmd', 'exert chillgaze'), ('wait', 6),
        ('unwield', 'whip'), ('fight', 60),                # 柔虹指
    ) + [
        ('home',),
        ('part', '三、补做：放下鞭子，空手练柔虹指、空手交手；运功强度加上去以后再使意寒睨'),
        ('unwield', 'whip'), ('cmd', 'enable unarmed tenderzhi'), ('cmd', 'practice unarmed'),
        ('walk', DUMMY),
    ] + FIGHT(('fight', 45)) + [
        ('weapon', 'whip'), ('wield', 'whip'), ('walk', DUMMY),
    ] + FIGHT(
        ('cmd', 'enforce 30'), ('cmd', 'hp'), ('fight', 5),
        ('cmd', 'exert chillgaze'), ('wait', 8), ('cmd', 'exert chillgaze'), ('wait', 8),
        ('cmd', 'enforce 0'),                           # the strength of the blows back to nothing
    ) + [
        ('home',),
    ],

    'buxuan': [
        ('part', '一、剑法、轻功'),
        ('weapon', 'bamboo sword'), ('wield', 'bamboo sword'), ('cmd', 'enable sword mystsword'),
        ('cmd', 'enable parry mystsword'), ('cmd', 'practice sword'),
        ('unwield',), ('cmd', 'practice dodge'),
        ('part', '二、步玄心法的通用运功'),
        ('cmd', 'exert regenerate'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'), ('cmd', 'exert regenerate'),
        ('walk', DUMMY), ('wield', 'bamboo sword'),
    ] + FIGHT(
        ('fight', 90),                                      # 小步玄剑, 步玄七诀 (dodging)
        ('cmd', 'perform move.hasten'), ('wait', 8), ('cmd', 'perform move.hasten'), ('wait', 8),
        ('cmd', 'perform dodge.hasten'), ('wait', 8),
    ) + [
        ('home',),
    ],

    'tianxie': [
        ('part', '一、天邪神功：发力（持续 有效内功 秒，自己收功）、压杀气'),
        ('cmd', 'hp'), ('cmd', 'exert powerup'), ('cmd', 'hp'), ('cmd', 'exert powerup'), ('watch', 150, '发力持续期间，直到自己收功'),
        ('cmd', 'hp'), ('cmd', 'exert powerfade'), ('cmd', 'hp'),
        ('cmd', 'exert recover'), ('cmd', 'exert regenerate'),
        ('part', '二、剑法、掌法、身法'),
        ('weapon', 'bamboo sword'), ('wield', 'bamboo sword'), ('cmd', 'enable sword six-chaos-sword'),
        ('cmd', 'practice sword'),
        ('unwield', 'sword'), ('cmd', 'enable unarmed celestrike'), ('cmd', 'practice unarmed'), ('cmd', 'practice dodge'),
        ('walk', DUMMY), ('wield', 'bamboo sword'),
    ] + FIGHT(
        ('fight', 90),                                      # 六阴追魂剑, 火蝠身法 (dodging)
        ('unwield',), ('fight', 60),                        # 天邪掌法
    ) + [
        ('weapon', 'blade'), ('walk', DUMMY), ('wield', 'blade'),     # 萧辟尘 teaches no blade art: the base art alone
    ] + FIGHT(('fight', 30)) + [
        ('cmd', 'exert powerup'), ('wait', 3), ('walk', DUMMY), ('wield', 'bamboo sword'),
    ] + FIGHT(
        ('fight', 10),
        ('cmd', 'exert roar'), ('wait', 12),                # last of all: everything in the room turns on him
    ) + [
        ('watch', 150, '第二次发力直到自己收功'), ('cmd', 'hp'), ('cmd', 'exert powerfade'), ('cmd', 'hp'),
        ('home',), ('drop', 'blade'),
        ('part', '三、补做：空手的天邪掌法（教练场里的武馆弟子和李火狮被虎啸惹恼了，换到塔林对扫地僧）'),
        ('unwield', 'sword'), ('cmd', 'enable unarmed celestrike'),
        ('walk', '塔林'),
    ] + [
        ('kill', 'work bonze', 120),
    ] + [
    ],

    'huazi': [
        ('part', '一、伏蛟功的通用运功；到井边（有水处）练伏蛟功'),
        ('cmd', 'exert regenerate'), ('cmd', 'exert recover'), ('cmd', 'exert refresh'), ('cmd', 'exert regenerate'),
        ('to', '工作站2'),                                  # 伏蛟功 is practised where there is water
    ] + rep('practice force', 3, 5) + [
        ('part', '二、油流麻香手'),
        ('cmd', 'enable unarmed spicyclaw'), ('cmd', 'practice unarmed'),
        ('via', DUMMY),
    ] + FIGHT(
        ('fight', 90),
        ('cmd', 'enforce 80'), ('fight', 60),               # the art's hit effect wants a damage bonus of 100
    ) + [
        ('part', '三、基本刀法、基本杖法（陆得财不教刀法、杖法的特殊功夫）'),
        ('weapon', 'blade'), ('wield', 'blade'), ('walk', DUMMY),
    ] + FIGHT(('fight', 45)) + [
        ('unwield', 'blade'), ('weapon', 'broom'), ('wield', 'broom'), ('walk', DUMMY),
    ] + FIGHT(('fight', 45)) + [
        ('home',), ('drop', 'broom'), ('drop', 'blade'),
        # 18:05 run: `enforce 80` was refused (at most the effective 基本内功 ÷ 2), so the hit effect was never seen; and
        # with 单刀 / 竹扫把 the character did not attack once (no special art enabled for the weapon's skill)
        ('part', '四、补做：运功强度的上限；油流麻香手加上内力（碎骨的消息）；没有配特殊功夫时的基本拳脚、基本刀法'),
        ('walk', DUMMY), ('cmd', 'enable unarmed spicyclaw'),
        ('cmd', 'enforce 76'), ('cmd', 'enforce 75'), ('cmd', 'hp'),
    ] + FIGHT(
        ('fight', 75), ('cmd', 'enforce none'), ('cmd', 'hp'),
        ('flush', '运功强度 75 交手，然后撤掉'),
        ('cmd', 'enable unarmed none'),
        ('fight', 40),
    ) + [
        ('weapon', 'blade'), ('wield', 'blade'), ('walk', DUMMY),
    ] + FIGHT(('fight', 40)) + [
        ('home',), ('drop', 'blade'),
        ('part', '五、enable 内功心法会把内力清空（代码这样写，试一次）'),
        ('cmd', 'hp'), ('cmd', 'enable force serpentforce'), ('cmd', 'hp'),
    ],

    'zhenyuan': [
        ('part', '一、振远镖局：没有内功心法，运功和打坐都被拒绝'),
        ('cmd', 'exert recover'), ('cmd', 'exercise 30'), ('cmd', 'exert regenerate'),
        ('part', '二、春风快意刀'),
        ('weapon', 'blade'), ('wield', 'blade'), ('cmd', 'enable blade spring-blade'),
        ('cmd', 'enable parry spring-blade'), ('cmd', 'practice blade'),
        ('walk', DUMMY), ('wield', 'blade'),
    ] + FIGHT(('fight', 90), ('cmd', 'enforce 50'), ('fight', 60)) + [     # 春风快意刀
        ('home',), ('drop', 'blade'),
        ('part', '三、总镖头陈天星的推荐信（按代码：抬西大街的石狮掉进神秘洞穴，杀护草神兽得忘忧草，交陈剑秋换信，'
                 '信送京师振远总局）'),
        ('walk', '西大街'), ('cmd', 'look statue'),
        ('until', 'lift statue', '神秘洞穴', 8),
        ('kill', 'guarder', 120),
        ('get', 'grass from corpse'), ('cmd', 'inventory'),
        ('cmd', 'smell grass'), ('cmd', 'look'),
        ('cmd', 'give grass to guardman'), ('cmd', 'inventory'),
        ('walk', '饮风客栈'),
        ('dirs', ('east', 'south', 'west', 'west', 'west', 'southwest'), '碎石小路'),
        ('rest',),
        ('climb',),
        ('dirs', ('southwest', 'south', 'south'), '隘口中道'),
        ('dirs', ('south',) * 7, '三叉路口3'),
        ('dirs', ('south',) * 5, '十字路口2'),
        ('dirs', ('south', 'south', 'east', 'north'), '振远总局'),
        ('cmd', 'look'), ('cmd', 'give letter to master chen'), ('cmd', 'score'),
        ('part', '四、原路回来（往上攀铁索更费精气神）'),
        ('dirs', ('south', 'west', 'north', 'north'), '十字路口2'),
        ('dirs', ('north',) * 5, '三叉路口3'),
        ('dirs', ('north',) * 7, '隘口中道'),
        ('dirs', ('north', 'north', 'northeast'), '黄石隘口尾'),
        ('rest',),
        ('climb',),
        ('walk', '城隍庙'),
    ],
}


def stand(cid, room, minutes):
    """Stand in a room for so long, awake (`hp` now and then): the patient and the target of other schools' arts."""
    code = 0
    with S.session(cid) as (p, X, txlib):
        state, st, here = S.body(p, X, txlib)
        print('登录在：%s（%s）' % (here, state))
        if state != 'ok':
            return 2
        B = T.Train(p, X, txlib, cid)
        if p.room() != room and not B.go(room):
            return 2
        t0 = time.time()
        try:
            while time.time() - t0 < minutes * 60:
                if os.path.exists(S.stop_file(cid)):
                    os.remove(S.stop_file(cid))
                    break
                time.sleep(20)
                st = B.hp()
                B.note(fig(st) + '  水 %d  食物 %d' % (st['water'][0], st['food'][0]))
                if p.room() == X.DEATH_ROOM:
                    print('死了')
                    code = 2
                    break
        except KeyboardInterrupt:
            pass
        finally:
            B.go(HOME)
            print('> save: %s' % ' '.join(S.say(p, X, 'save', 0.6, 2.5).split())[:80])
            B.save_log('stand')
    return code


def main(argv):
    if not argv or argv[0] not in DEMOS:
        print(__doc__)
        return 1
    cid, rest = argv[0], argv[1:]
    if rest and rest[0] == '--stand':
        return stand(cid, rest[1], int(rest[2]) if len(rest) > 2 else 30)
    steps = DEMOS[cid]
    pick = None
    for a in rest:
        if a.isdigit() or ',' in a:
            pick = set(int(x) for x in a.split(','))
    if pick:
        parts = [i for i, st in enumerate(steps) if st[0] == 'part']
        bounds = parts + [len(steps)]
        steps = [st for n in sorted(pick) for st in steps[bounds[n - 1]:bounds[n]]]
    for i, st in enumerate(steps, 1):
        print('%3d %s' % (i, ' '.join(str(x) for x in st)))
    if '--list' in rest:
        return 0
    name = '演示-%s-%s-%s.txt' % (T.SCHOOLS.get(cid, {}).get('school', '试傀'), cid, time.strftime('%Y%m%d-%H%M%S'))
    return T.run_steps(cid, steps, title='demo-' + cid, evidence=os.path.join(EV, name), cls=Demo, stock=False,
                       stop_on_fail=False)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
