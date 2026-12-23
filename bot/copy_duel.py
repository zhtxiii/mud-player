"""copy_duel.py - the copy 顾星尘二's bouts against 柳淳风, 封山剑派掌门, in 淳风武馆大厅 (2026-12-22).

The user's words (2026-12-22, about 03:5x): “你自己找到一个有挑战性的 NPC，通过练级后打败他就算目标完成。然后写一份
总结文档即可。”  The NPC found: the strongest within reach that takes a `fight` (bot/tools/npc_rank.py), the master of 封山剑派.
What a bout is, is read from the game's code in tools/bout_sim.py: the first blow that lands ends it, ours is struck first in
every heartbeat, and his 「封」字诀 (60 % of his heartbeats: we are busy for nine when random(his experience) is above half ours)
decides most of them against us - 11 % a bout as the copy was, 17 % with 招架 / 剑法 / 轻功 at 126 and no dodge art, 20 % at 127
with his 倒乱七星步 (the copy became his pupil on 2026-12-22: the game counts 杀气 / 50 into the 胆识 he asks for).  He cannot
kill this body (玄苏剑 58: a blow is some sixty against an effective kee of 1,500), and a lost bout is a light wound.

    python3 -X utf8 copy_duel.py --test walk            # to the hall and back: no bout (is he there, is the way free)
    python3 -X utf8 copy_duel.py N [--until-win]        # N bouts at most (accepted ones), the first win ends it with
                                                        # --until-win;  tools/copy_duel_run.sh stops the training
                                                        # for the while and starts it again

A visit: logged in in 城隍庙, the things of the floor taken back (copy_run.gear), water and food seen to; the
way to the hall leads through the school's gate (hazardous by its 门房's words only) and its yard; in the hall
the 竹剑 is wielded and 封山剑法 mapped on 剑法 and 招架.  Nothing on the floor of the hall is touched (顾星尘's
things lie there), and the hall is a valid start room: no `save` there - home first.  Before every bout the body
must be whole (97 % 气, a wound closed to 95 %); after a bout we won he is wounded and refuses the next until
healed (std/char/npc.c accept_fight: 90 %): asked again every twenty seconds, a quarter of an hour at most.
`set wimpy 0` for the while: a blow ends the bout anyway, fleeing would only cost the walk.

Every bout goes to evidence/於兰天武/copy-duel/: one file of the game's words a bout, a row in bouts.tsv, and the
running record L-副本比试柳淳风.txt.  Exit status 0 all went well, 3 the connection was lost, 2 otherwise.
"""
import os
import re
import sys
import time
import traceback

import copy_run as R                     # binds txlib to the copy before anything else takes its paths
import copylib as C
import bot
import bot2 as b
import tx_boot
import tx_duel                           # one_copy, outcome: the reading of a bout's lines (2026-12-10)
import txlib
import tx_sched as T
import tx_run as X
from txlib import ANSI, Player2, go_to, hp, log, now, skills, write_record

HALL, HIM, HID = '淳风武馆大厅', '柳淳风', 'master'
DUEL = os.path.join(C.EV, 'copy-duel')
RECORD = 'L-副本比试柳淳风.txt'
BOUTS = os.path.join(DUEL, 'bouts.tsv')
ACCEPT = ('奉陪', '出招吧')               # npc.c accept_fight: what he says when he takes the fight
MOVES = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')   # 封山剑法, his and ours
HIS_SEAL = '「封」字诀'                   # his 牵制攻击 (daemon/class/swordsman/fonxansword/counterattack.c)
STUNNED, RESISTED = '措手不及', '看破了柳淳风的企图'
NONE_AFTER = 90.0                         # seconds without a decision: the bout is given up
WAIT_AFTER_WIN = 15 * 60                  # he is wounded after a bout we won: asked again so long at most


def counts(lines):
    """(our strikes, his strikes, his 「封」字诀, of which we were stunned / resisted)."""
    mine = his = seal = stunned = resisted = 0
    for s in lines:
        s = tx_duel.clean(s)
        if s.startswith('你') and any(w in s for w in MOVES):
            mine += 1
        elif s.startswith(HIM) and any(w in s for w in MOVES):
            his += 1
        if HIS_SEAL in s:
            seal += 1
        if STUNNED in s:
            stunned += 1
        if RESISTED in s:
            resisted += 1
    return mine, his, seal, stunned, resisted


