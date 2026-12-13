# -*- coding: utf-8 -*-
"""One-off patch (2026-11-27 evening): tx_duel.py becomes a visit on the scheduler's connection.
A death ends the visit (back to the training), a visit has many windows.  Run once from bot/."""
import io

p = 'tx_duel.py'
s = io.open(p, encoding='utf-8').read()

a = s.index("So one attempt is: `fight champion`")
b = s.index("Usage:  python -X utf8 tx_duel.py")
s = s[:a] + r'''So one attempt is: `fight champion`, at most 5.6 s of waiting for his power-up (then
`surrender` and a new attempt at once - he is still "fresh"), and once he is powered up
three strikes, then `surrender` before he is free again.  If one of his blows lands the
character DIES (his blade houndbane has damage 96, plus strength 30 and his inner art: far
more than the 110 kee, and the wound takes eff_kee below zero): -10 % experience, every
skill loses a level or its points, the mappings are cleared (std/char.c heart_beat,
COMBAT_D->killer_reward, F_SKILL->skill_death_penalty).  The wardens of 鬼门关 bring the
dead back after half a minute.

What a window is worth (his dodge power in the window is (1,000,000 + 180^3/3)/3 = 981,333
with the +50 dodge of the power-up, his parry power 347,222; our attack power is
exp + (sword/2 + 封山剑法)^3/3):
    reached unhit   R = 0.4 x / (1 - 0.6 x)   with x = 1 - q/3, q = his chance to land a blow
                    (q = 0.89 with 招架 7 + 封山剑法 66 and 30,000 exp)      -> R = 0.49
    won in it       W = 1 - (1 - p)^3,   p = ap/(ap+981,333) * ap/(ap+347,222)
                    ap 353,000 -> W 0.35;   ap 404,000 -> W 0.40;   ap 621,000 -> W 0.58
So at ap 400,000 a window wins with 20 % and kills with 51 %: about 2.6 deaths to expect
before the win, and the experience has to be earned again after every death.  Below roughly
350,000 the deaths outweigh the windows (a death spiral: -10 % experience each time lowers
the level cap, the art cannot be kept up).  The scheduler (tx_sched.py) therefore starts a
visit only from `duel_ap_min` on, and trains again after every death.  A visit uses up to
`max_windows` windows (156 s apart: the life of his power-up); his bellicosity grows by 175
with every power-up, so the later windows of a visit are reached less often (R 0.49, 0.47,
0.46, ...) - still far better than leaving the hall for the twenty minutes the game needs
to recycle an empty room.

''' + s[b:]

s = s.replace("Usage:  python -X utf8 tx_duel.py [max attempts] [max minutes] [windows per visit]",
              "Usage:  python -X utf8 tx_duel.py [max windows per visit] [max minutes] [dry]")
s = s.replace("Exit codes: 0 win, 1 no win in this visit, 2 not ready.",
              "Exit codes: 0 win, 1 no win in this visit, 2 not ready, 4 died.")

