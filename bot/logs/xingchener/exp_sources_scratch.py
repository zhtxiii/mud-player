"""exp_sources_scratch.py (2026-12-23): where each quest target stands and how far from the quest giver / home.
Read-only: LPC sources and bot/logs/world_graph.json.  Run from the project root."""
import os, re, json, collections
root = 'MUD-ES2/mudlib'
targets = [
 ('守城官兵', 'd/choyin/npc/cityguard', 30, 100), ('武官', 'd/choyin/npc/sergeant', 40, 300), ('县城官兵', 'obj/npc/garrison', 40, 300),
 ('紫衣童子', 'd/choyin/npc/lboy', None, None), ('李信', 'd/canyon/npc/vice_general', 60, 300), ('严廷殷', 'd/canyon/npc/general', 100, 500),
 ('赫造基', 'd/canyon/npc/adviser', 50, 200), ('狼狗', 'd/oldpine/npc/wolf_dog', 80, 300), ('常老大', 'd/oldpine/npc/bandit_commander', 100, 500),
 ('蓝雨梅', 'd/latemoon/npc/yumay', 40, 50), ('蓝筱薇', 'd/latemoon/npc/shaowei', 40, 100), ('土匪首领', 'd/goathill/npc/bandit_leader', 60, 400),
 ('土匪首领', 'd/oldpine/npc/bandit_leader', 60, 400), ('疯老头子', 'd/oldpine/npc/maniac', 70, 400), ('莫欣芳', 'd/latemoon/upstar/npc/shinfun', 30, 500),
 ('邢千慧', 'd/latemoon/upstar/npc/huei', 20, 500), ('芙云', 'd/latemoon/npc/fuyun', 30, 100), ('芙云', 'd/latemoon/room/npc/guest', 30, 100),
 ('芙云', 'd/latemoon/npc/guest', 30, 100), ('梦玉楼', 'd/latemoon/room/npc/tguest', 20, 100), ('安惜迩', 'd/snow/npc/annihir', 30, 300),
 ('武器店', 'u/cloud/npc/weaponor', None, None), ('老者', 'd/choyin/npc/oldman', None, None), ('朱鸿雪', 'u/cloud/npc/god', None, None),
]
files = {}
for dp, dn, fn in os.walk(root):
    for f in fn:
        if f.endswith('.c'):
            files[os.path.join(dp, f)[len(root) + 1:]] = open(os.path.join(dp, f), encoding='utf-8', errors='replace').read()
g = json.load(open('bot/logs/world_graph.json', encoding='utf-8'))
def exits(cur):
    e = g.get(cur, {}).get('exits', {})
    return [v for v in (e.values() if isinstance(e, dict) else e) if isinstance(v, str)]
def bfs(start):
    dist = {start: 0}; q = collections.deque([start])
    while q:
        cur = q.popleft()
        for nxt in exits(cur):
            if nxt in g and nxt not in dist:
                dist[nxt] = dist[cur] + 1; q.append(nxt)
    return dist
dhome, dzhu = bfs('/d/snow/temple'), bfs('/u/cloud/god2')
print('from HOME: 朱鸿雪 %s 步, 青石峪(老者) %s 步, 兵器屋 %s 步' % (dhome.get('/u/cloud/god2'), dhome.get('/d/choyin/rockyu'), dhome.get('/u/cloud/weapony')))
for name, t, bonus, limit in targets:
    area, base = t.rsplit('/npc/', 1)
    pats = [re.escape('/' + t) + r'(\.c)?"\s*:\s*(\d+)', re.escape('__DIR__"npc/') + re.escape(base) + r'(\.c)?"\s*:\s*(\d+)']
    hits = []
    for p, s in files.items():
        if '/npc/' in p or p.startswith(('std/', 'obj/', 'adm/', 'daemon/', 'cmds/', 'quest/')):
            continue
        if not (p.startswith(area + '/') or ('/' + t) in s or ('npc/' + base + '"') in s):
            continue
        for pat in pats:
            m = re.search(pat, s)
            if m:
                t2 = re.search(r'set\("short",\s*"([^"]+)"', s)
                hits.append('%s|%s|%s' % (p[:-2] if p.endswith('.c') else p, t2.group(1) if t2 else '?', m.group(m.lastindex)))
                break
    rooms = ['%s ×%s [朱鸿雪→ %s 步, 家→ %s 步]' % (short, n, dzhu.get('/' + f, '无路'), dhome.get('/' + f, '无路'))
             for f, short, n in (h.split('|') for h in hits)]
    print('%-5s 奖励 %-4s 时限 %-4s %s' % (name, bonus, limit, '; '.join(rooms[:4]) or 'NOT FOUND'))
