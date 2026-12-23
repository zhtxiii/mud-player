#!/usr/bin/env python3
"""patch_final_content.py - report-20261222-copy/build/content.py: the final form of the summary document (2026-12-23).

The user's last order (“把潜能耗掉，提升一下刀法，然后提升一下高级刀法。然后直接挑战柳淳风。最后总结。”) replaces the
128 standard: the plan table gets its real end, a subsection tells the blade session, the model table gets the figures
the formal bouts were fought at, and the formal bouts are counted without his refusals.  Exact replacements, each
asserted to occur once.  Run from report-20261222-copy/build.
"""
import sys

p = 'content.py'
s = open(p, encoding='utf-8').read()


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:70])
    s = s.replace(a, b)


rep('''def stretches(since):
    """how many stretches with the old man the event log counts since a moment ('YYYY-MM-DD HH:MM')."""
    return len(re.findall(r'(?m)^%s[\\s\\S]*?' % '', '')) if False else sum(
        1 for l in (F._read(F.EVENTS) or '').split('\\n') if '\\tpot\\t老者' in l and l[:16] >= since)
''', '''def stretches(since, until=None):
    """the stretches with the old man the event log counts from a moment on ('YYYY-MM-DD HH:MM'), up to another one."""
    return sum(1 for l in (F._read(F.EVENTS) or '').split('\\n')
               if '\\tpot\\t老者' in l and l[:16] >= since and (until is None or l[:16] <= until))
''')
rep("""    bl_st = stretches(bl['t0'][:16])""", """    bl_st = stretches(bl['t0'][:16], bl['t1'][:16])""")

# ---- 四：what one self-study gives at this level (measured 2026-12-23: 293 potential, 44 -> 49) --------------------------
rep("""              '每攒到 97 上下就自学一次刀法，一共 %d 段、%s 点潜能，刀法 %d → %d。四十五级上下一次自学只涨三十五点左右，'
              '比一百级时少一半，所以两百点潜能只换来三级。' % (
                  sw_lv[1], bl_st, format(bl_pot, ','), bl['blade0'], bl['blade'])),""",
    """              '每攒到 97 上下就自学一次刀法，一共 %d 段、%s 点潜能，刀法 %d → %d。四十五级上下一次自学涨三十六点左右，'
              '不到一百级时的一半，所以这些潜能换来 %d 级。' % (
                  sw_lv[1], bl_st, format(bl_pot, ','), bl['blade0'], bl['blade'], bl['blade'] - bl['blade0'])),""")

# ---- 五、装备 -------------------------------------------------------------------------------------------------------------
rep("""            ['战靴、战盔', '京师，各 22,000 文', '没买：副本只有约两万文'],
        ], [0.14, 0.46, 0.4], '装备（来源：游戏房间文件、训练日志）', ()),""",
    """            ['战靴、战盔', '京师，各 22,000 文', '没买：副本只有约两万文'],
            ['鬼头刀', '卧龙岗强盗身上（12-23 %s，副本用竹剑杀了他取下）' % (bl['t1'][11:16] if bl.get('t1') else ''),
             '只为练春风快刀：这门功夫要手里有刀才能练习；练完收起来，比试不用'],
        ], [0.14, 0.46, 0.4], '装备（来源：游戏房间文件、训练日志）', ()),""")

