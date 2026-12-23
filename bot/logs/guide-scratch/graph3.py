#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Graph v3: static exits + scripted moves (dedup) + known puzzle exits. Routes from temple."""
import json, os
from collections import deque

OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch"
rooms = json.load(open(OUT + "/rooms.json"))
moves = json.load(open(OUT + "/moves.json"))
byfile = {r["file"].replace(".c", ""): r for r in rooms}

def norm(p):
    p = p.strip()
    if p.endswith(".c"): p = p[:-2]
    return p.lstrip("/") if p.startswith("/") else p

fwd = {}
for f, r in byfile.items():
    for dd, tt in (r.get("exits") or {}).items():
        ts = [tt] if isinstance(tt, str) else tt
        for t in ts:
            t = norm(t)
            if t in byfile:
                fwd.setdefault(f, {}).setdefault(dd, t)

# scripted moves: dedupe by (src,dst), command noted
for rel, v in moves.items():
    f = norm(rel)
    for t in v["move_targets"]:
        if t.startswith("DYN:"): continue
        t = norm(t)
        if t in byfile and t != f:
            dd = "ACT"
            fwd.setdefault(f, {}).setdefault(dd, t)

# puzzle exits (dynamically set), verified by reading code
PUZZLE = [
    ("d/city/jitan", "d/city/midao1", "turn button forward 1次 + backward 3次 + press；开3秒"),
    ("d/city/midao1", "d/city/jitan", "从密室内 up（对方开时）"),
    ("d/snow/weapon_storage", "d/snow/secret_storage", "push shelf×3；开10秒"),
    ("d/snow/secret_storage", "d/snow/weapon_storage", "密室 up"),
    ("d/village/road6", "d/village/valley2", "pushaside grass；开5秒"),
    ("d/village/valley2", "d/village/road6", "忘情谷外2 east"),
]
for a, b, note in PUZZLE:
    if a in byfile and b in byfile:
        fwd.setdefault(a, {}).setdefault("PUZ", b)

START = "d/snow/temple"
dist = {START: (None, None)}
q = deque([START])
while q:
    cur = q.popleft()
    for dd, t in fwd.get(cur, {}).items():
        if t not in dist:
            dist[t] = (cur, dd)
            q.append(t)
print("reachable:", len(dist), "/", len(byfile))
unreach = sorted(set(byfile) - set(dist))
import collections
cnt = collections.Counter(f.split("/")[1] for f in unreach)
print("unreachable:", dict(sorted(cnt.items())))

def route(dest):
    if dest not in dist: return None
    steps = []; cur = dest
    while dist[cur][0]:
        steps.append((dist[cur][1], cur)); cur = dist[cur][0]
    steps.reverse(); return steps

def show(label, dest):
    st = route(dest)
    if st is None:
        print("%-20s UNREACHABLE (%s)" % (label, dest)); return None
    dirs = " ".join(s[0] for s in st)
    print("%-20s %3d: %s" % (label, len(st), dirs))
    return {"n": len(st), "dirs": dirs, "rooms": [s[1] for s in st]}

