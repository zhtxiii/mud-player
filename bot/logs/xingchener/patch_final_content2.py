#!/usr/bin/env python3
"""patch_final_content2.py - report-20261222-copy/build: after the formal bouts (2026-12-23 05:27), what the first
build of the final form showed wrong: the blade session's potential and stretches were counted from its last event
only (facts.blade now reads the session's start from the raw log's name), the figures before the bouts came from the
last login line instead of DUEL_READY, the order of the fought-at figures in the model's paragraph, the end mark's
label, and the price of the blade art (the fifteenth learnt skill halves every gain from now on - verified in the
save's `learned` line against 顾星尘's) gets its place among the incidents.  Run from report-20261222-copy/build.
"""


def patch(path, pairs):
    s = open(path, encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a[:70])
        s = s.replace(a, b)
    open(path, 'w', encoding='utf-8').write(s)


# facts.py was patched by the first run of this script (the session's start from its raw log's name)

patch('content.py', [
    # the lead
    ("""12-22 凌晨目标收窄成一句：自己找一个有挑战性的 NPC，练级后打败他，然后写一份总结。'
                 '本文就是这份总结。'),""",
     """12-22 凌晨目标收窄成一句：自己找一个有挑战性的 NPC，练级后打败他，然后写一份总结；'
                 '12-23 凌晨是最后的吩咐：把潜能花在刀法上，然后直接去比。本文就是这份总结。'),"""),
    # the formal bouts in the summary
    ("""        doc += [('p', '**正式比试：%d 场，%d 胜 %d 负。**这一场是照用户 12-23 凌晨最后的吩咐打的，没有等到 128 级：训练在剑法 %d 级时停下，'""",
     """        doc += [('p', '**正式比试：%d 场，%d 胜 %d 负，第 %d 场赢。**这是照用户 12-23 凌晨最后的吩咐打的，没有等到 128 级：训练在剑法 %d 级时停下，'"""),
    ("""                          ta['n'], ta['win'], ta['hit'], fa[0]['sword'], bl.get('blade0', '—'), bl.get('blade', '—'), bl.get('art0', '—'),""",
     """                          ta['n'], ta['win'], ta['hit'], fa.index(fw_a) + 1 if fw_a else 0, fa[0]['sword'], bl.get('blade0', '—'),
                          bl.get('blade', '—'), bl.get('art0', '—'),"""),
    # the experience of the table of the copy
    ("""            ['经验', '191,163 → %s' % format(int(st.get('exp', 0)), ','),""",
     """            ['经验', '191,163 → %s' % format(fa[-1]['exp'] if fa else int(st.get('exp', 0)), ','),"""),
    # the blade session: from its login, all its potential
    ("""    bl_st = stretches(bl['t0'][:16], bl['t1'][:16])""",
     """    bl_since = bl.get('t_start', bl['t0'])[:16]            # the session's login
    bl_st = stretches(bl_since, bl['t1'][:16])"""),
    ("""    bl_pot = F.spent('blade', bl['t0'][:16])[1]""",
     """    bl_pot = F.spent('blade', bl_since)[1]
    bl_per = (sum(l * l for l in range(bl['blade0'] + 1, bl['blade'] + 1)) - 497) / float(bl_pot or 1)
    # what one self-study of 刀法 gave around level 45: the levels the session gained ask for their squares (13,558 for
    # 45 .. 50) less the 497 points 刀法 44 held at the login (the skills listing, 2026-12-23 04:51), for its potential"""),
    ("""            ['刀法', '%d → %d' % (bl['blade0'], bl['blade']), '打老者，自学', format(bl_pot, ','), '12-23 %s → %s' % (bl['t0'][11:16], bl['t1'][11:16])],""",
     """            ['刀法', '%d → %d' % (bl['blade0'], bl['blade']), '打老者，自学', format(bl_pot, ','),
             '12-23 %s → %s（其中跟老者打 %d 段）' % (bl_since[11:16], bl['t1'][11:16], bl_st)],"""),
    ("""'实际的步骤（一节课约 95 点；一次自学在 100 级上下约 60 到 75 点，在 45 级上下约 35 点；潜能按每小时约 480）'""",
     """'实际的步骤（一节课约 95 点；一次自学在 100 级上下约 60 到 75 点，在 45 级上下约 31 点；潜能按每小时约 480）'"""),
    ("""              '我在 04:36 停了训练程序。潜能存不下来（没花掉的被游戏压在 100 以下），所以“耗掉”只能是边挣边花：04:51 上线跟老者打，'
              '每攒到 97 上下就自学一次刀法，一共 %d 段、%s 点潜能，刀法 %d → %d。四十五级上下一次自学涨三十六点左右，'
              '不到一百级时的一半，所以这些潜能换来 %d 级。' % (""",
     """              '我在 04:36 停了训练程序。潜能存不下来（没花掉的被游戏压在 100 以下），所以“耗掉”只能是边挣边花：%s 上线跟老者打，'
              '每攒到 97 上下就自学一次刀法，一共 %d 段、%s 点潜能，刀法 %d → %d。四十五级上下一次自学涨 %.0f 点左右，'
              '不到一百级时的一半，所以这些潜能换来 %d 级。' % ("""),
    ("""                  sw_lv[1], bl_st, format(bl_pot, ','), bl['blade0'], bl['blade'], bl['blade'] - bl['blade0'])),""",
     """                  sw_lv[1], bl_since[11:16], bl_st, format(bl_pot, ','), bl['blade0'], bl['blade'], bl_per,
                  bl['blade'] - bl['blade0'])),"""),
    # the figures before the bouts: DUEL_READY's
    ("""        doc += [('p', '比试之前训练停下时的读数：经验 %s，招架 %d，剑法 %d，轻功 %d，倒乱七星步 %d，刀法 %d，春风快刀 %d；当时经验允许的上限是 %d 级。' % (
            format(int(st.get('exp', 0)), ','), ls.get('parry', 0), ls.get('sword', 0), ls.get('dodge', 0), int(st.get('steps', 0) or 0),
            bl['blade'], bl['art'], tr['cap']))]""",
     """        doc += [('p', '比试之前的读数（%s 写下的就绪标记）：经验 %s，招架 %d，剑法 %d，轻功 %d，倒乱七星步 %d，刀法 %d，春风快刀 %d；'
                      '当时经验允许的上限是 %d 级。' % (tr['t'][5:16], format(tr['exp'], ','), tr['parry'], tr['sword'], tr['dodge'] or 0,
                                                  tr.get('steps') or 0, bl['blade'], bl['art'], tr['cap']))]"""),
    # the order of the fought-at figures (asf = exp, 剑法, 封山剑法, 招架, 轻功, 倒乱七星步)
    ("""              + (asf_text % asf if asf else '') + '。'),""",
     """              + (asf_text % (asf[3], asf[1], asf[2], asf[4], asf[5], format(asf[0], ',')) if asf else '') + '。'),"""),
    # the end mark
    ("""            doc += [('p', '守候单元的收尾记录：%s。' % done)]""",
     """            doc += [('p', '收尾标记 DUEL_DONE：%s' % done)]"""),
    # incidents: the eleventh
    ("""        ('p', '这两天出了十件值得记下来的事，都不是游戏的问题，是我自己的程序或判断的问题。按时间：'),""",
     """        ('p', '这两天出了十一件值得记下来的事，都不是游戏的问题，是我自己的程序或判断的问题。按时间：'),"""),
    ("""            '这条规则只是每十几个小时白等一次。这回是“四十分钟没进展”的等待把我叫醒的。修法：去掉。',
        ]),""",
     """            '这条规则只是每十几个小时白等一次。这回是“四十分钟没进展”的等待把我叫醒的。修法：去掉。',
            '**练春风快刀带来一个没料到的代价（12-23 05:25）。**用户吩咐“提升一下高级刀法”，我查清了练法（要手里有一把刀）、'
            '找好了刀，却没有查这门功夫在游戏里还牵着什么：游戏对“涨过的技能”超过灵性的角色有惩罚，每学一次得到的点数除以超出的门数。'
            '副本本来正好在灵性 13 加一门的上限上，春风快刀一涨过就是第 15 门，从此减半。比试不受影响，这一条是在写总结、'
            '核对存档时才明白的；副本以后再练什么都要多花一倍的潜能，已经记进第四、九节。',
        ]),"""),
    ("""            '**我的程序的毛病比游戏的毛病多。**十件意外全在我这边。好在每一件都有日志、能复现、改完有检查。',""",
     """            '**我的程序的毛病比游戏的毛病多。**十一件意外全在我这边。好在每一件都有日志、能复现、改完有检查。',"""),
])
print('patched facts.py, content.py')