# ---- 六、比试模型：the opponents table ------------------------------------------------------------------------------------
rep("""        ('p', '同一副身体、同一个模型，换对手算出来的每场胜率（%）。“现在”是招架 65、剑法 91、轻功 75；“A”是三项都到 126、没有身法'
              '（改投之前的计划）；“B”是本计划：三项和倒乱七星步都到 128；“C”是经验涨到 25 万多以后、都到 137。'),
        ('table', ['对手', '现在', 'A：126，无身法', 'B：127，有身法', 'C：137，有身法', '他的特殊招'], [
            ['柳淳风', str(odds['柳淳风'][0]), str(odds['柳淳风'][1]), str(odds['柳淳风'][2]), str(odds['柳淳风'][3]), '「封」字诀：定住九拍'],
            ['骆云舟', str(odds['骆云舟'][0]), str(odds['骆云舟'][1]), str(odds['骆云舟'][2]), str(odds['骆云舟'][3]), '「玄羽乱舞」：连出七招'],
            ['带刀侍卫', str(odds['带刀侍卫'][0]), str(odds['带刀侍卫'][1]), str(odds['带刀侍卫'][2]), str(odds['带刀侍卫'][3]), '没有'],
            ['南危水', str(odds['南危水'][0]), str(odds['南危水'][1]), str(odds['南危水'][2]), str(odds['南危水'][3]), '「封」字诀七拍、运功'],
            ['於兰天武', str(odds['於兰天武'][0]), str(odds['於兰天武'][1]), str(odds['於兰天武'][2]), str(odds['於兰天武'][3]), '天邪神功：攻防 +50'],
            ['颜违', str(odds['颜违'][0]), str(odds['颜违'][1]), str(odds['颜违'][2]), str(odds['颜违'][3]), '运功'],
        ], [0.13, 0.09, 0.16, 0.16, 0.16, 0.3], '每场胜率（bot/tools/bout_sim.py，每格两万场；副本先出手、拿着竹剑；A、B、C 见上文，身法指倒乱七星步）', (1, 2, 3, 4)),
        ('p', '这张表说明了三件事。第一，在这套规则下，二十多万经验的角色对上一百万经验的 NPC，每场胜率到不了一半，'
              '不是练得不够，是特殊招的门槛按经验算。第二，练级的效果是实在的：对柳淳风从 %s%% 到 %s%%，对於兰天武从 %s%% 到 %s%%。'
              '第三，轻功特殊功夫对别的对手多赢一到两成，对柳淳风只多三个百分点（%s%% 对 %s%%）：他的「封」字诀把人定住，'
              '定住之后闪避只剩三分之一，身法再高也躲不开。所以对柳淳风，二十场里赢一场靠的是次数，不是稳赢。' % (
                  odds['柳淳风'][0], odds['柳淳风'][2], odds['於兰天武'][0], odds['於兰天武'][2], odds['柳淳风'][1], odds['柳淳风'][2])),""",
    """        ('p', '同一副身体、同一个模型，换对手算出来的每场胜率（%）。“现在”是练级之前：招架 65、剑法 91、轻功 75；“A”是三项都到 126、'
              '没有身法（改投之前的计划）；“B”是原计划：三项和倒乱七星步都到 128；“C”是经验涨到 25 万多以后、都到 137；'
              '“实战”是最后真正去比的那一副数字（招架 %d、剑法 %d / 封山剑法 %d、轻功 %d / 倒乱七星步 %d，经验 %s）。' % (
                  fa[0]['parry'], fa[0]['sword'], fa[0]['F'], fa[0]['dodge'], fa[0].get('steps') or 0, format(fa[0]['exp'], ','))),
        ('table', ['对手', '现在', 'A：126，无身法', 'B：128，有身法', 'C：137，有身法', '实战', '他的特殊招'], [
            [name] + [str(v) for v in odds[name]] + [special] for name, special in (
                ('柳淳风', '「封」字诀：定住九拍'), ('骆云舟', '「玄羽乱舞」：连出七招'), ('带刀侍卫', '没有'),
                ('南危水', '「封」字诀七拍、运功'), ('於兰天武', '天邪神功：攻防 +50'), ('颜违', '运功'))
        ], [0.11, 0.08, 0.14, 0.14, 0.14, 0.08, 0.31],
            '每场胜率（bot/tools/bout_sim.py，每格两万场；副本先出手、拿着竹剑；身法指倒乱七星步）', (1, 2, 3, 4, 5)),
        ('p', '这张表说明了三件事。第一，在这套规则下，二十多万经验的角色对上一百万经验的 NPC，每场胜率到不了一半，'
              '不是练得不够，是特殊招的门槛按经验算。第二，练级的效果是实在的：对柳淳风从 %s%% 到 %s%%，对於兰天武从 %s%% 到 %s%%。'
              '第三，轻功特殊功夫对别的对手多赢一到两成，对柳淳风只多三个百分点（%s%% 对 %s%%）：他的「封」字诀把人定住，'
              '定住之后闪避只剩三分之一，身法再高也躲不开。所以对柳淳风，二十场里赢一场靠的是次数，不是稳赢：实战那一副数字'
              '每场 %s%%，二十场里至少赢一场约 %s%%。' % (
                  odds['柳淳风'][0], odds['柳淳风'][2], odds['於兰天武'][0], odds['於兰天武'][2], odds['柳淳风'][1], odds['柳淳风'][2],
                  odds['柳淳风'][4], at_least_one(odds['柳淳风'][4]))),""")