def bout(p, lines):
    """One bout: `fight master`, then all the game says until it is decided.  'win', 'hit' (a blow of his
    landed), 'refused' (he would not take it) or 'none' (not decided in NONE_AFTER seconds)."""
    t = p.cmd('fight %s' % HID, 2.5)
    p.c.consume()
    X.EV.check()
    more = X.EV.drain(0.05, 2.0)
    r = ANSI.sub('', t) + '\n' + '\n'.join(more)
    first = [tx_duel.clean(x) for x in r.split('\n') if tx_duel.clean(x)]
    lines += tx_duel.one_copy(t, more)
    if not any(x in r for x in ACCEPT):
        return 'hit' if any(x in r for x in X.END_WORDS) else 'refused'
    w = tx_duel.outcome(X.watch(first))
    if w is not None:
        return w
    t0 = time.time()
    while time.time() - t0 < NONE_AFTER and p.alive():
        got = [tx_duel.clean(x) for x in X.EV.drain(0.15, 0.3)]
        lines += got
        w = tx_duel.outcome(X.watch(got))
        if w is not None:
            return w
    p.cmd('surrender', 2.0)
    p.c.consume()
    return 'none'


EFF_FLOOR = 800                          # the effective kee a bout is taken with at least: a blow of his is some fifty,
                                         # and the wound is above the effective kee only far below this


def whole(p, c, until):
    """The body ready for a bout: 气 at least 97 % of the effective kee and that at least EFF_FLOOR, 精 and 神
    at 97 %; water drunk from the bag and a bun eaten meanwhile.  False when the time ran out, the bags are
    empty, there is nothing to eat or the body is not awake.  A wound is NOT waited for: heal_up closes one
    point of it every six to fifteen heartbeats (feature/damage.c, std/char.c heart_beat: fifty points are
    a quarter of an hour), and the copy's effective kee is far above what a bout could cost - so after a
    lost bout one heal_up (气 back by 根骨 / 3 + 内力 / 10: 1,168) is enough, and the first version of this
    (04:54 .. 04:57 on 12-22), which asked for 95 % of the maximum kee, waited twenty minutes for nothing:
    the effective kee of this body is 1,700 of a maximum of 3,000 (it grows by one a heal_up)."""
    while time.time() < until and not X.stopped() and p.alive():
        st = hp(p)
        if 'kee' not in st:
            time.sleep(6)
            continue
        if st.get('water') and st['water'][0] < 60:
            # two bags are carried: an empty one answered, the other may still hold water
            if txlib.drink(p) == 'empty' and txlib.drink(p) == 'empty':
                log('duel: the water bags are empty')
                return False
            continue
        if st.get('food') and st['food'][0] < 10:
            for _ in range(4):
                t = X.ask(p, 'eat dumpling', 0.2, 1.0)
                if '没有这样东西' in t or '什么' in t or hp(p).get('food', (0,))[0] >= 60:
                    break
            st = hp(p)
            if st['food'][0] < 5:
                log('duel: nothing to eat (food %d) - the visit is over' % st['food'][0])
                return False
            continue
        if st['kee'][0] > 0 and st['kee'][2] >= 97 and st['kee'][1] >= EFF_FLOOR and st['sen'][2] >= 97 and st['gin'][2] >= 97:
            return st
        if st['kee'][1] < EFF_FLOOR:
            log('duel: the effective kee %d is below %d - the visit is over' % (st['kee'][1], EFF_FLOOR))
            return False
        time.sleep(5)
    return False


def stance(p, sk):
    """The 竹剑 in hand, 封山剑法 on 剑法 and on 招架, and 倒乱七星步 on 轻功 when the copy has it (since 2026-12-22,
    柳淳风's pupil: with it mapped the dodge level is 轻功 / 2 + the art).  False when the listing does not show them."""
    if X.lv(sk, 'fonxansword') < 1 or X.lv(sk, 'sword') < 1 or X.lv(sk, 'parry') < 1:
        return False
    if 'Bamboo sword' not in X.carried(p) and '竹剑' not in X.carried(p):
        log('duel: no 竹剑 carried')
        return False
    t = X.ask(p, 'wield sword', 0.3, 1.5)
    if '竹剑' not in t and 'Ok' not in t and '拿' not in t and '握' not in t:
        log('duel: wield sword -> %s' % t.strip()[-80:].replace('\n', ' '))
    for line in ('sword', 'parry'):
        X.ask(p, 'enable %s fonxansword' % line, 0.3, 1.5)
    steps = X.lv(sk, R.STEPS)
    if steps >= 1:
        X.ask(p, 'enable dodge %s' % R.STEPS, 0.3, 1.5)
    t = ANSI.sub('', X.ask(p, 'enable', 0.3, 1.5))
    ok = all(re.search(r'\(%s\)\s*[：:]\s*(fonxansword|封山剑法)' % line, t) for line in ('sword', 'parry'))   # the listing
    # shows the art's id (to_chinese knows it not):  剑法 (sword)：fonxansword  有效等级：168 - half 剑法 + 封山剑法
    if steps >= 1:
        ok = ok and bool(re.search(r'\(dodge\)\s*[：:]\s*%s' % R.STEPS, t))
    log('duel: stance %s - %s' % ('ready' if ok else 'NOT ready', ' | '.join(l.strip() for l in t.splitlines() if '剑法' in l or '招架' in l or '轻功' in l)))
    return ok


