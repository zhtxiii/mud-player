#!/usr/bin/env python3
"""Print what decides a bout for NPC files: attributes, skills, mapped arts, weapon, combat behaviour.

    python3 -X utf8 tools/npc_stats.py <mudlib dir> file.c [file.c ...]
"""
import re
import sys
from pathlib import Path


def load(path):
    b = Path(path).read_bytes()
    try:
        return b.decode('utf-8-sig')
    except UnicodeDecodeError:
        return b.decode('gbk', 'replace')


def main():
    root = sys.argv[1]
    for rel in sys.argv[2:]:
        t = load(root + '/' + rel).replace('\r', '')
        print('==== %s' % rel)
        keep = re.compile(r'set_name|nickname|set\("(?:str|int|con|cor|cps|per|spi|kar|age|max_kee|max_gin|max_sen|attitude|combat_exp|score|force_factor|force|bellicosity|env/wimpy|inquiry)"|set_skill|map_skill|carry_object|create_family|^\s*\(?\s*:\s*\w+,|chat_msg_combat|chat_chance_combat|perform|exert_function|^int accept_|^void accept_|kill_ob|fight_ob|inherit|set\("long"', re.M)
        for m in keep.finditer(t):
            line = t[m.start():t.index('\n', m.start()) if '\n' in t[m.start():] else len(t)]
            print('  ' + line.strip()[:150])
        for fn in ('accept_fight', 'accept_hit', 'accept_kill', 'hit_ob', 'confirm_hit'):
            m = re.search(r'^int %s\(.*?\n\}' % fn, t, re.M | re.S)
            if m:
                print('  --- %s:' % fn)
                for l in m.group(0).split('\n')[:14]:
                    print('    ' + l.strip()[:140])


if __name__ == '__main__':
    main()
