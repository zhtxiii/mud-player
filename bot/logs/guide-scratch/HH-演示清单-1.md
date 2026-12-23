# HH-演示清单 1：五门派 拜师·运功(exert)·招式(perform)·法术(cast/conjure/scribe) 全清单

代码根：`MUD-ES2/mudlib/`（下文路径均相对此根；行号为文件实际行）。
本文只写代码里读到的事实。旧攻略 06/07/08 章仅作对照，出入集中在文末"勘误"节。

## 0. 指令机制（先读，决定"怎么敲才对"）

- `exert <功能> [对象]`（cmds/std/exert.c:15-36）：忙时拒（"( 你上一个动作还没有完成，不能施用内功。)\n":16）。先查**当前 enable 的内功** `query_skill_mapped("force")`（:21），调其 `exert_function`（std/skill.c:61-79，`exert_function_file(func)` 指到的文件里 `exert(me,target)`）；没有该功能时**回落到基础内功** SKILL_D("force")（:27-32，即 /d/force/ 下三个通用功能）。成功后 `random(120)<有效内功` 则暗涨特殊内功 1 点（:24-25）；走基础回落则按 `random(内功*4)<内功` 涨基础内功（:28-30）。没 enable 内功 → "你请先用 enable 指令选择你要使用的内功。\n"（:36）。
- `perform [种类.]<招式> [对象]`（cmds/std/perform.c）：忙时拒（:14）。**不写种类时**：手里有武器取 `weapon->query("skill_type")`，空手一律 `"unarmed"`（:19-24）。先查该种类 enable 的特殊功夫（:26），回落 SKILL_D(种类) 基础技能（:32）；都无 → "你所使用的外功中没有这种功能。\n"。成功暗涨对应技能（:29-30,33-34）。没 enable → "你请先用 enable 指令选择你要使用的外功。\n"（:40）。对象解析同 exert（std/skill.c:86-88，"这里没有 X。\n"）。
- `cast <咒文> [on <目标>]`（cmds/std/cast.c:32-35）：只走 enable 的 `spells` 系，**无基础回落**；no_magic 房间拒（:17）。`conjure <神通> [on <目标>]`（cmds/std/conjure.c:30-33）走 enable 的 `magic` 系。`scribe <符> on <物品> [for <对象>]`（cmds/std/scribe.c:19-21）：需桃符纸，画符固定再花 神30+有效气伤1（:16-17,30-31），符用 `attach` 贴（:51-52 帮助）。
- `enable <种类> <技能>`（cmds/std/enable.c:82）会校验 `valid_enable`；换 force/spells/magic 系分别把 内力/法力/灵力 清零（:92-101）。有效等级=基本÷2+特殊（feature/skill.c query_skill）。
- `practice <种类>`（cmds/std/practice.c:14-16）只能练 enable 中的技能；先过 `valid_learn`（:24），再扣 `practice_skill`，得 `基本技能÷5+1` 点（:30）。
- `learn <技能> from <师父>`（cmds/std/learn.c）：师父该项≥1 才能教（:74-75），过 `valid_learn`（:79-80）；耗精=150/师悟+150/己悟，初学加倍（:82-85）；潜能到顶拒（:90-91）。同门但非嫡传：师父 F_MASTER 的 `prevent_learn` 限"只教到你的 3 倍"（std/char/master.c:21-30），叛师者再减 20×叛师次（:8-19）。
- 拜师 `apprentice <英文id>`（cmds/std/apprentice.c:78-83 触发 NPC 的 `attempt_apprentice`；:43-66 双向确认后 `recruit_apprentice`，家族=师父代+1，feature/apprentice.c:52-66）。
- 演示注意：招式/运功几乎都要求**先 enable 对应功夫**；每条演示前先 `enable force <x>` / `enable sword <x>` 等。

## 1. 封山剑派（柳淳风）

师父：daemon/class/swordsman/master.c。柳淳风，id `master swordsman`/`swordsman`/`master`（:8），别号"风雨双侠"，称号"柳馆主"（:21）。在 **淳风武馆大厅**（d/snow/schoolhall.c:20 加载）。`create_family("封山剑派",13,"掌门人")`（:28）。佩剑"玄苏剑"（blackthorn.c:8，剑属性 58）。

收徒 attempt_apprentice（master.c:71-83）：胆识 cor<20 **或** 定力 cps<20 → `say 学剑之人必须胆大心细，依我看<敬称>的资质似乎不宜？`；否则 `smile` + `say 很好，<敬称>多加努力，他日必定有成。` + recruit。入门后 class=swordsman（:85-89）。

战斗行为（:33-36）：chat_chance_combat 60，仅一招 `perform_action "sword.counterattack"`（自动使"封"字诀）。无 exert/cast、无追杀代码。

