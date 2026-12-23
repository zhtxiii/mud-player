#!/usr/bin/env python3
# 反查引用：item 文件名 -> 引用它的文件及引用写法（只读）
import os, re, json, sys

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
    # target 形如 __DIR__obj/foo 或 __DIR__"obj/foo" 或绝对路径
    t = target.replace("__DIR__", refdir + "/").replace('"', "")
    t = re.sub(r'/+', '/', t)
    while "/./" in t:
        t = t.replace("/./", "/")
    return t

# 对给定物品文件列表，输出引用位置
def find_refs(item_relpath):
    base = os.path.splitext(os.path.basename(item_relpath))[0]
    out = []
    for relp, txt in allfiles.items():
        if relp == item_relpath:
            continue
        refdir = os.path.dirname(relp)
        # __DIR__ 形式
        for m in re.finditer(r'__DIR__\s*"?\w*/?' + re.escape(base) + r'\.?"?', txt):
            raw = m.group(0).rstrip('.')
            r = resolve(refdir, raw)
            if r == item_relpath or r == item_relpath[:-2] if item_relpath.endswith(".c") else False:
                out.append((relp, raw))
        # 绝对路径形式（以 / 开头的字符串内含 base）
        for m in re.finditer(r'"([\w/\._]+' + re.escape(base) + r')(?:\.c)?"', txt):
            s = m.group(1)
            if s.startswith("/"):
                cand = s.lstrip("/")
                if cand == item_relpath or cand + ".c" == item_relpath:
                    out.append((relp, s))
    # 归并
    agg = {}
    for relp, target in out:
        agg.setdefault(target, set()).add(relp)
    return agg

if __name__ == "__main__":
    for item in sys.argv[1:]:
        print("###", item)
        agg = find_refs(item)
        for target, refs in sorted(agg.items()):
            print(f"  -> {target} : {sorted(refs)}")
