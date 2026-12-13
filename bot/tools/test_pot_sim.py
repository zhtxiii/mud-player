#!/usr/bin/env python3
"""test_pot_sim.py - pot_fight() of tx_run.py against a scripted game, without a connection.

    cd bot && python3 -X utf8 tools/test_pot_sim.py

Why (2026-12-05 night): the measured stretch with 采药老者 (23:13-23:19) never saw him walk
off, so the paths that follow him, wait for him at home and give him up were run by nobody -
and they are to run unattended days later.  The game here is a few rooms around 青石峪, the
old man in one of them, and a script that says after which of our won bouts he walks, and
where.  The module-level functions pot_fight() calls (ask, go_to, hp, upkeep, ...) and the
player object are replaced; the function itself is the real one.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import tx_run as X

WORLD = {
    '青石峪': {'northdown': '青石小路9', 'westdown': '竹林', 'southup': '桐柏山'},
    '青石小路9': {'northdown': '青石小路10', 'southup': '青石峪'},
    '青石小路10': {'north': '土路2', 'southup': '青石小路9'},
    '竹林': {'west': '草堂', 'eastup': '青石峪'},
    '桐柏山': {'northdown': '青石峪'},
    '草堂': {'west': '庭院', 'east': '竹林'},
    '庭院': {'east': '草堂'},
    '土路2': {'west': '东城门', 'south': '青石小路10', 'north': '荒野小径'},
    '东城门': {'east': '土路2'},
    '荒野小径': {'south': '土路2'},
    '棺材铺': {},
}
NOFIGHT = X.POT_NOFIGHT
HIS = '桐柏山妖  山药蛋(yam)'
ST = {'exp': (9461,), 'pot': (50,), 'water': (90,), 'food': (100,), 'kee': (150, 155), 'gin': (140, 140), 'sen': (100, 100)}
SK = {'sword': (30, 0), 'unarmed': (20, 0), 'fonxansword': (24, 0), 'parry': (23, 0)}


class Game:
    """The rooms, the old man and the script.  The script holds one item for every bout of ours
    that is won: None (he stays), one way he takes, or a list (he walks on at once).  Every bout
    is decided by our third blow."""

    def __init__(self, script, returns_after=0, warm=None):
        self.us, self.om = '棺材铺', '青石峪'
        self.fighting, self.countdown, self.pending = False, None, []
        self.script = list(script)
        self.warm, self.won, self.paid = warm, 0, 0     # (patch_potwarm) a copy above our attack power: `warm` of our won
                                                        # bouts pay nothing, then one of potential each
        self.looks, self.returns_after = 0, returns_after
        self.moves, self.fights, self.events, self.log = [], [], [], []
        self.buf = []                           # what the last step or look showed: in the log of the events as well
        self.done = False

    def drain(self, quiet=0.2, limit=2.0):
        out = []
        if self.fighting and self.countdown is not None:
            self.countdown -= 1
            if self.countdown == 0:
                self.fighting = False
                item = self.script.pop(0) if self.script else None
                if item == 'him':                 # (patch_potspent) he wins the bout: his blow ends it
                    out.append('老者哈哈大笑，说道：承让，承让！')
                elif item == 'flee':              # (patch_potspent) our body runs from the fight (wimpy)
                    out.append('你慌里慌张地落荒而逃了。')
                else:
                    out.append('老者向後退了几步，说道：这场比试算我输了，佩服，佩服！')
                    if self.warm is not None:    # (patch_potwarm) nothing paid until the copy has grown past us
                        self.won += 1
                        time.sleep(0.15)         # the reading of the potential comes ten seconds into the stretch
                        if self.warm > 0:
                            self.warm -= 1
                        elif ST['pot'][0] < 100:
                            ST['pot'] = (ST['pot'][0] + 1,)
                            self.paid += 1
                    if item:                      # he walks the moment the bout is over
                        self.om = WORLD[self.om].get(item, self.om)
                        out.append('老者往%s离开。' % X.DIR_WORDS[item])
                self.done = not self.script and not item
        out = self.buf + out
        self.buf = []
        return out

    def look(self):
        self.looks += 1
        if self.returns_after and self.looks >= self.returns_after:
            self.om, self.pending = self.us, []
        lines = ['▲ %s' % self.us, '    这里明显的出口是 …'] + (['    ' + HIS] if self.om == self.us else [])
        self.buf.extend(lines)
        return '\n'.join(lines)

    def fight(self):
        if self.om != self.us:
            return '你想攻击谁？'
        if self.us in NOFIGHT:
            return '这里禁止战斗。'
        self.fighting, self.countdown = True, 3
        self.fights.append(self.us)
        return '你对著老者说道：在下顾星尘，领教老爷子的高招！'


class Conn:
    def consume(self):
        pass


class Player:
    def __init__(self, g):
        self.g, self.cur, self.c, self.world = g, g.us, Conn(), WORLD

    def room(self):
        self.g.looks += 1
        return self.us

    us = property(lambda self: self.g.us)

    def go(self, way):
        assert way in self.world[self.us], 'go %s from %s: no such way' % (way, self.us)
        self.g.us = self.cur = self.world[self.us][way]
        self.g.moves.append((way, self.us))
        return self.g.look()

    def cmd(self, line, timeout=2.0):
        return ''

    def alive(self):
        return True


def run(script, returns_after=0, seconds=6.0, warm=None):
    g = Game(script, returns_after, warm)
    if warm is not None:
        ST['pot'] = (90,)
    p = Player(g)
    X.EV = g
    X.ask = lambda pl, cmd, q=0.2, l=2.0: g.fight() if cmd.startswith('fight') else g.look()
    def go_to(pl, target):                      # the real one keeps p.cur as well
        g.us = p.cur = target
        return True
    X.go_to = go_to
    X.hp = lambda pl: dict(ST)
    X.upkeep = lambda pl, st, c, back: st
    X.status = lambda *a, **k: None
    X.event = lambda kind, text: g.events.append((kind, text))
    X.save_state = lambda: None
    X.log = lambda text: g.log.append(text)
    X.stopped = lambda: g.done
    for name in ('bare_stance', 'shield_stance', 'kee_now', 'kee_spend'):
        setattr(X.T, name, lambda *a, **k: None)
    c = dict(X.DEFAULT_CFG, pot_wait_s=2)
    result = X.pot_fight(p, SK, dict(ST), c, [], time.time() + seconds)
    return g, p, result


def case(name, script, result='stop', returns_after=0, want=None):
    g, p, r = run(script, returns_after)
    print('%s: result %r, fights in %s, moves %s, looks %d, we in %s' % (name, r, g.fights, g.moves, g.looks, p.us))
    for _kind, text in g.events:
        print('    event: %s' % text)
    for line in g.log:
        print('    log: %s' % line)
    ok = r == result and (want is None or want(g, p))
    print('    %s' % ('OK' if ok else 'FAIL'))
    return ok


def main():
    good = True
    # 1. he stays: bout after bout at home
    good &= case('stays', [None, None, None], want=lambda g, p: g.fights == ['青石峪'] * 4 and not g.moves)      # the fourth begins before the stop is seen
    # 2. he walks after a bout: followed every time (竹林, back home, the dead end 桐柏山 and back)
    good &= case('followed', ['westdown', 'eastup', 'southup', 'northdown', None], want=lambda g, p: (
        g.fights == ['青石峪', '竹林', '青石峪', '桐柏山', '青石峪', '青石峪'] and g.moves == [
            ('westdown', '竹林'), ('eastup', '青石峪'), ('southup', '桐柏山'), ('northdown', '青石峪')]))
    # 3. on to 草堂, where no fight is allowed: we wait at home; the room's reset brings him back
    good &= case('no-fight room', ['westdown', 'west', None], returns_after=3, want=lambda g, p: (
        g.fights == ['青石峪', '竹林', '青石峪', '青石峪'] and g.moves == [('westdown', '竹林'), ('west', '草堂')] and p.us == '青石峪'))
    # 4. he goes out of the area (土路2 -> 东城门): not followed, waited for at home, given up
    good &= case('lost for good', ['northdown', 'northdown', 'north', 'west'], result='lost', want=lambda g, p: (
        p.us == '青石峪' and g.fights == ['青石峪', '青石小路9', '青石小路10', '土路2'] and g.looks > 3
        and ('west', '东城门') not in g.moves and ('north', '荒野小径') not in g.moves))
    # 5. (patch_potspent) he wins three bouts and our body runs from the fourth: spent - 2026-12-12 07:17 and 07:35
    X.R['pot_spent_t'] = 0.0
    good &= case('he is the stronger: fled = spent', ['him', 'him', 'him', 'flee'], result='spent', want=lambda g, p: (
        X.R['pot_spent_t'] > 0 and g.fights == ['青石峪'] * 4))
    # 6. (patch_potspent) the body runs while WE had landed more: not his doing - a stretch that simply ended
    X.R['pot_spent_t'] = 0.0
    good &= case('fled while we led: only the end of the stretch', [None, None, 'flee'], result='time',
                 want=lambda g, p: X.R['pot_spent_t'] == 0.0 and g.fights == ['青石峪'] * 3)
    # 7. (patch_potspent) the legs of 2026-12-12 through pot_worn: minutes, potential, his landed, ours
    legs = [(1.9, 24, 1, 32), (3.0, 47, 1, 56), (4.6, 48, 1, 68), (6.8, 50, 1, 85), (5.9, 50, 1, 83), (5.0, 49, 1, 73),
            (6.2, 50, 1, 78), (3.0, 17, 3, 31), (6.9, 48, 3, 74), (5.0, 50, 4, 74), (5.7, 48, 4, 69), (5.6, 48, 5, 64),
            (6.1, 49, 14, 76), (7.2, 44, 14, 75), (7.9, 49, 38, 81), (9.8, 48, 38, 71), (13.0, 49, 142, 75),
            (1.5, 3, 16, 6), (0.1, 1, 3, 0), (0.8, 1, 10, 4), (0.1, 0, 1, 0)]
    want_worn = [False] * 16 + [True] + [False] * 4        # the last four are the fled ones (rule of end(), not of pot_worn)
    got = [X.pot_worn(m, g, l, d) for m, g, l, d in legs]
    ok = got == want_worn
    print('pot_worn over the 21 legs of 12-12: %s' % ('OK' if ok else 'FAIL %r' % [i + 1 for i, x in enumerate(got) if x != want_worn[i]]))
    good &= ok
    # 8. (patch_potwarm) a copy above our attack power: the first twenty blows of ours that land pay nothing, the
    #    stretch goes on all the same and ends at the cap of the potential ('pot'), not as 'spent' and not given up
    X.R['pot_spent_t'] = 0.0
    g, p, r = run([None] * 100, seconds=12, warm=20)
    print('cold copy: result %r, %d of ours landed, %d paid, pot %d' % (r, g.won, g.paid, ST['pot'][0]))
    paid = min(g.won - 20, 10)                    # from 90 the cap of 100 is ten paid blows away
    ok = r == 'pot' and 27 <= g.won <= 90 and g.paid == paid and ST['pot'][0] == 90 + paid \
        and X.R['pot_spent_t'] == 0.0
    print('    %s' % ('OK' if ok else 'FAIL'))
    good &= ok
    print('ALL OK' if good else 'SOMETHING FAILED')
    return 0 if good else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main())