| 技能 | 中文名(出处) | 师父级 | 配在(valid_enable) | 学(valid_learn) | 练(practice) |
|---|---|---|---|---|---|
| fonxansword | 封山剑法(fonxansword.c:59) | 150 | sword、parry(:71-74) | 内力上限≥50(:58)；enable 的内功必须是 fonxanforce(:61) | 气30+内3(:83-89)，"你按著所学练了一遍封山剑法。\n"(:89)，须持剑 |
| fonxanforce | 封山派内功(fonxanforce.c:12) | 60 | force(:5) | 无限制(:7) | 不可练："封山派内功只能用学的，或是从运用(exert)中增加熟练度。\n"(:11-12) |
| liuh-ken | 柳家拳法(liuh-ken.c:31) | 60 | unarmed(:35-38) | 空手(:30-31) | 气30(:45-51) |
| chaos-steps | 倒乱七星步(chaos-steps.c:23) | 100 | dodge、move(:15-18) | 内力上限≥50(:22) | 气30+内3(:33-41) |
| spider-array | 灵蛛剑阵(spider-array.c:16) | 85 | array(:7) | — | 不能练；`team form spider-array` 需**恰 8 人**队伍，"灵蛛剑阵共需八人，少一个多一个都不行。\n"(:14-15)，成阵显示"组成了「灵蛛剑阵」！"(:16) |
| 基础 | sword150 parry120 dodge80 unarmed40 force40 literate60 | — | — | — | — |

### 1.1 封山剑法 fonxansword —— 招式(perform)，文件目录 daemon/class/swordsman/fonxansword/（fonxansword.c:93-96）
平时攻击招式 8 句（fonxansword.c:5-52）：峰回路转/空山鸟语/御风而行/旭日东升/旭日…/金光泻地/童子引路/柳暗花明/空谷秋虹。

| 键入 | 条件 | 消耗 | 效果 | busy | 消息(节选原文) |
|---|---|---|---|---|---|
| `perform sword.counterattack`（counterattack.c） | 必须战斗中对对手(:20-23 "牵制攻击只能对战斗中的对手使用。\n")；目标未定身(:24-26) | 无内力消耗 | 掷 `random(经验)>对方经验/2` 成功→目标定身 `fonxansword/20+2` 拍(:31) | 自己 1 拍(:28) | 成功"…结果$p被$P攻了个措手不及！\n"，失败"…可是$p看破了$P的企图，并没有上当。\n"；引语"$N使出封山剑法「封」字诀，连递数个虚招企图扰乱$n的攻势，"(:26) |
| `perform sword.fakefault`（fakefault.c） | 战斗中、目标活着且同房(:25-31 "'缺'字诀只能在战斗中使用。\n")；未在运用中(:32 检 `query_temp("fonxansword")`) | 无 | 掷 `random(经验)>对方经验/2` 成功：`skill=(300-剑法)/20` 限 2..10(:37-40)，自己 attack−skill×3、dodge+(12−skill)×5(:41-42)，`skill` 拍后反击：attack+(12−skill)×10+skill×3、damage+(12−skill)×3 打一击，同时**挨对方一击**(:11-15) | 失败时 1 拍(:55)；成功期间不定身 | 成功"$N剑招陡变，空门大开，诱使$n进招，\n"(:34)；失败"…可是$n看破了$N的企图，并没有上当。\n"(:53)；反击时"$N突然对$n发出奋力一击！\n"(:11) |
| `perform sword.swordjab`（swordjab.c） | 战斗中对对手(:15-18 "「逐」字诀只能对战斗中的对手使用。\n") | **有效气−10，必扣**(:36) | 掷 `random(经验)>对方经验×2/3` 成功→连击 `random(3)+1`(1-3)击(:24-26)。**注意 :25 用 `query("weapon")`（恒 0，应为 query_temp）→ 追加攻击按"空手"攻/防结算** | 无 | 成功"…剑光罩向$n，$p已显吃力。\n"，失败"…$p从容化解\n"(:21-28) |
| ~~`perform sword.powerfocus`~~ | doc/skill/fonxansword 提到「点」字诀，**文件不存在**（目录仅 3 个 .c）→ 实际必失败 | | | | |

### 1.2 封山派内功 fonxanforce —— 运功(exert)，daemon/class/swordsman/fonxanforce/（fonxanforce.c:15-18）

| 键入 | 条件 | 消耗 | 效果 | busy | 消息 |
|---|---|---|---|---|---|
| `exert heal`（heal.c） | 非战斗(:7-8 "战斗中运功疗伤？找死吗？\n")；`内力−内力上限≥50`(:9-10 "你的真气不够。\n")；有效气≥上限/2(:11-13 "你已经受伤过重，只怕一运真气便有生命危险！\n") | 内力50，运功强度清零(:26-28) | 疗气 `receive_curing("kee",10+内功/5)`(:26) | 无 | 自己"你全身放松，坐下来开始运功疗伤。\n"(:19)；房间"<名字>坐下来运功疗伤，脸上一阵红一阵白，不久，吐出一口瘀血，脸色看起来好多了。\n"(:21-24) |

### 1.3 通用内功运功（任何 enable 的内功都可用；exert.c:27 回落到 /d/force/）
`exert recover`（回气）、`exert refresh`（回神）、`exert regenerate`（回精）：各耗内力20，只对自己（"你只能用内功调匀自己的气息。\n"等），补 `内功÷3+10`（不超差额），房间消息"$N深深吸了几口气，脸色看起来好多了。\n"/"$N微一凝神，缓缓地吸了口气，看起来有精神多了。\n"/"$N深深地吸了口气，手脚活动了几下，看起来有活力多了。\n"，战斗中 busy 1（recover.c:12-38、refresh.c:11-38、regenerate.c:11-36）。

## 2. 花紫会（陆得财）

