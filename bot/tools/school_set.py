#!/usr/bin/env python3
"""school_set.py - copy each school master's skills onto the character of that school, set up, ready for the demonstration.

Why (2026-12-23 16:03, the user, stopping the lessons: “别练等级了，直接把master的skills copy过去设置好就开始”):  the
nine school characters had been raised by lessons for an hour; now their skills are simply the master's.  Done the way
the duel lab always did it - offline, in the character's own save file (the character must be logged out), with a copy
of the untouched save kept beside it:

    skills     exactly the master's set_skill(...)          (daemon/class/*/master.c, u/cloud/npc/b_header.c)
    skill_map  the master's map_skill(...) - and, where the master has a 心法 but maps none (柳淳风, 林忌), that
               心法 on 基本内功, or no exert function could be shown
    learned    emptied (the levels are whole)
    内力 / 法力 / 灵力: the limits the game's own code allows for these skills - 内力上限 (基本内功 + 有效内功 ÷ 5) × 10
               (exercise.c), 法力上限 咒文 × 10 (meditate.c), 灵力上限 法术 × 10 (respirate.c) - and the 内力 at
               nearly twice its limit (what exercise could reach), 法力 and 灵力 full.  Nothing else is touched: the
               experience (100,970,426 each, from the training dummy), the potential, the attributes, the family stay.

    cd bot && python3 -X utf8 tools/school_set.py            # all nine (dry run: prints what would be written)
    cd bot && python3 -X utf8 tools/school_set.py --write    # write them
    cd bot && python3 -X utf8 tools/school_set.py --wound [--write] [id …]   # only the starting wound again (before
                                       # a second demonstration of 运功疗伤: three ids above, or those given)
"""
import io
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import duel_lab as L                                          # noqa: E402

MUD = os.path.join(L.ROOT, 'MUD-ES2', 'mudlib')
MASTERS = {
    'fengshan': 'daemon/class/swordsman/master.c',
    'huazi': 'daemon/class/beggar/master.c',
    'maoshan': 'daemon/class/taoist/taolord.c',
    'wanyue': 'daemon/class/dancer/master.c',
    'shanyan': 'daemon/class/bonze/master.c',
    'tianxie': 'daemon/class/fighter/master.c',
    'juechen': 'daemon/class/juechen/master.c',
    'buxuan': 'daemon/class/scholar/master.c',
    'zhenyuan': 'u/cloud/npc/b_header.c',
}
EXTRA_MAP = {'fengshan': {'force': 'fonxanforce'}, 'maoshan': {'force': 'gouyee'}}     # the master has the 心法, maps none
FORCE_ARTS = ('fonxanforce', 'serpentforce', 'gouyee', 'iceforce', 'lotusforce', 'celestial', 'juechen-force', 'mystforce')


def master_of(rel):
    src = io.open(os.path.join(MUD, rel), encoding='utf-8', errors='replace').read()
    src = re.sub(r'/\*.*?\*/', '', src, flags=re.S)
    src = re.sub(r'//[^\n]*', '', src)
    skills = re.findall(r'set_skill\(\s*"([\w-]+)"\s*,\s*(\d+)\s*\)', src)
    maps = re.findall(r'map_skill\(\s*"([\w-]+)"\s*,\s*"([\w-]+)"\s*\)', src)
    assert skills and (maps or rel.endswith('b_header.c')), rel
    return dict((k, int(v)) for k, v in skills), dict(maps)


def parse(text):
    """The lines of a user .o: a header, then dbase, skills, learned, (skill_map when not empty), autoload."""
    lines = text.split('\n')
    assert lines[0] == '#/obj/user.c' and lines[-1] == '', lines[0]
    sec = {}
    for ln in lines[1:-1]:
        m = re.match(r'(\w+) \(\[(.*),\]\)$', ln)
        if m:
            sec[m.group(1)] = m.group(2)
            continue
        m = re.match(r'autoload \(\{(.*?)\}\)$', ln)
        assert m, ln[:40]
        sec['autoload'] = m.group(1)
    assert all(n in sec for n in ('dbase', 'skills', 'learned')), sorted(sec)
    return sec


def build(sec):
    out = '#/obj/user.c\n'
    for n in ('dbase', 'skills', 'learned'):
        out += '%s ([%s,])\n' % (n, sec[n])
    if sec.get('skill_map'):
        out += 'skill_map ([%s,])\n' % sec['skill_map']
    return out + 'autoload ({%s})\n' % sec.get('autoload', '')


