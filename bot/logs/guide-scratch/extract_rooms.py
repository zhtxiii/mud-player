#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only extractor for LPC rooms/NPCs. Writes JSON to scratch dir."""
import os, re, json, sys

MUDLIB = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"

def strip_comments(s):
    # remove // line comments and /* */ block comments (crude but ok)
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"//[^\n]*", " ", s)
    return s

def parse_set_blocks(code):
    """Return list of (key, rawvalue) for set("key", value) calls."""
    res = []
    for m in re.finditer(r'set\(\s*"([^"]+)"\s*,\s*(.*?)(?=\n\tset\(|\n\t\}\n|\n\}\n|\n\t[a-z_]+\(|\Z)', code, flags=re.S):
        res.append((m.group(1), m.group(2)))
    return res

def parse_mapping(raw):
    """Parse LPC mapping body: "key" : value, ... returns dict key->value string."""
    d = {}
    for m in re.finditer(r'"([^"]*)"\s*:\s*([^,\n]+)', raw):
        k = m.group(1)
        v = m.group(2).strip()
        if k not in d:
            d[k] = v
        else:
            # repeated key: merge into list
            if isinstance(d[k], list):
                d[k].append(v)
            else:
                d[k] = [d[k], v]
    return d

def resolve_path(v, dirpath):
    v = v.strip()
    m = re.match(r'CLASS_D\(\s*"([^"]+)"\s*\)\s*\+\s*"/([^"]+)"', v)
    if m:
        return "daemon/class/%s/%s" % (m.group(1), m.group(2))
    m = re.match(r'__DIR__\s*"([^"]+)"', v)
    if m:
        return (dirpath + "/" + m.group(1)).replace("//", "/")
    m = re.match(r'"([^"]+)"', v)
    if not m:
        return v
    s = m.group(1)
    if s.startswith("/"):
        return s.lstrip("/")
    return (dirpath + "/" + s).replace("//", "/")

def extract_string_val(raw):
    m = re.search(r'"((?:[^"\\]|\\.)*)"', raw)
    return m.group(1) if m else None

def extract_number(raw):
    m = re.search(r'-?\d+', raw)
    return int(m.group(0)) if m else None