师父：daemon/class/beggar/master.c。陆得财，id `beggarhead`/`beggar`（:10），别号"黑水伏蛟"。在**福林大街**（d/choyin/n_street1.c:21 加载），`chat_chance 30` 的 `random_move`（:36-39）→ 会在乔阴县街上走动，演示前先 `look beggar` 找人。`create_family("花紫会",4,"龙头")`（:64）。

收徒（:70-81）：先 `look 你`；`can_afford(100)`（现金≥100 文）→ `say 我们花紫会只收化子，<敬称>您还是回去享福吧。`；否则 `nod` + recruit。入门 class=beggar（:83-87）。

战斗行为：attitude peaceful（:21）；`set wimpy 50`（:34）→ 气低于 50% 会逃跑；**combat 闲聊整段被注释**（:40-47）→ 无特殊招式，纯靠 spicyclaw(拳)+serpentforce(内功 factor 20) 硬打。

| 技能 | 中文名(出处) | 师父级 | 配在 | 学 | 练 |
|---|---|---|---|---|---|
| spicyclaw | 油流麻香手(spicyclaw.c:52) | 100 | unarmed(:58) | 空手(:51-52)；内力上限≥80(:53-54) | 气25+内3(:65-74) |
| serpentforce | 伏蛟功(serpentforce.c:12) | 100 | force(:5) | 无限制(:7) | **唯一可练的内功**：须有水房间(:11-12 "伏蛟功只能在有水的地方练。\n")，气<30 "你的气不够。\n"，内<10 "你的内力不够"(:13-16)；气30+内10(:17-18) |
| 基础 | dodge100 force100 staff90 unarmed80 blade70 parry60 throwing60 perception80 stealing40 | — | — | — | — |

### 2.1 油流麻香手 spicyclaw —— 无 exert/perform；命中附伤 hook（spicyclaw.c:76-88）
空手打中且 `damage_bonus≥100`、`random(bonus/2)>对方膂力` → 对方受**内伤** `(bonus−100)/2`，随机消息之一："你听到「喀啦」一声轻响，竟似是骨碎的声音！\n"/"$N劲力一吐，$n的$l发出「喀」地一声爆响！\n"/"只听见$n的$l「喀」地一声 ...\n"。平时招式 7 句（:5-47，毒龙扑舟/撺锅手/撮灰手/青蛇十段锦/梁上君子/拨草寻履/随棍上身）。

### 2.2 伏蛟功 serpentforce —— **没有任何专用运功**
serpentforce.c:22-25 指向 `CLASS_D("beggar")/serpentforce/<func>`，**该目录不存在**（daemon/class/beggar/ 只有 master.c、wineskin.c）→ 任何 `exert <名>` 都找不到文件、回落基础内功。演示结论：花紫会只有 `exert recover/refresh/regenerate`（见 1.3）。练功涨点同样只在 `practice force`（内功÷5+1 点，且**不涨 serpentforce 本身**——practice 涨的是 enable 的特殊技能 practice.c:16+30，注意 `practice force` 练的是 serpentforce；基础 force 不动）。

## 3. 茅山派（林忌）

师父：daemon/class/taoist/taolord.c（**不是 master.c**，daemon/class/taoist/ 下无 master.c）。林忌，id `master taolord`/`master`/`taolord`（:8），别号"六指真人"。在**灵心观大殿**（d/temple/temple1.c:29 加载，valid_startroom）。`create_family("茅山派",5,"天师")`（:55）。佩"咒剑王□"（taoist/sword.c:9，对鬼有伤害 :37-49）。`ask 林忌 about 茅山派/谷衣心法` 有应答（:39-44）。

收徒（:84-104）：每天 `apprentice_available 3`（:46，但 :110 `add("apprentice_availavble",-1)` 拼写错误→计数实际永不减，等价无限收）；已在招一个时 "慢著，一个一个来。"；收满 "贫道今天已经收了三个弟子，不想再收徒了。"（:92）。**只收男**：女 → "贫道是出家人，不便收女徒，得罪了。"（:99）；男 → "嗯... 想入我茅山派？也好...."+recruit（:101-102）。入门 class=taoist（:106-111）。

战斗行为（:47-53）：chat_chance_combat 30，轮流 `cast drainerbolt / netherbolt / feeblebolt / invocation`；apply dodge 20、armor 20（:73-74）。

| 技能 | 中文名(出处) | 师父级 | 配在 | 学 | 练 |
|---|---|---|---|---|---|
| gouyee | 谷衣心法(gouyee.c:11) | 60 | force(:5) | 法力上限≥该技能×5(:9-11 "你的魔力不够，无法提升谷衣心法的造诣。\n") | 不可练(:16-20) |
| necromancy | 茅山道术(necromancy.c:12,43) | 100 | spells(:7) | 天师正道≥其一半(:11-12 "你的天师正道修为不够，无法领悟更高深的茅山道术。\n") | 法力10+神30(:40-41)，"你闭目凝神，神游物外，开始修习茅山道术中的法术....\n"(:43)；`random(神)<5` 时生出心魔/心兽(:44-58) |
| scratching | 天师剑法(scratching.c:48) | 100 | sword、parry(:53-56) | 内力上限≥80(:47-48) | 气30+内5(:71-77)，须持剑 |
| taoism | 天师正道(taoism.c:12) | 100 | —(知识) | 杀气≤100(:11-12 "你的杀气太重，无法修炼天师正道。\n") | 不可练："法术类技能必须用学的或是从实战中获取经验。\n"(:18) |
| 基础 | spells100 literate70 magic40 sword40 parry40 dodge40 unarmed30 force30 | — | — | — | — |
| 同门 | 僵尸侍者 trainer（d/temple/npc/trainer.c，gouyee/taoism/necromancy 各60、剑法100）可当"学长"请教 | | | | |