rep("""    ls = F.last_start()
    now = time.strftime('%Y-%m-%d %H:%M')""",
    """    ls = F.last_start()
    now = time.strftime('%Y-%m-%d %H:%M')
    fa = fenced(after)          # the formal bouts (his refusals left out)""")
rep("""    if ta['n']:
        fa = fenced(after)
        mo = F.detail(fa[0])""", """    if ta['n']:
        mo = F.detail(fa[0])""")

# ---- 七、实战 -------------------------------------------------------------------------------------------------------------
rep("""              '程序绝不在那里存盘，地上的东西一件不碰。停训练、比试、重开训练由 tools/copy_duel_run.sh 包成一条命令。'),""",
    """              '程序绝不在那里存盘，地上的东西一件不碰。tools/copy_duel_run.sh 能把“停训练、比试、重开训练”包成一条命令，'
              '守候单元 mud-copy-duel-watch 能在练成时自动去比；这两样这次都没有用上——训练按用户的吩咐停掉以后，比试是我直接运行的。'),""")
rep("""    doc += [('h2', '正式比试：练成之后的 %d 场' % ta['n'])]
    if ta['n']:
        doc += [
            ('p', '从 %s 到 %s，招架 %d、剑法 %d / 封山剑法 %d、轻功 %d / 倒乱七星步 %d，经验 %s。%d 胜 %d 负，其中 %d 场是被「封」字诀定住后输的。' % (
                ta['first'], after[-1]['time'], after[0]['parry'], after[0]['sword'], after[0]['F'], after[0]['dodge'], after[0].get('steps') or 0,
                format(after[0]['exp'], ','), ta['win'], ta['hit'], ta['stun'])),
            ('table', ['场', '时间', '结果', '招架', '剑法', '轻功', '倒乱七星步', '被定住', '用时(秒)'], [
                ['%d' % r['n'], r['time'][5:16], '胜' if r['outcome'] == 'win' else ('负' if r['outcome'] == 'hit' else r['outcome']),
                 str(r['parry']), str(r['sword']), str(r['dodge']), str(r.get('steps') or 0), str(r['stunned']), '%.1f' % r['seconds']] for r in after],
             [0.07, 0.16, 0.09, 0.1, 0.1, 0.1, 0.14, 0.11, 0.13], '练成之后的比试（同一张 bouts.tsv）', (0, 2, 3, 4, 5, 6, 7, 8)),
        ]
        ob, mo = F.observed(after), F.detail(after[0])""",
    """    refused = len(after) - len(fa)
    doc += [('h2', '正式比试：照用户最后的吩咐去比的 %d 场' % ta['n'])]
    if ta['n']:
        doc += [
            ('p', '从 %s 到 %s，招架 %d、剑法 %d / 封山剑法 %d、轻功 %d / 倒乱七星步 %d，经验 %s。%d 胜 %d 负，其中 %d 场是被「封」字诀定住后输的%s。' % (
                ta['first'], fa[-1]['time'], fa[0]['parry'], fa[0]['sword'], fa[0]['F'], fa[0]['dodge'], fa[0].get('steps') or 0,
                format(fa[0]['exp'], ','), ta['win'], ta['hit'], ta['stun'], '；另有 %d 次他伤着不肯比，不计场数' % refused if refused else '')),
            ('table', ['场', '时间', '结果', '招架', '剑法', '轻功', '倒乱七星步', '被定住', '用时(秒)'], [
                ['%d' % (i + 1), r['time'][5:16], '胜' if r['outcome'] == 'win' else ('负' if r['outcome'] == 'hit' else r['outcome']),
                 str(r['parry']), str(r['sword']), str(r['dodge']), str(r.get('steps') or 0), str(r['stunned']), '%.1f' % r['seconds']]
                for i, r in enumerate(fa)],
             [0.07, 0.16, 0.09, 0.1, 0.1, 0.1, 0.14, 0.11, 0.13], '正式比试（同一张 bouts.tsv）', (0, 2, 3, 4, 5, 6, 7, 8)),
        ]
        ob, mo = F.observed(fa), F.detail(fa[0])""")
