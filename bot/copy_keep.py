"""copy_keep.py - supervisor of the long training of the copy 顾星尘二 (bot/copy_run.py); the twin of
tx_keep.py (2026-12-05) for the copy, with its own files under logs/xingchener/.

Starts the trainer again at once whenever it ends, so that a lost connection is a few seconds of
link-death followed by a reconnect to the same body.  A run that ends within two minutes is an error
that would repeat: then it waits 15 s, never longer, because the game keeps a link-dead body for only
15 minutes.  Everything goes to logs/xingchener/long.out.

The trainer ends a session by itself after session_hours: it walks to 城隍庙, saves and quits there,
and the next launch is a fresh login in that room, which finds the copy's things on the floor
(copy_run.gear).  Nothing of 顾星尘's is touched (its scheduler and its supervisor are not started here).

The STOP file (logs/xingchener/STOP) lets the trainer finish and pauses this loop while it is being
edited.  A pause that nobody lifts within STOP_GRACE minutes is lifted here.  Only a STOP whose text
starts with "won" or contains "hold" (a deliberate stop: written by copy_run.py when the copy died or
nothing was gained for three hours) ends the loop for good - write "hold ..." into the file to stop the
training by hand.

When three launches in a row end within two minutes and nothing listens on 127.0.0.1:4000, the game
server unit (mud-server.service) is started.  FAIL_RUNS launches in a row that each end with an error
within FAIL_S seconds are an error that repeats itself (a fault in the trainer, a body in a place it
cannot leave, a server that does not come back): then the STOP file is made final ("hold: ..."), the
user is rung up through bot/tools/bark.sh and this script ends - nobody would see a loop that fails
every quarter of a minute for days.  The exit status tells systemd what happened: 3 when the
STOP file was final, 0 for an ordinary end, anything else an error, which systemd answers by starting
this script over.  A STOP whose text contains "quit" (written by the unit's stop,
run/systemd-user/stop-copy.sh) is a pause that ends with this script exiting once the trainer has
closed its session; the unit's stop takes the file away again.
"""
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MYLOG = os.path.join(HERE, 'logs', 'xingchener')
OUT = os.path.join(MYLOG, 'long.out')
STOP = os.path.join(MYLOG, 'STOP')
STOP_GRACE = 45 * 60                      # seconds a pause may last before it is lifted here
SCHED = 'copy_run.py'                     # without arguments: session_hours comes from tx_run's configuration
FINAL_STOP = 3                            # exit status: the STOP file was final
FAIL_RUNS, FAIL_S = 6, 90                # so many launches in a row ending with an error so quickly: stop for good
SERVER_UNIT = 'mud-server.service'
SYSTEMD_USER = os.path.expanduser('~/.config/systemd/user')


def server_listening():
    try:
        socket.create_connection(('127.0.0.1', 4000), timeout=2).close()
        return True
    except OSError:
        return False


def restart_server():
    """The driver is gone: start its unit (the unit restarts the driver by itself after a crash; this is
    for a unit that is not running at all).  True when 127.0.0.1:4000 answers afterwards."""
    if not os.path.exists(os.path.join(SYSTEMD_USER, SERVER_UNIT)):
        return False
    note('nothing listens on 127.0.0.1:4000 - starting %s' % SERVER_UNIT)
    env = dict(os.environ)
    env.setdefault('XDG_RUNTIME_DIR', '/run/user/%d' % os.getuid())
    try:
        with open(OUT, 'a', encoding='utf-8') as fh:
            subprocess.call(['systemctl', '--user', 'start', SERVER_UNIT], stdout=fh, stderr=subprocess.STDOUT,
                            timeout=180, env=env)
    except (OSError, subprocess.SubprocessError) as e:
        note('could not start %s: %r' % (SERVER_UNIT, e))
    time.sleep(5)
    return server_listening()


