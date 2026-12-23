#!/usr/bin/env python3
# 只读扫描 mudlib：归类武器/护具/食物/液体/书/特殊物品
import os, re, sys

ROOT = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
SKIP_DIRS = {"doc", "log", "data", "adm/obj"}

def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""

def strip_comments(txt):
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)
    txt = re.sub(r"//[^\n]*", "", txt)
    return txt

def q(txt, key):
    # set("key", value) 或 set("key", "value") —— 简单提取，含 armor_prop/xxx, weapon_prop/xxx
    out = []
    for m in re.finditer(r'set\(\s*"(%s)"\s*,\s*(".*?"|[\w\.\:\/\(\)\-\+\s]+?)\s*[,)]' % re.escape(key), txt, flags=re.S):
        out.append(m.group(2).strip())
    return out

def prop_block(txt):
    # set("armor_prop/armor", 5) 形式
    res = {}
    for m in re.finditer(r'set\(\s*"(armor_prop|weapon_prop)/([\w_]+)"\s*,\s*(\-?[\w\.]+)\s*\)', txt):
        res.setdefault(m.group(1)+"/"+m.group(2), []).append(m.group(3))
    return res

def set_name(txt):
    m = re.search(r'set_name\(\s*"(.*?)"\s*,\s*\(\{(.*?)\}\)', txt, flags=re.S)
    if m:
        ids = [x.strip().strip('"') for x in m.group(2).split(",") if x.strip()]
        return m.group(1), ids
    m = re.search(r'set_name\(\s*"(.*?)"\s*,\s*(".*?")\s*\)', txt, flags=re.S)
    if m:
        return m.group(1), [m.group(2).strip('"')]
    m = re.search(r'set_name\(\s*"(.*?)"', txt, flags=re.S)
    if m:
        return m.group(1), []
    return None, []

weapons, armors, foods, liquids, books, others = [], [], [], [], [], []

for dirpath, dirnames, filenames in os.walk(ROOT):
    rel = os.path.relpath(dirpath, ROOT)
    parts = set(rel.split(os.sep))
    if parts & SKIP_DIRS:
        dirnames[:] = []
        continue
    for fn in filenames:
        if not fn.endswith(".c"):
            continue
        p = os.path.join(dirpath, fn)
        relp = os.path.relpath(p, ROOT)
        raw = read(p)
        txt = strip_comments(raw)
        inh = " ".join(re.findall(r'inherit\s+([A-Z_]+|[A-Za-z0-9_\/\.]+)\s*;', txt))
        name, ids = set_name(txt)
        entry = {
            "path": relp, "name": name, "ids": ids,
            "value": q(txt, "value"),
            "weight": q(txt, "weight"),
            "material": q(txt, "material"),
            "skill_type": q(txt, "skill_type"),
            "flag": q(txt, "flag"),
            "props": prop_block(txt),
            "inherit": inh,
            "init_calls": re.findall(r'init_(\w+)\s*\(', txt),
        }
        has_weapon_prop = "weapon_prop/" in txt and 'set("weapon_prop' in txt
        has_armor_prop = 'set("armor_prop' in txt
        initw = re.search(r'init_(blade|sword|dagger|axe|fork|hammer|staff|whip|throwing)\s*\(', txt)
        # 武器：inherit WEAPON 宏 或 init_xxx 调用 或 weapon_prop
        if initw or (has_weapon_prop and "F_EQUIP" in inh):
            entry["wtype"] = initw.group(1) if initw else "?"
            weapons.append(entry)
        elif has_armor_prop or "inherit CLOTH" in inh or re.search(r'inherit\s+(HEAD|NECK|CLOTH|ARMOR|SURCOAT|WAIST|WRISTS|SHIELD|FINGER|HANDS|BOOTS)\s*;', inh):
            entry["atype"] = re.search(r'set\(\s*"armor_type"\s*,\s*TYPE_(\w+)\s*\)', txt)
            entry["atype"] = entry["atype"].group(1).lower() if entry["atype"] else (re.search(r'set\(\s*"armor_type"\s*,\s*"(\w+)"', txt).group(1) if re.search(r'set\(\s*"armor_type"\s*,\s*"(\w+)"', txt) else "?")
            armors.append(entry)
        if 'query("food_supply")' in txt or "food_remaining" in txt or '"food_supply"' in txt:
            foods.append(entry)
        if '"liquid/' in txt or "F_LIQUID" in inh:
            liquids.append(entry)
        if 'set("skill"' in txt or "skill_book" in txt.lower() or '"literate"' in txt and "book" in fn:
            books.append(entry)

for title, lst in (("WEAPONS", weapons), ("ARMORS", armors)):
    print("=" * 20, title, len(lst))
    for e in sorted(lst, key=lambda x: x["path"]):
        print(f"{e['path']}")
        print(f"  name={e['name']} ids={e['ids']} type={e.get('wtype', e.get('atype','?'))} skill={e['skill_type']} flag={e['flag']}")
        print(f"  value={e['value']} weight={e['weight']} material={e['material']} props={e['props']} init={e['init_calls']}")
print("=" * 20, "FOOD", len(foods))
for e in sorted(foods, key=lambda x: x["path"]):
    print(f"{e['path']} name={e['name']} ids={e['ids']} value={e['value']}")
print("=" * 20, "LIQUID", len(liquids))
for e in sorted(liquids, key=lambda x: x["path"]):
    print(f"{e['path']} name={e['name']} ids={e['ids']} value={e['value']}")
print("=" * 20, "BOOK-like", len(books))
for e in sorted(books, key=lambda x: x["path"]):
    print(f"{e['path']} name={e['name']} ids={e['ids']}")
