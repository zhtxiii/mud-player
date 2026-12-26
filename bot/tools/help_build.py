#!/usr/bin/env python3
"""help_build.py - put the player's guide (玩家攻略/) into the game, so that `help` shows it inside the MUD.

    cd bot && python3 -X utf8 tools/help_build.py            # (re)write MUD-ES2/mudlib/doc/guide/
    cd bot && python3 -X utf8 tools/help_build.py --check     # only report: stale files, wide lines, sizes, leftovers

What it writes (UTF-8 like the rest of the mudlib, LF, no line wider than 76 columns - a Chinese character is 2):
  index          what `help` alone prints: how to ask, the chapters
  topics         "topic<TAB>chapter<TAB>section": chapter names and numbers, and the names of the old help topics
  00 .. 15       a whole chapter (00 is the guide's README);  NN.S  section S of chapter NN
  cmd/<name>     one entry per command of 指令大全 (写法 / 作用 / 要注意, what the errata and the list of known
                 defects say about it, where else to read) and per English skill name of 技能一览
  /cmds/usr/help.c reads these.  The text files take effect as soon as they are written; help.c itself only after
  `update /cmds/usr/help.c` or a restart.  The Markdown stays the source: change it, run this, commit both.
"""
import glob
import io
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(ROOT, '玩家攻略')
OUT = os.path.join(ROOT, 'MUD-ES2', 'mudlib', 'doc', 'guide')
W = 76                                     # a line's width in columns
MAX_BYTES = 190000                         # the driver reads at most 200000 bytes (config: maximum read file size)

