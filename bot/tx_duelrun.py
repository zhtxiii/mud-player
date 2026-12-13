"""tx_duelrun.py - the duel phase: visits to 水烟阁正厅, separated by training.

Each cycle is one visit (tx_duel.py: bouts with 封山剑法 in hand, up to two of the
champion's power-up windows, three strikes each) and then a gap of `gap` minutes of
training (tx_sched.py: lessons, exercise, farm).  The gap has a second purpose: the hall
is left empty for more than twenty minutes, so the game recycles the room and the next
visit meets a freshly loaded champion (his power-ups add bellicosity for good; a fresh
one attacks with one chance in three while the character waits for the power-up).

Both programs end by saving and - while a fresh login is still harmless - quitting;
after 22 h 25 m of online time they only close the socket (txlib.may_quit), and the next
process re-attaches to the body within seconds.

Usage:  python -X utf8 tx_duelrun.py [max visits] [gap minutes]
Output: logs/xingchen/long.out (prefixed "duel run"); every bout is written to
evidence/於兰天武/duel/.  Stops at the win, with the STOP file, or when a visit ends with
"not ready" / "needs a hand".
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MYLOG = os.path.join(HERE, 'logs', 'xingchen')
OUT = os.path.join(MYLOG, 'long.out')
STOP = os.path.join(MYLOG, 'STOP')


def note(msg):
    with open(OUT, 'a', encoding='utf-8') as fh:
        fh.write('%s duel run: %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))


def run(args):
    with open(OUT, 'a', encoding='utf-8') as fh:
        fh.write('%s duel run: > python %s\n' % (time.strftime('%H:%M:%S'), ' '.join(args)))
        fh.flush()
        return subprocess.call([sys.executable, '-X', 'utf8'] + args, cwd=HERE, stdout=fh, stderr=subprocess.STDOUT)


def main():
    max_visits = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    gap = float(sys.argv[2]) if len(sys.argv) > 2 else 25
    os.makedirs(MYLOG, exist_ok=True)
    note('start (max %d visits, gap %g min)' % (max_visits, gap))
    n = 0
    while n < max_visits and not os.path.exists(STOP):
        n += 1
        t0 = time.time()
        code = run(['tx_duel.py', '8', '12', '2'])
        if code == 0:
            note('WIN in visit %d' % n)
            return 0
        if code in (2, 3):
            note('visit %d ended with code %d (not ready / needs a hand) - stopping' % (n, code))
            return code
        if os.path.exists(STOP):
            break
        # the training gap; never shorter than what the hall needs to be recycled
        left = gap * 60 - (time.time() - t0)
        if left > 60:
            run(['tx_sched.py', '%.1f' % (left / 60.0)])
    note('stopped after %d visits' % n)
    return 1


if __name__ == '__main__':
    sys.exit(main())