def note(msg):
    with open(OUT, 'a', encoding='utf-8') as fh:
        fh.write('%s supervisor: %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), msg))


def stop_text():
    try:
        return open(STOP, encoding='utf-8', errors='replace').read().strip().lower()
    except OSError:
        return ''


def final_stop(text):
    return text.startswith('won') or 'hold' in text


def quit_asked(text=None):
    text = stop_text() if text is None else text
    return 'quit' in text and not final_stop(text)


def drop_stale_quit():
    """A STOP that only asked to quit (the unit's stop) and was not taken away: the training was not
    stopped for good, so it goes on."""
    text = stop_text()
    if quit_asked(text):
        try:
            os.remove(STOP)
            note('STOP file %r left over from a stop: removed - the training goes on' % text[:48])
        except OSError as e:
            note('could not remove the STOP file: %r' % (e,))


def wait_stop():
    """The STOP file is there: wait until it is lifted.  False when the pause is final."""
    t0 = time.time()
    note('STOP file present (%r): waiting up to %d minutes' % (stop_text()[:40], STOP_GRACE // 60))
    while os.path.exists(STOP):
        if final_stop(stop_text()):
            note('STOP is final (%r) - not relaunching' % stop_text()[:20])
            return False
        if time.time() - t0 > STOP_GRACE:
            note('STOP file still there after %d minutes and nobody lifted it: removed - the training goes on'
                 % (STOP_GRACE // 60))
            try:
                os.remove(STOP)
            except OSError as e:
                note('could not remove the STOP file: %r' % (e,))
                return False
            return True
        time.sleep(5)
    note('STOP file lifted')
    return True


def bark_ring(title, body):
    """A ringing notice to the user's telephone (bot/tools/bark.sh, their wish of 2026-12-13)."""
    try:
        subprocess.run(['bash', os.path.join(HERE, 'tools', 'bark.sh'), title, body, 'ring'], timeout=90, check=False)
    except (OSError, subprocess.SubprocessError) as e:
        note('bark: %r' % (e,))


def main():
    os.makedirs(MYLOG, exist_ok=True)
    drop_stale_quit()
    n = 0
    quick = 0                                # launches in a row that ended within two minutes
    fails = 0                                # launches in a row that ended with an error within FAIL_S seconds
    while True:
        while os.path.exists(STOP):
            if quit_asked():
                note('exit=0 (quit was asked through the STOP file: not for good)')
                return 0
            if not wait_stop():
                note('exit=%d (stopped for good)' % FINAL_STOP)
                return FINAL_STOP
            time.sleep(2)
        n += 1
        note('launch %d' % n)
        t0 = time.time()
        with open(OUT, 'a', encoding='utf-8') as fh:
            try:
                code = subprocess.call([sys.executable, '-X', 'utf8', SCHED], cwd=HERE, stdout=fh, stderr=subprocess.STDOUT)
            except OSError as e:
                note('could not start: %r' % (e,))
                code = 99
        ran = time.time() - t0
        note('exit=%d after %d s' % (code, ran))
        if os.path.exists(STOP):
            if quit_asked():
                note('exit=0 (quit was asked through the STOP file: not for good)')
                return 0
            continue                           # the pause is handled at the top of the loop
        quick = quick + 1 if ran < 120 else 0
        if quick >= 3 and not server_listening() and restart_server():
            quick = 0
        fails = fails + 1 if (code != 0 and ran < FAIL_S) else 0
        if fails >= FAIL_RUNS:
            with open(STOP, 'w', encoding='utf-8') as fh:
                fh.write('hold: %d launches in a row ended with an error within %d seconds (last exit=%d)\n'
                         % (fails, FAIL_S, code))
            note('%d launches in a row failed within %d s (last exit=%d): stopped for good - the STOP file says hold'
                 % (fails, FAIL_S, code))
            bark_ring('副本：训练反复出错，已停', '顾星尘二的训练连续 %d 次在 %d 秒内出错退出（最后一次 exit=%d），'
                     '看门程序已写下 STOP（hold）。需要人看 bot/logs/xingchener/long.out。' % (fails, FAIL_S, code))
            return FINAL_STOP
        time.sleep(15 if ran < 120 else 4)


if __name__ == '__main__':
    sys.exit(main())
