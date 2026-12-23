#!/usr/bin/env python3
# 汇总武器/护具物品 + 反查引用（只读）
import os, re

ROOT = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"

allfiles = {}
for dirpath, dirnames, filenames in os.walk(ROOT):
    rel = os.path.relpath(dirpath, ROOT)
    if set(rel.split(os.sep)) & {"doc", "log", "data"}:
        dirnames[:] = []
        continue
    for fn in filenames:
        if fn.endswith(".c"):
            p = os.path.join(dirpath, fn)
            try:
                allfiles[os.path.relpath(p, ROOT)] = open(p, encoding="utf-8", errors="replace").read()
            except Exception:
                pass

def resolve(refdir, target):
    t = target.replace("__DIR__", refdir + "/").replace('"', "")
    t = re.sub(r'/+', '/', t)
    while "/./" in t:
        t = t.replace("/./", "/")
    return t.strip("/")

ARMOR_MAP = {"HEAD":"head","NECK":"neck","CLOTH":"cloth","ARMOR":"armor","SURCOAT":"surcoat",
             "WAIST":"waist","WRISTS":"wrists","SHIELD":"shield","FINGER":"finger","HANDS":"hands","BOOTS":"boots"}
WTYPES = ["axe","blade","dagger","fork","hammer","staff","sword","throwing","whip"]

def item_info(relp, txt):
    stripped = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    stripped = re.sub(r"//[^\n]*", "", stripped)
    m = re.search(r'set_name\(\s*(.*?)\s*,\s*\(\{(.*?)\}\)', stripped, flags=re.S)
    name = ids = None
    if m:
        name = m.group(1).replace('"',"").replace(" NOR","").replace(" HIR","").replace(" HIG","").replace(" HIW","").replace(" CYN","").replace(" HIB","").replace(" HIM","").replace(" YEL","").replace(" MAG","").strip()
        ids = ",".join(x.strip().strip('"') for x in m.group(2).split(","))
    else:
        m2 = re.search(r'set_name\(\s*"(.*?)"\s*,\s*"([\w\s]+)"', stripped, flags=re.S)
        if m2:
            name = m2.group(1); ids = m2.group(2)
    if name is None:
        m3 = re.search(r'set_name\(\s*"(.*?)"', stripped, flags=re.S)
        name = m3.group(1) if m3 else "?"
        ids = ""
    w = re.search(r'set_weight\(\s*(\d+)\s*\)', stripped)
    if not w:
        w = re.search(r'set\(\s*"weight"\s*,\s*(\d+)\s*\)', stripped)
    weight = w.group(1) if w else ""
    vals = re.findall(r'set\(\s*"value"\s*,\s*(\d+)\s*\)', stripped)
    if not vals:
        vals = re.findall(r'set\(\s*"base_value"\s*,\s*(\d+)\s*\)', stripped)
    mat = re.findall(r'set\(\s*"material"\s*,\s*"([\w]+)"\s*\)', stripped)
    props = re.findall(r'set\(\s*"(armor_prop|weapon_prop)/([\w_]+)"\s*,\s*(-?\w+)\s*\)', stripped)
    # armor_type
    at = re.search(r'set\(\s*"armor_type"\s*,\s*"?TYPE_(\w+)"?\s*\)', stripped)
    atype = at.group(1).lower() if at else ""
    # inherit base class
    for k, v in ARMOR_MAP.items():
        if re.search(r'inherit\s+%s\s*;' % k, stripped):
            atype = atype or v
    initw = re.search(r'init_(%s)\s*\(\s*(-?\w+)?' % "|".join(WTYPES), stripped)
    wtype = initw.group(1) if initw else ""
    wdmg = initw.group(2) if initw and initw.group(2) else ""
    flags = re.search(r'init_(?:%s)\(\s*-?\w+\s*,\s*([\w\|\s]+)\)' % "|".join(WTYPES), stripped)
    return dict(name=name, ids=ids, weight=weight, value="/".join(vals), material="/".join(mat),
                props=" ".join(f"{p[1]}:{p[2]}" for p in props), atype=atype, wtype=wtype, wdmg=wdmg,
                flags=(flags.group(1).strip() if flags else ""))

def find_refs(item_relpath):
    base = os.path.splitext(os.path.basename(item_relpath))[0]
    cands = {item_relpath}
    if item_relpath.endswith(".c"):
        cands.add(item_relpath[:-2])
    out = []
    for relp, txt in allfiles.items():
        if relp == item_relpath:
            continue
        refdir = os.path.dirname(relp)
        for m in re.finditer(r'__DIR__\s*"?\w*/?' + re.escape(base) + r'\.?"?', txt):
            raw = m.group(0).rstrip('.').strip()
            if resolve(refdir, raw) in cands:
                out.append((relp, raw))
        for m in re.finditer(r'"(/[\w/\._]+' + re.escape(base) + r')(?:\.c)?"', txt):
            s = m.group(1).lstrip("/")
            if s in cands:
                out.append((relp, "/" + s))
    agg = {}
    for relp, target in out:
        agg.setdefault(target, set()).add(relp)
    return agg

lines = ["file|name|ids|atype|wtype|dmg|flags|weight|value|material|props|refs"]
for relp in sorted(allfiles):
    txt = allfiles[relp]
    if relp.startswith("std/"):
        continue
    stripped = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    stripped = re.sub(r"//[^\n]*", "", stripped)
    is_armor = re.search(r'inherit\s+(HEAD|NECK|CLOTH|ARMOR|SURCOAT|WAIST|WRISTS|SHIELD|FINGER|HANDS|BOOTS)\s*;', stripped) or 'set("armor_prop' in stripped
    initw = re.search(r'init_(axe|blade|dagger|fork|hammer|staff|sword|throwing|whip)\s*\(\s*\w', stripped)
    is_weapon = bool(initw) or ('set("weapon_prop/damage"' in stripped)
    if not (is_armor or is_weapon):
        continue
    info = item_info(relp, txt)
    agg = find_refs(relp)
    refstr = "; ".join(f"{t} <= {','.join(sorted(rs))}" for t, rs in sorted(agg.items()))
    lines.append("|".join([relp, info["name"], info["ids"], info["atype"], info["wtype"], info["wdmg"],
                           info["flags"], info["weight"], info["value"], info["material"], info["props"], refstr]))
out = "\n".join(lines)
open("/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch/items_table.txt", "w").write(out)
print(len(lines)-1, "items")