map_skill：仅 `spells→necromancy`（:71）。

### 3.1 谷衣心法 gouyee —— 运功，daemon/class/taoist/gouyee/（gouyee.c:22-25）

| 键入 | 条件 | 消耗 | 效果 | busy | 消息 |
|---|---|---|---|---|---|
| `exert concentrate` | 只对自己(:7-9 "「灵神诀」只能用来恢复自己的法力。\n")；内力≥30(:11-13) | 内30、神10(:18-19) | 法力+`10+内功/5`（不超上限）(:15-17) | 战斗中 1 拍(:26) | "$N闭目凝神，用谷衣心法的内力运转了一次「灵神诀」...\n一股青气从$N身上散出，汇聚在$P的顶心，然後缓缓淡去。\n"(:21-24) |
| `exert heal`（gouyee/heal.c） | 同 1.1 heal（文字完全相同的副本） | 内50 | 疗气 10+内功/5 | 无 | 同 1.1 |

### 3.2 茅山道术 necromancy —— 咒文 `cast <名> [on <目标>]`，daemon/class/taoist/necromancy/（necromancy.c:16-19）；符 `scribe <名> on <物品>`（necromancy.c:21-24）
所有 bolts 共用骨架：目标须是活人非自己（"你要对谁施展这个法术？\n"）；`random(法力上限)<50` → "你失败了。\n"（必中失败线）；命中公式 `damage=法力上限÷20(+netherbolt ÷10)+random(有效神÷10) − 对方法力上限÷30 − random(施法者有效神÷15)`，>0 才有伤害并伤 1/3 内伤；命中后 `improve necromancy`、对玩家 fight/对 NPC kill 互杀；busy 2。

| 键入 | 条件 | 消耗 | 效果 | 消息(节选) |
|---|---|---|---|---|
| `cast drainerbolt on <x>` | 法力≥25、神≥20 | 法25、神20 | 伤**精** gin，吸精自补(:47) | "手中聚起一团紫光射向$n！"；命中"紫光从$p身上透体而过，拖出一条长长的七彩光气，光气绕了\n回转过来又从$N顶门注入$P的体内！" |
| `cast netherbolt on <x>` | 法力≥25、神≥10 | 法25、神10 | 伤**气** kee(伤害取上限÷10，最强) | "一团青光…"；命中"…拖出一条长长的血箭直射到\n两三丈外的地下！" |
| `cast feeblebolt on <x>` | 法力≥25、神≥10 | 法25、神10 | 伤**神** sen | "一团白光…"；命中"…拖出一条长长的黑气直射到\n两三丈外的地下！" |
| `cast invocation` | **必须战斗中**(:11-13 "只有战斗中才能召唤天将！\n")；法≥100、神≥60 | 法100、神60 | `random(法力上限)<200` → "但是什麽也没有发生。\n"；否则 1/3 天将 heaven_soldier、2/3 阴差 hell_guard 助战(:30-35) | "$N喃喃地念了几句咒语。\n"(:21) |
| `cast animate on <尸体>` | 非战斗(:9 "你正在战斗中！\n")；目标是尸体(:11-12 "你要驱动哪一具尸体？\n")；法≥50 | 法50、神30 | 尸体变僵尸，战力 `spells×3+30`(:21) | "$N对著地上的$n喃喃地念了几句咒语，$n抽搐了几下竟站了起来！\n"(:17-19) |
| `cast astral_vision`（阴阳眼） | 法≥30；已施(:10-11 "你已经施展过阴阳眼的法术了。\n") | 法30、神5 | 施 `apply/astral_vision`，持续 `spells` 秒后"你的阴阳眼法术失效了。\n"(:38-41)；战斗中 busy 3(:29) | "$N微一凝神，闭著眼睛念了几句咒语，施展「阴阳眼」法术。\n"(:23) |
| `scribe haunt on <桃符纸> for <名>` | 非战斗；法≥20；须给名字(:20-21 "你要在这张符上写谁的名字？\n") | 符：法20、神10；scribe 指令再固定神30+气伤1 | 画"僵尸追魂符"，attach 到**被镇住的僵尸**上令其追杀指定目标(:56-90)；非僵尸 "僵尸追魂符只能用在僵尸身上。"(:58-59)；未镇住 "你必须先用法力镇住…才能使用这道符。"(:61-62)；僵尸睁眼 "杀....死....$n....\n"(:69-70) | — |
| `scribe earth-warp on <桃符纸>` | 非战斗；法≥90、神≥10 | 符：法90、神10(+scribe 固定耗) | 画"阴界传送符"；attach 后**自己**被传送：先丢掉全部东西(:38 `DROP all`)，`move(DEATH_ROOM)` 进**鬼门关**(:39) | "祭起一张阴界传送符。…忽然四周吹起了一阵凉飕飕的阴风，阴风之中彷佛有许多人影在晃动...\n\n然後一阵火光突然爆起！"(:30-37) |

（注：d/skill/necromancy/、d/skill/gouyee/、d/skill/fonxansword.c 等是**废弃副本**——SKILL_D 恒指 daemon/skill（include/globals.h:37），实际生效的只有 daemon/class/taoist/necromancy/ 与 /d/force/。）

