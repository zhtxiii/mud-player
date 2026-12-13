"""mudclient.py - a minimal telnet client for the local ES2 MUD.

This is an ordinary client: it opens a TCP connection to the driver and
types commands, exactly like mud_client.py / a telnet program would.
It never touches mudlib code or save files.
"""
import codecs
import re
import socket
import time

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240

ANSI_RE = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')


def strip_ansi(s):
    return ANSI_RE.sub('', s)


class MudClient:
    def __init__(self, host='127.0.0.1', port=4000, logfile=None):
        self.sock = socket.create_connection((host, port), timeout=10)
        self.sock.settimeout(0.2)
        self.buf = bytearray()          # raw bytes not yet parsed
        self.text = ''                  # decoded text, all received so far
        self.pos = 0                    # how much of self.text has been consumed
        self.dec = codecs.getincrementaldecoder('utf-8')(errors='replace')
        self.log = open(logfile, 'a', encoding='utf-8') if logfile else None
        self.closed = False

    # ---- low level ----
    def _pump(self):
        """Read whatever is available; return True if anything new arrived."""
        got = False
        while True:
            try:
                data = self.sock.recv(65536)
            except socket.timeout:
                break
            except OSError:
                self.closed = True
                break
            if not data:
                self.closed = True
                break
            self.buf += data
            got = True
            if len(data) < 65536:
                # one short read is enough; loop once more only if full
                if len(data) < 65536:
                    break
        if not got:
            return False
        out = bytearray()
        b = self.buf
        i = 0
        n = len(b)
        while i < n:
            c = b[i]
            if c == IAC and i + 1 < n:
                cmd = b[i + 1]
                if cmd == IAC:
                    out.append(IAC); i += 2
                elif cmd in (WILL, WONT, DO, DONT):
                    opt = b[i + 2] if i + 2 < n else None
                    if opt is None:
                        break  # wait for the rest
                    # refuse every option so the line mode stays dumb & simple
                    reply = DONT if cmd == WILL else WONT
                    try:
                        self.sock.sendall(bytes([IAC, reply, opt]))
                    except OSError:
                        pass
                    i += 3
                elif cmd == SB:
                    j = b.find(bytes([IAC, SE]), i + 2)
                    if j == -1:
                        break
                    i = j + 2
                else:
                    i += 2
            elif c == IAC:
                break  # lone IAC at end of buffer
            elif c in (0, 10, 13):
                # normalise line ends; drop NUL/CR
                if c == 10:
                    out += b'\n'
                i += 1
            else:
                out.append(c); i += 1
        # keep unparsed tail
        self.buf = bytearray(b[i:])
        if out:
            s = self.dec.decode(bytes(out))
            self.text += s
            if self.log:
                self.log.write(s)
                self.log.flush()
        return True

    def send(self, line):
        self.sock.sendall((line + '\n').encode('utf-8'))

    # ---- helpers ----
    def unread(self):
        """Plain (ANSI-free) text received since the last consume()."""
        return strip_ansi(self.text[self.pos:])

    def consume(self):
        self.pos = len(self.text)

    def wait_for(self, pattern, timeout=30, flags=0):
        """Wait until `pattern` (regex, searched on ANSI-stripped text) shows up
        in the unread text. Returns the matched text window, or None on timeout."""
        rx = re.compile(pattern, flags)
        end = time.time() + timeout
        while True:
            u = self.unread()
            m = rx.search(u)
            if m:
                return m
            if self.closed or time.time() >= end:
                return None
            self._pump()
            if not u:
                time.sleep(0.05)

    def drain(self, quiet=1.0, max_wait=20):
        """Collect output until nothing new has arrived for `quiet` seconds."""
        end = time.time() + max_wait
        last = time.time()
        while time.time() < end:
            if self._pump():
                last = time.time()
            elif time.time() - last > quiet:
                break
            else:
                time.sleep(0.05)
        return self.unread()

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass
        if self.log:
            self.log.close()
