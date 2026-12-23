# D. 物品、装备、商店、药物与毒 —— 代码事实清单

游戏：新东方故事Ⅱ 天朝帝国（东方故事Ⅱ 改版），FluffOS。
本文全部结论只来自对 `MUD-ES2/mudlib` 代码的阅读，未运行任何程序。引用原文保留繁/简原样。
反查来源用的是自写只读脚本（`guide-scratch/batch_items.py`、`revmap.py`，只 grep/读文件）。

---

## 1. 武器与护具的底层规则

### 1.1 物品基类与装备类

| 类 | 文件 | 事实 |
|---|---|---|
| 普通物品 | `std/item.c` | 只有 dbase/move/name 等基础功能，无战斗作用 |
| 可叠加物品 | `std/item/combined.c`（宏 `COMBINED_ITEM`，`include/globals.h:58`） | 飞镖、药粉、钱币等按数量叠加 |
| 装备 | `std/equip.c`（宏 `EQUIP`，`globals.h:59`）+ `feature/equip.c`（`F_EQUIP`） | wield()/wear()/unequip() 都在 `feature/equip.c` |
| 武器种类基类 | `std/weapon/{axe,blade,dagger,fork,hammer,sword,staff,throwing,whip}.c`（`include/weapon.h:14-32` 定义宏 AXE/BLADE/…/WHIP） | 各自 `init_<种类>(damage, flag)` 设 `weapon_prop/damage`、`skill_type`、默认动词 |
| 护具种类基类 | `std/armor/{head,neck,cloth,armor,surcoat,waist,wrists,shield,finger,hands,boots}.c`（`include/armor.h:5-28`） | 各自 `setup()` 设 `armor_type` |

### 1.2 武器种类 → 技能（`skill_type`，写入于各基类 init_ 函数）

| 种类(基类) | skill_type | 默认 flag | 默认攻击动词（weapond.c 动作表里的键） |
|---|---|---|---|
| axe.c | `axe` | EDGED(锋利) | chop / slice / hack |
| blade.c | `blade` | EDGED | slash / slice / hack |
| dagger.c | `dagger` | EDGED+SECONDARY(可副手) | slice / pierce / thrust |
| fork.c | `fork` | POINTED(尖锐) | thrust |
| hammer.c | `hammer` | （无） | bash / crush / slam |
| staff.c | `staff` | LONG | bash / crush / slam |
| sword.c | `sword` | EDGED | slash / slice / thrust |
| whip.c | `whip` | （无） | whip |
| throwing.c | `throwing`（`setup()` 里设，`std/weapon/throwing.c:23`） | 继承 COMBINED_ITEM+F_EQUIP，可叠加 | throw |

每个动词在 `adm/daemons/weapond.c:6-73` 的 `weapon_actions` 有固定动作描述、伤害类型（割伤/砍伤/刺伤/鞭伤/挫伤）与修正，例如 `"thrust"`：`"dodge":15, "parry":-15`；`"hack"`：`"damage":30, "dodge":30`；`bash/crush/slam` 带 `post_action`（`bash_weapon`，可震脱/震断对方武器）；`throw` 的 `throw_weapon` 用掉一支（`weapond.c:90-100`）。

出招时先用门派武功：`feature/attack.c:202 reset_action()` — 若把武器技能 map 到武功（如 sword→fonxansword），动作用武功 daemon 生成；否则用武器自带 verbs（weapond.c）。

### 1.3 武器属性各起什么作用

| 属性 | 谁写入 | 谁读取、效果 |
|---|---|---|
| `weapon_prop/damage` | `init_<种类>(damage,...)` | wield 时累加到持有者 `apply/damage`（`feature/equip.c:94-96`）；combatd 伤害公式第一步 `damage = me->query_temp("apply/damage")`（`adm/daemons/combatd.c:311`） |
| `weapon_prop/<其他>`（如 dodge、courage） | 物品 set | 同样累加进 `apply/*`：`apply/dodge` 加进闪避技能有效级（`feature/skill.c:68`）；`apply/courage` 加勇气（`feature/attribute.c:14`） |
| `skill_type` | init_ 函数 | 决定攻击用的技能与动作（`combatd.c:232`：`attack_skill = weapon->query("skill_type")`，无武器则 `unarmed`） |
| `flag` | init_ 第二参 | `TWO_HANDED`双手 / `SECONDARY`可副手 / `EDGED` / `POINTED` / `LONG`（`include/weapon.h:8-12`）。combat 只直接用前两个（`feature/equip.c:57-92`） |
| `weight`（`set_weight`） | 物品 | ≥3000 时自动获得 `weapon_prop/dodge = -weight/3000`（`std/equip.c:10-11`）；另在武器相击（`weapond.c bash_weapon`）时 weight/500+rigidity+str 参与断器判定 |
| `material` | 物品 set | 代码里只发现两处实际读取：撕布衣要求 `material=="cloth"`（`std/armor/cloth.c` do_tear）；硬度对战斗的影响未在代码中找到读取点【未核实，旧帮助 doc/help/weapon 称质料影响硬度】 |
| `rigidity` | 个别鞭类物品（如 `d/chuenyu/npc/obj/chwhip.c:16` 设 100、`d/latemoon/obj/whip.c:17` 设 70、`u/cloud/obj/npc/lm_guard/whip.c:18` 设 30） | 仅 `weapond.c bash_weapon` 相击判定用 |
| `value` | 物品 | 买卖/当铺价格，与战斗无关 |

战斗伤害公式（`adm/daemons/combatd.c do_attack`，行号 311-381）：
1. `damage = apply/damage`；`damage = (damage + random(damage)) / 2`；
2. 加动作修正 `action["damage"] * damage / 100`；
3. `damage_bonus = str`；内功 force 的 `hit_ob`、武功 `hit_ob`、武器 `hit_ob`（武器物品基本都没定义 hit_ob，除非特殊 NPC 武器）可追加；
4. `damage += (damage_bonus + random(damage_bonus)) / 2`；
5. 对方实战经验可削减（362-365 的 while 循环）；
6. `receive_damage("kee", damage)`；若 `(me->is_killing(victim) || weapon) && random(damage) > apply/armor`，再 `receive_wound("kee", damage - apply/armor)`（373-380）。**护甲值只减少“创伤”（eff_kee），不减少普通耗气。**

命中判定：`ap = skill_power(攻击方, weapon 的 skill_type 或 unarmed, 攻)`、`dp = skill_power(防守方, dodge, 防)`；`random(ap+dp) < dp` 则被闪避。挡格：防守方有武器→`skill_power(parry)`（攻击方空手时 pp*2）；防守方空手且攻击方持械→pp=0（必不挡格）。`skill_power`（combatd.c:165-190）：`level = 有效技能级(含 apply) (+apply/attack 或 apply/defense)`；`power = level³/3/max_sen×当前sen + combat_exp`。

### 1.4 护具属性各起什么作用

