"""tx_duel.py - one visit to the hall of 水烟阁: bouts against 於兰天武 with the sword (2026-11-27).

What the code says (adm/daemons/combatd.c, std/char.c, feature/attack.c, action.c):
  * a non-lethal bout ends with the first blow that does damage: the game then lets the
    WINNER say "承让…" or the LOSER "佩服，佩服…" / "…果然高明！";
  * every heartbeat a fighter attacks a busy opponent for certain, otherwise with a
    chance of (cor + bellicosity/50) over 3 x the other's cps - one in three for him;
  * his blows kill this character outright (wounds take eff_kee below zero), also in a
    non-lethal bout, and every regular attack of ours that he parries or dodges while he
    is "guarding" is answered at once by a riposte (do_attack, end of the function);
  * while fighting he "运起天邪神功" with 40 % per heartbeat: that sets him busy for
    THREE heartbeats (no attack, no riposte; his dodge and parry powers /3) and in those
    three heartbeats this character attacks every heartbeat;
  * each of his power-ups adds 175 bellicosity (100 + skill/2) for good: his attack
    chance grows from one in three towards certainty.  A champion that has just been
    loaded by the game is therefore used for ONE window, then the hall is left for at
    least twenty minutes (the game recycles an empty room after "time to clean up").

So one attempt is: `fight champion`, at most 5.6 s of waiting for his power-up (then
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

Usage:  python -X utf8 tx_duel.py [max windows per visit] [max minutes] [dry]
Writes every attempt to evidence/於兰天武/duel/ and stops at the first win.
Exit codes: 0 win, 1 no win in this visit, 2 not ready, 4 died.
"""
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot3 as B
import tx_boot
import txlib
from txlib import (ANSI, MYLOG, Player2, connect, go_to, hp, log, now, skills, snapshot, write_record)

HALL, HIM = '水烟阁正厅', '於兰天武'
TEMPLE = '城隍庙'                                   # /d/snow/temple, where the wardens bring the dead back
DUEL = os.path.join(txlib.EV, 'duel')
HIS_POWERUP = '运起天邪神功'
MY_BLOWS = ('峰回路转', '空山鸟语', '御风而行', '旭日东升', '金光泻地', '童子引路', '柳暗花明', '空谷秋虹')
HIS_BLOWS = ('春风拂人醉', '远山伴人痴', '飞花逐人香', '柳叶随人笑', '倩影惹人怜', '芦雪碎人影', '彩蝶灼人衣')
LOST = ('佩服', '果然高明', '算我输了')
WAIT_S = 5.6                                        # heartbeats waited for his power-up
WINDOW = 3                                          # of my strikes after his power-up, then surrender
STOP_FILE = tx_boot.STOP_FILE


class Bout:
    def __init__(self):
        self.text = ''
        self.my = self.his = self.wmy = 0
        self.powered = False
        self.result = None                          # 'win' / 'down'

    def parse(self):
        self.my = self.his = self.wmy = 0
        self.powered = False
        self.result = None
        for line in self.text.split('\n'):
            s = ANSI.sub('', line).strip()
            if s.startswith('你') and '承让' in s:
                self.result = 'win'
            elif s.startswith(HIM) and any(w in s for w in LOST):
                self.result = 'win'
            elif s.startswith(HIM) and HIS_POWERUP in s:
                self.powered = True
            elif s.startswith('你') and any(w in s for w in MY_BLOWS):
                self.my += 1
                if self.powered:
                    self.wmy += 1
            elif s.startswith(HIM) and any(w in s for w in HIS_BLOWS):
                self.his += 1
            elif '眼前一黑' in s or '你死了' in s:
                self.result = 'down'

    def pump(self, c):
        c._pump()
        u = c.unread()
        if u:
            c.consume()
            self.text += u
            self.parse()
        return bool(u)


def is_ghost(p):
    t = ANSI.sub('', p.cmd0('hp', 2.5))
    p.c.consume()
    return '鬼' in t.split('\n')[0]


def attempt(p, n, visits):
    """One bout.  Returns the Bout with `.outcome` set."""
    c = p.c
    c.consume()
    b = Bout()
    t0 = time.time()
    c.send('fight champion')
    outcome = None
    while True:
        b.pump(c)
        if b.result:
            outcome = b.result
            break
        if b.powered and b.wmy >= WINDOW:
            c.send('surrender')
            outcome = 'window'
            break
        if time.time() - t0 > WAIT_S and not b.powered:
            c.send('surrender')
            outcome = 'no window'
            break
        time.sleep(0.002)
    t1 = time.time()
    while time.time() - t1 < 1.2:                   # the rest of the story
        b.pump(c)
        time.sleep(0.01)
    b.outcome = outcome
    os.makedirs(DUEL, exist_ok=True)
    name = os.path.join(DUEL, 'visit_%02d_attempt_%02d_%s.txt' % (visits, n, time.strftime('%Y%m%d-%H%M%S')))
    with open(name, 'w', encoding='utf-8') as fh:
        fh.write('第 %d 次来访，第 %d 次切磋  %s\n我方出招 %d 次（他运功之后 %d 次），他出招 %d 次，他运功：%s，结果：%s\n\n%s\n' % (
            visits, n, now(), b.my, b.wmy, b.his, '是' if b.powered else '否', outcome, ANSI.sub('', b.text)))
    log('attempt %d.%d: my strikes %d (after his power-up %d), his strikes %d, power-up %s -> %s' % (
        visits, n, b.my, b.wmy, b.his, b.powered, outcome))
    return b


def wait_alive(p, seconds=150):
    """After a death: the wardens revive the character at 鬼门关; wait for it."""
    t0 = time.time()
    while time.time() - t0 < seconds:
        if not is_ghost(p):
            return True
        time.sleep(4)
    return False


def stance(p, sk):
    p.cmd('unwield dagger', 2.0)
    t = p.cmd('wield sword', 2.0)
    p.cmd('enable sword fonxansword', 2.0)
    p.cmd('enable parry fonxansword', 2.0)
    en = ANSI.sub('', p.cmd0('enable', 2.5))
    p.c.consume()
    ok = 'fonxansword' in en and lv(sk, 'fonxansword') >= 1
    log('stance: wield -> %s; enable: %s' % (ANSI.sub('', t).strip().replace('\n', ' ')[:40], en.strip().replace('\n', ' | ')[:200]))
    return ok


def lv(sk, name):
    return sk.get(name, (0, 0))[0]


def leave(p, code):
    """Save and quit - or, once a fresh login would re-roll the gift stats (see
    txlib.may_quit), only save and close the socket: the body stays in the world
    link-dead and the scheduler's next process re-attaches to it."""
    try:
        p.cmd('surrender', 2.0)
        snapshot(p.c, 'D%d' % hp(p)['exp'][0], '挑战来访结束（经验 %d）' % hp(p)['exp'][0],
                 extra_cmds=('i', 'enable', 'skills', 'hp'), phase='duel')
        if txlib.may_quit():
            p.cmd('quit', 3.0)
            time.sleep(1.5)
            log('saved and quit')
        else:
            log('saved; NOT quitting (a fresh login would re-roll the gift stats)')
    except Exception as e:
        log('leave: %r' % e)
    p.c.close()
    return code


def visit(p, max_windows=12, max_minutes=60, dry=False):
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