def scan_file(path, kind):
    try:
        code = open(path, encoding='utf-8', errors='replace').read()
    except Exception as e:
        return {"error": str(e)}
    code2 = strip_comments(code)
    dirpath = os.path.dirname(path)[len(MUDLIB):].lstrip('/')
    rec = {"file": path[len(MUDLIB)+1:], "dir": dirpath, "kind": kind}
    # short
    m = re.search(r'set\(\s*"short"\s*,\s*(.+?)\s*\)\s*;', code2, re.S)
    if m: rec["short"] = extract_string_val(m.group(1))
    # inherit
    m = re.search(r'inherit\s+([A-Za-z_0-9]+)\s*;', code2)
    if m: rec["inherit"] = m.group(1)
    # find set("key", ...) values with a simpler approach: iterate all set calls
    for mm in re.finditer(r'set\(\s*"([^"]+)"\s*,', code2):
        key = mm.group(1)
        # take text until matching ");" at depth 0 of parens
        i = mm.end()-1
        depth = 0
        j = i
        in_str = False
        while j < len(code2):
            c = code2[j]
            if in_str:
                if c == '\\': j += 2; continue
                if c == '"': in_str = False
            else:
                if c == '"': in_str = True
                elif c == '(': depth += 1
                elif c == ')':
                    depth -= 1
                    if depth == 0:
                        break
            j += 1
        raw = code2[mm.end():j]
        # resolve CLASS_D("x")+"/y" macros before mapping parse
        raw = re.sub(r'CLASS_D\(\s*"([^"]+)"\s*\)\s*\+\s*"(/[^"]+)"', r'"daemon/class/\1\2"', raw)
        if key == "exits":
            # keep all occurrences; last (reset) wins
            rec.setdefault("exits_all", []).append(raw)
            rec["exits_raw"] = raw
        elif key == "objects":
            rec["objects_raw"] = raw
        elif key == "short":
            rec["short"] = extract_string_val(raw)
        elif key in ("no_fight","valid_startroom","outdoors","indoors","no_fight_room","no_steal","no_beg","no_magic","no_jump","resource","no_clean_up","item_desc","query","cant_revive","light","names","noun","verb"):
            if key in ("no_fight","valid_startroom","outdoors","indoors","resource"):
                rec.setdefault("flags", {})
                if key not in rec["flags"]:
                    rec["flags"][key] = extract_string_val(raw) if extract_string_val(raw) else raw.strip()
        else:
            rec.setdefault("set_keys", [])
            if key not in rec["set_keys"]:
                rec["set_keys"].append(key)
    # exits
    if "exits_raw" in rec:
        if "random(" in rec["exits_raw"]:
            rec["random_exits"] = True
            rec["exits_all_raws"] = rec.pop("exits_all")
        del rec["exits_raw"]
        m2 = parse_mapping(rec.get("exits_all")[-1] if rec.get("exits_all") else "")
        ex = {}
        for k, v in m2.items():
            if isinstance(v, list):
                ex[k] = [resolve_path(x, dirpath) for x in v]
            else:
                ex[k] = resolve_path(v, dirpath)
        if ex: rec["exits"] = ex
        rec.pop("exits_all", None)
    # objects
    if "objects_raw" in rec:
        m2 = parse_mapping(rec["objects_raw"])
        objs = []
        for k, v in m2.items():
            # value is number usually; key is path possibly with __DIR__
            n = extract_number(v) or 1
            p = resolve_path(k, dirpath)
            objs.append({"path": p, "n": n})
        rec["objs"] = objs
        del rec["objects_raw"]
    # long text first line
    m = re.search(r'set\(\s*"long"\s*,\s*@LONG\s*\n(.*?)\nLONG', code2, re.S)
    if m:
        rec["long_first"] = m.group(1).strip().split("\n")[0]
    # special actions / functions in room code
    specials = []
    for pat, tag in [
        (r'add_action\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"', "add_action:%s->%s"),
        (r'do_climb|"(?:climb|pa)"', "climb"),
        (r'do_swim', "swim"),
        (r'do_push|do_pull', "pushpull"),
        (r'create_door|set\(\s*"door', "door"),
        (r'\benter\b.*?__DIR__', None),
    ]:
        pass
    if re.search(r'add_action\s*\(', code2):
        acts = re.findall(r'add_action\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"', code2)
        rec["add_actions"] = ["%s(%s)" % (a, b) for a, b in acts]
    for kw, tag in [(r'\bclimb\b','climb'),(r'\bswim\b','swim'),(r'\bpush\b','push'),(r'\bpull\b','pull'),(r'\benter\b','enter'),(r'\bjump\b','jump')]:
        # only if it's a command name in add_action or do_ function
        if re.search(kw, code2) and re.search(r'"%s"' % kw, code2):
            rec.setdefault("kw", [])
            if tag not in rec["kw"]:
                rec["kw"].append(tag)
    # danger text hints in long
    return rec

def main():
    rooms = []
    npcs = []
    others = []
    for root, dirs, files in os.walk(os.path.join(MUDLIB, "d")):
        for fn in files:
            p = os.path.join(root, fn)
            if not fn.endswith(".c"): continue
            rel = p[len(MUDLIB)+1:]
            if "/npc/" in rel or fn.startswith("npc_"):
                npcs.append(scan_file(p, "npc"))
            elif "/obj/" in rel:
                others.append(scan_file(p, "obj"))
            else:
                rooms.append(scan_file(p, "room"))
    for root, dirs, files in os.walk(os.path.join(MUDLIB, "u")):
        for fn in files:
            p = os.path.join(root, fn)
            if not fn.endswith(".c"): continue
            rel = p[len(MUDLIB)+1:]
            if "/npc/" in rel:
                npcs.append(scan_file(p, "npc"))
            else:
                rooms.append(scan_file(p, "room"))
    json.dump(rooms, open(os.path.join(OUT, "rooms.json"), "w"), ensure_ascii=False)
    json.dump(npcs, open(os.path.join(OUT, "npcs_in_rooms.json"), "w"), ensure_ascii=False)
    json.dump(others, open(os.path.join(OUT, "objs.json"), "w"), ensure_ascii=False)
    print("rooms:", len(rooms), "npcs(dir):", len(npcs), "objs(dir):", len(others))

if __name__ == "__main__":
    main()