def keep(p, sk, st, n, outcome, lines, t0):
    """The bout in the evidence: a file of the game's words, a row in bouts.tsv, a paragraph in the record."""
    mine, his, seal, stunned, resisted = counts(lines)
    fig = [X.lv(sk, k) for k in ('sword', 'fonxansword', 'parry', 'dodge')]
    steps = X.lv(sk, R.STEPS)
    head = ('第 %d 场 %s：结果 %s；此前经验 %d，剑法 %d / 封山剑法 %d，招架 %d，轻功 %d / 倒乱七星步 %d，气 %d/%d（有效 %d%%）；'
            '我方出招 %d，他出招 %d，他「封」字诀 %d（定住 %d，被看破 %d）；%d 秒' % (
                n, now(), outcome, st['exp'][0], fig[0], fig[1], fig[2], fig[3], steps, st['kee'][0], st['kee'][1], st['kee'][3],
                mine, his, seal, stunned, resisted, time.time() - t0))
    os.makedirs(DUEL, exist_ok=True)
    name = os.path.join(DUEL, 'bout_%03d_%s.txt' % (n, time.strftime('%Y%m%d-%H%M%S')))
    with open(name, 'w', encoding='utf-8') as fh:
        fh.write(head + '\n\n' + '\n'.join(lines) + '\n')
    new = not os.path.exists(BOUTS)
    with open(BOUTS, 'a', encoding='utf-8') as fh:
        if new:
            fh.write('time\tn\toutcome\texp\tsword\tF\tparry\tdodge\tkee\teff_pct\tmine\this\tseal\tstunned\tresisted\tseconds\tfile\tsteps\n')
        fh.write('\t'.join(str(x) for x in (
            time.strftime('%Y-%m-%d %H:%M:%S'), n, outcome, st['exp'][0], fig[0], fig[1], fig[2], fig[3], st['kee'][0], st['kee'][3],
            mine, his, seal, stunned, resisted, round(time.time() - t0, 1), os.path.basename(name))) + '\t%d\n' % steps)
    X.event('duel', 'bout %d: %s (my strikes %d, his %d, his 「封」字诀 %d, stunned %d; exp %d before; 剑法 %d, 招架 %d, 轻功 %d, %s %d)'
            % (n, outcome, mine, his, seal, stunned, st['exp'][0], fig[0], fig[2], fig[3], R.STEPS, steps))
    return head, lines


def visit(p, sk, st, c, out, bouts, until_win):
    """'win' / 'nowin' / 'notready' / 'lost' (the body gave out)."""
    if p.room() != HALL and not go_to(p, HALL, allow=(R.SCHOOL_GATE,)):
        log('duel: cannot reach %s (in %s)' % (HALL, p.room()))
        return 'notready'
    if HIM not in X.ask(p, 'look', 0.3, 2.0):
        log('duel: %s is not in the hall' % HIM)
        return 'notready'
    sk = skills(p)
    if not stance(p, sk):
        return 'notready'
    wins = n = refused_since = 0
    while n < bouts and not X.stopped() and p.alive():
        st = whole(p, c, time.time() + 20 * 60)
        if not st:
            log('duel: the body not ready within twenty minutes - the visit is over')
            break
        lines = []
        t0 = time.time()
        try:
            outcome = bout(p, lines)
        except X.Dead:
            lines += X.EV.drain(0.5, 3.0)
            keep(p, sk, st, n + 1, 'killed', lines, t0)
            bark_dead()
            return 'lost'
        if outcome == 'refused':
            # he is wounded after a bout we won (accept_fight: 90 % of his 气): asked again twenty seconds
            # later, a quarter of an hour at most; such an attempt is written down but not counted
            keep(p, sk, st, 0, 'refused', lines, t0)
            if not refused_since:
                refused_since = time.time()
                out.extend(['', '%s：%s不肯比试（上一场他受了伤）' % (now(), HIM)])
            if time.time() - refused_since > WAIT_AFTER_WIN:
                log('duel: he would not take the fight for a quarter of an hour')
                break
            time.sleep(20)
            continue
        refused_since = 0
        n += 1
        head, _ = keep(p, sk, st, n, outcome, lines, t0)
        out.extend(['', head, ''] + lines[-40:])
        if outcome == 'win':
            wins += 1
            if until_win:
                log('duel: WON in bout %d' % n)
                return 'win'
        time.sleep(3)
    log('duel: %d bouts, %d won%s' % (n, wins, '' if until_win else ''))
    return 'win' if wins else 'nowin'