targets = [
    ("雪亭镇广场", "d/snow/square"),
    ("饮风客栈", "d/snow/inn"),
    ("安记钱庄", "d/snow/bank"),
    ("打铁铺子", "d/snow/smithy"),
    ("桑邻药铺", "d/snow/herbshop"),
    ("丰登当铺", "d/snow/hockshop"),
    ("雪亭驿", "d/snow/postoffice"),
    ("书院", "d/snow/school"),
    ("淳风武馆大厅", "d/snow/schoolhall"),
    ("兵器储藏室", "d/snow/weapon_storage"),
    ("山坳十字路口", "d/snow/crossroad"),
    ("青石官道", "d/snow/sroad4"),
    ("青石官道3", "d/snow/sroad5"),
    ("黄土小径3(庙外)", "d/snow/eroad1"),
    ("山路11(东)", "d/snow/eroad3"),
    ("野羊山山路8", "d/goathill/mroad1"),
    ("野羊山土地庙", "d/goathill/temple1"),
    ("青石村石板路2", "d/green/path6"),
    ("青石村沈记商行", "d/green/shop0"),
    ("青石村迷阵口", "d/green/eight0"),
    ("青石村石室大厅", "d/green/cavehall"),
    ("老松林小路3", "d/oldpine/npath1"),
    ("老松林林间空地", "d/oldpine/clearing"),
    ("老松林大松树顶", "d/oldpine/tree3"),
    ("老松林小石桥", "d/oldpine/epath2"),
    ("老松林瀑布前", "d/oldpine/waterfall"),
    ("老松林秘密通道", "d/oldpine/passage"),
    ("老松林水潭", "d/oldpine/lake"),
    ("老松林老松寨", "d/oldpine/keep3"),
    ("卧龙岗", "u/cloud/dragonhill/hummock"),
    ("绮云镇入口", "u/cloud/entrance"),
    ("绮云兵器屋", "u/cloud/weapony"),
    ("绮云镖局", "u/cloud/biaoju"),
    ("绮云香茗坊", "u/cloud/tearoom"),
    ("绮云药店", "u/cloud/drugstore"),
    ("江北渡口", "u/cloud/dukou"),
    ("泓水北侧", "u/cloud/sunhill/northriver"),
    ("江心", "u/cloud/sunhill/midriver"),
    ("泓水南侧", "u/cloud/sunhill/southriver"),
    ("江南渡口", "u/cloud/sunhill/dukou"),
    ("日照山盘山小径", "u/cloud/sunhill/road2"),
    ("乔阴县城北门", "d/choyin/n_gate"),
    ("福林大街", "d/choyin/n_street1"),
    ("福林大街5", "d/choyin/n_street3"),
    ("树王坟2", "d/choyin/tree_tomb"),
    ("福林酒楼", "d/choyin/hotel1"),
    ("南门广场", "d/choyin/s_street1"),
    ("火龙将军庙", "d/choyin/dragon_temple"),
    ("十字路口3", "d/choyin/crossroad"),
    ("县府衙门", "d/choyin/court1"),
    ("乔阴县城南门", "d/choyin/s_gate"),
    ("东大街", "d/choyin/e_street1"),
    ("东城门", "d/choyin/e_gate"),
    ("西大街", "d/choyin/w_street3"),
    ("曲桥", "d/choyin/bridge1"),
    ("曼雩台2(书生)", "d/choyin/entrance"),
    ("土路2", "d/choyin/solidpath1"),
    ("青石小路10", "d/choyin/rockpath2"),
    ("青石峪", "d/choyin/rockyu"),
    ("桐柏山", "d/choyin/tongbhill"),
    ("竹林(草堂)", "d/choyin/fence"),
    ("绝壁", "d/choyin/guyehill"),
    ("砾石路", "d/choyin/rockroad"),
    ("云梦大泽", "d/choyin/cloudpool"),
    ("碎石小径(晚月庄)", "d/latemoon/entrance"),
    ("晚月庄大门", "d/latemoon/gate"),
    ("晚月庄大厅", "d/latemoon/latemoon1"),
    ("晚月庄后门", "d/latemoon/park/moondoor"),
    ("晚月庄山路12", "d/latemoon/sroad1"),
    ("晚月庄小径4", "d/latemoon/sroad5"),
    ("山烟寺隧道", "d/sanyen/tunnele"),
    ("山烟寺大雄宝殿", "d/sanyen/temple"),
    ("水烟阁青石官道7", "d/waterfog/sroad1"),
    ("水烟阁正门", "d/waterfog/entrance"),
    ("水烟阁正厅", "d/waterfog/guildhall"),
    ("水烟阁半山亭", "d/waterfog/clifftop"),
    ("葬剑亭", "d/waterfog/swordtomb"),
    ("灵心观前", "d/temple/entrance"),
    ("灵心观广场", "d/temple/square"),
    ("灵心观大殿", "d/temple/temple1"),
    ("练功房", "d/temple/trainroom"),
    ("青石官道4(灵心观)", "d/temple/sroad"),
    ("京师北驿道", "d/city/nroad1"),
    ("京师北门", "d/city/northdoor"),
    ("京师大栅栏", "d/city/street16"),
    ("京师十字路口2", "d/city/street7"),
    ("京师祭坛", "d/city/jitan"),
    ("京师天桥", "d/city/bridge"),
    ("京师校武场", "d/city/jiaowu"),
    ("京师午门", "d/city/wumen"),
    ("京师东街", "d/city/street3"),
    ("京师西街", "d/city/street4"),
    ("京师武器店", "d/city/weapon"),
    ("旺金钱庄", "d/city/bank"),
    ("振远总局", "d/city/biaoju"),
    ("太白酒楼", "d/city/jiulou"),
    ("尚书府庭院", "d/city/shangshu/yuan"),
    ("京师南门", "d/city/southdoor"),
    ("京师东一门", "d/city/eastdoor1"),
    ("京师西二门", "d/city/westdoor2"),
    ("黑松山黑松阁正厅", "d/chuenyu/center"),
    (" Yellowstone隘口尾", "d/canyon/canyon1"),
    ("黄石隘口中道", "d/canyon/canyon4"),
    ("天驼关谷地", "d/canyon/canyon6"),
    ("军营将军帐", "d/canyon/camp8"),
    ("傅家坡黄土大道2", "d/village/road1"),
    ("三叉路口3(村)", "d/village/road2"),
    ("玉螺湖畔", "d/village/lakeside"),
    ("玉螺湖", "d/village/lake"),
    ("忘情谷外", "d/village/valley1"),
    ("刘老农家(村)", "d/village/home"),
    ("鬼门关", "d/death/gate"),
]
res = {}
for label, dest in targets:
    r = show(label, dest)
    if r: res[label] = r
json.dump(res, open(OUT + "/routes_final.json", "w"), ensure_ascii=False, indent=1)