## 4. 晚月庄（蓝止萍、瑷伦）

师父：daemon/class/dancer/master.c。蓝止萍，id `master dancer`/`master`/`dancer`（:12），称号"晚月庄主"、别号"回音仙子"。在**晚月庄大厅**（d/latemoon/latemoon1.c:30 加载，valid_startroom）。`create_family("晚月庄",1,"庄主")`（:71）。佩鞭"魔鞭翩珑"（echowhip.c:8，53）。apply/defense 100（:73）。

收徒（:89-113）：`apprentice_available 10`（:24，:119 拼写错误 `availavble`→计数不减=无限收；reset 每轮回 10，:83-87）；忙则 "慢著，一个一个来。"；满则 "本庄主今天已经收了十个弟子，不想再收徒了。"（:97）。**只收女**：男 → "男人都不是好东西，滚开！"（:104）；女 → "很好，只要你对本庄主忠心耿耿，好处是少不了的。"，且容貌>25 且年龄<20 时加演"$N暧昧地抚摸著$n的脸，说道：特别是像你这样的女孩 ....\n"（:107-110）。入门 class=dancer。

战斗行为（:39-49）：chat_chance_combat 60：四句闲话 + `use_poison`（:122-135：随机敌人未中"火玫瑰毒"时，先"你觉得脸上似乎沾上了什麽东西，伸手一摸却什麽也没有。\n"，掷经验赢则 `apply rose_poison 20`）+ `exert chillgaze`。**火玫瑰毒**（daemon/condition/rose_poison.c:4-9）：每拍伤神(内伤)20、气10，"你中的火玫瑰毒发作了！"——和庄主切磋也有中毒风险。attitude peaceful。

其他师父：
- **瑷伦**（开山祖师）d/latemoon/room/npc/elon.c，id `eelon`（:6），在**东厢房**（room/eastroom.c:20）。`create_family("晚月庄",0,"弟子")`（:45）。拜她（attempt_apprentice :110-133）：经验<10万 → "拜师! 不敢当，我都老了!你去找「芷萍」好了，看她收不收你? "；男 → "老身不收男徒!\n"；**称号已非"普通百姓"（已拜过师）→ 大叫"要叛师！！！"并 `kill_ob` 当场下杀手**（:119-126）；否则 "若真的有心，不妨让我看看你的所学\n"+"如果想拜师的话，就请接受测试（accept test）\n"。`accept test`（:59-108）：连受她三鞭（真攻击），任一鞭后 kee<0 或被打出房间即失败（"瑷伦叹了口气道：看来还是不行啊…"），撑住 → "看来我没看错人。"+recruit+称号"晚月庄第一代弟子"。
- 无名老妇 `old`（room/npc/old.c:8，第1代"前辈"）：stormdance70/tenderzhi70/snowwhip60（:27-30）——**snowwhip 除庄主(90)外只有她会**。凤姐/娟姐（fong.c/jane.c，第1代，只 100 基本功）。另有第2-4代弟子（昭蓉、蓝筱薇、莫欣芳、邢千慧、曲馥琪等）带 stormdance/tenderzhi 50-70。

| 技能 | 中文名(出处) | 蓝止萍/瑷伦级 | 配在 | 学 | 练 |
|---|---|---|---|---|---|
| iceforce | 意寒神功(doc)；练习消息作"意寒功"(iceforce.c:12) | 100/130 | force(:5) | 无限制(:7) | 不可练(:9-13) |
| stormdance | 七宝天岚舞(stormdance.c:19) | 100/130 | dodge(:14) | **只限女性**(:18-19)；灵性 spi≥20(:20-21) | 神30(:31-37)；每满10级容貌<级÷4时容貌+2(:39-50) |
| tenderzhi | 柔虹指(tenderzhi.c:43) | 100/130 | unarmed(:49-52) | 只限女性(:42-43)；空手(:44-45) | 神30+内10(:59-70) |
| snowwhip | 寒雪鞭法(snowwhip.c:52) | 90/130 | whip(:61-64) | 内力上限≥150(:51-52)；须持鞭(:54-56) | 气30+内5(:71-79) |
| 基础(蓝止萍) | dodge100 throwing100 whip100 literate100 perception100 parry70 sword70 unarmed40 force30 | — | — | — | — |
| 基础(瑷伦) | unarmed150 dodge150 force150 whip150 throwing150 sword120 parry120 | — | — | — | — |

map_skill（两人相同）：dodge→stormdance、unarmed→tenderzhi、force→iceforce、whip→snowwhip。

### 4.1 意寒神功 iceforce —— 运功 + 命中附伤，daemon/class/dancer/iceforce/（iceforce.c:15-18，仅 chillgaze 一个文件）