| armor_prop | 进入 `apply/…` 后的效果 | 代码出处 |
|---|---|---|
| `armor` | 受击时 `random(damage) > apply/armor` 才会受创，创伤量 `damage - apply/armor` | combatd.c:373-380 |
| `armor_vs_force` | 内功附加伤害先减掉这个值 | `std/force.c:33` |
| `dodge` | 直接加在闪避技能有效级上（`query_skill` 把 `apply/dodge` 计入） | feature/skill.c:55-77 |
| `defense` | 加到 dodnge/parry 的 `skill_power` level 上 | combatd.c:176-179 |
| `attack` / `damage` | 加攻 / 加伤 | combatd.c:175 / 311 |
| `unarmed`、`spells`、`magic`、`sword`、`move` 等技能名 | 加该技能有效级 | feature/skill.c:68 |
| `strength/courage/intelligence/spirituality/composure/personality/constitution/karma` | 加对应先天属性（膂力/胆识/悟性/灵性/定力/容貌/根骨/福缘） | feature/attribute.c:5-52 |
| （无 armor_prop 时）重量 ≥3000 | 自动 `armor_prop/dodge = -weight/3000` | std/armor/*.c setup、std/equip.c:8-9 |

例：牛皮盾 `armor:5 defense:3`（`obj/weapon/shield.c`）；冥府战甲 `armor:50 dodge:-15 armor_vs_force:50 defense:10`（`d/death/obj/hell_armor.c`）。

### 1.5 能穿几件、穿在哪个部位（`feature/equip.c`）

- 护具：每种 `armor_type` 只能穿 1 件（`wear()` 检查 `query_temp("armor/"+type)`，重复→“你已经穿戴了同类型的护具了。\n”）。类型共 11 种：head、neck、cloth、armor、surcoat、waist、wrists、shield、finger、hands、boots（`include/armor.h`），另有特殊 `bandage`（布条，`obj/bandage.c`）。理论最多 12 件。
- 武器：主手 + 副手。`TWO_HANDED` 双手武器要求主手、副手、盾位全空（“你必须空出双手才能装备双手武器。\n”）；`SECONDARY` 标记的（dagger 基类默认带）才能当副手；盾占副手位（`query_temp("armor/shield")` 参与“手”判定，feature/equip.c:57-92）。
- `wear` 指令有 `female_only` 检查：男穿女装→“这是女人的衣衫，你一个大男人也想穿，羞也不羞？”（`cmds/std/wear.c`）。
- 拿/放物品过重：`feature/move.c:72-77`，超 `max_encumbrance` 放不进。
- 撕布条：布料衣服可 `tear`，一件最多撕 4 条，得“从XX撕下的布条”（`/obj/bandage`），`std/armor/cloth.c` do_tear。

---

## 2. 武器表

通用说明：
- “伤害”= `init_<种类>(N)` 传入的 `weapon_prop/damage`。“价值”单位为文（`value`）。
- 大量物品在 `d/*/obj/` 与 `d/*/npc/obj/` 有两份相同拷贝，来源只写实际引用到的那份。
- 武器主属性之外所有 `weapon_prop/xxx` 都写成属性加成。

### 2.1 商店出售的武器

| 名称 | id | 文件 | 技能 | 伤害 | 重量 | 价值 | 材料 | 属性加成 | 来源 |
|---|---|---|---|---|---|---|---|---|---|
| 单刀 | blade | obj/weapon/blade.c | blade | 25 | 4000 | 500 | iron | — | 京师武器店/兵器屋有售（见 §4）；u/cloud 兵器贩子也卖 |
| 长剑 | sword | obj/weapon/longsword.c | sword | 25 | 7000 | 400 | steel | — | 两家武器店有售 |
| 匕首 | dagger | obj/weapon/dagger.c | dagger | 4 | 1000 | 50 | steel | — | 两家武器店有售 |
| 细剑 | thin sword, sword | obj/weapon/thin_sword.c | sword | 16 | 1400 | 700 | steel | courage:-4 | 两家武器店有售 |
| 八角锤 | sixhammer | obj/weapon/sixhammer.c | hammer | 25 | 12000 | 400 | iron | — | 两家武器店有售 |
| 皮鞭 | whip | obj/weapon/whip.c | whip | 1 | 500 | 500 | skin | — | 兵器屋有售 |
| 飞镖 | dart | obj/weapon/dart.c | throwing | 20 | 40/枝(base_weight) | 5/枝 | — | 可叠加 | 兵器屋有售；杂货贩(u/cloud/npc/seller.c)随身带 |
| 牛皮盾 | leather shield, shield | obj/weapon/shield.c | —（盾） | — | 7000 | 340 | leather | armor:5 defense:3 | 两家武器店有售 |
| 烟雨鞭 | rain whip,whip | d/city/npc/obj/rain_whip.c | whip | 28 | 17000 | 20000 | leather | — | 万晓生(京师武器店) |
| 无情剑 | cool sword,sword | d/city/npc/obj/wuqing_sword.c | sword | 45 | 4500 | 24000 | 异类金属 | — | 万晓生；另李掌柜/老板娘各自佩一把 |
| 多情刀 | duoqing blade,blade | d/city/npc/obj/duoqing_blade.c | blade | 35 | 12000 | 20000 | steel | — | 万晓生；陈家洛(d/city/npc/chen.c)佩 |
| 天魔杵 | demon staff,staff | d/city/npc/obj/demon_staff.c | staff | 50 | 25000 | 20000 | — | — | 万晓生 |
| 紫铜战盔 | armor | d/city/npc/obj/armor1.c | —（护具，armor 部位！） | — | 42000 | 10000 | copper | armor:30 dodge:-8 | 万晓生（vendor_goods 键名就是“紫铜战盔”） |

### 2.2 常见通用武器（obj/、obj/example/）

| 名称 | id | 文件 | 技能 | 伤害 | 重量 | 价值 | 材料 | 属性 | 来源 |
|---|---|---|---|---|---|---|---|---|---|
| 长剑 | sword | obj/longsword.c | sword | 25 | 7000 | 400 | steel | — | 京师/朝云观/幻影/绣祾坊/缺月山庄等大批守卫佩带（d/choyin、d/city、d/snow、obj/npc/garrison.c 等 17 处）；`obj/weapon/sword.c`、`obj/example/sword.c` 是同数值的另两份拷贝（前者无引用） |
| 铁锤 | hammer | obj/weapon/hammer.c | hammer | 15 | 8000 | 3 | iron | — | 【未核实】无引用点；雪亭镇铁匠佩的是 d/snow/npc/obj/hammer.c 同名拷贝 |
| 匕首(样例) | dagger | obj/example/dagger.c | dagger | 4 | 1000 | 50 | steel | — | 雪亭镇店小二有售(50文)；老公公(d/green)、宝官(u/cloud)、颜慧如(d/latemoon)随身带 |
| 飞镖(样例) | dart | obj/example/dart.c | throwing | 20 | 40/枝 | 5/枝 | — | — | u/cloud gangster、杂货贩带 |
| 烤鸡腿 | chicken leg | obj/example/chicken_leg.c | hammer | 1 | 350 | 30 | bone | 可吃(见§6)，啃完变“啃得精光的鸡腿骨头”仍可当锤使 | 雪亭镇店小二卖 |

### 2.3 各地区 NPC 佩戴（打死可拾尸获得，携带关系来自 carry_object 反查）

| 名称 | id | 文件 | 技能 | 伤害 | 重量 | 价值 | 材料 | 属性 | 佩戴者 |
|---|---|---|---|---|---|---|---|---|---|
| 銮鱼衡冰 | sword | d/chuenyu/npc/obj/hengbing.c（village 同款） | sword | 70 | 7000 | 50000 | crimsonsteel | — | 刘老农(翠云乡/小村 d/chuenyu/npc/oldliu.c:115) |
| 碧玉刀 | knife | d/chuenyu/npc/obj/bknife.c | dagger | 40 | 6500 | 20000 | crimsonsteel | — | 厨子(d/chuenyu/npc/cook.c) |
| 蛇鳞皮鞭 | snakewhip | d/chuenyu/npc/obj/chwhip.c | whip | 15 | 5000 | 500 | skin | rigidity:100 | 翠云乡女主人 chuenyu.c |
| 六角锤/七星锤/八楞玄铁锤 | sixhammer/sevenhammer/eighthammer | d/chuenyu/npc/obj/6hammer.c / 7hammer.c / 8hammer.c | hammer | 10/15/20 | 6000/7000/8000 | 400/600/800 | iron/steel/blacksteel | — | 家丁一/二/三号 |
| 园工剪 | scissors | d/chuenyu/npc/obj/scissors.c | sword | 15 | 4000 | 100 | iron | — | 园丁 |
| 紫花瓣儿/鸡毛 | flower/feather | d/chuenyu/npc/obj/flower.c / feather.c | throwing | 2/1 | — | 1 | — | — | 卖花姑娘/小姑娘/清洁婢 |
| 烤山猪肉 | pork | d/chuenyu/npc/obj/pigmeat.c | hammer | 4 | 600 | 60 | rib | 可吃 | 厨子、膳房(d/chuenyu/kitchen.c) |
| 单刀 | blade | d/city/npc/obj/blade.c | blade | 25 | 4000 | 500 | iron | — | 【未核实】京师这份无引用；书尚书府、老松镇、雪亭镇各有同数值拷贝，分别由尚书府护卫、土匪头目、雪亭镇武官佩 |
| 胡刀 | hu-blade | d/city/npc/obj/hu-blade.c | blade | 30 | 6500 | 2000 | steel | — | 胡商 trader3 |
| 破残奇剑 | broken sword,sword | d/canyon/npc/obj/broken_sword.c | sword | 65 | 4500 | 4000 | 异类金属 | replica_ob 指向长剑 | 大将军(d/canyon/npc/general.c) |
| 铁扇剑 | fan sword | d/canyon/npc/obj/fan_sword.c | sword | 20 | 3000 | 600 | iron | — | 军师 adviser |
| 军刀 | blade | d/canyon/npc/obj/blade.c | blade | 14 | 5500 | 450 | iron | — | 门卫、二当家、小贩 |
| 长剑(峡谷款) | sword | d/canyon/npc/obj/sword.c | sword | 13 | 5500 | 420 | iron | — | 尉迟 captain、大当家 |
| 乌檀木刀 | ebony blade,blade | d/choyin/npc/obj/blade.c | blade | 37 | 7000 | 600 | wood | — | 女捕头、黑衣人、衙役 |
| 银簪 | clasp | d/choyin/npc/obj/silver_clasp.c | dagger(兼 head 护具 armor:1 personality:2，female_only) | 6 | 100 | 800 | silver | — | 小姐/姑娘 |
| 短斧 | hand axe,axe | d/goathill/npc/obj/hand_axe.c | axe | 22(SECONDARY) | 5000 | 500 | steel | attack:3 defense:-2 | 土匪头目 |
| 大金槌 | sledge hammer | d/goathill/npc/obj/sledge_hammer.c | hammer | 45(SECONDARY) | 40000 | 1600 | steel | attack:-4 defense:5 | 土匪黄老四 bandit_hwang |
| 钢刀 | steel blade | d/goathill/npc/obj/steel_blade.c | blade | 30 | 9000 | 700 | steel | karma:-4 | 土匪 |
| 鬼头刀 | glaive | d/oldpine/npc/obj/glaive.c | blade | 45 | 20000 | 1500 | steel | — | 土匪司令 bandit_commander |
| 短剑 | short sword | d/oldpine/npc/obj/short_sword.c | sword | 15(SECONDARY) | 3000 | 300 | iron | — | 土匪、卫兵、胖土匪 |
| 长剑(老松款) | long sword | d/oldpine/npc/obj/long_sword.c | sword | 25 | 7000 | 700 | iron | — | 高个子土匪 |
| 飞刀 | throwing knife | d/oldpine/npc/obj/throwing_knife.c（snow 同款） | throwing | 20 | 80/把 | 80 | iron | — | 间谍 spy；雪亭镇独行镖客 trav_blade |
| 夜行衣同源见§3 | — | — | — | — | — | — | — | — | — |
| 戒刀 | blade | d/sanyen/npc/obj/blade.c | blade | 18 | 4000 | 300 | iron | — | 三眼寺武僧 |
| 黄铜禅杖 | brass staff | d/sanyen/npc/obj/brass_staff.c | staff | 34 | 20000 | 1200 | brass | — | 【未核实】无引用点 |
| 竹扫把 | bamboo broom | d/sanyen/npc/obj/broom.c（temple 同款） | staff | 3 | 1000 | 50 | bamboo | — | 打扫僧 work_bonze；道观小道童 |
| 菜刀 | carver | d/sanyen/npc/obj/carver.c | blade | 10 | 2000 | 300 | iron | — | 火夫 cook_bonze |
| 菜刀 | kitchen knife | d/green/npc/obj/knife.c（village 同款） | blade | 7 | 2000 | （无value） | iron | — | 妇人 woman1 |
| 竹剑 | bamboo sword | d/snow/obj/bamboo_sword.c | sword | 10 | 1000 | 100 | bamboo | — | 【未核实】雪亭镇这份无引用；书院学童等用 npc/obj 拷贝 |
| 铁斧 | lumber axe,axe | d/snow/obj/lumber_axe.c | axe | 11(TWO_HANDED) | 22000 | 11 | — | — | 樵夫 woodcutter |
| 细剑(雪镇款) | thin sword | d/snow/npc/obj/thin_sword.c | sword | 16 | 1400 | 700 | steel | courage:-4 | 卖花女 girl(d/snow)、杀手 killer(d/latemoon) |
| 苍绒剑 | whitethorn sword | d/snow/obj/whitethorn.c | sword | 63 | 15000 | 2400 | greysteel | — | 【未核实】无引用点 |
| 拂尘 | whip | d/temple/npc/obj/whip.c | whip | 10 | 1000 | 100 | — | — | 老道 old_taoist |
| 长鞭 | whip | d/latemoon/obj/whip.c | whip | 10 | 1000 | 500 | leather | rigidity:70 | 侍女 servant2；funlin 用 npc/obj 拷贝 |
| 绣花针/花针 | needle | d/latemoon/npc/obj/needle.c(伤害30)/room/npc/obj/needle.c(10) | throwing | 30/10 | — | 100 | iron | — | 玉梅/绍德；侍女 |
| 柳玉刀 | blade,yu-blade | d/latemoon/npc/obj/yu_blade.c | blade | 27 | 2000 | 500 | iron | — | 舞衣楼婢女 girl.c（fuyun/shinyu/tenlon 里对 /u/s/seraph/.../yu_blade 的引用已注释掉） |
| 玉竹剑/紫玉宝剑 | bamboo sword / yu sword | d/latemoon/obj/bamboo_sword.c / sword.c | sword | 7 / 27 | 1000 | 100 | bamboo | — | 绍威/左龙；Annihilator 化身 annihi、u/cloud 神 god/goddd |
| 黑铁杖 | iron staff | d/waterfog/obj/iron_staff.c | staff | 54 | 70000 | 2800 | iron | — | 水烟阁六长老 elder6 |
| 焦殇剑 | sword of sorrowfire | d/waterfog/npc/obj/sorrowfire.c | sword | 74 | 15000 | 7800 | iron | — | 五长老 elder5 |
| 霜月刀 | moon blade | u/cloud/obj/npc/b_header/moon_blade.c | blade | 40 | 10000 | 1800 | steel | — | 黑店头子 b_header |
| 拂柳鞭 | whip | u/cloud/obj/npc/lm_guard/whip.c | whip | 23 | 7000 | 3000 | leather | rigidity:30 | 拂柳楼护卫（d/latemoon/room/npc/old.c 也用） |
| 僧棍 | monk stick | u/cloud/obj/npc/monk/stick.c | staff | 13 | 3000 | 100 | wood | — | 香积厨武僧 |
| 解牛刀 | knife | u/cloud/obj/npc/butcher/knife.c | dagger | 10 | 1500 | 200 | steel | — | 郑屠夫 |
| 量衣尺/裁衣剪 | ruler / scissors | u/cloud/obj/npc/tailor/ruler.c / scissors.c | dagger(2) / sword(15) | — | 300/1000 | 30/100 | wood/iron | — | 裁缝 |
| 鬼头刀(u/cloud款) | blade | u/cloud/obj/npc/gangster/blade.c | blade | 25 | 5000 | 700 | iron | — | 地痞 gangster |
| 麻绳 | rope | u/cloud/obj/etc/rope.c | whip（武器！） | 1 | 500 | 10 | cloth | — | 杂货贩卖(10文) |
| 牛腿/牛尾 | hind / tail | u/cloud/obj/meat/hind.c / tail.c | hammer(5) / whip(2) | — | 800/200 | 150/50 | rib/skin | 可吃 | 郑屠夫卖/带 |
| 棋子 | chess | u/cloud/obj/npc/chess_player/chess.c | throwing | 2 | — | 1 | — | — | 棋童 chess_player |
| 茶叶 | tea_leaf | u/cloud/obj/npc/worker/tea_leaf.c | throwing | 1 | — | 1 | — | — | 茶工 worker |
| 红桂花 | osmanthus flower | d/latemoon/park/npc/obj/guihua.c | throwing | 1 | — | 1 | — | — | 卖花女 flwgirl |
| 七股钢叉 | steel fork | d/death/obj/fork.c | fork | 62 | 30000 | 5100 | steel | — | 阴府守卫 hell_guard(d/death/npc) |
| 五股钢叉 | steel fork,fork | obj/npc/obj/steel_fork.c | fork | 50 | 30000 | 3400 | steel | — | 阴间守卫 obj/npc/hell_guard.c |
| 金锋剑 | golden sword | obj/npc/obj/golden_sword.c | sword | 40 | 20000 | 3400 | gold | — | 天兵 heaven_soldier |
| 霰血天魔杵 | demon staff | obj/npc/obj/demon_staff.c | staff | 100 | 400000 | （无value） | — | — | 天魔王 demogorgon |

### 2.4 门派镇派武器（各派 master/化身佩带，`daemon/class/*`）

| 名称 | id | 文件 | 技能 | 伤害 | 重量 | 价值 | 材料 | 属性 | 佩带者 |
|---|---|---|---|---|---|---|---|---|---|
| 妖刀狗屠 | houndbane | daemon/class/fighter/houndbane.c | blade | 96 | 17000 | 42000 | crimsonsteel | courage:10 | fighter 派 champion |
| 邪剑穿灵 | soulimpaler | daemon/class/fighter/soulimpaler.c（beggar/wineskin.c 同款） | sword | 80 | 7000 | 4000000 | crimsonsteel | — | fighter 派 executioner |
| 风泉之剑 | sword of windspring | daemon/class/scholar/windspring.c | sword | 75 | 14000 | 35000 | sapphire | courage/intelligence/personality 各15 | scholar 派 master、剑魂 sword_soul |
| 菩提禅杖 | buddha staff | daemon/class/bonze/buddha_staff.c | staff | 93 | 80000 | 6200 | brass | — | 桃花寺 master |
| 魔鞭翩珑 | echo whip | daemon/class/dancer/echowhip.c | whip | 53 | 17000 | 10000 | leather | — | 舞衣楼 master |
| 金刚杖 | jingang staff | daemon/class/juechen/jingang_staff.c | staff | 78 | 13000 | 80000 | brass | spells:10 dodge:-5 | 绝尘 master |
| 玄苏剑 | blackthorn sword | daemon/class/swordsman/blackthorn.c | sword | 58 | 15000 | 2400 | blacksteel | — | 剑客派 master |
| 咒剑王□ | sword | daemon/class/taoist/sword.c | sword | 44 | 7000 | 18000 | steel | spirituality:30 | 天师道 taolord |
| 追风剑 | windsword | d/green/obj/windsword.c | sword | 70 | 7000 | 1000000 | crimsonsteel | attack:5 courage:10 | 放在 d/green/water.c 房间里 |

### 2.5 武器被打断/用完

- `bash/crush/slam` 被格挡时可触发 `weapond.c bash_weapon`：判定胜则对方武器脱手；大胜则对方武器“已经断为两截”，改名“断掉的XX”、价值变 1/10、`weapon_prop` 清零（weapond.c:128-137）。
- 投掷武器（飞镖类）掷完最后一支自动卸下并提示“你的飞镖用完了！”（weapond.c:90-100）。

---

## 3. 护具与衣物表

（armor_prop 简写：armor→甲、dodge→闪、def→防、avf→armor_vs_force；"来源"是反查到的 wear/携带处或商店）

### 3.1 商店出售

| 名称 | id | 文件 | 部位 | 数值 | 重量 | 价值 | 材料 | 其他 | 来源 |
|---|---|---|---|---|---|---|---|---|---|
| 紫铜战盔 | armor | d/city/npc/obj/armor1.c | **armor(身甲)** | 甲30 闪-8 | 42000 | 10000 | copper | — | 万晓生（虽名“盔”实为身甲位） |
| 鹿皮小靴 | deer boots | d/city/npc/obj/deer_boot.c | boots | 甲2 闪1 | 700 | 2000 | — | — | 李记鞋店 |
| 象皮战靴 | elephant boots | d/city/npc/obj/xiang_boot.c | boots | 甲15 闪5 | 1000 | 12000 | — | — | 李记鞋店 |
| 绣花鞋 | flower boots | d/city/npc/obj/flower_boot.c | boots | 甲3 | 600 | 2500 | — | — | 李记鞋店 |
| 轻罗绸衫 | lady dress | d/city/npc/obj/lady_dress.c | cloth | 甲1 容6 | 1200 | 20000 | cloth | — | 四喜绸缎庄 |
| 淡青长袍 | green cloth | d/city/npc/obj/green_cloth.c | cloth | 甲1 容5 | 1000 | 26000 | cloth | — | 四喜绸缎庄 |
| 艳红绸衫 | color cloth | d/city/npc/obj/color_cloth.c | cloth | 甲1 容5 | 1000 | 1500 | cloth | — | 四喜绸缎庄 |
| 布衣 | cloth | u/cloud/obj/cloth/cloth.c | cloth | 甲1 | 3000 | 10 | cloth | — | 布庄(裁缝) |

### 3.2 NPC 佩戴/场景放置

| 名称 | id | 文件 | 部位 | 数值 | 重量 | 价值 | 材料 | 来源 |
|---|---|---|---|---|---|---|---|---|
| 布衣 | cloth | obj/cloth.c | cloth | 甲1 | 3000 | （无value） | cloth | 全库 82 个 NPC 的默认衣服（login 发放，adm/daemons/logind.c 也给） |
| 玫瑰花 | flower,rose | obj/flower.c | head | 甲1 容3，female_only | 50 | 15 | grass | — |
| 青铜战盔 | armor | d/canyon/npc/obj/armor.c | **armor** | 甲35 闪-10 | 42000 | 2000 | copper | 峡谷 NPC（文件名 armor，未逐个反查佩带者） |
| 火云战甲 | cloud armor | d/canyon/npc/obj/cloud_armor.c | armor | 甲40 | 12000 | 12000 | cloud | — |
| 迷幻经纶 | dream hat | d/canyon/npc/obj/hat.c | head | spells:5 悟性3 | 500 | 7000 | cloud | — |
| 青铜道冠 | copper hat | d/canyon/npc/obj/hat2.c（temple 同款） | head | 甲1 magic:1 | 1500 | 500 | copper | 道观 NPC |
| 平安符 | amulet | d/choyin/npc/obj/amulet.c | neck | 福缘1 定力1 防-5 | 200 | 60 | paper | 乾瘪老太婆卖(60文)；衙役带 |
| 玉带冠 | hat | d/choyin/npc/obj/hat.c | head | 甲2 容3 | 1000 | 400 | cloth | 王公子 youngman |
| 轻罗绸衫(稻香款) | lady dress | d/choyin/npc/obj/lady_dress.c | cloth | 甲1 容5 | 1200 | 700 | cloth | 小姐/姑娘 |
| 女子亵衣 | underwear | d/choyin/npc/obj/underwear.c | cloth | 容5，female_only | 800 | 300 | cloth | — |
| 银簪 | clasp | d/choyin/npc/obj/silver_clasp.c | head（兼匕首） | 甲1 容2，female_only | 100 | 800 | silver | 小姐/姑娘 |
| 花朵类(黑牡丹/蓝天鹅/紫罗兰/红枚瑰/白茶花/黄玫瑰) | xxx flower | d/chuenyu/npc/obj/*.c | head | 甲0 容3 | 10 | 6 | plant | 卖花姑娘卖 |
| 粉红布衫 | pink cloth | d/chuenyu/npc/obj/pink_clo.c | cloth | 甲1 容3 | 1000 | 600 | cloth | — |
| 破烂的粉红布衫 | pink cloth | d/chuenyu/npc/obj/torn_pink_cloth.c | cloth | 甲1 容-3 | 1000 | 200 | cloth | — |
| 粉红绸衫/月白色长裙 | pink cloth / white cloth | d/city/shangshu/npc/obj/pink_cloth.c / white_cloth.c | cloth | 甲1容3 / 容4 | 1000 | 600 | cloth | 书香尚书府 NPC |
| 冥府战甲 | hell armor | d/death/obj/hell_armor.c | armor | 甲50 闪-15 avf50 防10 | 70000 | 19000 | steel | 阴府（佩带者未反查到具体 NPC【未核实】） |
| 熊皮短靴 | bearskin boots | d/goathill/npc/obj/boots.c | boots | 甲7 防1 | 1000 | 400 | fur | 黄老四 |
| 护心镜 | breast mirror | d/goathill/npc/obj/breast_mirror.c | armor | 甲25 avf20 胆4 攻-1 | 6000 | 800 | steel | 【未核实】无引用点 |
| 腰带 | belt | d/latemoon/obj/belt.c | waist | 甲4 闪1 | 1000 | 700 | cloth | 长月楼 佛心/心帆 |
| 宝蓝缎衫 | blue dress | d/latemoon/obj/blue_dress.c | cloth | 甲10 闪10 | 700 | 40000 | cloth | 长月楼 Elon/old |
| 紫霜血蝉衣 | bloody dress | d/latemoon/obj/dress.c | cloth | 甲3 闪10 | 700 | 40000 | cloth | — |
| 玛瑙手镯 | bracelet onyx | d/latemoon/obj/bracelet.c | wrists | 甲2 闪2 spells:2 | 50 | 5000 | — | 放在 d/latemoon/latemoon2.c 房间 |
| 银翅金簪 | clasp | d/latemoon/obj/clasp.c | head | 甲1 | 100 | 1500 | gold | 长月楼多名女子 |
| 珍珠项链 | necklace | d/latemoon/obj/necklace.c | neck | 甲5 spells:5 | 700 | 10000 | pearl | 金仪彤 eton |
| 裙类(布裙/青绫绸裙/绿罗裙/青纱裙/绵裙/白布裙) | skirt | d/latemoon/obj/skirt*.c | **waist** | 甲1/4/4/2/2/1 | 1000 | —/1400/2100/700/700/400 | cloth | 长月楼女子（裙子算腰部位！） |
| 鹿皮小靴(长月款) | deer boots | d/latemoon/obj/deer_boot.c | boots | 甲2 闪1 | 700 | 2000 | — | 长月楼 11 处 NPC 及 u/cloud 神 |
| 绣花鞋(长月款) | flower boots | d/latemoon/obj/flower_boot.c | boots | 甲3 | 600 | 2500 | — | 迈桑/春姑娘 |
| 护身符 | amulet | d/latemoon/park/npc/obj/amulet.c | neck | 甲2 spells:1 | 60 | 100 | paper | — |
| 冰玉戒指 | ice ring | d/latemoon/park/npc/obj/ring.c | finger | 空手2 甲1 spells:2 | 60 | 3000 | gold | — |
| 钻石胸针 | brooch | d/latemoon/room/npc/obj/brooch.c | neck | 甲2 | 200 | 1500 | gold | — |
| 耳环 | earring | d/latemoon/room/npc/obj/earring.c | head | 甲1 | 100 | 1500 | gold | — |
| 黄金令牌 | gold ream | d/latemoon/room/npc/obj/gold_token.c | neck | 空手1 闪1 | 300 | 3000 | gold | — |
| 夜行衣 | black cloth / black suit | d/oldpine/npc/obj/black_cloth.c / black_suit.c | cloth | 甲1闪1容-1 / 甲1 | 1000/3000 | 800/1100 | cloth | 间谍 spy；夜行衣(suit)无引用【未核实】 |
| 狼皮披风 | wolfskin cloak | d/oldpine/npc/obj/fur_coat.c | surcoat | 甲8 攻1 | 9000 | 1200 | fur | 土匪司令 |
| 皮衣 | leather | d/oldpine/npc/obj/leather.c | cloth | 甲5 | 6000 | 200 | leather | 土匪头目/司令/领袖/胖土匪 |
| 太阴八卦袍 | robe | d/oldpine/npc/obj/robe.c | cloth | 甲2 spells:3 | 3000 | 10000 | cloth | 疯汉 maniac |
| 青布僧衣 | cloth | d/sanyen/npc/obj/cloth.c | cloth | 甲1 闪1 | 3000 | （无） | cloth | 三眼寺众僧 |
| 灰布僧衣 | cloth | d/sanyen/npc/obj/monk_cloth.c | cloth | 甲2 | 3000 | （无） | cloth | — |
| 僧鞋 | shoes | d/sanyen/npc/obj/shoe.c | boots | move:1 | 800 | （无） | cloth | — |
| 黑眼罩 | eye patch | d/sanyen/npc/obj/eye_patch.c | head | 攻3 防-3 | 300 | 30 | cloth | — |
| 粗布衣 | linen | d/snow/obj/linen.c | cloth | 甲2 | 5000 | 40 | cloth | — |
| 艳红绸衫/粉红绸衫(雪镇款) | color cloth / pink cloth | d/snow/npc/obj/color_cloth.c / pink_cloth.c | cloth | 甲1容1(female_only) / 甲1容3 | 1000 | 500/600 | cloth | — |
| 蓑衣 | raincoat | d/snow/obj/raincoat.c | surcoat | 甲2 容-1 | 7000 | 30 | plant | — |
| 草鞋 | sandals | d/snow/obj/sandals.c | boots | dodge:0 | 900 | 10 | wood | — |
| 牛皮盾(雪镇款) | leather shield | d/snow/npc/obj/shield.c | shield | 甲5 防3 | 7000 | 340 | leather | 雪镇密室 secret_storage 放置 |
| 绣花小鞋 | shoes | d/snow/npc/obj/shoe.c | boots | 甲1，female_only | 900 | 300 | cloth | — |
| 黑布鞋 | black boots | d/temple/npc/obj/boots.c | boots | 甲1 move:1 | 400 | 100 | cloth | 道观 |
| 旧道袍 | old robe | d/temple/npc/obj/old_robe.c | cloth | 甲1 闪-1 | 900 | （无） | — | 道观 |
| 青布道袍 | robe,cloth | d/temple/npc/obj/robe.c | cloth | spells:1 | 900 | 100 | — | 道观 |
| 水烟阁武士氅 | guard suit | d/waterfog/obj/guard_suit.c | armor | 甲10 | 7000 | 1400 | — | 水烟阁武士 |
| 牛皮靴 | leather boots | d/waterfog/npc/obj/leather_boot.c | boots | 闪1 甲4 | 4000 | 300 | leather | — |
| 鲜红金乌冠 | crimson hat | d/waterfog/npc/obj/red_hat.c | head | 攻2 防-2 甲4 | 1000 | 800 | — | — |
| 鲜红锦衣 | crimson suit | d/waterfog/npc/obj/red_suit.c | cloth | 甲5 攻5 防-5 | 6500 | 2000 | cloth | — |
| 水烟阁司事帽/司事褂 | watcher hat / suit | d/waterfog/npc/obj/watcher_hat.c / watcher_suit.c | head / cloth | 攻-2甲3 / 甲4 | 1000/7000 | 200/2000 | — | 水烟阁司事 |
| 舞蝶彩衫 | color cloth | u/cloud/obj/npc/lm_guard/color_cloth.c | cloth | 甲1 容2 | 1000 | 800 | cloth | 拂柳楼护卫 |
| 青布袈裟 | monk cloth | u/cloud/obj/npc/monk/jiasha.c | cloth | 甲2 | 2000 | 100 | cloth | 香积厨僧 |
| 夜行衣(u/cloud款) | black cloth | u/cloud/obj/cloth/black_cloth.c | cloth | 甲1 闪1 容-1 | 1000 | 800 | cloth | — |

### 3.3 门派套装（daemon/class/fighter/）

| 名称 | id | 文件 | 部位 | 数值 | 价值 |
|---|---|---|---|---|---|
| 吹雪残云衣 | icy cloth | daemon/class/fighter/icy_cloth.c | cloth | 甲10 闪5 | 40000 |
| 吹雪残云靴 | icy boots | daemon/class/fighter/icy_boot.c | boots | 甲1 闪5 | 8000 |
| 吹雪残云带 | icy girth | daemon/class/fighter/icy_girth.c | waist | 甲1 闪5 | 7000 |
| 吹雪残云巾 | icy ribbon | daemon/class/fighter/icy_ribbon.c | head | 甲1 闪5 | 4000 |

### 3.4 天界/阴间重甲（obj/npc/）

| 名称 | id | 文件 | 部位 | 数值 | 重量 | 价值 | 材料 |
|---|---|---|---|---|---|---|---|
| 重钢战甲 | steel armor | obj/npc/obj/steel_armor.c | armor | 甲70 闪-30 | 70000 | 9000 | steel |
| 天兵战甲 | golden armor | obj/npc/obj/golden_armor.c | armor | 甲50 闪-20 | 50000 | 9000 | gold |
| 可程式战斗装甲 | battle armor <P> | obj/npc/obj/battle_armor.c | armor | 甲50 闪-20 | 50000 | 9000 | gold |
| 黑丝背心 | black vest | obj/prize/black_vest.c | cloth | 甲30 avf70 攻-5 | 6000 | 14000 | blacksilk |

黑丝背心属于 `obj/prize/`（奖品目录），但全库未发现任何发放/放置代码【未核实，可能来自旧任务】。

---

## 4. 商店总表

### 4.1 全部 vendor_goods 商店（grep `vendor_goods` 共 24 个 NPC 文件）

买法：`buy <货品id> from <店主>`（`cmds/std/buy.c`，货品 id 用 vendor_goods 映射表的键）。看货：`list`（店主 add_action；`list <店主id>` 也行）。

| 店主(原文) | id | 房间 | 货品（键→文件，价格=value） |
|---|---|---|---|
| 万晓生（武器店掌柜） | weaponor | 京师武器店 d/city/weapon.c | 紫铜战盔→obj/armor1(10000)；rain whip→obj/rain_whip(20000)；cool sword→obj/wuqing_sword(24000)；duoqing blade→obj/duoqing_blade(20000)；demon staff→obj/demon_staff(20000)；leather shield→/obj/weapon/shield(340)；sixhammer→/obj/weapon/sixhammer(400)；thin sword→/obj/weapon/thin_sword(700)；dagger→/obj/weapon/dagger(50) |
| 李掌柜（鞋店） | seller | 李记鞋店 d/city/boots.c | deer boots(2000)；elephant boots(12000)；flower boots(2500) |
| 老板娘（绸缎庄） | woman | 四喜绸缎庄 d/city/cloth.c | lady dress(20000)；green cloth(26000)；color cloth(1500) |
| 店小二 | waiter | 太白酒楼 d/city/jiulou.c | cake→obj/cake 雪花糕(300)；fish→obj/fish 西湖醋鱼(500)；wine→obj/wine 状元红(350)。另给钱≥1000文给店里（give 钱给小二）可获 `marks/酒楼` 上二楼（waiter.c accept_object/go_up） |
| 卖包子的 | dumpling seller | 天桥 d/city/bridge.c；稻香城南街 d/choyin/n_street3.c 等 | dumpling→obj/example/dumpling 包子(15) |
| 卖饼大叔 | cake vendor | 天桥 d/city/bridge.c；稻香城福林大街 d/choyin/n_street1.c | big cake→obj/cake 大饼(25) |
| 卖艺壮汉 | vendor man | 天桥 d/city/bridge.c | medicine→/obj/drug/hurt_drug 金疮药(2000) |
| 杨掌柜（桑邻药铺） | herbalist yang | 桑邻药铺 d/snow/herbshop.c | medicine 金疮药(2000)；snake drug 蛇药(1000) |
| 店小二(雪亭镇) | waiter | 雪亭镇酒店 | dagger→/obj/example/dagger(50)；wineskin→/obj/example/wineskin(20)；dumpling(15)；chicken leg(30)。对他说“ES2 生日快乐”送蛋糕（relay_say） |
| 瓜农 | meloner | 瓜棚 d/village/melonguard.c | water melon→/d/village/obj/melon 西瓜(60)。偷瓜被抓后须 `return melon cost` 了事 |
| 卖花姑娘 | flower seller | 山脚乡田 d/chuenyu/sunnyroad.c | purple/red/yellow/blue/white/black flower→obj/*.c 花朵(6) |
| 乾瘪老太婆 | crone | 火龙将军庙 d/choyin/dragon_temple.c | amulet→obj/amulet 平安符(60)；red guay→obj/red_guay 红龟(25) |
| 卖糖葫芦的 | chapman | 稻香城南门广场 d/choyin/s_street1.c | sugar cucurbit→obj/cucurbit 糖葫芦(40) |
| 兵器贩子 | weaponor | 兵器屋 u/cloud/weapony.c | whip(500)；sword→/obj/weapon/longsword(400)；blade→/obj/weapon/blade(500)；dart(5)；leather shield(340)；sixhammer(400)；thin sword(700)；dagger(50) |
| 郑屠夫 | butcher | 镇北肉铺 u/cloud/butchery.c | beef→b_beef 生牛肉(70)；hind 牛腿(150)；tail 牛尾(50)；fragment 熟杂碎(50)；dog meat 狗肉(60) |
| 裁缝 | tailor | 布庄 u/cloud/tailory.c | cloth→u/cloud/obj/cloth/cloth 布衣(10) |
| 杂货贩 | seller | 杂货铺 u/cloud/zaihuoy.c | rope→u/cloud/obj/etc/rope 麻绳(10)；bag→/obj/example/bag 布袋(1)；dust→/obj/dust 化尸粉(1000) |
| 伙计（药店） | waiter | 药店 u/cloud/drugstore.c | medicine 金疮药(2000)；snake drug 蛇药(1000) |
| 潘若秋（书局老板） | seller | 书局 u/cloud/bookstore.c | literate book→u/cloud/obj/literate_book 说文解字(2000) |
| 茶博士 | waiter | 香茗坊 u/cloud/tearoom.c | **vendor_goods 整段被注释掉**，list 也被注释——现在不卖东西（tea_waiter.c） |

无效/挂名：u/cloud/npc/teacher.c 文件内容其实是又一个“郑屠夫”（肉铺拷贝，title 镇北肉铺），并非教书先生；未见房间引用它【未核实用途】。

### 4.2 vendor.c 的交易规则（`feature/vendor.c` + `cmds/std/buy.c`）

- `buy_object` 返回货品母版的 `query("value")`，即价格（vendor.c:5-13）。
- `compelete_trade` 每次 `new()` 一件新货给买主，**无限库存**，店主也不收钱、不补货。
- 付款：`me->can_afford(price)`（`feature/finance.c`）→ `pay_money(price)`。钱不够→“你的钱不够。”；够但找不开零钱→“你没有足够的零钱，而对方也找不开...。”
- 支付出去的钱直接扣减消失，店主钱不变。
- `list` 输出格式：`你可以购买下列这些东西：` + 每行 `名称(id)： 价格`；价格显示规则（vendor.c price_string）：value 整万→“N两黄金”；整百→“N两银子”；否则“N文钱”。

### 4.3 当铺（唯一的“卖东西给系统”渠道）

房间继承 `std/room/hockshop.c`：现有丰登当铺 `d/snow/hockshop.c`（另一间 hockshop2 是内室，普通 ROOM）。
- `value <物品>`：估价；`pawn <物品>`：典当得 **60%**（value*60/100）；`sell <物品>`：卖断得 **80%**。钱从 `pay_player` 发放，**只发银子和铜钱**（不足 100 文给铜钱，百位以上给银子，没有金币形式，hockshop.c:22-38）。当掉/卖掉即 destruct 物品。钱不能典当（“你要当「钱」？”）。
- 当铺招牌写着“要赎回(retrieve)典物，请保持当票完整”（d/snow/hockshop.c item_desc），但 std/room/hockshop.c **没有 retrieve 指令、也没有当票**——见 §10 不符清单。

---

## 5. 钱币与钱庄

### 5.1 货币（obj/money/*.c，均 inherit /std/money，COMBINED_ITEM 叠加）

| 名称 | id | base_value | base_unit | 每单位重量 | 换算 |
|---|---|---|---|---|---|
| 钱 | coin/coins/coin_money | 1 | 文 | 1 | 100 文 = 1 两银 |
| 银子 | silver | 100 | 两 | 37 | 100 两银 = 1 两金 |
| 黄金 | gold | 10000 | 两 | 37 | 10000 文/两 |
| 一千两银票 | thousand-cash, cash | 100000 | 张 | 3 | = 1000 两银 = 10 万文 |

- 钱随存档保存（`std/money.c query_autoload/autoload`）。
- **负重**：钱是实体物品占负重；人物最大负重 = 膂力×5000（`adm/daemons/chard.c:42`），超重提示“你的负荷过重了！”（feature/move.c:24-28），**走路都不行**：“你的负荷过重，动弹不得。”（cmds/std/go.c:38）。因此背几千文铜钱（每文重 1）或大量金银（每两 37）会压垮自己。
- `can_afford`/`pay_money`（feature/finance.c）**只认 gold_money/silver_money/coin_money 三种**——身上只有一千两银票时**不能**付款（找不开也提示零钱不足）。
- `score` 显示的攻击/防御里也用 `apply/damage`、`apply/armor`（cmds/usr/score.c:121-122）。

### 5.2 钱庄（`std/room/bank.c`，inherit BANK 的房间）

- 只有 `convert` 一个指令（bank.c:5-9 注册 convert/deposit，**do_deposit 函数体是空的**，withdraw 根本不存在——存款/取款功能未实现）。
- 语法：`convert <数量> <货币> to <货币>`；简写 `convert <数量> gold`（默认换银）、`convert silver`（默认换铜钱 1 个）。只能换自己身上有的货币；小面额换大面额必须整除倍数（如 100 文银起换，bank.c:58 `amount -= amount % (bv2/bv1)`）。
- 两家钱庄：旺金钱庄 d/city/bank.c（京师，no_fight/no_magic）、安记钱庄 d/snow/bank.c（雪亭镇）。招牌都只写 convert。

---

## 6. 食物与饮水

### 6.1 机制（feature/food.c、feature/liquid.c、feature/damage.c heal_up）

- 人物心搏每 5+random(10) 拍执行一次 `heal_up`（std/char.c:103-111）：`water -1`、`food -1`。
- **water 归零**：直接返回，精气（gin/kee/sen）**完全停止自然恢复**（damage.c:190）；**food 归零**：精/气/神照回，但 atman/force/mana 停止恢复（damage.c:210）。都不会扣血。
- 恢复量：精 += con/3 + atman/10；气 += con/3 + force/10；神 += con/3 + mana/10（damage.c:192-208）。
- 吃/喝容量：`max_food_capacity = max_water_capacity = query_weight()/200`（damage.c:172-174）。太饱→“你已经吃太饱了……”；鬼不能吃/喝。
- 吃(`eat`)加 `food_supply`；`drink_func` 类食物同时加 `water_supply`；喝(`drink`)每口固定 +30 water（liquid.c:53）并减 `liquid/remaining` 一口。
- 酒类 `liquid/type: alcohol` 每口加 `drunk_apply` 点醉意（liquid.c:62-68，apply_condition("drunk", …)）。
- 战斗中吃喝会 busy 2 拍。
- `fill <容器>`：在有 `resource/water` 的房间把容器灌满清水（liquid.c:73-94）。

### 6.2 食物/饮品表

| 名称 | id | 文件 | 口数 | 每口食物/水 | 价值 | 来源 |
|---|---|---|---|---|---|---|
| 包子 | dumpling | obj/example/dumpling.c | 3 | 食60 | 15 | 卖包子的（京师/稻香） |
| 烤鸡腿 | chicken leg | obj/example/chicken_leg.c | 4 | 食40 | 30 | 雪亭镇店小二；啃完变鸡腿骨头(可当锤) |
| 牛皮酒袋(红酒) | wineskin,skin | obj/example/wineskin.c | 15口 | 每口水30，酒 drunk_apply 6 | 20 | 雪亭镇店小二 |
| 杏仁糖 | sugar | obj/sugar.c | 4 | 食60 | 50 | 【未核实】无放置点 |
| 大饼 | big cake | d/choyin/npc/obj/cake.c | 5 | 食60 | 25 | 卖饼大叔（稻香城） |
| 糖葫芦 | sugar cucurbit | d/choyin/npc/obj/cucurbit.c | 4 | 食50 | 40 | 卖糖葫芦的 |
| 红龟 | red guay | d/choyin/npc/obj/red_guay.c | 6 | 食45 | 25 | 乾瘪老太婆 |
| 山药蛋 | tomatoo | d/choyin/npc/obj/tomatoo.c | 5 | 食10 | 25 | 【未核实】无放置点 |
| 雪花糕(京师) | cake | d/city/npc/obj/cake.c | 5 | 食80 | 300 | 太白酒楼 |
| 西湖醋鱼 | fish | d/city/npc/obj/fish.c | 6 | 食90 | 500 | 太白酒楼 |
| 状元红(红酒) | wine | d/city/npc/obj/wine.c | 30口 | 酒（无 drunk_apply） | 350 | 太白酒楼 |
| 西瓜 | water melon | d/village/obj/melon.c | 8口 | 食20 **水40** | 60 | 瓜农；啃完变西瓜皮(id: bone)。注意文件里 `//inherit F_LIQUID;` 被注释——只能吃不能 drink |
| 脆皮烤鸭/宫保鸡丁/水饺 | duck / chicken / boiled dumplings | d/latemoon/npc/obj/food.c / food2.c / food3.c | 5/5/2 | 食80/70/30 | 50 | 长月楼大饭厅/膳房房间放置（d/latemoon/room/eat1.c、eat2.c） |
| 雪花糕(长月款) | cake | d/latemoon/npc/obj/cake.c | 5 | 食80 | 50 | 同上 |
| 女儿红(红酒) | wine | d/latemoon/npc/obj/wine.c | 30口 | 酒 | 20 | 【未核实】无放置点 |
| 玉瓷茶杯(金轩茶) | tea cup | d/latemoon/npc/obj/teacup.c | 5口 | 水（type water） | 20 | 茶房 yumay 递茶 |
| 陶壶(米酒) | pottery | d/green/npc/obj/ricewine.c | 10口 | 酒 drunk_apply 7 | 0 | 绿柳山庄场景 |
| 竹叶青(人皮酒袋) | wineskin,skin | d/chuenyu/npc/obj/qiwine.c | 20口 | 酒 drunk_apply 10 | 50 | 厨子身带 |
| 生牛肉/狗肉/熟杂碎 | beef / dog meat / fragment | u/cloud/obj/meat/b_beef.c / dog_m.c / zasui.c | —/3/2 | —/食60/食30 | 70/60/50 | 郑屠夫 |
| 牛腿/牛尾 | hind / tail | u/cloud/obj/meat/hind.c / tail.c | — | — | 150/50 | 郑屠夫（同时是武器，§2.3） |
| 烤山猪肉 | pork | d/chuenyu/npc/obj/pigmeat.c | 6 | 食90 | 60 | 厨子、膳房 |

补品类（人参等）的效果**未启用**，统一见 §7.3。

---

## 7. 药物与毒

### 7.1 药品

| 名称 | id | 文件 | 用法 | 效果 | 价值 | 来源 |
|---|---|---|---|---|---|---|
| 金疮药 | medicine | obj/drug/hurt_drug.c | `apply`（非战斗中） | `eff_kee +20`（上限到 max_kee）；没伤提示“你没有受伤啊?”；战斗中不能用 | 2000 | 卖艺壮汉(京师天桥)、杨掌柜(桑邻药铺)、药店伙计(u/cloud) |
| 蛇药 | drug,snake drug | obj/drug/snake_drug.c | `apply` | 蛇毒计数 -1；1 包只解 1 点持续，毒深要多吃；`base_weiht`（拼写错误的键，重量实际未设） | 1000 | 杨掌柜、药店伙计 |
| 蒙汗药 | slumber drug,drug | obj/slumber_drug.c | `pour 蒙汗药 in 酒水`；喝下者 drunk_drug：slumber_drug 状态 +100 | 见 §7.2 slumber_drug | 20 | 绿柳山庄棺材铺老板（d/green/npc/shen.c、s.c、shen1.c）：先说暗语拿到 `know_drug`，老板 whisper “一份只要 10 两银子”，给 ≥1000 文才给药（accept_object） |
| 极乐逍遥散 | poison dust,dust | obj/toy/poison_dust.c | `pour poison dust in 酒水`；喝下 slumber_drug +100（liquid/slumber_effect） | 同 slumber_drug | 700 | 母亲(u/cloud/npc/mother.c)身带 |
| 火玫瑰花蕊 | flower(pistil) | d/latemoon/park/npc/obj/flower.c | `eat pistil` | 精(sen)+50，火玫瑰毒 -10（≥10 时） | 1 | 卖花女 flwgirl |

### 7.2 状态（daemon/condition/*.c，全库只有这 7 种）

心搏每 5+random(10) 拍 `update_condition` 一次（feature/condition.c），condition daemon 返回非 CND_CONTINUE 即移除。死亡时 `clear_condition()` 清空全部（feature/damage.c die、combatd killer_reward 里玩家死亡也清）。

| 状态 | 中招来源 | 每次发作 | 结束 | 解法 |
|---|---|---|---|---|
| snake_poison 蛇毒 | 毒蛇 venomsnake 命中即 `apply_condition("snake_poison", 20)`（d/oldpine/npc/venomsnake.c:35-39，身上已有 <10 才加） | 创伤(kee)10、耗神(sen)10；提示“你中的蛇毒发作了！” | 计数到 0 | 吃蛇药（每包 -1）；死亡清除 |
| rose_poison 火玫瑰毒 | 长月楼浴池男性沐浴 (bathroom.c:41 加15 / bathroom1.c:33 加5)、绍音掌法（shaoin.c 加2/10）、雪玉 shinyu、舞衣楼掌门（master.c:134 加20） | 创伤(神)20、耗气10；提示“你中的火玫瑰毒发作了！” | 计数到 0 | 吃火玫瑰花蕊 -10；女性入浴无事 |
| iceshock 意寒掌毒 | 冰湖真气 iceforce 的 hit_ob（daemon/skill/iceforce.c:29，`factor/3`） | 耗精25 创伤(气)25 耗神25；“你中的意寒掌毒发作了！” | 计数到 0 | 无对应解药【未核实】；死亡清除 |
| slumber_drug 蒙汗药 | 喝下蒙汗药/极乐逍遥散 | limit=(根骨+最大内力/50)×2：计数>limit 直接昏迷(unconcious)；>limit/2 提示“蒙汗药的药力发作了” | 计数递减到 0 | 时间到自醒；死亡清除 |
| drunk 醉酒 | 喝酒（每口 +drunk_apply） | limit 同上；>limit 昏迷；>limit/2 耗神10 “大概是醉了”；>limit/4 耗神3、回精10 回气15 “酒意上冲” | 计数递减到 0 | 时间到自醒 |
| bandaged 裹伤 | `bandage` 指令用布条裹伤（obj/bandage.c，加 40 拍） | `eff_kee < max_kee` 时 eff_kee+3（receive_curing） | 40 拍到 0 | 时间到；取下布条立即清零 |
| poison（通用毒） | **没有任何代码 apply 它**（daemon/condition/poison.c 存在但无调用者） | 耗气 info["damage"]、创伤 damage/2；注意它更新时错写成 apply 回 "snake_poison" | — | — |

另：`busy`、`sleep` 之类**不是 condition**——busy 是 `start_busy` 的临时机制，不存在同名 condition daemon【未核实之外的确认：daemon/condition/ 只有上列 7 文件】。

### 7.3 补品（效果未启用！）

人参/灵芝/雪莲/乌雪莲/死岩蛭都 set 了 `eat_func: eat_tonic`，但：
1. `feature/food.c:32` 中 `//if( query("eat_func") ) return 1;` **被注释掉**（foodold.c 旧版才有此调用）；
2. `eat_tonic` 函数**全库没有定义**。
所以这些补品吃下去**只有 food_supply 的普通食物效果**，tonic 属性（如乌雪莲 force:60 max_force:2000）不生效【依据：d/snow/npc/obj/ginseng.c、agaric.c、ice_lotus.c、ebony_lotus.c、d/goathill/obj/dead_leech.c】。

| 名称 | id | 文件 | 价值 | tonic(不生效) | 来源 |
|---|---|---|---|---|---|
| 人参 | ginseng | d/snow/obj/ginseng.c | 3000 | atman:5 max_atman:150 | 【未核实】全库无放置点 |
| 灵芝 | magical agaric | d/snow/obj/agaric.c | 4000 | mana:5 max_mana:150 | 无放置点 |
| 雪莲 | ice lotus | d/snow/obj/ice_lotus.c | 4500 | force:5 max_force:300 | 无放置点 |
| 乌雪莲 | ebony lotus | d/snow/obj/ebony_lotus.c | 30000 | force:60 max_force:2000 | 无放置点 |
| 死岩蛭 | dead leech | d/goathill/obj/dead_leech.c | 0 | force:1 max_mana:60 | 无放置点 |

### 7.4 用毒/下毒相关物品汇总

- 蒙汗药 → slumber_drug（§7.1/7.2）
- 极乐逍遥散 → slumber_drug（obj/toy/poison_dust.c）
- 蛇毒：毒蛇 NPC（d/oldpine/npc/venomsnake.c，attack/damage/armor apply 各 70/70/60）
- 火玫瑰毒：长月楼浴池/掌法/掌门（§7.2）
- 意寒掌毒：iceforce 武功
- 化尸粉 obj/dust.c：`dissolve <尸体>` 毁尸灭迹，1 包化 1 具，1000 文，杂货贩卖；间谍(spy)、地痞(gangster)、杂货贩身带。

---

## 8. 秘籍与书

### 8.1 study 规则（cmds/std/study.c）

- `study <物品>`：物品须有 `skill` 映射；**文盲不能读**（“你是个文盲，先学学读书识字(literate)吧。”，需 literate>0）；实战经验 < `exp_required` → “你的实战经验不足……”；消耗神：`sen_cost + sen_cost×(difficulty - int)/20`；技能已超 `max_skill` → 读不出东西。每次成功 `improve_skill(skill, literate/5+1)`。
- `literate` 本身可靠“说文解字”自读升级，也可以找教书先生 learn（另章）。

### 8.2 全库能读的书（grep `set("skill"`）

| 书名 | id | 文件 | 教的技能 | 需经验 | 每次耗神基数 | difficulty | 等级上限 | 价值 | 在哪 |
|---|---|---|---|---|---|---|---|---|---|
| 柳家拳法要旨 | book | obj/example/book.c | liuh-ken(柳家拳) | 0 | 40 | 20 | 10 | 100 | 【未核实】无放置点（样例） |
| 旧书 | book | obj/old_book.c（d/snow、u/cloud 各有同款拷贝） | force(基本内功) | 0 | 30 | 20 | 10（snow/u/cloud 版为 30） | 70 | 【未核实】无放置点 |
| 残破刀谱 | book | d/snow/obj/blade_book.c | blade(基本刀法) | 1000 | 30 | 20 | 40 | 260 | 无放置点【未核实】 |
| 残破剑谱 | book | u/cloud/obj/sword_book.c | sword | 1000 | 30 | 20 | 40 | 260 | 无放置点【未核实】 |
| 说文解字 | literate book | u/cloud/obj/literate_book.c | literate(读书识字) | 0 | 30 | 20 | 30 | 2000 | 书局潘若秋卖 |
| 过招要旨 | parrybook | d/village/npc/obj/parrybook.c（chuenyu 同款；oldpine 版需经验 15000/上限50/difficulty25） | parry(基本招架) | 2000 | 20 | 15 | 60 | 100 | 刘老农身带（d/village、d/chuenyu/npc/oldliu.c:40）；老松镇版由另一 NPC 带【未核实具体】 |
| 悟疾风劲竹书 | book | d/canyon/bamboo/obj/parry_book.c | parry | 20000 | 30 | 15 | 50 | 100 | 放在书匣(d/canyon/bamboo/obj/slipcase.c create 时装入) |
| 古 剑 | old sword | d/canyon/npc/obj/old_sword.c | sword | 2500 | 20 | 15 | 50 | 100 | 【未核实】无放置点（既是剑又是书） |
| 玉佩 | jade | d/green/obj/jade.c | force | 100 | 20 | 25 | 40 | 1000 | 绿柳山庄老板（shen.c）给：先给酒(get give_alcohol 流程) 后“give jade to 你”，每人一次 |
| 域摩经 | book | d/oldpine/obj/book.c | phantomforce(幽冥真气?) | 1000000 | （无 sen_cost 键） | 30 | 40 | 100 | 【未核实】无放置点 |
| 魔法入门 | magicbook | d/temple/obj/magic_book.c（u/cloud、choyin 各有拷贝） | magic(法术) | 100 | 30 | 10 | 20 | 260（choyin 白杨经版 0 需经验/25 耗神/价值200） | 无放置点【未核实】；稻香版名“「白杨经」” |
| 符咒简介 | spellsbook | d/temple/obj/spells_book.c（u/cloud 拷贝） | spells(符咒) | 100 | 30 | 10 | 20 | 260 | 无放置点【未核实】 |
| 舞曲谱 | dance book | d/latemoon/obj/book.c | music(音律) | 5000 | 30 | 20 | 60 | 1000 | 【未核实】无放置点；no_drop |
| 丝罗巾 | hankie | d/latemoon/obj/hankie.c | move(舞步) | 5000 | 30 | 20 | 50 | 100 | 无放置点；no_drop |
| 寒雪鞭法 | whipbook | d/latemoon/room/npc/obj/whip_book.c | snowwhip(寒雪鞭法) | 1000 | 30 | 20 | 20 | 260 | 【未核实】无放置点 |
| 从寿衣撕下的布条 | shroud piece | d/choyin/obj/cloth_piece.c | spells | 0 | 60 | 25 | 40 | — | 从寿衣上撕（寿衣 shroud 场景，稻香） |
| （书籍类 NPC 拷贝） | book | d/choyin/npc/obj/book.c / book1.c / book2.c | literate(上限50，随机书名) / unarmed(上限80，需exp100) / dodge(上限80，需exp100) | 0/100/100 | 40/20/20 | 30 | 50/80/80 | 100 | 【未核实】未见 NPC 引用这三份 |

另有非 skill 类旧书 obj/old_book_r.c（“旧书”，30 文，无 skill 属性，不能 study）。

---

## 9. 特殊物品

| 名称 | id | 文件 | 用途/效果 | 价值 | 来源 |
|---|---|---|---|---|---|
| 布条(从XX撕下的布条) | cloth piece | obj/bandage.c（由 std/armor/cloth.c tear 生成） | `bandage [对象]` 裹伤：加 bandaged 状态 40 拍（每拍 eff_kee+3）；占 bandage 部位；自身 attack/defense/unarmed -10；一条最多用 2 次（blood_soaked）；战斗中不能裹 | 0 | 撕布衣类(cloth material)衣服，一件 4 条 |
| 化尸粉 | dust | obj/dust.c | `dissolve <尸体>` | 1000/包 | 杂货贩卖；间谍/地痞带 |
| 蒙汗药 | slumber drug | obj/slumber_drug.c | 下药 | 20/包 | 棺材铺暗语买卖（§7.1） |
| 极乐逍遥散 | poison dust | obj/toy/poison_dust.c | 下药 | 700/包 | 母亲(u/cloud/npc/mother.c) |
| 青葫芦(甘泉水) | green calabash | obj/toy/calabash.c | 水容器 max_liquid 60，装“甘泉水”type water | 80 | 【未核实】无放置点 |
| 桃符纸 | paper seal | obj/paper_seal.c | 道士画符材料（scribe 指令用，另章） | — | 【未核实】无放置点 |
| 符咒 | seal | obj/magic_seal.c | `attach <符咒> to <目标>`：执行 attach_func（具体效果由画符时设定） | — | 【未核实】无放置点 |
| 领袖信物 | token | obj/token.c | 门派掌门信物（leader_title“掌门人”，F_SAVE/F_AUTOLOAD） | — | daemon/class/*（另章） |
| 婚约 | marrycard | obj/marry_card.c | 夫妻专用 ct/ce 私聊频道；no_get/no_drop，只能去红娘庄解除 | — | 红娘庄（另章） |
| 战斗力探测器 | detector,glass | obj/glass.c | `detect [对象]` 显示对方战斗力（skill³×(100+神)/100+经验） | 500 | 【未核实】无放置点 |
| 布袋 | bag | obj/example/bag.c | 容器（is_container，max_encumbrance 8000） | 1 | 杂货贩卖 |
| 书匣 | slipcase | d/canyon/bamboo/obj/slipcase.c | 容器（max_encumbrance 5000），自带一本悟疾风劲竹书 | 1 | 峡谷竹林 |
| 功德箱 | denotation box | d/snow/obj/denotation.c（choyin 同款） | 寺庙捐钱箱：放钱进去 value>100 且 random(val/10)>福缘 时减杀气（bellicosity）；no_get | 1 | 雪亭镇庙 d/snow/temple.c、稻香祭坛 d/choyin/altar.c |
| 缚仙绳 | golden rope | d/choyin/obj/goldenrope.c | `tie crane` 借仙鹤飞往 /d/choyin/platform（耗神50）；no_drop | 1000 | 半山洞 d/choyin/halfhole.c 房间放置 |
| 绳子 | rope | d/green/obj/rope.c | `hang <自己id或self>` 上吊自杀（室内才行，outdoors 不行）→ die() | — | 绿柳山庄 d/green/npc/worker2.c 携带 |
| 麻绳 | rope | u/cloud/obj/etc/rope.c | 是鞭类**武器**（§2.3），不是攀爬工具 | 10 | 杂货贩卖 |
| 钥匙类 | — | — | 全库未发现钥匙物品；d/village/lordhouse3.c 石书谜题用房间属性 query("key") 计数（拿石书 book 9/3/11/6 的顺序逻辑），不是实体钥匙 | — | — |
| 火折子/火把 | — | — | 未发现此类物品（d/latemoon/gate.c 的 lantern 只是房间 item_desc 文字） | — | — |
| 黑丝背心 | black vest | obj/prize/black_vest.c | cloth 位重甲：甲30 内力抗70 攻-5 | 14000 | obj/prize 奖品目录，无发放代码【未核实】 |
| 尸体 | corpse | obj/corpse.c | 容器（is_container），可从中取装备；可被化尸粉销毁 | — | NPC 死亡生成（chard.c make_corpse） |

---

## 10. 游戏内旧帮助与代码不符清单

| # | 帮助怎么说 | 代码实际 | 依据 |
|---|---|---|---|
| 1 | doc/help/weapon：“武器本身并没有伤害力或武器等级，只有种类、质料、重量、攻击范围等属性” | 每件武器都有 `weapon_prop/damage` 数值（init_xxx 传入），wield 后直接进 apply/damage 参与伤害公式；武器伤害是伤害的第一项 | std/weapon/*.c；feature/equip.c:94-96；combatd.c:311 |
| 2 | doc/help/weapon：“每个和你作战中的敌人都和你有一个距离变数……攻击范围” | combatd.c 里没有任何距离/攻击范围变数 | adm/daemons/combatd.c do_attack 全文 |
| 3 | doc/help/weapon：“质料主要的影响是硬度，硬度高的武器较容易在武器的特殊作用上发挥作用” | `material` 只在撕布衣判断（=="cloth"）里被读到；“硬度”没有读取点（相击判定用的是 weight+rigidity+str） | std/armor/cloth.c do_tear；weapond.c:110-116 |
| 4 | doc/help/armor 护具种类只列 cloth/armor/head/neck/hands/waist/wrists/boots/finger 9 种 | 代码有 11 种，还有 surcoat(外套)与 shield(盾)：蓑衣、狼皮披风是 surcoat；牛皮盾是 shield | include/armor.h:5-28；std/armor/surcoat.c、shield.c；实例 d/snow/obj/raincoat.c、d/oldpine/npc/obj/fur_coat.c |
| 5 | 丰登当铺招牌：“要赎回(retrieve)典物，请保持当票完整” | std/room/hockshop.c 只有 value/pawn/sell 三个指令，没有 retrieve，也没有“当票”物品 | d/snow/hockshop.c item_desc 对比 std/room/hockshop.c |
| 6 | doc/etc/money 是一篇 Dark Sun（黑暗太阳）设定资料 | 与本 mud 无关的遗留文件，玩家帮助里没有真正的货币说明；货币实况见 §5 | doc/etc/money |
| 7 | doc/help/material 质料表只列 plant/cloth/linen/fur/wood/leather/iron/steel/blacksteel/crimsonsteel 10 种 | 代码实际还使用 silver/gold/copper/brass/bone/skin/bamboo/greysteel/sapphire/cloud/paper/pearl/grass/rib/plant 以及中文“异类金属”等 | 各物品文件的 set("material", …)，例：obj/money/*.c、d/canyon/npc/obj/broken_sword.c、d/sanyen/npc/obj/brass_staff.c |
| 8 | 钱庄概念（存钱） | convert 可用；deposit 函数体为空、withdraw 不存在——存取款未实现 | std/room/bank.c:79-81 |

---

## 11. 未核实/存疑项汇总

1. **补品类效果**（人参/灵芝/雪莲/乌雪莲/死岩蛭）：eat_func 调用被注释 + eat_tonic 未定义，实际效果只有充饥（§7.3，已按代码写明“未启用”）。
2. 无放置点的孤品（代码存在、全库无 new/carry/vendor 引用，正常游戏拿不到，除非向导/任务另有代码我未读到）：杏仁糖、山药蛋、女儿红、护心镜、苍绒剑、黄铜禅杖、北京单刀(city/obj/blade)、夜行衣(black_suit)、 various 书（柳家拳谱/旧书/刀谱/剑谱/域摩经/魔法入门/符咒简介/舞曲谱/丝罗巾/寒雪鞭法/古剑）、青葫芦、黑丝背心、冰玉戒指、钻石胸针、黄金令牌、玛瑙手镯除外（后者有房间放置 d/latemoon/latemoon2.c）。
3. `material` 的战斗作用（硬度）：未找到读取点【§10.3】。
4. u/cloud/npc/teacher.c 与 butcher.c 内容重复（“郑屠夫”），用途不明。
5. d/choyin/npc/obj/book.c/book1.c/book2.c（教书先生的三本书）未见 NPC 引用。
6. 钥匙、火折子类物品不存在（§9）；若旧攻略提到，属旧版内容。
7. 蒙汗药暗语流程：shen.c 的 relay_say/sell_drug 需要玩家说出某个词才给 know_drug——具体触发词是哪个字串我没有逐行读完（函数在 d/green/npc/shen.c relay_say 中，需实地验证）【未核实】。
8. 杨掌柜“治伤/疗伤/开药”问询：heal_me 只写了 ratio≥100 与 ≥95 两段话，**伤重(>5%)时函数没有返回内容**——即他不会真的开药治你，只让你买金疮药（d/snow/npc/herbalist.c:38-46）。
9. 千两银票无法用于付款（finance.c 只认金银铜），但 codebase 未阻止它作为钱被给/捡——实际使用场景未读到【未核实】。
10. obj/npc/obj/battle_armor.c“可程式战斗装甲”属于 obj/npc 测试 NPC（demogorgon 等）装备，是否玩家可触达未核实。