BAR = '═' * (W // 2)
RULE = '─'
NO_START = set('，。、；：？！）〉》」』】”’·…%,.;:?!)]}')      # a line does not begin with these
NO_END = set('（〈《「『【“‘([{')                                # nor end with these


# ---- text ----------------------------------------------------------------------------------------------------------------
def cw(ch):
    return 2 if unicodedata.east_asian_width(ch) in ('W', 'F', 'A') else 1


def width(s):
    return sum(cw(c) for c in s)


def rule(n):
    return RULE * (n // 2) + ('-' if n % 2 else '')


def inline(s):
    """Markdown inside a line -> plain text."""
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', s)          # [text](target) -> text
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = s.replace('\\|', '|')
    s = s.replace('**', '').replace('`', '')
    s = re.sub(r'~~(.+?)~~', r'\1', s)
    for k in range(len(s) - 2, -1, -1):                 # a space between two wide characters (where ** stood)
        if s[k] == ' ' and 0 < k < len(s) - 1 and cw(s[k - 1]) == 2 and cw(s[k + 1]) == 2:
            s = s[:k] + s[k + 1:]
    return s.strip()


def tokens(s):
    """Units that are never cut: one wide character, or a run of the others (a word, a number, brackets)."""
    out, cur = [], ''
    for ch in s:
        if ch == ' ':
            if cur:
                out.append(cur)
                cur = ''
            out.append(' ')
        elif cw(ch) == 2:
            if cur:
                out.append(cur)
                cur = ''
            out.append(ch)
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def wrap(text, width_=W, first='', hang=''):
    """Lines of at most width_ columns: the first begins with `first`, the others with `hang`."""
    hangw = width(hang)
    lines, cur, curw = [], [first], width(first)
    space = False
    for t in tokens(text):
        if t == ' ':
            if len(cur) > 1:
                space = True
            continue
        tw = width(t)
        if len(cur) > 1 and curw + (1 if space else 0) + tw > width_:
            carry = []
            while len(cur) > 2:                             # what goes down to the next line
                if cur[-1][-1] in NO_END:                   # an opening mark goes with what follows it
                    carry.insert(0, cur.pop())
                elif (carry[0] if carry else t)[0] in NO_START or carry[:1] == [' ']:   # a closing mark (with the
                    carry.insert(0, cur.pop())              # space before it) stays with what precedes it
                else:
                    break
            if carry and all(c == ' ' or c[0] in NO_START for c in carry) and len(cur) > 2:
                carry.insert(0, cur.pop())                  # a line of closing marks only: bring a word along
            if len(carry) > 1 and carry[0] == ' ' and cw(carry[1]) == 2 and cw(cur[-1]) == 2:
                del carry[0]                                # a space that stood where Markdown syntax was
            lines.append(''.join(cur).rstrip())
            cur, curw = [hang] + carry, hangw + sum(width(c) for c in carry)
            space = False
        if space:
            cur.append(' ')
            curw += 1
        space = False
        while curw + tw > width_ and (len(cur) > 1 or tw > width_ - hangw):     # a unit too long for a line: cut it
            piece = ''
            for ch in t:
                if curw + cw(ch) > width_:
                    break
                piece += ch
            lines.append(''.join(cur))
            cur, curw = [hang], hangw
            t = t[len(piece):]
            tw = width(t)
        cur.append(t)
        curw += tw
    if len(cur) > 1 and ''.join(cur).strip():
        lines.append(''.join(cur).rstrip())
    return lines


def blank(out):
    if out and out[-1] != '':
        out.append('')


# ---- Markdown -------------------------------------------------------------------------------------------------------------
def split_row(line):
    line = line.strip()
    if line.startswith('|'):
        line = line[1:]
    if line.endswith('|'):
        line = line[:-1]
    cells, cur, code = [], '', False
    for ch in line:
        if ch == '`':
            code = not code
        if ch == '|' and not code:
            cells.append(cur)
            cur = ''
        else:
            cur += ch
    cells.append(cur)
    return [c.strip() for c in cells]


def join_lines(parts):
    out = ''
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if out and cw(out[-1]) == 2 and cw(p[0]) == 2:
            out += p
        else:
            out += (' ' if out else '') + p
    return out


def parse(md):
    """Markdown -> blocks: ('h1'..'h4', text) ('p', text) ('li', level, marker, text) ('code', lines) ('table', header, rows)."""
    lines = md.split('\n')
    blocks, para = [], []
    i = 0
    li_line = -2                                      # the line number of the last list item

    def flush():
        if para:
            blocks.append(('p', join_lines(para)))
            del para[:]
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if s.startswith('```'):
            flush()
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code.append(lines[i])
                i += 1
            blocks.append(('code', code))
            i += 1
            continue
        if not s:
            flush()
            i += 1
            continue
        m = re.match(r'^(#{1,4})\s+(.*?)\s*$', ln)
        if m:
            flush()
            blocks.append(('h%d' % len(m.group(1)), m.group(2)))
            i += 1
            continue
        if ln.lstrip().startswith('|') and i + 1 < len(lines) and re.match(r'^\s*\|[\s:|-]+\|\s*$', lines[i + 1]):
            flush()
            header = split_row(ln)
            i += 2
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith('|') and lines[i].strip():
                rows.append(split_row(lines[i]))
                i += 1
            blocks.append(('table', header, rows))
            continue
        if re.match(r'^(-{3,}|\*{3,})$', s):
            flush()
            i += 1
            continue
        m = re.match(r'^(\s*)([-*+]|\d+\.)\s+(.*)$', ln)
        if m:
            flush()
            blocks.append(('li', len(m.group(1)) // 2, m.group(2), m.group(3).strip()))
            li_line = i
            i += 1
            continue
        if blocks and blocks[-1][0] == 'li' and not para and i == li_line + 1:   # the rest of a list item, next line
            k = blocks.pop()
            blocks.append(('li', k[1], k[2], k[3] + ' ' + s))
            i += 1
            continue
        para.append(s)
        i += 1
    flush()
    return blocks


def render_blocks(blocks):
    out = []
    last = None
    for b in blocks:
        if not (b[0] == 'li' and last == 'li'):
            blank(out)
        k = b[0]
        if k == 'h3':
            out.extend(wrap('◆ ' + inline(b[1]), hang='  '))
        elif k == 'h4':
            out.extend(wrap('◇ ' + inline(b[1]), hang='  '))
        elif k == 'p':
            out.extend(wrap(inline(b[1])))
        elif k == 'li':
            level, marker, text = b[1], b[2], b[3]
            mk = ('• ' if level == 0 else '  ' * level + '◦ ') if marker in '-*+' else '  ' * level + marker + ' '
            out.extend(wrap(inline(text), first=mk, hang=' ' * width(mk)))
        elif k == 'code':
            for l in b[1]:
                if l.strip():
                    out.extend(wrap(l.strip(), first='  ', hang='      '))
        elif k == 'table':
            out.extend(render_table(b[1], b[2]))
        last = k
    return out


def fmt(cells, widths):
    return '  '.join(cells[i] + ' ' * (widths[i] - width(cells[i])) for i in range(len(widths))).rstrip()


def grid(header, rows, widths):
    return [fmt(header, widths), '  '.join(rule(w) for w in widths)] + [fmt(r, widths) for r in rows]


def wrapped_grid(header, rows, widths):
    """Slightly too wide for the screen: the longest columns are narrowed and their cells wrap."""
    n = len(widths)
    ws = widths[:]
    while sum(ws) > W - 2 * (n - 1):
        i = ws.index(max(ws))
        if ws[i] <= 4:
            break
        ws[i] -= 1
    out = [fmt(header, ws), '  '.join(rule(w) for w in ws)]
    for ri, r in enumerate(rows):
        parts = [wrap(c, width_=ws[i]) or [''] for i, c in enumerate(r)]
        for k in range(max(len(p) for p in parts)):
            out.append(fmt([(p[k] if k < len(p) else '') for p in parts], ws))
        if max(len(p) for p in parts) > 1 and ri < len(rows) - 1:
            out.append('  '.join('·' * (w // 2) for w in ws))
    return out


def record_long(header, row):
    """A row whose cells are sentences: the first cell names it, every other cell gets a line of its own."""
    out = wrap(row[0] or '·', first='▶ ', hang='  ')
    for h, c in zip(header[1:], row[1:]):
        if c not in ('', '—'):
            out.extend(wrap((h + '：' if h else '') + c, first='    ', hang='      '))
    return out


def record_compact(header, row):
    """A row of many short cells: the first cell names it, the others follow labelled, several to a line."""
    out = wrap(row[0] or '·', first='▶ ', hang='  ')
    items = [((h + '：' if h else '') + c) for h, c in zip(header[1:], row[1:]) if c not in ('', '—')]
    line, lines = '', []
    for it in items:
        if line and width(line) + 2 + width(it) <= W - 4:
            line += '　' + it
        else:
            if line:
                lines.append(line)
            line = it
    if line:
        lines.append(line)
    for l in lines:
        out.extend(wrap(l, first='    ', hang='      '))
    return out


def render_table(header, rows):
    header = [inline(h) for h in header]
    n = len(header)
    rows = [[inline(c) for c in r] + [''] * n for r in rows]
    rows = [r[:n] for r in rows]
    widths = [max([width(header[i])] + [width(r[i]) for r in rows]) for i in range(n)]
    natural = sum(widths) + 2 * (n - 1)
    if natural <= W:
        return grid(header, rows, widths)
    if natural <= W + 24:
        return wrapped_grid(header, rows, widths)
    rec = record_compact if (n >= 4 or max(widths) <= 40) else record_long
    out = []
    for r in rows:
        out.extend(rec(header, r))
    return out


# ---- chapters -------------------------------------------------------------------------------------------------------------
SHORT = {                                  # one line per chapter for the index
    '01': '原来的帮助错在哪里（留作记录）',
    '02': '建人物、第一天照着做、新手最容易栽的跟头',
    '03': '全部 75 条指令的写法和要注意的地方',
    '04': '新人物、天赋、精气神、内力、经验、年龄、称号',
    '05': '等级和点数、五种涨技能的办法、潜能、拜师叛师',
    '06': '切磋和真打、三项战力、伤害、逃命、杀气、组队',
    '07': '八个进得去的门派、各派教什么、怎么选',
    '08': '全部技能的英文名对照中文名、条件、花费、招式',
    '09': '各地区、路线速查表、危险、机关、水源、存盘点',
    '10': '装备规矩、武器、护具、商店、钱、吃穿、药和毒',
    '11': '朱鸿雪的杀人任务：每一档的全部任务表',
    '12': '会送命、丢东西的事，死了怎么办，毛病和绕法',
    '13': '游戏原有的三篇背景设定原文',
    '14': '气和内力怎么互换、内功多少级循环才合得上',
    '15': '九个门派的功夫真的用了一遍：原话、花费、效果',
}


def load_chapter(num, name, md):
    blocks = parse(md)
    title = next((inline(b[1]) for b in blocks if b[0] == 'h1'), name)
    ch = dict(num=num, name=name, title=title, intro=[], sections=[])
    for b in blocks:
        if b[0] == 'h1':
            continue
        if b[0] == 'h2':
            ch['sections'].append(dict(h=inline(b[1]), blocks=[]))
        elif ch['sections']:
            ch['sections'][-1]['blocks'].append(b)
        else:
            ch['intro'].append(b)
    parts = re.split(r'^## (.*)$', md, flags=re.M)             # the raw text of each section, to look things up
    ch['raw'] = [parts[i + 1] for i in range(1, len(parts), 2)]
    assert len(ch['raw']) == len(ch['sections']), (name, len(ch['raw']), len(ch['sections']))
    return ch


def load():
    chs = []
    for path in sorted(glob.glob(os.path.join(SRC, '[0-9][0-9]-*.md'))):
        base = os.path.basename(path)[:-3]
        chs.append(load_chapter(base[:2], base[3:], io.open(path, encoding='utf-8').read()))
    chs.insert(0, load_chapter('00', '攻略', io.open(os.path.join(SRC, 'README.md'), encoding='utf-8').read()))
    return chs


def heading_line(text):
    return text + ' ' + RULE * max(3, (W - width(text) - 1) // 2)


SHORTNAME = {'12': '生存须知'}               # what the other chapters call it (README: the name in brackets)


def short_ref(ch, si):
    """《战斗》五 - the number the section's heading carries itself; 《任务》第1节 when it has none."""
    m = re.match(r'^([一二三四五六七八九十]+)、', ch['sections'][si - 1]['h'])
    return '《%s》%s' % (SHORTNAME.get(ch['num'], ch['name']), m.group(1) if m else '第%d节' % si)


def full_ref(ch, si):
    return '《%s》%s' % (SHORTNAME.get(ch['num'], ch['name']), ch['sections'][si - 1]['h'])


def chapter_lines(ch, whole=True, sec=None):
    """The text of a whole chapter, or of one of its sections."""
    out = []
    if whole:
        head = '《玩家攻略》· ' + ch['title'] if ch['num'] == '00' else '《玩家攻略》第 %d 章 · %s' % (int(ch['num']), ch['title'])
        out += [BAR, head, BAR, '']
        n = len(ch['sections'])
        if n > 1:
            out.append('这一章有 %d 节。只看一节：help %s <节号>；其他章：help' % (n, ch['name']))
            out.append('')
        if n > 3:
            for i, s in enumerate(ch['sections'], 1):
                out.append('  %2d  %s' % (i, s['h']))
            out.append('')
        out.extend(render_blocks(ch['intro']))
    else:
        out += ['《玩家攻略》· %s · 第 %d 节' % (ch['title'], sec), '']
    for i, s in enumerate(ch['sections'], 1):
        if whole or i == sec:
            blank(out)
            out.append(heading_line(s['h']))
            out.extend(render_blocks(s['blocks']))
    while out and out[-1] == '':
        out.pop()
    return out


# ---- entries: commands and skills -----------------------------------------------------------------------------------------
def cross_refs(chs, name, skip):
    """Where else a word is mentioned: up to five sections, the most mentioned first."""
    pat = re.compile(r'(?<![A-Za-z0-9_-])%s(?![A-Za-z0-9_-])' % re.escape(name))
    hits = []
    for ci, ch in enumerate(chs):
        if ch['num'] in skip:
            continue
        for si, raw in enumerate(ch['raw'], 1):
            n = len(pat.findall(raw))
            if n:
                hits.append((-n, ci, si))
    hits.sort()
    return [short_ref(chs[ci], si) for _, ci, si in hits[:5]]


def build_entries(chs):
    entries = {}

    def get(name):
        return entries.setdefault(name, dict(title=name, src='', fields=[], extras=[], errata=[], defects=[], skill=False))

    def tables(ch):
        for si, s in enumerate(ch['sections'], 1):
            for b in s['blocks']:
                if b[0] == 'table':
                    yield si, b[1], b[2]

    ch1, ch3, ch8, ch12 = chs[1], chs[3], chs[8], chs[12]
    # commands: every table of 指令大全
    for si, header, rows in tables(ch3):
        heads = [inline(h) for h in header[1:]]
        for row in rows:
            toks = re.findall(r'`([^`]+)`', row[0])
            cells = [inline(c) for c in row[1:]]
            fields = [(h, c) for h, c in zip(heads, cells) if c not in ('', '—')]
            simple = [t for t in toks if re.match(r'^[a-z_][a-z0-9_]*$', t)]
            for t in toks:
                m = re.match(r'^([a-z_][a-z0-9_]*)', t)
                if not m:
                    continue
                e = get(m.group(1))
                if t in simple:
                    e.update(src=full_ref(ch3, si), fields=fields, title=' / '.join(simple))
                else:                                     # a way of using it, e.g. `set wimpy <0 到 80>`
                    e['extras'].append((full_ref(ch3, si), [inline(t)] + [c for c in cells if c not in ('', '—')]))
    # the commands that hang in rooms: the bullets of the last section of 指令大全
    for b in ch3['sections'][-1]['blocks']:
        if b[0] == 'li':
            for t in re.findall(r'`([^`]+)`', b[3]):
                m = re.match(r'^([a-z_][a-z0-9_]*)', t)
                if m and m.group(1) not in entries:
                    e = get(m.group(1))
                    e.update(src=full_ref(ch3, len(ch3['sections'])), fields=[('', inline(b[3]))])
    # what the errata say about a command
    for si, header, rows in tables(ch1):
        if '帮助里怎么说' in [h.strip() for h in header]:
            for row in rows:
                names = [t.strip() for t in re.split('[、,，]', inline(row[0]))]
                for name in set(names) & set(entries):
                    said = inline(row[1])
                    entries[name]['errata'].append('帮助里说%s；实际：%s' % (said if said[:1] == '“' else '“%s”' % said, inline(row[2])))
    # the list of known defects
    for si, header, rows in tables(ch12):
        if len(header) > 1 and header[1].strip() == '实际情况':
            for row in rows:
                for t in re.findall(r'`([^`]+)`', row[0]):
                    m = re.match(r'^([a-z_][a-z0-9_]*)', t)
                    if m:
                        cells = [inline(c) for c in row[:3]]
                        get(m.group(1))['defects'].append('%s。实际：%s。怎么办：%s' % tuple(cells))
    # skills: every table of 技能一览 but the first (the kinds a skill can be enabled on)
    for si, header, rows in list(tables(ch8))[1:]:
        heads = [inline(h) for h in header[1:]]
        for row in rows:
            m = re.match(r'^([a-z][a-z0-9-]*)', inline(row[0]))
            if not m:
                continue
            e = get(m.group(1))
            e.update(title=inline(row[0]), src=full_ref(ch8, si), skill=True,
                     fields=[(h, inline(c)) for h, c in zip(heads, row[1:]) if inline(c) not in ('', '—')])

    texts = {}
    for name, e in entries.items():
        if not (e['fields'] or e['defects'] or e['errata']):
            continue
        src = e['src'] or (full_ref(ch12, 4) if e['defects'] else full_ref(ch1, 3))
        out = ['%s　（%s）' % (e['title'], src), rule(W)]
        for h, c in e['fields']:
            out.extend(wrap((h + '：' if h else '') + c, hang='  '))
        for where, parts in e['extras']:
            out.extend(wrap('另见%s：%s（%s）' % (where, parts[0], '；'.join(parts[1:])), hang='  '))
        if e['errata']:
            out.append('旧帮助里不对的地方：')
            for x in e['errata']:
                out.extend(wrap(x, first='  • ', hang='    '))
        if e['defects']:
            out.append('已知毛病：')
            for x in e['defects']:
                out.extend(wrap(x, first='  • ', hang='    '))
        refs = cross_refs(chs, name, skip={'00', '01', '08' if e['skill'] else '03'})
        if refs:
            out.extend(wrap('还要看：' + '、'.join(refs), hang='  '))
        texts[name] = out
    return entries, texts


# ---- topics ----------------------------------------------------------------------------------------------------------------
ALIAS = {
    '勘误': 1, '勘误表': 1, '帮助勘误': 1, '帮助勘误表': 1, 'errata': 1, '旧的帮助': 1,
    '新手': 2, '新手指南': 2, 'newbie': 2, 'start': 2, '上手': 2, '怎么玩': 2, '入门': 2,
    '指令': 3, '命令': 3, 'cmds': 3, 'command': 3, 'commands': 3,
    '说话': (3, 4), '频道': (3, 4), 'channels': (3, 4),
    '环境变量': (3, 8), '环境设定': (3, 8), 'settings': (3, 8),
    '留言板': (3, 9), '留言': (3, 9), 'board': (3, 9),
    '房间里的指令': (3, 10), '探险动作': (3, 10),
    '人物': 4, '数值': 4, '属性': 4, 'stats': 4, 'setup': 4, 'whatsnew': 4, '新消息': 4,
    '天赋': (4, 2), 'attribute': (4, 2), 'attributes': (4, 2), 'gift': (4, 2),
    '精气神': (4, 3), 'health': (4, 3),
    '内力': (4, 4), '灵力': (4, 4), '法力': (4, 4),
    '评价': (4, 5), '综合评价': (4, 5),
    '年龄': (4, 6), '时间': (4, 6), '时辰': (4, 6),
    '称号': (4, 7), '头衔': (4, 7), 'rank': (4, 7),
    '成长': 5, 'skill': 5, '技能': 5, '怎么涨': (5, 2), '练功': (5, 2), '涨技能': (5, 2),
    '潜能': (5, 3), '门槛': (5, 4), '经验的门槛': (5, 4),
    '灵性': (5, 5), '叛师': (5, 6), '逐出': (5, 6), '逐出师门': (5, 6), '拜师叛师': (5, 6),
    '打架': 6, 'combat': 6, '伤害': (6, 5), 'damage': (6, 5), '逃命': (6, 7), '昏倒': (6, 8), '死亡': (6, 8),
    '杀气': (6, 9), '官府': (6, 9), '记仇': (6, 9), 'attitude': (6, 9), '组队': (6, 10),
    '门派': 7, '师父': 7, 'guild': 7, '拜师': (7, 1), '怎么拜师': (7, 1),
    '进不去的门派': (7, 5), '选哪一派': (7, 6), '选门派': (7, 6), 'taoist': (7, 3), '道士': (7, 3),
    '技能一览': 8, '功夫': 8, '功夫一览': 8, '武功': 8, '技能表': 8, 'martial': (8, 3), '招式': (8, 3), '外功': (8, 3),
    '内功': (8, 4), 'force': (8, 4), '法术': (8, 5), '咒文': (8, 5), 'magic': (8, 5),
    '学不到的': (8, 6), '书': (8, 7),
    '世界': 9, '路线': 9, '地图': 9, 'map': 9, '总览': (9, 1), '雪亭镇': (9, 2), '地区': (9, 3), '区域': (9, 3), 'plan': (9, 3),
    '路线表': (9, 4), '怎么走': (9, 4), '主动攻击': (9, 5), '危险': (9, 5), '不能惹': (9, 5),
    '机关': (9, 6), '陷阱': (9, 6), '水源': (9, 7), '存盘': (9, 7), '走不到': (9, 8), '房间数': (9, 9),
    '物品': 10, '装备': 10, '商店': (10, 4), '钱': (10, 5), '食物': (10, 6), '吃喝': (10, 6), '药': (10, 7), '毒': (10, 7),
    'material': 10, '零碎': (10, 8), 'weapon': (10, 2), '武器': (10, 2), 'armor': (10, 3), '护具': (10, 3),
    '杀人任务': 11, 'quest': 11, '朱鸿雪': 11, '任务表': (11, 3),
    '生存': 12, '须知': 12, '缺陷': 12, '已知缺陷': (12, 4), '毛病': (12, 4), '已知问题': (12, 4), 'bugs': (12, 4),
    '送命': (12, 1), '丢东西': (12, 2), '死了怎么办': (12, 3), '没核实': (12, 5),
    '故事': 13, '背景': 13, '背景故事': 13, 'story': 13, 'about': 13, 'theme': (13, 1), 'history': (13, 2), 'myth': (13, 3),
    '历史': (13, 2), '神话': (13, 3),
    '循环': 14, '正循环': 14, '打坐': (14, 1), '运功疗伤': (14, 1),
    '实测': 15, '演示': 15, '功夫实测': 15, '各派功夫': 15, '各派': 15, '通用运功': (15, 2), '交手': (15, 12), '没试到的': (15, 13),
    '封山剑派': (15, 3), '花紫会': (15, 4), '茅山派': (15, 5), '晚月庄': (15, 6), '山烟寺': (15, 7),
    '天邪派': (15, 8), '绝尘派': (15, 9), '步玄派': (15, 10), '振远镖局': (15, 11),
}
OLD_SKILL_DOC = {'celestial': (15, 8), 'six-chaos-sword': (15, 8), 'chaos-steps': (15, 3), 'fonxansword': (15, 3),
                 'liuh-ken': (15, 3), 'gouyee': (15, 5), 'necromancy': (15, 5), 'iceforce': (15, 6),
                 'lotusforce': (15, 7), 'essencemagic': (15, 7), 'mysterrier': (15, 10), 'perception': (8, 2),
                 'taoism': (8, 2)}


def build_topics(chs, texts):
    topics = {}
    for ch in chs[1:]:
        for t in (ch['num'], str(int(ch['num'])), ch['name']):
            topics[t] = (ch['num'], None)
    for t in ('攻略', '目录', 'readme', '00', '0'):
        topics[t] = ('00', None)
    for t in ('要紧', '十条', '十条最要紧的'):
        topics[t] = ('00', 3)
    for t, v in ALIAS.items():
        if t in topics or t in texts:                      # a chapter's own name and a command/skill entry win
            continue
        topics[t] = ('%02d' % v[0], str(v[1])) if isinstance(v, tuple) else ('%02d' % v, None)
    for t, (num, sec) in OLD_SKILL_DOC.items():
        if t not in topics and t not in texts:             # an entry of 技能一览 is fuller than the chapter's section
            topics[t] = ('%02d' % num, str(sec))
    return topics


# ---- output ---------------------------------------------------------------------------------------------------------------
def index_text(chs):
    out = [BAR, '东方故事Ⅱ · 玩家攻略（游戏里的 help 就是它）', BAR, '', '怎么看：']
    rows = [('help', '这张目录', ''), ('help <章名>', '看一整章，写章的编号也行', '例：help 新手上路、help 6'),
            ('help <章名> <节号>', '只看那一节', '例：help 战斗 5'), ('help <指令>', '一条指令', '例：help kill'),
            ('help <英文技能名>', '一门技能', '例：help fonxansword')]
    for a, b, ex in rows:
        line = '  ' + a + ' ' * max(1, 25 - width(a)) + b
        if ex:
            if width(line) + 4 + width(ex) <= W:
                line += '    ' + ex
            else:
                out.append(line)
                line = ' ' * 29 + ex
        out.append(line)
    out += ['']
    out.extend(wrap('原先帮助的主题名也能用：help newbie 就是《新手上路》，help combat 就是《战斗》。', first='提示：', hang='      '))
    out += ['']
    out.extend(wrap('看到“== 未完继续 N% ==”时回车翻页，q 退出，b 上一页。', first='注意：', hang='      '))
    out.extend(wrap('文中说“见《战斗》第六节”，在游戏里就是 help 战斗 6。', first='      ', hang='      '))
    out += ['', '各章：']
    for ch in chs[1:]:
        head = '  %2s  %s' % (ch['num'].lstrip('0'), ch['name'])
        desc = SHORT[ch['num']]
        if width(head) + 2 + width(desc) <= W:
            out.append(head + '  ' + desc)
        else:
            out.append(head)
            out.extend(wrap(desc, first=' ' * 9, hang=' ' * 9))
    out += ['', '攻略全文（Markdown 文件）在项目的 玩家攻略/ 文件夹里，内容相同。']
    return out


def write(rel, lines):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, 'w', encoding='utf-8', newline='') as fh:   # CRLF like every other file of the mudlib here
        fh.write('\r\n'.join(lines) + '\r\n')


def main(argv):
    check_only = '--check' in argv
    chs = load()
    entries, texts = build_entries(chs)
    topics = build_topics(chs, texts)
    files = {'index': index_text(chs),
             'topics': ['%s\t%s\t%s' % (t, v[0], v[1] or '-') for t, v in sorted(topics.items())]}
    for ch in chs:
        files[ch['num']] = chapter_lines(ch)
        for i in range(1, len(ch['sections']) + 1):
            files['%s.%d' % (ch['num'], i)] = chapter_lines(ch, whole=False, sec=i)
    for name, lines in texts.items():
        files[os.path.join('cmd', name)] = lines

    problems = []
    for rel, lines in files.items():
        size = sum(len(l.encode('utf-8')) + 1 for l in lines)
        if size > MAX_BYTES:
            problems.append('%s: %d bytes (more than %d)' % (rel, size, MAX_BYTES))
        for l in lines:
            if width(l) > W:
                problems.append('%s: %d columns: %s' % (rel, width(l), l[:50]))
            if re.search(r'\*\*|`|\]\(|^\s*#', l):
                problems.append('%s: markdown left: %s' % (rel, l[:50]))
    names = [os.path.basename(p)[:-2] for d in ('std', 'usr')
             for p in glob.glob(os.path.join(ROOT, 'MUD-ES2', 'mudlib', 'cmds', d, '*.c'))]
    for name in names:
        if name not in texts:
            problems.append('no entry for the command %s' % name)
    for t, (num, sec) in topics.items():
        if (num if sec is None else '%s.%s' % (num, sec)) not in files:
            problems.append('topic %s -> %s.%s: no such file' % (t, num, sec))
    stale = []
    if os.path.isdir(OUT):
        for dirpath, _, fnames in os.walk(OUT):
            for fn in fnames:
                rel = os.path.relpath(os.path.join(dirpath, fn), OUT)
                if rel not in files:
                    stale.append(rel)
    print('files: %d (chapters %d, sections %d, entries %d, topics %d) | lines %d | largest file %d bytes' % (
        len(files), len(chs), sum(len(c['sections']) for c in chs), len(texts), len(topics),
        sum(len(v) for v in files.values()),
        max(sum(len(l.encode('utf-8')) + 1 for l in v) for v in files.values())))
    for p in problems:
        print('PROBLEM', p)
    for rel in stale:
        print('stale:', rel)
    if check_only:
        return 1 if problems else 0
    for rel, lines in files.items():
        write(rel, lines)
    for rel in stale:                                      # made by an earlier run and not made any more
        os.remove(os.path.join(OUT, rel))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
