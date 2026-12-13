"""keepbot.py - watchdog: keep the player bot (BOT) running until the goal is reached.

Restarts the bot if it crashes or loses its connection for good.  Stops when
the STOP file exists or the character has reached the target experience.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
STOP = os.path.join(HERE, 'STOP')
TARGET = 10000
BOT = 'bot3.py'
sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def last_exp():
    try:
        rows = [l.strip().split(',') for l in open(os.path.join(HERE, 'logs', 'stats.csv'), encoding='utf-8')]
        rows = [r for r in rows if len(r) == 7 and r[1].isdigit()]
        return int(rows[-1][1]) if rows else 0
    except OSError:
        return 0


def say(msg):
    with open(os.path.join(HERE, 'logs', 'bot.log'), 'a', encoding='utf-8') as fh:
        fh.write('%s keepbot: %s\n' % (time.strftime('%H:%M:%S'), msg))


def main():
    n = 0
    while not os.path.exists(STOP) and last_exp() < TARGET:
        n += 1
        say('starting %s (run %d)' % (BOT, n))
        rc = subprocess.call([sys.executable, '-I', BOT], cwd=HERE,
                             stdout=open(os.path.join(HERE, 'logs', 'bot-stdout.log'), 'a', encoding='utf-8'),
                             stderr=subprocess.STDOUT)
        say('%s exited rc=%s, exp=%d' % (BOT, rc, last_exp()))
        if os.path.exists(STOP) or last_exp() >= TARGET:
            break
        if rc != 0 and n > 200:
            break
        time.sleep(5 if rc == 0 else 20)
    say('finished, exp=%d' % last_exp())


if __name__ == '__main__':
    main()