| 键入 | 条件 | 消耗 | 效果 | busy | 消息 |
|---|---|---|---|---|---|
| `exert chillgaze`（可 `exert chillgaze <对象>`） | **必须战斗中**(:9-10 "「意寒睨」之术只能在战斗中使用。\n")；内力≥50(:13-15)；无目标时取当前对手(:16-19) | 内50、神20(:21-23) | 先 busy 4(:11)。掷 `random(对方经验)>我经验/2` 被避开(:29-32)；否则 `damage=运功强度×2 − 对方内力上限÷15`(:34)，<1 则 "但是$N对$n的注视视若无睹....。"(:39-42)；>0 伤**精**，且 `random(内功)>对方定力×2` 时追加 1/2 内伤(:43-45) | **先手即 4 拍** | "$N眼神忽然发出异光，双瞳犹如两把利刃般盯著$n！\n"(:25-27)；被避开"$N很快地转过头去，避开了$n的目光。\n"(:31)；命中"$N被$n的目光所摄，不自禁地打了个寒噤。\n"(:46) |
| （被动）iceforce hit_ob（iceforce.c:20-35） | 打中且 `random(iceforce)>伤害+内伤加成` | — | 对方受**内伤**=伤害+加成，中"意寒掌毒" `iceshock` | — | "$N的招式挟著一股阴寒无比的劲风使得$n不禁打了个寒噤。\n"(:31)。毒发（condition/iceshock.c:6-13）：每拍精25/气内伤25/神25，"你中的意寒掌毒发作了！" |

### 4.2 七宝天岚舞 stormdance / 柔虹指 tenderzhi / 寒雪鞭法 snowwhip —— 无 exert/perform
- stormdance：**闪避消息 5 句**（stormdance.c:6-12），战斗闪避时随机显示，例："但$n一式「蕙芳下凡」随著轻轻一叹，顺著$N的招式飘出六尺之外！\n"。
- tenderzhi：平时攻击 4 句（:5-38：菊楼采月/雪桥翦梅/柳亭簪花/桃坟扑蝶），伤害以"右手食指/左手中指"点出（"weapon" 字段）。
- snowwhip：平时攻击 6 句（:7-45：寒风起兮/漫天飞雪/雪花翩翩/积雪三尺/狂风骤雪/风雪交加；后两招 damage 100/150）。

## 5. 山烟寺（玄智和尚）

师父：daemon/class/bonze/master.c。玄智和尚，id `master bonze`/`master`/`bonze`（:12）。在**大雄宝殿**（d/sanyen/temple.c:26 加载）。`create_family("山烟寺",26,"住持")`（:64）。佩"菩提禅杖"（buddha_staff.c:8，93）。`ask master bonze about 剃度` 或 `about 出家` 触发（:40-43）。

**出家流程**（:76-112）：已出家 → "阿弥陀佛！你我同是出家人，何故跟老衲开这等玩笑？"；女性 → "阿弥陀佛！女施主，这里是寺庙，请□到尼庵去剃度吧。"；否则设 `pending/join_bonze`，"阿弥陀佛！善哉！善哉！施主若真心皈依我佛，请跪下(kneel)受戒。\n" → 玩家 `kneel`（:71-74 注册）→ 双方消息"$N双手合十，恭恭敬敬地跪了下来。\n\n$n伸出手掌，在$N头顶轻轻地摩挲了几下，将$N的头发尽数剃去。\n\n"，法名="空/明/圆/净/虚/悟/方/渡/慧/法"+名字前两字节（:93-105），class=bonze。

收徒（:114-136）：满员 "老纳今天已经收了十个弟子，不想再收徒了。"；女 → "阿弥陀佛，女施主不要跟老纳开玩笑。"；**class≠bonze → "阿弥陀佛，施主愿入佛门，请先到小寺剃度出家。"**（必须先剃度）；否则 "阿弥陀佛，善哉！善哉！"+recruit。

战斗行为：attitude peaceful（:16）；**`accept_fight` 一律拒绝**（:146-154：对同门"阿弥陀佛！出家人戒逞强恶斗！老衲不敢违反清规。"，对外人"施主既然身负绝艺，老衲佩服便是，也不必较量了。"）→ **无法和他切磋**；无 combat 闲聊、无 exert/perform。寺中其他僧人（d/sanyen/npc/：烧饭僧、药僧、跛僧人 lotusforce 50-90，扫地僧 cloudstaff15 等）**都无 create_family、无 F_MASTER → 谁也学不到**。

| 技能 | 中文名(出处) | 师父级 | 配在 | 学 | 练 |
|---|---|---|---|---|---|
| lotusforce | 莲华心法(doc/skill/lotusforce；lotusforce.c:17) | 100 | force(:5) | 大乘佛法≥其等级(:9-14 "你的大乘佛法修为不够，无法领会更高深的莲华心法。\n") | 不可练(:16-20) |
| essencemagic | 八识神通(essencemagic.c:19) | 100 | magic(:7) | 佛法≥10 **且高于它**(:9-16 "你的佛法修为还不够高深，无法学习八识神通。\n") | 无 practice（纯 knowledge） |
| cloudstaff | （代码无中文名；doc 亦无。旧攻略"云梯杖法"是猜测） | 100 | staff、parry(:45-48) | `膂力+内力上限÷10 ≥50`(:36-43 "你的膂力还不够，也许该练一练内力来增强力量。\n") | 气60(:55-69)，须持杖(:59-62 "你必须先找一根木杖或者是类似的武器，才能练杖法。\n") |
| buddhism | 大乘佛法(buddhism.c:12) | 100 | —(知识) | 杀气≤100(:11-12 "你的杀气太重，无法修炼大乘佛法。\n") | 无 |
| chanting | （代码无中文名，仅 type knowledge，chanting.c:4-5） | 100 | — | 无限制 | 无 |
| 基础 | force100 staff100 magic100 unarmed80 literate60 chanting100 parry50 dodge30 | — | — | — | — |

