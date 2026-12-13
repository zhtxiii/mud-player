# -*- coding: utf-8 -*-
"""One-off patch (2026-11-29 20:10): the QUEST CHAIN - the fastest exp/pot source (the scout
measured the formats in-game; Agent A read the mechanics; 15-30 exp + 8-22 pot per quest,
+1 bellicosity per kill, exp 600-1200/h expected vs the farm 130/h).

Flow: walk to 朱鸿雪 (场院前厅) -> `quest` -> parse `替我杀了『X』` -> walk to X's room ->
`kill <id>` (bare fists: no wounds, and our punches land) -> fight until the reward ->
back for the next quest.  Unhandled/unkillable targets: re-roll immediately (the expired
quest revisit costs kee/2 - trivial).  Run once from bot/."""
import io

p = 'tx_sched.py'
s = io.open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new, 1)


# (1) the target table + the quest block, inserted before choose()
rep("""BAD_ROOMS = set()
armed = set()""",
    """BAD_ROOMS = set()
armed = set()
ZHU = '场院前厅'                                # 朱鸿雪, u/cloud/god2.c: the quest giver
QUEST_TARGETS = {                               # name -> (room, kill id); from the sources
    '旅客': ('饮风客栈', 'traveller'),           # exp 40/pot 40, bare, weak
    '李火狮': ('淳风武馆教练场', 'trainer'),      # exp 28/pot 26, bare, fights back (liuh-ken 20)
    '玄真': ('石英岩石阶2', 'xuan jen'),          # exp 25/pot 15, broom unmapped: never attacks
    '芳绫': ('禁闭房', 'funlin'),                # exp 30/pot 20, whip unmapped: never attacks
    '贵公子': ('福林酒楼2', 'youngman'),          # exp 30/pot 20, sword unmapped: never attacks
    '杜宽': ('雪亭驿', 'post officer'),           # exp 24/pot 20, bare, weak
    '农夫': ('雪亭镇街道4', 'farmer'),            # exp 50/pot 30, bare, weakest
    '知客僧': ('山烟寺前广场', 'greeting'),        # bare, weak
    '金丝雀': ('暖香榭', 'sparrow'),              # bare, weak
    '蝴蝶': ('翠绿的小草坪', 'butterfly'),        # bare, weak
    '裁缝': ('布庄', 'tailor'),                  # sword unmapped: never attacks
    '药僧': ('流云轩', 'drug bonze'),             # bare + force: fights back moderately
}


def quest_block(p, minutes, out, c):
    \"\"\"The quest chain: quest -> kill the drawn target -> the reward settles on the kill ->
    back for the next one.  The rewards: exp_bonus/2 + random(exp_bonus/2) exp and pot the
    same way (combatd.c:698-699, cap 100), +1 bellicosity per kill.  An unhandled or
    missing target is re-rolled at once (the expired-quest revisit costs kee/2 - trivial).
    The kill is a REAL fight: bare fists (no wounds either side), wimpy 25 % as the exit.\"\"\"
    import re as _re
    sk = skills(p)
    st = hp(p)
    t0 = time.time()
    done = skipped = failed = 0
    exp0 = st['exp'][0]
    fist_stance(p, sk)                          # bare fists: no wounds either side
    while time.time() < t0 + minutes * 60 and not os.path.exists(STOP_FILE):
        if not p.alive():
            raise ConnectionError('closed')
        if p.room() != ZHU:
            if not go_to(p, ZHU):
                log('quest: cannot reach %s' % ZHU)
                break
        t = say(p, 'quest', 0.6, 4.0)
        if '还不快滚' in t:
            log('quest: refused (exp too low?!)')
            break
        m = _re.search(r'替我杀了『(.+?)』', t)
        if not m:
            skipped += 1
            time.sleep(8)                       # already carrying one? wait it out, ask again
            st = hp(p)
            st2 = say(p, 'kill %s' % 'x', 0.2, 1.0)  # a no-op probe (never matches anybody)
            continue
        name = m.group(1)
        tgt = QUEST_TARGETS.get(name)
        if tgt is None or tgt[0] in BAD_ROOMS:
            log('quest: %s not in the table - re-roll (kee/2)' % name)
            st = hp(p)
            t = say(p, 'quest', 0.6, 4.0)       # the expired one: kee halved, a new quest at once
            continue
        room, tid = tgt
        if p.room() != room and not go_to(p, room):
            BAD_ROOMS.add(room)
            log('quest: cannot reach %s (%s) - re-roll' % (name, room))
            st = hp(p)
            say(p, 'quest', 0.6, 4.0)
            continue
        # the kill fight: bare fists, every punch lands on the weak, the reward on death
        r = say(p, 'kill %s' % tid, 0.5, 3.0)
        tkill = time.time()
        dead = '恭喜' in r or '你被奖励了' in r
        while not dead and time.time() - tkill < 75 and time.time() < t0 + minutes * 60:
            text = read(p, 1.0)
            if '恭喜' in text or '你被奖励了' in text:
                dead = True
            if '眼前一黑' in text or '慌里慌张' in text:
                break                           # fled/knocked out: the quest is lost, re-roll
            st = hp(p)
            if st['kee'][0] < 30:
                break                           # too hurt: give up this one
            if st['water'][0] < 40 and not water(p, room):
                break
            say(p, 'kill %s' % tid, 0.3, 2.0)   # re-issue while the fight is on
        if dead:
            done += 1
        else:
            failed += 1
            st = hp(p)
            active_stop(p)
        st = hp(p)
        if st['pot'][0] >= 97:
            log('quest: pot at the cap - off to the lessons')
            break
        if st['kee'][0] < 40:
            time.sleep(15)                      # heal up before the next cycle
        eat_food(p, st)
    st = hp(p)
    gain = st['exp'][0] - exp0
    mins = max(2.0, (time.time() - t0) / 60.0)
    S['quest_rate'] = round(gain * 60.0 / mins, 1)
    log('quest block: %d done, %d skipped, %d failed, %+d exp in %.0f min (%.0f/h)' % (
        done, skipped, failed, gain, mins, gain * 60.0 / mins))
    save_state()
    return 'ok'


""")

