"""quest_blade.py - one-off: earn the silver for a blade the ordinary way.

Kill 汤掌柜 (innkeeper of 福林酒楼: combat_exp 1000, carries 15 silver; the 武官 in
the same room is a peaceful quest NPC without any helper code), take the silver from
the corpse and buy a 单刀 (5 silver) at the 兵器屋.  Ordinary player commands only.

Why a blade: the bamboo sword's attack actions are void, so while holding it we
never attack.  A blade with `enable blade spring-blade` makes our attacks work: a
missed attack draws a riposte from the partner (COMBAT_D->do_attack) and every hit
on a better-dodging partner is worth experience and potential.
"""
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bot3
from bot import log, snapshot
from bot2 import Player2

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]')


def watch(p, secs):
    """Collect what the MUD sends for `secs` seconds; return the plain text."""
    c = p.c
    c.consume()
    t0 = time.time()
    out = []
    while time.time() < t0 + secs:
        c._pump()
        u = c.unread()
        if u:
            c.consume()
            out.append(u)
        time.sleep(0.01)
    return ANSI.sub('', ''.join(out)).replace('\r', '')


def main():
    p = Player2()
    if not p.connect():
        return
    try:
        p.cmd('set wimpy 25', 2.0)
        st = p.hp()
        log('blade quest: start %s in %s' % (st, p.room()))
        if not p.navigate('福林酒楼'):
            log('blade quest: cannot reach 福林酒楼')
            return
        t = p.cmd('look', 2.0)
        if '汤掌柜' not in t:
            log('blade quest: 汤掌柜 is not here (%r)' % t.strip()[-120:])
            return
        if st['kee'] < 90 or st['eff_kee'] < 90 or st['gin'] < 60 or st['sen'] < 60:
            log('blade quest: not fit enough %s' % st)
            return
        p.cmd('unwield sword', 2.0)                 # attacks only work bare-handed / with a working weapon
        p.cmd('enable unarmed liuh-ken', 2.0)
        t = p.cmd('kill tang', 2.0)
        log('blade quest: kill -> %r' % t.strip()[-80:])
        dead = False
        for i in range(400):
            txt = watch(p, 0.5)
            if txt:
                keep = [l for l in txt.split('\n') if re.search(r'汤掌柜|尸体|Corpse|死|倒在地|眼前一黑|你死了|win|胜', l)]
                for l in keep[:3]:
                    log('blade quest: %s' % l.strip()[:100])
                if re.search(r'尸体\(Corpse\)|倒在地上死去|死了', txt) and '你死了' not in txt:
                    dead = True
            if i % 6 == 5:
                st = p.hp()
                if st['kee'] < 35 or st['eff_kee'] < 35 or st['sen'] < 30 or st['gin'] < 30:
                    log('blade quest: too weak, retreating upstairs %s' % st)
                    p.go('up')
                    return
            if dead:
                break
        if not dead:
            log('blade quest: gave up (not dead yet) %s' % p.hp())
            p.go('up')
            return
        for cmd in ('get silver from corpse', 'get coin from corpse', 'get all from corpse'):
            log('blade quest: %s -> %r' % (cmd, p.cmd(cmd, 2.0).strip()[-60:]))
        t = p.cmd('i', 2.0)
        log('blade quest: inventory %s' % [l.strip() for l in t.split('\n') if '(' in l])
        if not p.navigate('兵器屋'):
            log('blade quest: cannot reach 兵器屋')
            return
        log('blade quest: list -> %s' % p.cmd('list', 2.0).strip()[:300].replace('\n', ' | '))
        log('blade quest: buy -> %r' % p.cmd('buy blade from weaponor', 3.0).strip()[-80:])
        t = p.cmd('i', 2.0)
        inv = [l.strip() for l in t.split('\n') if '(' in l]
        log('blade quest: inventory %s' % inv)
        if any('Blade' in l or 'blade' in l for l in inv):
            snapshot(p.c, 'Q1', '击杀福林酒楼汤掌柜取得银两，在兵器屋购得单刀（春风快意刀可用于攻击）',
                     extra_cmds=('i', 'enable'))
            log('blade quest: done, blade bought')
        else:
            log('blade quest: no blade in inventory!')
    finally:
        p.hp()
        p.c.close()


if __name__ == '__main__':
    main()