a = s.index("def main():")
s = s[:a] + r'''def visit(p, max_windows=12, max_minutes=60, dry=False):
    """One visit to the hall on an existing connection.  'win' / 'died' / 'nowin' / 'notready' / 'crash'."""
    visits_file = os.path.join(MYLOG, 'duel_visits.txt')
    visits = 0
    if os.path.exists(visits_file):
        visits = int(open(visits_file).read().split()[-1])
    p.cmd('set wimpy 0', 2.0)                        # fleeing is pointless: one blow kills
    sk = skills(p)
    if not stance(p, sk):
        log('the sword art is not mapped - not ready for the duel')
        p.cmd('set wimpy 25', 2.0)
        return 'notready'
    if not go_to(p, HALL):
        log('cannot reach %s' % HALL)
        p.cmd('set wimpy 25', 2.0)
        return 'notready'
    t = ANSI.sub('', p.cmd0('look', 2.5))
    p.c.consume()
    if HIM not in t:
        log('%s is not in the hall just now: %r' % (HIM, t.strip()[-120:]))
        p.cmd('set wimpy 25', 2.0)
        return 'notready'
    if '匕首' in t:
        log('the dagger marker is still in the hall')
    if dry:
        log('dry run: the hall is reached, the champion is there, no bout')
        p.cmd('set wimpy 25', 2.0)
        return 'nowin'
    visits += 1
    open(visits_file, 'w').write('visits %d\n' % visits)
    snapshot(p.c, 'D%d' % hp(p)['exp'][0], '第 %d 次来访挑战之前' % visits,
             extra_cmds=('enable', 'i', 'skills', 'hp'), phase='duel')
    t0 = time.time()
    n = deaths = windows = 0
    result = 'nowin'
    try:
        while time.time() - t0 < max_minutes * 60 and not os.path.exists(STOP_FILE):
            n += 1
            st = hp(p)
            t1 = time.time()
            while time.time() - t1 < 600 and (st['kee'][2] < 95 or st['sen'][2] < 95 or st['gin'][2] < 95):
                time.sleep(3)                       # eff_kee is whole again before the next bout
                st = hp(p)
            b = attempt(p, n, visits)
            if b.outcome == 'win':
                log('WIN: %s' % hp(p))
                snapshot(p.c, 'D-win', '切磋中一剑命中於兰天武，游戏判定我方获胜（第 %d 次来访，第 %d 次切磋）' % (visits, n),
                         extra_cmds=('enable', 'i', 'skills', 'hp'), phase='duel')
                write_record('D-胜利.txt', ['挑战成功：%s' % now(),
                                            '第 %d 次来访、第 %d 次切磋。我方出招 %d 次，他出招 %d 次。完整游戏输出见 duel/ 目录。' % (
                                                visits, n, b.my, b.his), '', ANSI.sub('', b.text)])
                p.cmd('drop dagger', 2.0)
                result = 'win'
                break
            if b.outcome == 'down':
                deaths += 1
                time.sleep(5)
                if not is_ghost(p):
                    log('knocked out but alive')
                    t2 = time.time()
                    while time.time() - t2 < 240 and p.room() is None:
                        time.sleep(5)
                    continue
                log('KILLED by his blow (visit %d, attempt %d, death %d)' % (visits, n, deaths))
                write_record('D-阵亡-第%02d次来访.txt' % visits, ['第 %d 次来访第 %d 次切磋被於兰天武击中，角色死亡。%s' % (visits, n, now()),
                                                                 '', ANSI.sub('', b.text)])
                result = 'died'
                if not wait_alive(p):
                    log('still a ghost after 150 s: revival needs a hand')
                    break
                log('revived by the wardens; now in %s' % (p.room()))
                snapshot(p.c, 'D-death%d' % deaths, '被於兰天武击中阵亡后被送回（第 %d 次来访）：经验 %d，技能见下' % (
                    visits, hp(p)['exp'][0]), extra_cmds=('skills', 'hp', 'i'), phase='duel')
                break                               # back to the training: everything is lower now
            if b.outcome == 'window':
                windows += 1
                log('window used (visit %d, window %d): %d strikes, no hit' % (visits, windows, b.wmy))
                if windows >= max_windows or time.time() - t0 > max_minutes * 60 - 170:
                    break
                t2 = time.time()                    # his power-up lasts 150 heartbeats; then he can power up again
                while time.time() - t2 < 156 and not os.path.exists(STOP_FILE):
                    p.c._pump()
                    p.c.consume()
                    time.sleep(0.2)
                continue
            time.sleep(1.0)                         # no window: he is still fresh, try again at once
    except Exception:
        log('CRASH in the duel: ' + traceback.format_exc().replace('\n', ' | '))
        result = 'crash'
    log('visit %d over: %d attempts, %d windows, %d deaths -> %s; exp %d' % (
        visits, n, windows, deaths, result, hp(p)['exp'][0]))
    p.cmd('drop dagger', 2.0)                       # the marker: gone only if the hall was recycled
    p.cmd('set wimpy 25', 2.0)
    return result


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tx_boot.overrides()
    max_windows = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    max_minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    dry = 'dry' in sys.argv
    p = Player2()
    p.pt, p.plan = None, None
    p.session_log = os.path.join(MYLOG, time.strftime('session-%Y%m%d-%H%M%S.raw.log'))
    p.c = connect(logfile=p.session_log)
    try:
        r = visit(p, max_windows, max_minutes, dry)
    except Exception:
        log('CRASH: ' + traceback.format_exc().replace('\n', ' | '))
        r = 'crash'
    return leave(p, {'win': 0, 'nowin': 1, 'notready': 2, 'crash': 2, 'died': 4}[r])


if __name__ == '__main__':
    sys.exit(main())
'''
io.open(p, 'w', encoding='utf-8').write(s)
print('patched')
