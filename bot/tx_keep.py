"""tx_keep.py - supervisor of the long training of 顾星尘 (run detached: run/start-long.sh).

Starts the scheduler again at once whenever it ends, so that a lost connection is a few
seconds of link-death followed by a reconnect to the same body.  A run that ends within two
minutes is an error that would repeat: then it waits 15 s, never longer, because the game
keeps a link-dead body for only 15 minutes.  Everything goes to logs/xingchen/long.out.

The scheduler is tx_run.py (since 2026-12-05; tx_sched.py before).  It ends a session by
itself after session_hours (logs/xingchen/run_cfg.json): it walks to 淳风武馆大厅, saves
and quits there, and the next launch is a fresh login in that room - which brings max_kee
and max_gin up to the character's age and finds the gear on the floor.  (Until 2026-11-30
a fresh login after 24 h of online time re-rolled the gift stats, so the body was never
logged in afresh; with the character's gift_tag that rule is gone.)

The STOP file (logs/xingchen/STOP) lets the scheduler finish and pauses this loop while
the scheduler is being edited.  A pause that nobody lifts within STOP_GRACE minutes is
lifted here: on 2026-11-27 a stopped run stayed stopped for the night because the session
that had stopped it never came back.  Only a STOP whose text starts with "won" (the
champion is beaten: written by the scheduler) or contains "hold" (a deliberate stop) ends
the loop for good - write "hold ..." into the file to stop the training by hand.

Since 2026-12-05 (Linux): when three launches in a row end within two minutes and nothing
listens on 127.0.0.1:4000, the game server is started with run/start-mud.sh - a run of
days should not stand still because the driver died in the night.  The script refuses to
start when the port is taken, so nothing that runs is touched; a file
logs/xingchen/no_server_restart switches the restart off.

Also since 2026-12-05: this supervisor and the game server can be units of the user's
systemd (run/systemd-user/install.sh), so that a reboot of the machine costs only the
few seconds until they are started again (at boot when `loginctl enable-linger` was
allowed for the user, otherwise at the first login), this script with the same arguments.
The exit status tells the unit what happened: 3 when the STOP file was final (won / hold -
not to be started again until somebody lifts it), 0 for an ordinary end, anything else an
error, which systemd answers by starting this script over.  A STOP whose text contains
"quit" (written by the unit's stop, run/systemd-user/stop-training.sh) is a pause that
ends with this script exiting once the scheduler has closed its session; the unit's stop
takes the file away again, so that the next start goes on training.
"""
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MYLOG = os.path.join(HERE, 'logs', 'xingchen')
OUT = os.path.join(MYLOG, 'long.out')
STOP = os.path.join(MYLOG, 'STOP')
STOP_GRACE = 45 * 60                      # seconds a pause may last before it is lifted here
SCHED = 'tx_run.py'                       # without arguments: session_hours comes from run_cfg.json
SERVER_START = os.path.join(os.path.dirname(HERE), 'run', 'start-mud.sh')
NO_RESTART = os.path.join(MYLOG, 'no_server_restart')
FINAL_STOP = 3                            # exit status: the STOP file was final
SERVER_UNIT = 'mud-server.service'        # once installed, the server is started through it
SYSTEMD_USER = os.path.expanduser('~/.config/systemd/user')


def server_listening():
    try:
        socket.create_connection(('127.0.0.1', 4000), timeout=2).close()
        return True
    except OSError:
        return False


def restart_server():
    """The driver is gone: start it again.  True when 127.0.0.1:4000 answers afterwards.
    With the server as a systemd user unit it is started there (the unit restarts the driver
    by itself after a crash; this is for a unit that is not running at all); otherwise
    run/start-mud.sh is run, which never touches a port that is taken."""
    if os.path.exists(NO_RESTART):
        return False
    if os.path.exists(os.path.join(SYSTEMD_USER, SERVER_UNIT)):
        note('nothing listens on 127.0.0.1:4000 - starting %s' % SERVER_UNIT)
        env = dict(os.environ)
        env.setdefault('XDG_RUNTIME_DIR', '/run/user/%d' % os.getuid())   # set by systemd, not by every shell
        try:
            with open(OUT, 'a', encoding='utf-8') as fh:
                subprocess.call(['systemctl', '--user', 'start', SERVER_UNIT], stdout=fh, stderr=subprocess.STDOUT,
                                timeout=180, env=env)
        except (OSError, subprocess.SubprocessError) as e:
            note('could not start %s: %r' % (SERVER_UNIT, e))
        time.sleep(5)
        return server_listening()
    if not os.path.exists(SERVER_START):
        return False
    note('nothing listens on 127.0.0.1:4000 - starting the game server with run/start-mud.sh')
    try:
        with open(OUT, 'a', encoding='utf-8') as fh:
            subprocess.call(['bash', SERVER_START], stdout=fh, stderr=subprocess.STDOUT, timeout=180)
    except (OSError, subprocess.SubprocessError) as e:
        note('could not start the server: %r' % (e,))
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


def quit_asked():
    text = stop_text()
    return 'quit' in text and not final_stop(text)


def drop_stale_quit():
    """A STOP that only asked to quit (the unit's stop) and was not taken away: the training
    was not stopped for good, so it goes on."""
    text = stop_text()
    if 'quit' in text and not final_stop(text):
        try:
            os.remove(STOP)
            note('STOP file %r left over from a stop (the machine went down before the unit could take it '
                 'away): removed - the training goes on' % text[:48])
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


def main():
    os.makedirs(MYLOG, exist_ok=True)
    drop_stale_quit()
    n = 0
    quick = 0                                # launches in a row that ended within two minutes
    while True:
        while os.path.exists(STOP):
            if quit_asked():                   # between two sessions: nothing is left to finish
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
                code = subprocess.call([sys.executable, '-X', 'utf8', SCHED], cwd=HERE,
                                       stdout=fh, stderr=subprocess.STDOUT)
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
        time.sleep(15 if ran < 120 else 4)


if __name__ == '__main__':
    sys.exit(main())