def new_save(cid, text):
    """The save text with the master's skills, the mapping and the inner strength."""
    skills, maps = master_of(MASTERS[cid])
    maps.update(EXTRA_MAP.get(cid, {}))
    for base, art in maps.items():
        assert art in skills, (cid, base, art)
        if base not in skills:
            skills[base] = 0                   # 萧辟尘 maps 行动 (move) to 火蝠身法 without ever having set the base skill
    s = parse(text)
    s['skills'] = ','.join('"%s":%d' % (k, v) for k, v in skills.items())
    s['learned'] = ','.join('"%s":0' % k for k in skills)
    s['skill_map'] = ','.join('"%s":"%s"' % (k, v) for k, v in maps.items())
    d = s['dbase']
    F = skills.get('force', 0)
    art = maps.get('force')
    if F and art:
        eff = F // 2 + skills[art]
        max_force = (F + eff // 5) * 10
    else:
        max_force = 0                       # 振远镖局 teaches no 心法: a disciple there can never exercise
    add = {}
    if F and art:
        add.update(max_force=max_force, force=2 * max_force - 20)
    if skills.get('spells'):
        add.update(max_mana=skills['spells'] * 10, mana=skills['spells'] * 10)
    if skills.get('magic'):
        add.update(max_atman=skills['magic'] * 10, atman=skills['magic'] * 10)
    # the body as the game computes it at login (human.c: the age table, 100 at 14, + 内力上限 ÷ 4 for 气, + 灵力上限 ÷ 4
    # for 精, + 法力上限 ÷ 4 for 神) - and its effective values: whole, except the three characters whose own school has
    # `exert heal`, who start wounded above half (the art refuses below half) so that the cure can be shown; 精 at 50
    # so that the first regenerate has a gap to fill
    mk, mg, ms = 100 + add.get('max_force', 0) // 4, 100 + add.get('max_atman', 0) // 4, 100 + add.get('max_mana', 0) // 4
    wounded = cid in ('fengshan', 'maoshan', 'shanyan')
    add.update(max_kee=mk, eff_kee=(mk // 2 + 10) if wounded else mk, max_gin=mg, eff_gin=mg, max_sen=ms, eff_sen=ms,
               kee=(mk // 2 + 10) if wounded else mk, gin=50, sen=ms)
    for k, v in add.items():
        if '"%s":' % k in d:
            d = L.set_key(d, k, v)
        else:
            d = '"%s":%d,' % (k, v) + d
    s['dbase'] = d
    return build(s), skills, maps, add


def rewound(cid, write):
    """Only the starting state again, for a second demonstration of 运功疗伤: 气 and its effective value at half + 10
    of the maximum, 精 at 50 - nothing else (the skills, the inner strength and everything learned stay)."""
    path = L.user_file(cid)
    assert not os.path.exists(L.lock_file(cid)), 'a session of %s is on' % cid
    text = io.open(path, encoding='utf-8').read()
    s = parse(text)
    mk = L.get_key(s['dbase'], 'max_kee')
    for k, v in (('eff_kee', mk // 2 + 10), ('kee', mk // 2 + 10), ('gin', 50)):
        s['dbase'] = L.set_key(s['dbase'], k, v)
    print('%s：气 %d/%d（最大 %d），精 %d' % (cid, mk // 2 + 10, mk // 2 + 10, mk, 50))
    if write:
        bak = os.path.join(L.lab_dir(cid), '%s.before-wound-%s.o' % (cid, time.strftime('%Y%m%d-%H%M%S')))
        shutil.copyfile(path, bak)
        with io.open(path, 'w', encoding='utf-8') as fh:
            fh.write(build(s))
        print('    已写入（原档备份：%s）' % os.path.basename(bak))


def main(argv):
    write = '--write' in argv
    ids = [a for a in argv if not a.startswith('--')]
    if '--wound' in argv:
        for cid in ids or ['fengshan', 'maoshan', 'shanyan']:
            rewound(cid, write)
        return 0
    for cid in ids:
        path = L.user_file(cid)
        assert not os.path.exists(L.lock_file(cid)), 'a session of %s is on' % cid
        text = io.open(path, encoding='utf-8').read()
        out, skills, maps, add = new_save(cid, text)
        print('%s（%s）: %s' % (cid, L.get_str(parse(text)['dbase'], 'name'),
                               ' '.join('%s %d' % kv for kv in skills.items())))
        print('    配着 %s；%s' % (' '.join('%s→%s' % kv for kv in maps.items()),
                                ' '.join('%s %d' % kv for kv in add.items() if kv[0] in ('max_force', 'force', 'max_mana', 'mana', 'max_atman', 'atman')) or '没有内功'))
        print('    气 %d/%d  精 %d/%d  神 %d/%d' % (add['kee'], add['eff_kee'], add['gin'], add['max_gin'], add['sen'], add['max_sen']))
        if write:
            bak = os.path.join(L.lab_dir(cid), '%s.before-copy-%s.o' % (cid, time.strftime('%Y%m%d-%H%M%S')))
            shutil.copyfile(path, bak)
            with io.open(path, 'w', encoding='utf-8') as fh:
                fh.write(out)
            chk = parse(io.open(path, encoding='utf-8').read())
            assert dict(L.pairs(chk['skills'])) == skills
            assert chk['skill_map'] == ','.join('"%s":"%s"' % kv for kv in maps.items())
            for k, v in add.items():
                assert L.get_key(chk['dbase'], k) == v, k
            print('    已写入（原档备份：%s）' % os.path.basename(bak))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]) or 0)
