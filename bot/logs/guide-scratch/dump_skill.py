#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only helper: dump key functions of skill files (type/valid_enable/
practice_skill/valid_learn/skill_improved + list of exert/perform/cast/conjure
function files referenced). Never modifies mudlib."""
import os, re, sys

MUD = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"

def func_names(text, fname):
    out = []
    for m in re.finditer(r'\b(exert_function_file|perform_action_file|cast_spell_file|conjure_magic_file|scribe_spell_file|enchant_function_file)\s*\(\s*string\s+\w+\s*\)\s*\{?\s*\n?\s*(return|switch)', text):
        out.append(m.group(1))
    return out

def summarize(path):
    with open(path, 'r', errors='replace') as f:
        t = f.read()
    info = {}
    m = re.search(r'set_name\(\s*"([^"]*)"', t)
    info['name'] = m.group(1) if m else ''
    m = re.search(r'set_name\([^,]+,\s*\(\s*\{([^}]*)\}', t)
    if m:
        ids = re.findall(r'"([^"]+)"', m.group(1))
        info['ids'] = ids
    for fn in ('type', 'valid_enable', 'practice_skill', 'valid_learn',
               'skill_improved', 'exert_function_file', 'perform_action_file',
               'cast_spell_file', 'conjure_magic_file', 'scribe_spell_file',
               'query("family'):
        info[fn] = bool(re.search(r'\b' + fn.split('"')[0] + r'\s*\(', t)) if fn != 'query("family' else ('query("family' in t)
    return t, info

def main():
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join(MUD, 'daemon/skill')
    ext = sys.argv[2] if len(sys.argv) > 2 else '.c'
    files = sorted(f for f in os.listdir(base) if f.endswith(ext) and os.path.isfile(os.path.join(base, f)))
    for f in files:
        p = os.path.join(base, f)
        try:
            t, info = summarize(p)
        except Exception as e:
            print(f"{f}: ERROR {e}")
            continue
        flags = ','.join(k for k, v in info.items() if v is True)
        print(f"{f}\t{info.get('name','')}\t{','.join(info.get('ids', []))}\t[{flags}]")

if __name__ == '__main__':
    main()
