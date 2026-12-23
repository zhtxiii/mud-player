# G — 我自己查实的零散事实（写攻略时用；每条都读过代码）

## 游戏时间（adm/daemons/natured.c、adm/etc/nature/day_phase）
- `#define TIME_TICK (time()*60)`：现实 1 秒 = 游戏 1 分钟；现实 24 分钟 = 游戏 1 天。
- 一天八个时段，长度单位是“游戏分钟”，等于现实秒数。每段开始时向在户外的人喊一句 time_msg：
  | 段 | 长度（现实秒） | 开始时的话 | 时段里的描述 |
  |---|---|---|---|
  | 黎明前 | 240 | 东方的天空中开始出现一丝微曦。 | 东方的天空已逐渐发白 |
  | 日出 | 120 | 太阳从东方的地平线升起了。 | 太阳刚从东方的地平线升起 |
  | 早晨 | 180 | 太阳已经高高地挂在东方的天空中。 | 太阳正高挂在东方的天空中 |
  | 正午 | 180 | 已经是正午了，太阳从你正上方照耀著大地。 | 现在是正午时分，太阳高挂在你的头顶正上方 |
  | 下午 | 180 | 太阳开始从西方的天空中慢慢西沉。 | 太阳正高挂在西方的天空中 |
  | 傍晚 | 180 | 傍晚了，太阳的馀晖将西方的天空映成一片火红。 | 一轮火红的夕阳正徘徊在西方的地平线上 |
  | 夜 | 120 | 夜晚降临了。 | 夜幕笼罩著大地 |
  | 午夜 | 240 | 已经是午夜了。 | 夜幕低垂，满天繁星 |
- 八段里只有“正午”那一段有事件（event_noon，natured.c 53–71）：段开始时，**在户外**的人若身上有法力：没学过 spells（法术技能）的法力清零（“你觉得一阵晕眩，好像有一股能量从身上被人吸走了。”），学过但不到 25 级的法力乘以 等级/25（“随著太阳升到天空的正中央，你觉得你的法力开始消失了。”）。其余 event_dawn 等函数在 natured.c 里没有定义，调用了也没有事。
- `game_time()` 返回中文日期；`outdoor_room_description()` 把时段描述加在户外房间的 look 里。

## 称号（adm/daemons/rankd.c）
- `score`/`hp` 里方括号中的称号由 rankd.c 的 query_rank 决定，**只看三样**：是不是鬼魂、职业（class）、杀人/偷窃记录。
  - 鬼魂：【 鬼  魂 】
  - 职业称号（男性 / 女性）：swordsman 剑士 / 女剑士；fighter 武者 / 女武者；bonze 僧人 / 尼姑；taoist 道士 / 女冠；scholar 书生 / 才女；beggar 叫化子 / 叫化子；bandit 盗贼 / 女飞贼；dancer （男无）/ 舞妓；officer （男）官差 / 女官；alchemist 方士 / 方士；shaman 巫医 / 巫医；其余 平民 / 平民。
  - 杀人魔：PKS > 100 且 PKS > MKS。惯窃：thief > 10。
- 游戏内帮助 `help rank` 列的那一大串（侠客、剑侠、剑仙、武状元、方丈、真人、天师、秀才、状元……）**在代码里不存在**，只是原设计稿。
- NPC 对玩家的称呼也在这里：query_respect（壮士/姑娘/大师/道长…按年龄）、query_rude（臭贼/死老太婆/死秃驴…）、query_self（在下/小女子/贫僧/贫道…）。

## 任务（u/cloud/npc/god.c、quest/qlist*.c、combatd.c 693–737）——已写成 玩家攻略/11-任务.md
- 15 档 253 张，全是“杀”；`quest` 指令只在朱鸿雪（场院前厅）面前有效；经验 > 1000；未过期时再敲没有反应。
- 奖励在杀死目标的一刻由 combatd.c 发放：基数/2 + random(基数/2)；quest_factor = 10（不折）；没花掉的潜能最多 100；tfinished +1（>9 归零；< -10 则置 1）。
- 过期：当前气减半（kee/2+1），tfinished 清零（已 ≤ -10 的再 -1）。
- 表：F-任务表.md（quest_tables.py）：来得及 211，走不到 30，做不成 12。
- killer_reward：杀 NPC 一律 杀气 +1、MKS +1（combatd.c 688–691、739–740），**不按 attitude 翻倍**——`help attitude` 里“杀 friendly 的人杀气 ×2”等说法在这段代码里没有。
- 杀死自己的师父（family/master_id 等于对方 id 且 generation 相差 1）：betrayer −1、title 改“普通百姓”、family 清空（combatd.c 751–758）。
- 带 vendetta_mark 的目标：杀手 `vendetta/<mark>` +1（combatd.c 742–743）。带标记的 NPC 文件：d/latemoon/room/npc/killer.c、d/death/npc/hell_guard.c、d/jail/cityguard.c、d/choyin/npc/cityguard.c、d/city/npc/guard.c、obj/npc/garrison.c。

## 今天（12-23）亲身验证的生存规则
- feature/clean_up.c：没有交互对象的房间过一阵被销毁，地上的东西一起没。城隍庙地上的东西活得下来只因为常有人登录。
- quit 丢下身上所有东西（钱除外）；尸体 300 秒后把东西留在地上（obj/corpse.c）。
- 状态（condition）跟着人存档；火玫瑰毒每拍神伤 20、气伤 10（daemon/condition/rose_poison.c）；蓝止萍的 use_poison（daemon/class/dancer/master.c 122–135）。
- 没有 start_death 这个函数（feature/damage.c 159 调用，全库没有定义）；白无常自己会把鬼魂送回城隍庙。
- 杀气 bellicosity：只在 killer_reward 里 +1（杀 NPC）或 +10（NPC 杀人），被凶手杀时清零（combatd.c 672）；没有上限，没有衰减。
- 出手概率（combatd.c 485–486）：random(对方身法 × 3) < 我的胆识 + 我的杀气/50。
- start_berserk（combatd.c 540–546）：内力 > (random(杀气) + 杀气)/2 就不动手；杀气 > 评价 才会动。
- 恢复（feature/damage.c heal_up 176–215；std/char.c 106–112）：饮水 < 1 时直接返回，什么都不恢复；食物 < 1 时精、气、神照常恢复但灵力不恢复。气 +con/3 + 内力/10；精 +con/3 + 灵力/10；神 +con/3 + 法力/10；当前值满了以后上限每拍 +1。heal_up 前面的 `if( is_fighting() ) return -1;` 被注释掉了——**战斗中照样恢复**。每拍 = 5 + random(10) 个心跳。