def bark_dead():
    try:
        R.bark('副本：比试中死了', '顾星尘二 在与柳淳风比试时死亡。看 evidence/於兰天武/copy-duel/。', ring=True)
    except Exception as e:                                  # noqa: BLE001
        log('bark: %r' % (e,))


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    args = list(sys.argv[1:])
    test = args[0] == '--test' and args[1] if args and args[0] == '--test' else None
    bouts = int(args[0]) if args and args[0].isdigit() else 0
    until_win = '--until-win' in args
    tx_boot.overrides()
    bot.Player.cmd0 = X.cmd0
    b.GEAR_ROOMS = (R.HOME,)
    T.load_state()
    X.load_state()
    R.load()
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(R.MYLOG, 'duel-%s.raw.log' % time.strftime('%Y%m%d-%H%M%S'))
    p.c = R.connect(logfile=p.session_log)
    X.EV = X.Events(p.c)
    out = ['记录 L：顾星尘二（副本）与柳淳风的比试', '记录时间（本机时钟）：' + now(), '角色：顾星尘二。以下是指令和游戏的回答（节选）。']
    c = R.cfg()
    code = 0
    try:
        p.cmd('look', 2.5)
        R.gear(p, c)
        st = hp(p)
        sk = skills(p)
        if test == 'walk':
            ok = go_to(p, HALL, allow=(R.SCHOOL_GATE,))
            t = X.ask(p, 'look', 0.3, 2.0)
            log('duel walk: hall reached %s; %s there: %s; %s' % (ok, HIM, HIM in t, [l.strip() for l in t.splitlines() if l.strip()][:14]))
            log('duel walk: stance %s' % stance(p, sk))
            X.ask(p, 'unwield sword', 0.3, 1.5)
            return 0
        X.upkeep(p, st, c, R.HOME)                      # water and food from home
        p.cmd('set wimpy 0', 2.0)
        st = hp(p)
        log('duel: going - exp %d pot %d kee %d/%d gin %d force %d/%d food %d water %d | 剑法 %d 封山剑法 %d 招架 %d 轻功 %d' % (
            st['exp'][0], st['pot'][0], st['kee'][0], st['kee'][1], st['gin'][0], st['force'][0], st['force'][1], st['food'][0],
            st['water'][0], X.lv(sk, 'sword'), X.lv(sk, 'fonxansword'), X.lv(sk, 'parry'), X.lv(sk, 'dodge')))
        r = visit(p, sk, st, c, out, bouts, until_win)
        out.append('比试结果：%s  %s' % (r, now()))
        log('duel: %r' % (r,))
    except (ConnectionError, X.Danger) as e:
        log('duel LOST: %r' % (e,))
        code = 3
    except X.Dead:
        code = 2
    except Exception:
        log('duel CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        code = 2
    finally:
        try:
            p.cmd('set wimpy %d' % c['wimpy'], 2.0)
            p.cmd('surrender', 2.0)
            p.c.consume()
            if p.room() != R.HOME:
                go_to(p, R.HOME, allow=(R.SCHOOL_GATE,))
        except Exception as e:                          # noqa: BLE001
            log('duel end: %r' % (e,))
        room = p.room()
        if room == R.HOME:
            X.txlib.save_game(p)                        # only here: the hall is a valid start room
        else:
            log('duel end: not in %s (in %s): no save command' % (R.HOME, room))
        write_record(RECORD, out)
        try:
            p.cmd('quit', 3.0)
        except Exception:                               # noqa: BLE001
            pass
        time.sleep(1.5)
        log('duel: quit in %s' % room)
        p.c.close()
    return code


if __name__ == '__main__':
    sys.exit(main())