# (2) the share logic gains the quest as a third player
rep("""    srate = S.get('strike_rate', {}).get(punch[1][2]) if punch else None
    farm_rate = (srate or 15.0) * 60 * punch[0] if punch else 0.0
    spar_rate = brawl[0]['rate'] if brawl else 0.0
    if farm_rate + spar_rate <= 0:
        share = 0.5
    else:
        share = farm_rate / (farm_rate + spar_rate)
    share = min(share, 0.85)
    tf, ts = S.get('t_farm', 0.0), S.get('t_spar', 0.0)
    behind = tf / (tf + ts) < share if tf + ts >= 1e-6 else share >= 0.5   # the fist is behind its share
    return ('farm' if behind else 'spar'), lesson, (punch, brawl)""",
    """    srate = S.get('strike_rate', {}).get(punch[1][2]) if punch else None
    farm_rate = (srate or 15.0) * 60 * punch[0] if punch else 0.0
    spar_rate = brawl[0]['rate'] if brawl else 0.0
    quest_rate = S.get('quest_rate', 600.0)     # measured per block; the formats are verified
    tf, ts, tq = S.get('t_farm', 0.0), S.get('t_spar', 0.0), S.get('t_quest', 0.0)
    total_t = tf + ts + tq
    rates = {'farm': farm_rate, 'spar': spar_rate, 'quest': quest_rate}
    acts = sorted(rates, key=lambda k: -rates[k])
    # the act whose accumulated share is furthest behind its measured rate goes next
    if total_t < 1e-6:
        return acts[0], lesson, (punch, brawl)
    behind = max(acts, key=lambda k: rates[k] - total_t * (tf if k == 'farm' else ts if k == 'spar' else tq) / total_t)
    act = {'farm': 'farm', 'spar': 'spar', 'quest': 'quest'}[behind]
    if act == 'farm' and punch is None:
        act = 'spar' if spar_rate > 0 else 'base'
    if act == 'spar' and brawl is None:
        act = 'farm' if farm_rate > 0 else 'base'
    if act == 'quest' and E < 1000:
        act = 'farm' if farm_rate > 0 else 'base'
    return act, lesson, (punch, brawl)""")

# (3) the main dispatch: the quest branch
rep("""            elif act == 'farm':
                if farm_block(p, c['farm'], out, c) != 'ok':
                    act = 'farm-failed'""",
    """            elif act == 'quest':
                if quest_block(p, c['farm'], out, c) != 'ok':
                    act = 'quest-failed'""")

io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