map_skill：staff→cloudstaff、parry→cloudstaff、force→lotusforce、magic→essencemagic（:59-62）。

### 5.1 莲华心法 lotusforce —— 运功，daemon/class/bonze/lotusforce/（lotusforce.c:22-25）

| 键入 | 条件 | 消耗 | 效果 | busy | 消息 |
|---|---|---|---|---|---|
| `exert heal` | 同 1.1（同一文本的副本） | 内50 | 疗自己气 10+内功/5 | 无 | 同 1.1 |
| `exert lifeheal <对象>`（lifeheal.c） | 须给目标(:7-9 "你要用真气为谁疗伤？\n")；双方非战斗(:11-13 "战斗中无法运功疗伤！\n")；`内力−上限≥150`(:15-17)；对方有效气≥上限/5(:19-21 "…已经受伤过重，经受不起你的真气震□！\n") | 内150，自己运功强度清零 | 疗**对方**气 `10+内功/3`(:29) | 无 | "$N坐了下来运起内功，将手掌贴在$n背心，缓缓地将真气输入$n体内....\n\n过了不久，$N额头上冒出豆大的汗珠，$n吐出一口瘀血，脸色看起来红润多了。\n"(:23-27) |

### 5.2 八识神通 essencemagic —— 神通 `conjure <名> [on <目标>]`，daemon/class/bonze/essencemagic/（essencemagic.c:18-21）
doc/skill/essencemagic 列了八识，**实际只有 3 个文件**：heart_sense、drift_sense、void_sense；其余（mind/light/soul/shade/silent sense）`conjure` 必失败。

| 键入 | 条件 | 消耗 | 效果 | busy | 消息 |
|---|---|---|---|---|---|
| `conjure heart_sense on <人>`（heart_sense.c） | 目标须是活人(:8-9 "你要对谁使用心识神通？\n")；非尸体(:10-11 "来不及了，只有活人才能救醒。\n")；灵力≥50(:12) | 灵50、神30(:15-16) | `random(灵力上限)>100` 救醒对方 `revive()`；否则**自己昏倒** `unconcious()`(:22-26) | 战斗中 3 拍(:28-30) | "$N一手放在$n的天灵盖上，一手贴在$n的後心，闭上眼睛缓缓低吟 ...\n"(:20-21) |
| `conjure void_sense` | 只对自己(:8-9 "空识神通只能对自己使用。\n")；灵力≥50(:10-11) | 灵50、精50(:14-15) | `random(magic)>悟性` 且 `random(灵力上限)<灵力/2` → **潜能−1**("你觉得脑中一片混乱，你的潜能降低了！\n":22-24)；否则潜能+`灵性÷5+1`("你的潜能提高了！\n":26-30)；再否则 "可是你只觉得一无所获。\n"(:32) | 无 | "$N盘膝而座，开始运用空识神通静思入定 ...\n"(:16) |
| `conjure drift_sense`（游识神通） | 非战斗(:8-9 "战斗中无法使用游识神通！\n")；灵力≥75(:10-11)；不带对象(:12-13 "游识神通只能对自己使用！\n") | 灵75、精30(:46-47) | 问"你要移动到哪一个人身边？"输入玩家/活物名(:17)；找不到/不可见 → "你无法感受到这个人的灵力 ....\n" 并重问(:36-41)；`random(对方灵力上限)>我灵力/2` → "你感受到对方的灵力，但是不够强烈。\n"(:55-57)；`random(magic)<对方灵力/50` → "你因为不够熟练而失败了。\n"(:58-60)；成功→传送到对方身边 | 无 | "$N低头闭目，开始施展游识神通 ....\n"(:49)；两房间各见"一道耀眼的光芒忽然罩住…人一齐消失得无影无踪！"(:62-63)/"你的眼前突然出现一团耀眼的光芒，光芒中浮现出一个人影！"(:65) |

### 5.3 云?杖法 cloudstaff —— 无 exert/perform
平时攻击 4 句（cloudstaff.c:5-34：天光乍现/雨後初晴/浮云写意/游龙穿云）。

## 6. 消息数组与战斗钩子总览

