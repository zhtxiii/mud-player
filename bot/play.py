"""play.py - log in as the character and type game commands in this terminal.

Usage (PowerShell or CMD, any directory; or just double-click play.cmd):
    python -X utf8 C:\\Users\\project\\mud\\bot\\play.py

After the login you are in the game: type ordinary player commands (hp, skills, look,
north, fight ..., save, quit ...).  An empty line is sent as ENTER, which is what the
game's pager ("== 未完继续 ==") wants for the next page; q leaves the pager.

This is a plain client: it only sends what you type.  The one exception is leaving:
if the program is closed with Ctrl+C / end of input, it types `quit` first, so the
character is saved and is not left standing in the world.  Every session is recorded
in bot\\logs\\manual-*.raw.log.
"""
import getpass
import os
import sys
import threading
import time

if os.name == 'nt':
    os.system('chcp 65001 >nul')                # UTF-8 console (Windows)
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bot import CID, PW, LOG_DIR
from login import enter, LoginError

# how to start the server on this machine: the PowerShell scripts on Windows, the shell scripts elsewhere
if os.name == 'nt':
    START_CMD = r'powershell -NoProfile -ExecutionPolicy Bypass -File run\start-mud.ps1'
else:
    START_CMD = 'bash run/start-mud.sh'

HELP = """已登录。在这里直接输入游戏指令，例如：
  hp          气血、精力、潜能、经验        skills      技能
  look / l    看所在房间和出口              who         在线的人
  north / south / east / west / up / down   移动
  fight <人>  切磋（点到为止）              kill <人>   真打，会死，慎用
  help cmds   指令一览；help start 新手说明
  save        存盘                          quit        存盘并离开
分页：看到“== 未完继续 ==”时，回车是下一页，q 是退出分页。
离开请输入 quit（按 Ctrl+C 也会自动替你 quit）。详细说明见 evidence\\登录指南.md。
"""

DONE = threading.Event()       # set once we have typed `quit` ourselves


def login():
    """Log in like any player; ask for the password if the stored one no longer works."""
    cid, pw = CID, PW
    for _ in range(4):
        try:
            logfile = os.path.join(LOG_DIR, time.strftime('manual-%Y%m%d-%H%M%S.raw.log'))
            return enter(cid, pw, logfile=logfile)
        except LoginError as e:
            if 'wrong password' not in str(e):
                print('登录失败：%s' % e)
                return None
            print('%s 的密码已经改过，请输入现在的密码（直接回车放弃）。' % cid)
            pw = getpass.getpass('密码：')
            if not pw:
                return None
        except OSError as e:
            print('连不上 MUD 服务器（127.0.0.1:4000）：%s' % e)
            print('服务器没有运行。请先启动游戏服务器（项目根目录下的 start-mud.cmd 或 run/start-mud.sh），或者运行：')
            print('    ' + START_CMD)
            return None
    print('密码连续输错，退出。')
    return None


def reader(c):
    """Print everything the MUD sends, until the server closes the connection."""
    while not c.closed:
        c._pump()
        u = c.unread()
        if u:
            c.consume()
            sys.stdout.write(u)
            sys.stdout.flush()
        else:
            time.sleep(0.02)
    if not DONE.is_set():
        sys.stdout.write('\n[连接已断开：服务器关闭了连接]\n')
        sys.stdout.flush()
    os._exit(0)               # input() in the main thread cannot be interrupted


def leave(c):
    """Type `quit`; if a pager swallowed it, leave the pager and try again.

    Returns True once the server has closed the connection (= the character has left)."""
    for line in ('quit', 'q', 'quit'):
        if c.closed:
            return True
        DONE.set()
        c.send(line)
        end = time.time() + 1.5
        while not c.closed and time.time() < end:
            time.sleep(0.05)
    return c.closed


def main():
    c = login()
    if c is None:
        return 1
    print(HELP)
    threading.Thread(target=reader, args=(c,), daemon=True).start()
    try:
        while not c.closed:
            try:
                line = input()
            except EOFError:
                break
            if line.strip() == 'quit':
                if leave(c):
                    break
                DONE.clear()
                print('quit 没有生效（服务器没有回应）。可以再试一次，或直接关闭窗口。')
                continue
            c.send(line)
    except KeyboardInterrupt:
        pass
    if not leave(c):
        print('没能替你退出：角色会在原地停留，最多 15 分钟后自动退出。')
    c.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
