#!/usr/bin/env python3
"""How fast MudClient takes in the game's answers (2026-12-21 21:2x).

The engine sends hundreds of lines in one write and the game answers within milliseconds, but in the
service the trainer was at 100 % of a core and the game at 9 %: the client, not the game, set the pace.
This replays raw bytes of a real session through the client's own receiving code with a fake socket, and
prints the rate over time.  Nothing is sent anywhere; no connection is made.

    python3 -X utf8 tools/client_bench.py <raw log> [chunk bytes = 4096] [MB of text = 48] [drop MB = 0]

`drop MB` > 0: the text gathered is let go of whenever it has grown that big (copy_run.drop_text does this
after every batch of the engine); 0: never, as the client did before 2026-12-21 21:30.
"""
import codecs
import sys
import time

sys.path.insert(0, __file__.rsplit('/tools/', 1)[0])
from mudclient import MudClient


class FakeSock:
    def __init__(self, data, chunk):
        self.data, self.chunk, self.off = data, chunk, 0

    def recv(self, n):
        if self.off >= len(self.data):
            raise TimeoutError
        take = min(n, self.chunk)
        d, self.off = self.data[self.off:self.off + take], self.off + take
        return d

    def sendall(self, b):
        pass


def main():
    path = sys.argv[1]
    chunk = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    mb = float(sys.argv[3]) if len(sys.argv) > 3 else 48
    drop = float(sys.argv[4]) if len(sys.argv) > 4 else 0
    raw = open(path, 'rb').read()
    need = int(mb * 1e6)
    data = (raw * (need // len(raw) + 1))[:need]
    c = MudClient.__new__(MudClient)
    c.sock = FakeSock(data, chunk)
    c.buf = bytearray()
    c.text = ''
    c.pos = 0
    c.dec = codecs.getincrementaldecoder('utf-8')(errors='replace')
    c.log = None
    c.closed = False
    t0, t1, got1, total = time.time(), time.time(), 0, 0
    print('chunk %d, %d MB of bytes, drop at %s MB' % (chunk, len(data) // 1000000, drop or 'never'))
    while not c.closed:
        c._pump()
        total += len(c.text) - got1
        got = len(c.text)
        if drop and got >= drop * 1e6:
            c.text, c.pos, got = '', 0, 0            # what copy_run.drop_text does
        if total >= 16_000_000:
            now = time.time()
            print('  %5.1f s  %6.1f MB of text in the last stretch, %6.1f MB/s' % (now - t0, total / 1e6, total / 1e6 / (now - t1)))
            t1, total = now, 0
        got1 = got
        if c.sock.off >= len(data):
            break
    now = time.time()
    print('  %5.1f s in all: %d MB of bytes, mean %.1f MB/s' % (now - t0, len(data) // 1000000, len(data) / 1e6 / (now - t0)))


if __name__ == '__main__':
    main()