- 闪避消息：combatd.c:253-255 用**enable 的轻功**的 `query_dodge_msg` → chaos-steps 7 句（chaos-steps.c:5-13，"天玑离枢/天璇乱步/倒转天权/逐影天枢/风动玉衡/开阳薄雾/瑶光音迟"）、stormdance 5 句；无自定义时用基础 dodge.c:5-15。
- 招架消息：combatd.c:295 **恒用基础 parry.c**（:293-294 注释明言特殊功夫未加招架消息）→ fonxansword/cloudstaff 配招架**不改变招架文本**，演示时别等特殊招架消息。
- 内功命中附伤：std/force.c:5-37（内力反震消息 4 档，如"$N受到$n的内力反震，闷哼一声。\n":20-21）+ iceforce（4.1）+ spicyclaw（2.1）。
- NPC 战斗内自动使招：std/char/npc.c:123-150（cast_spell/exert_function/perform_action 供 chat_msg_combat 调用）。
- 技能中文名显示：`to_chinese` 依赖运行期词典（adm/daemons/chinesed.c:8 `DATA_DIR+"chinese"`，仓库中无此文件，由巫师命令 cmds/arch/chinese.c 逐条添加）→ 游戏里 `skills` 大概率显示英文；本文中文名来自代码字符串与 doc/skill/*（`help <技能>` 显示，doc/help.h:6）。

## 7. 与旧攻略（06/07/08 章）的出入

1. **07 章 茅山派师父路径错误倾向**：07 把他写在"daemon/class/taoist/master.c"一类的位置（本章任务描述同）——实际文件是 `daemon/class/taoist/taolord.c`；taoist/ 目录下没有 master.c。
2. **07 章"茅山道术的咒文：驱尸、紫电、伤神、伤气、召唤"名称有误导**：代码与 doc 的正式名称是 紫幽之箭 drainerbolt、青冥之箭 netherbolt、苍灵之箭 feeblebolt、天兵召唤 invocation、阴阳眼 astral_vision、驱尸 animate（doc/skill/necromancy）。玩家键入的是英文小写。**07 还漏了 astral_vision**。
3. **07 章"山烟寺…学它要大乘佛法 10 级以上，并且佛法比它高"**：对（essencemagic.c:9-16），但 07 未说明 essencemagic 走 `conjure` 而非 `cast`（08 章写了，07 章表格里把八识神通排在"法术"一栏易混淆）。
4. **08 章遗漏**：iceforce 的 exert 目录里**只有 chillgaze**（无 heal 等）；essencemagic 的 doc 八识只有 3 识存在（08 只列了 3 个，正确，但未点破 doc 虚列 8 识，演示时敲 `conjure mind_sense` 等必失败）；fonxansword 的 `help` 文本（doc/skill/fonxansword）还宣传「点」字诀 powerfocus，**文件不存在**，`perform sword.powerfocus` 必失败——演示清单必须避开。
5. **08 章 serpentforce"没有专用功能"正确，但漏了原因与后果**：exert 目录 daemon/class/beggar/serpentforce/ 不存在，且 practice 也不涨 serpentforce 的"从运用中增加"路径（练习涨点 practice.c:30 涨的是 enable 的特殊功夫 serpentforce 本身，可以练上去；但没有 exert 可加速）。07 章说"伏蛟功能练"正确（serpentforce.c:9-20）。
6. **07 章"晚月庄…没有别的门槛"基本对，但漏了**：蓝止萍的 `apprentice_available` 计数因拼写错误永不减少（master.c:119），"收满十人"的话术不会真卡人；瑷伦那里**拜过师的人（称号非"普通百姓"）会被她当场击杀**（elon.c:119-126），演示叛师测试时危险。
7. **07 章"花紫会…不到 100 文钱"**：代码是 `can_afford(100)`（master.c:73），即随身现金折合≥100 文就拒，与 07 描述一致；补充：他先 `look 你`（:72）。
8. **06 章"招架"一节**：正确（空手对兵器招架为 0 等，combatd.c:276-284）；补充：**配了特殊功夫也不改招架文本**（combatd.c:293-295），演示招架时只有基础文本。
9. **08 章说"游戏里的技能名没有翻成中文"**：与代码一致（词典文件缺失），但 `help <技能>` 仍有中文说明文本（doc/skill/*，doc/help.h:6），演示时可对照。
10. **07 章晚月庄同门表**漏了最实用的**无名老妇（old，snowwhip 60）**与各第 2 代弟子的 tenderzhi（70），若要演示寒雪鞭法/柔虹指的学艺链路应以她们为节点。
11. **swordjab 的代码 bug**（追加攻击按空手结算）与 **fakefault 的 set/set_temp 错配**（"已经在运用中"的防重复检查永不生效，可叠加闪避增益）旧攻略均未提；演示时若看到连击杀伤异常/可反复开"缺"字诀，属代码本貌，不是操作错误。

## 8. 演示顺序速查（每派一段，可直接照抄）

- 封山：`enable force fonxanforce` → `exert heal`；`enable force force` → `exert recover / refresh / regenerate`；`enable sword fonxansword`（持剑）→ 战斗中 `perform sword.counterattack` / `perform sword.fakefault` / `perform sword.swordjab`；`practice sword`（练封山剑法）；`team with …`×7 后 `team form spider-array`。
- 花紫：`enable unarmed spicyclaw` → 空手打人看"喀啦"骨碎；到有水处 `practice force`；`exert recover` 等通用三项。
- 茅山：`enable force gouyee` → `exert concentrate` / `exert heal`；`enable spells necromancy` → `cast drainerbolt on x` / `cast netherbolt on x` / `cast feeblebolt on x` / 战斗中 `cast invocation` / 对尸体 `cast animate on corpse` / `cast astral_vision`；`scribe haunt on paper seal for <名>`、`scribe earth-warp on paper seal` 后 `attach sheet to <僵尸/自己>`；`enable sword scratching`（持剑）练/打看天师剑法六招；`practice spells`（小心心魔）。
- 晚月：`enable force iceforce` → 战斗中 `exert chillgaze`（自己 busy 4 拍）；`enable dodge stormdance` 挨打看五句闪避；`enable unarmed tenderzhi` 空手攻击看四句；`enable whip snowwhip`（持鞭）攻击看六句；打中看"意寒掌毒"；同门切磋看"火玫瑰毒"。
- 山烟：`enable force lotusforce` → `exert heal` / `exert lifeheal <人>`；`enable magic essencemagic` → `conjure heart_sense on <昏迷者>` / `conjure void_sense` / `conjure drift_sense`（交互输入人名）；`enable staff cloudstaff`（持杖）练/打；`practice staff`。
