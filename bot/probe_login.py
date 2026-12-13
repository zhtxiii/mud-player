"""probe_login.py - connect and show the first screen of the login flow."""
import sys
import time

sys.path.insert(0, __file__.rsplit('\\', 1)[0])
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from mudclient import MudClient

c = MudClient(logfile=sys.argv[1] if len(sys.argv) > 1 else None)
time.sleep(2)
c.drain(quiet=1.5, max_wait=8)
print('---- received ----')
print(c.unread())
print('---- closed:', c.closed)
c.close()