rep("""                    ob['hit'], sum(r['stunned'] > 0 for r in after if r['outcome'] == 'hit'), round(mo['stun_loss']),
                    ob['win'], sum(1 for r in after if r['outcome'] == 'win' and r['seconds'] < 1.5 and r['mine'] == 1),
                    round(mo['first_win'])))]
        if fw_a:
            doc += [('p', '正式比试里第一场胜利（第 %d 场）的游戏原话：' % sum(1 for r in after if r['time'] <= fw_a['time'])),""",
    """                    ob['hit'], sum(r['stunned'] > 0 for r in fa if r['outcome'] == 'hit'), round(mo['stun_loss']),
                    ob['win'], sum(1 for r in fa if r['outcome'] == 'win' and r['seconds'] < 1.5 and r['mine'] == 1),
                    round(mo['first_win'])))]
        if fw_a:
            doc += [('p', '正式比试里第一场胜利（第 %d 场）的游戏原话：' % (fa.index(fw_a) + 1)),""")
rep("""'还没有进行。练成之后由守候单元自动执行，结果出来后本文重新生成。'""",
    """'还没有进行。结果出来后本文重新生成。'""")

# ---- 八、意外 -------------------------------------------------------------------------------------------------------------
rep("""        ('p', '这两天出了九件值得记下来的事，都不是游戏的问题，是我自己的程序或判断的问题。按时间：'),""",
    """        ('p', '这两天出了十件值得记下来的事，都不是游戏的问题，是我自己的程序或判断的问题。按时间：'),""")

# ---- 九、反思 -------------------------------------------------------------------------------------------------------------
rep("""            '**我的程序的毛病比游戏的毛病多。**九件意外全在我这边。好在每一件都有日志、能复现、改完有检查。',""",
    """            '**我的程序的毛病比游戏的毛病多。**十件意外全在我这边。好在每一件都有日志、能复现、改完有检查。',
            '**用户改了主意就照办，把已经花出去的说清楚。**12-23 凌晨用户要“把潜能耗掉，提升刀法，然后直接挑战”，'
            '128 级的标准就作废了：我先停训练，再把潜能转到刀法上。停下时剑法已经 %d 级，比原计划的 128 少 %d 级，'
            '按模型每场胜率从 21%% 降到 17%% 上下，二十场里至少赢一场仍然有九成多。' % (sw_lv[1], 128 - sw_lv[1]),""")
rep("""            '**留给以后的事**：比试之后副本还能把杖法、刀法靠自学练到上限，再往上要等经验；内功按用户的意思停在 855。',""",
    """            '**留给以后的事**：副本还能把招架、剑法、轻功靠上课和自学练到经验允许的上限（到 128 还差约一万三千潜能、一天），'
            '杖法、刀法再往上要等经验；内功按用户的意思停在 855。',""")

# ---- 附录 -----------------------------------------------------------------------------------------------------------------
rep("""            ['比试程序', 'bot/copy_duel.py；外一层 tools/copy_duel_run.sh；守候 tools/copy_duel_watch.sh（单元 mud-copy-duel-watch）'],""",
    """            ['比试程序', 'bot/copy_duel.py；外一层 tools/copy_duel_run.sh；守候 tools/copy_duel_watch.sh（单元 mud-copy-duel-watch）'],
            ['刀法那一趟', 'bot/tools/copy_blade.py（打老者、自学刀法、取鬼头刀、练春风快刀）；日志 bot/logs/xingchener/blade-*.raw.log'],""")
open(p, 'w', encoding='utf-8').write(s)
print('patched', p)
