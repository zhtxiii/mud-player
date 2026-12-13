"""login.py - walk through the normal login / character-creation prompts."""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mudclient import MudClient

HOST, PORT = '127.0.0.1', 4000


class LoginError(Exception):
    pass


def _expect(c, pattern, timeout=30):
    m = c.wait_for(pattern, timeout)
    if not m:
        raise LoginError('timeout waiting for %r; got tail: %r' % (pattern, c.unread()[-400:]))
    c.consume()
    return m


def enter(cid, passwd, newname=None, email='you@example.com', gender='m',
          logfile=None, verbose=False):
    """Connect and log in as `cid`. If the character does not exist yet and
    `newname` (Chinese name) is given, go through the normal creation prompts.
    Returns the connected client, positioned in the game."""
    c = MudClient(HOST, PORT, logfile=logfile)
    _expect(c, r'您的英文名字')
    c.send(cid)
    # Either the password prompt (existing char) or the "create?" question.
    m = c.wait_for(r'请输入密码|您确定吗\(y/n\)|对不起|使用者已经太多', 30)
    if not m:
        raise LoginError('no response to id; got: %r' % c.unread()[-400:])
    if '请输入密码' in m.group(0):
        c.consume()
        c.send(passwd)
        m = c.wait_for(r'密码错误|重新连线完毕|目前权限|请利用 guest|取而代之|有了知觉', 60)
        if not m:
            raise LoginError('no response to password; got: %r' % c.unread()[-600:])
        if '密码错误' in m.group(0):
            raise LoginError('wrong password')
        if '有了知觉' in m.group(0):
            # the body was unconscious when the link dropped: the game plays
            # the wake-up sequence instead of the normal reconnect banner
            c.consume()
            c.wait_for(r'\n> |目前权限', 60)
            c.drain(quiet=1.0, max_wait=3)
            c.consume()
            return c
        if '取而代之' in m.group(0):
            c.consume()
            c.send('y')
            c.wait_for(r'重新连线完毕|目前权限', 60)
        c.consume()
        return c
    c.consume()
    if newname is None:
        raise LoginError('character does not exist and no name given: ' + m.group(0))
    if '您确定吗' not in m.group(0):
        raise LoginError('unexpected: ' + m.group(0))
    c.send('y')
    _expect(c, r'您的中文名字')
    c.send(newname)
    _expect(c, r'请设定您的密码')
    c.send(passwd)
    _expect(c, r'请再输入一次您的密码')
    c.send(passwd)
    _expect(c, r'您的电子邮件地址')
    c.send(email)
    _expect(c, r'男性\(m\)的角色或女性\(f\)')
    c.send(gender)
    c.wait_for(r'目前权限', 60)
    c.drain(quiet=1.5)
    c.consume()
    return c


if __name__ == '__main__':
    # usage: python login.py <id> <password> [chinese-name-for-new-char]
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    cid, pw = sys.argv[1], sys.argv[2]
    nn = sys.argv[3] if len(sys.argv) > 3 else None
    cl = enter(cid, pw, newname=nn)
    print(cl.unread())
    cl.send('quit')
    print(cl.drain(quiet=1.5))
    cl.close()
