# HH 上限与练法（代码事实表）

> 依据：MUD-ES2/mudlib（下文路径均相对该目录，行号为文件实际行号）。
> 驱动：FluffOS，心跳 1000ms。训练靶：`d/snow/npc/dummy.c`（修炼傀儡，位于 `d/snow/school2.c` 淳风武馆教练场）。
> 标注【推断】= 由代码逻辑推导、非直接一句代码；标注【未找到】= 全库检索未见。

## 1. 技能如何涨：improve_skill 机制（所有指令共用）

| 项 | 规则 | 出处 |
|---|---|---|
| 涨点 | 每次学习给 learned[技能] 累加 amount 点 | feature/skill.c:146-147 |
| 升级条件 | learned > (当前等级+1)^2 → 等级+1，learned 清零，提示 `你的「%s」进步了！` | feature/skill.c:149-155 |
| 升到 L 级总点数 | Σ(k+1)² = L(L+1)(2L+1)/6 ≈ L³/3【推断】 | 由上式 |
| 灵性惩罚 | `sizeof(learned) > spi` 时 `amount /= sizeof(learned) - spi`；amount 最小补为 1 | feature/skill.c:139-144 |
| 灵性阈值含义 | 灵性 13 时：第 14 门已涨过的技能不减，第 15 门 ÷2，第 16 门 ÷3（learned 计所有曾涨过的技能，不删） | feature/skill.c:140-142 |
| weak_mode | practice 传入 weak_mode=1 时（用户）只积点**不升级** | feature/skill.c:134-137,149 |

死亡惩罚：所有技能各 -1 级（learned 足够多者改为清 learned），feature/skill.c:85-109；死亡还 -10% 经验、潜能向 learned_points 收敛一半（adm/daemons/combatd.c:673-683）。

### 1.1 learn（向人请教）cmds/std/learn.c

| 项 | 数值/规则 | 行 |
|---|---|---|
| 战斗中 | 禁止，`临阵磨枪？来不及啦。` | 27-28 |
| 师承检查 | 非 is_appr_of 且非伴侣：需同门派或对方 recognize_apprentice 放行 | 54-64 |
| 嫡传判定 | family/master_id 相同且我的 generation = 师父+1，否则按外人处理 | 134-145 |
| 师父等级 | `master_skill = ob->query_skill(skill,1)`；`my_skill >= master_skill` → `这项技能你的程度已经不输你师父了。` | 66-75 |
| 前置 | 对方 prevent_learn（见 1.8）、SKILL_D valid_learn（默认放行 std/skill.c:23） | 70-78 |
| 精 gin 消耗 | `150/师父int + 150/自己int`，新技能（0 级）×2 | 80-85 |
| 潜能检查 | `learned_points >= potential` → `你的潜能已经发挥到极限了，没有办法再成长了。` | 87-89 |
| 师父消耗 | 师父 -sen (gin_cost/5+1)，sen 不足 → `但是X显然太累了，没有办法教你什麽。` | 100-108 |
| 经验闸门 | martial 类且 `my_skill³/10 > combat_exp` → `也许是缺乏实战经验，你对X的回答总是无法领会。` 不涨 | 111-116 |
| 成功 | `你听了X的指导，似乎有些心得。`；+1 learned_points；improve_skill(skill, random(int + combat_exp/(1000+combat_exp/1000))) | 118-121 |
| 自己消耗 | -gin gin_cost；gin ≤ cost 时只扣光剩余 → `你今天太累了，结果什麽也没有学到。` | 111,124-129 |

### 1.2 selflearn（自学）cmds/std/selflearn.c

| 项 | 数值/规则 | 行 |
|---|---|---|
| 限 7 种基础技 | dodge/force/sword/blade/staff/parry/unarmed，否则 `这项技能不能通过自学取得进步！` | 18-20 |
| 起始门槛 | 等级 < 40 → `你得有「X」的入门知识才行。`（40 级起才能自学） | 25-28 |
| 消耗 | gin = 300/int；潜能同 learn 检查（32-33） | 30 |
| 经验闸门 | `level³/10 > combat_exp` → `也许是缺乏实战经验，结果是一无所获。` | 38-40 |
| 成功 | `你苦思冥想，似乎有些心得。`；+1 learned_points；improve_skill(skill, random(int + level)) | 42-44 |

### 1.3 practice（练特殊武功）cmds/std/practice.c

| 项 | 数值/规则 | 行 |
|---|---|---|
| 战斗中 | 禁止，`你已经在战斗中了，学一点实战经验吧。` | 13-14 |
| 对象 | 只能练已 enable 映射的特殊技（query_skill_mapped） | 18-19 |
| 前置 | 特殊技与基础技均 ≥1 级；SKILL_D(valid_learn) | 24-30 |
| 消耗 | 由各技能自身 practice_skill 决定，例 ts-fist：每次 -kee 25、-force 3 | daemon/skill/ts-fist.c:72-81 |
| 涨点 | improve_skill(特殊技, 基础技等级/5+1, weak_mode) | 34 |
| 上限 | weak_mode = 基础>特殊 ? 0 : 1：**特殊技只能练到基础技同级**，再多只积点不升级；无师父等级检查、无经验闸门 → 可以青出于蓝（超过师父）但超不过自己基础技 | 34 + feature/skill.c:149 |
| 提示 | `你的X进步了！` | 35 |

### 1.4 study（读书）cmds/std/study.c

| 项 | 数值/规则 | 行 |
|---|---|---|
| 战斗中 | `你无法在战斗中专心下来研读新知！` | 15-16 |
| 前置 | 需 literate（`你是个文盲，先学学读书识字(literate)吧。`）；exp ≥ 书的 exp_required | 24-33 |
| 消耗 | -sen = sen_cost + sen_cost×(difficulty − int)/20 | 38-39 |
| 上限 | 我的等级 > 书 max_skill → `你研读了一会儿，但是发现上面所说的对你而言都太浅了…` | 45-48 |
| 涨点 | improve_skill(书技能, literate/5+1) | 54 |
| 例书 | obj/old_book.c：force，exp_required 0，sen_cost 30，difficulty 20，max_skill 10 | obj/old_book.c |

### 1.5 exercise（练内力）cmds/std/exercise.c

| 项 | 数值/规则 | 行 |
|---|---|---|
| 战斗中 | `战斗中不能练内功，会走火入魔。` | 13-14 |
| 前置 | 已 enable 内功；参数 ≥10 点气；kee ≥ 消耗；sen、gin 均 ≥70% 上限 | 16-35 |
| 增内力 | force_gain = 气消耗 × (force 基础级 + con) / 300 | 42-43 |
| 上限 | force > max_force×2 时：若 `max_force ≥ (force基础级 + force有效级/5)×10` → 瓶颈提示（源文件此处有乱码字节）；否则 `你的内力增强了！` max_force+1；随后 force=max_force | 52-63 |
| 消耗 | receive_damage("kee", 气消耗) | 39 |

### 1.6 respirate（灵力）/ meditate（法力）

| 项 | respirate.c | meditate.c |
|---|---|---|
| 战斗中 | `战斗也是一种修行，但不能和灵力的修行同时进行。`（14-15） | `战斗中冥思——找死吗？`（13） |
| 前置 | 精 ≥10 且足够；kee、sen ≥70%（21-30） | 神 ≥10 且足够；kee、gin ≥70%（19-28） |
| 增长 | atman_gain = 精消耗 × (magic有效级 + spi)/300（37-38） | mana_gain = 神消耗 × (spells有效级 + spi)/300（35-36） |
| 上限 | max_atman ≥ magic基础级×10 → 瓶颈 `…似乎灵力的修行已经遇到了瓶颈。`；否则 `你的道行提高了！`+1（47-54） | max_mana ≥ spells基础级×10 → `…似乎魔力的提升已经到了瓶颈。`；否则 `你的魔力提高了！`+1（45-53） |

三条练功指令均**无 start_busy**（全 cmds/std 仅 get/steal/suicide 用 start_busy）。

### 1.7 enable / enforce

- enable 表（拳脚/剑法/刀法/棍法/杖法/暗器/内功/招架/轻功/法术/咒文/行动/阵法/鞭法）cmds/std/enable.c:7-22；换内功 → force 清零 `你改用另一种内功，内力必须重新锻炼。`（104-107）；换 magic → atman 清零；换 spells → mana 清零（100-112）。
- enforce：内力发劲 ≤ query_skill("force")/2 点/击（cmds/std/enforce.c:19-23）。

### 1.8 师父侧限制 std/char/master.c（prevent_learn）

| 规则 | 内容 | 行 |
|---|---|---|
| 叛师记录 | `betrayer` 非零且 我的等级 ≥ 师父等级 − betrayer×20 → 拒教 `嗯 .... 师父能教你的都教了，其他的你自己练吧。` | 4-19 |
| 非嫡传 | 非 is_apprentice_of 且 师父该技能 ≤ 我该技能×3 → 拒教 `我只能教你这些粗浅的本门功夫…` | 21-31 |
| betrayer 来源 | 改投他派 +1（cmds/std/apprentice.c:45-51、cmds/std/recruit.c:61）；弑师 -1（combatd.c:746-750） | — |

## 2. 各种“上限”

| 项 | 结论 | 出处 |
|---|---|---|
| 技能绝对上限 | **无任何绝对上限**；实际闸门=learn/selflearn 的 `技能³/10 ≤ combat_exp` → 上限 ≈ ∛(10×exp)（1M exp→约 215 级）【推断】+ 师父等级 + practice≤基础技 | learn.c:112-116、selflearn.c:39、practice.c:34 |
| combat_exp | **无上限**。加出处：dummy.c:56、combatd.c:260/266/393/401、任务 combatd.c:711-713、daemon/class/scholar/sword_soul.c:66(+100000)；唯一扣减=死亡 -10% | 各处 |
| potential | **无绝对上限**。初始 99（logind.c:345）；傀儡发放无检查（dummy.c:59）；战斗渠道要求 surplus<100（combatd.c:394-396,402-404）；user reset 每次重置 +1 若 surplus<100（obj/user.c:24-30）；任务奖励把 surplus 钳到 100（combatd.c:714-719） | 各处 |
| max_force | 练气上限 = (force 基础级 + force 有效级/5) × 10 | exercise.c:52-63 |
| max_atman / max_mana | = magic / spells 基础级 × 10 | respirate.c:47-55、meditate.c:45-53 |
| max_gin/kee/sen | 按年龄表 + max_atman/4、max_force/4、max_mana/4（登录时按玩家年龄重算） | adm/daemons/race/human.c:59-77 |
| 年龄 | = 14 + age_modify + mud_age/86400（在线秒数） | obj/user.c:60 |
| 属性上限 | **未找到**绝对上限；技能每过 10 级（s%10==9 且 属性<s/4）+2：unarmed→str、force→con、literate→int、music→spi、celestial→cps、stormdance→per；cor、kar 无来源【未找到】 | daemon/skill/{unarmed,force,literate,music,celestial,stormdance}.c |

气/精/神恢复 heal_up（feature/damage.c:176-231，战斗中也照常执行——181 行旧判定已注释）：
每 5~14 个心跳执行一次（std/char.c:103-104 tick=5+random(10)）：gin += con/3 + atman/10；kee += con/3 + force/10；sen += con/3 + mana/10（192-208）。饮水<1 则三者不回（187-190）；食物<1 则 force/atman/mana 不回（210）；force 每轮 +force基础级/2（218-221）。

## 3. 建号流程（adm/daemons/logind.c）

| 顺序 | 提示（原文） | 接受输入 | 行 |
|---|---|---|---|
| 1 | `您的英文名字：` | 3~12 个小写字母 a-z | 61、445-462 |
| 2 | `使用 X 这个名字将会创造一个新的人物，您确定吗(y/n)？` | y/n | 122-124 |
| 3 | `您的中文名字：` | 1~6 个中文字（UTF-8 CJK 校验），禁名“你我他她它/安尼席洛特尔” | 227、464-523、10-13 |
| 4 | `请设定您的密码：` | ≥5 字元；再输一次确认（`请再输入一次您的密码，以确认您没记错：`） | 240、247、253 |
| 5 | `您的电子邮件地址：` | 任意 | 268 |
| 6 | `您要扮演男性(m)的角色或女性(f)的角色？` | m/f | 285 |

- **没有天赋/属性分配问答**。init_new_player（341-361）：title 普通百姓，potential=99，八属性 str/cps/int/cor/con/spi/per/kar **全部固定 30**（347-354，原 random 已注释），food/water 满，初始 channel chat。
- 年龄在 setup 时定为 14（obj/user.c:60），故 max_gin/max_kee/max_sen = 100（human.c:59-77 age≤14 档）。
- **天赋陷阱**：enter_world 里 `gift_tag && age≥15` 会把八属性重掷为 `10+random(21)`（logind.c:380-392）。建号时 age=14 不触发；在线累计满 86400 秒（1 天）后 age=15，**下次登录必触发**，属性从 30 变成 10~30 随机且不可逆【推断，依据代码顺序】。
- 初始：combat_exp=0、无技能、无钱、仅发一件布衣（logind.c:394-396）；出生房间 START_ROOM=/d/snow/inn 饮风客栈（include/login.h:12、logind.c:407-408；客栈地上有 99 枚铜钱，d/snow/inn.c:39）。
- 属性事后变更：仅上述技能升级 +2 渠道；物品 apply 类未见【未找到】。拜师柳淳风需 cor≥20 且 cps≥20（daemon/class/swordsman/master.c:71-78）。

## 4. 打修炼傀儡（d/snow/npc/dummy.c）

傀儡数据：str1 / con100 / cor200 / cps1 / int1；max_gin/kee/sen=1,000,000；combat_exp=100；apply/attack 60、apply/damage 0、apply/dodge 40、apply/armor 10000；attitude "heroism"（19-35）。

(a) 心跳：驱动心跳 = **1000ms**（bin/config.ES2.in:146 `heartbeat interval msec : 1000`，startmud 由 .in 生成 config.ES2；gametick 同 1000）。dummy 的 heart_beat 每跳对**每个正在与它战斗的 USER**发放：
`combat_exp += max(2, exp/500)`（53-56）、`potential += max(1, exp/2000)`（57-59）。→ 到 1M exp 理论耗时 ≈ 8.3 分（2→1000）+ 57.6 分（1000→1M，τ=500s 指数）≈ **66 分钟连续战斗**【推断】；同程累计 potential ≈ Δexp/4 ≈ 25 万【推断】。

(b) 会死吗：**不会**。它出手伤害恒为 0：damage=(apply/damage+random(apply/damage))/2=0（combatd.c:311-314），damage_bonus=str1→再 +(1+random(1))/2=0（355-358），经验减伤循环只减不加，`receive_damage("kee",0)`（371）→ 气**一分不掉**；创伤需 damage>random(armor)（373-381），0 恒不成立。玩家 kee/sen/gin 全程满，无法昏倒/死亡。恢复见 §2 heal_up（新人 con30 每轮 +10 气，完全用不上）。
命中率：dummy ap=60³/3/1e6*1e6(整除=0)+exp100=100，玩家 dp=exp/2=0→1 → 每跳被打中 100/101；玩家 ap=1 对 dummy dp=50 → 每跳命中 1/51（combatd.c:165-190,238-251,276-287）。双方每跳都出手（fight() 判定 random(cps×3)<cor，combatd.c:485-489）。

(c) 不会主动开打：init() 只处理 aggressive/vendetta/hatred/berserk（feature/attack.c:250-273）；heroism 不在其中，berserk 需 bellicosity（dummy 无）。它只会**应战**：NPC accept_fight 对 heroism 态——正在打也接 `哼！出招吧！`，且自身 gin/kee/sen ≥90% 即接受（std/char/npc.c:26-63；dummy 满血恒成立）。can_speak 经 race 默认对象回溯为 1（feature/dbase.c:46 + human.c:31）【推断】→ `fight dummy` 走 accept_fight 路径。

(d) 战斗涨技能点：被打闪躲时 improve_skill("dodge",1)+exp1（combatd.c:257-262）；招架 +1（297-302）；命中且 ap<dp 时 improve_skill("unarmed",1)+exp1+potential+1（surplus<100）（389-398）。是**积点**走正常升级公式（§1）。

(e) fight（切磋）vs kill：
- `fight dummy`：点到为止。任一击 damage>0 且双方均非 kill 关系 → 双方解除战斗并出 `承让了！` 等胜局语（combatd.c:29-36,429-441）。dummy 打你 0 伤不停战；**你第一次打中它就自动收场**，需再下 fight（它会再接受）。玩家打到它的概率初始仅 1/51，随 unarmed 升高而升。
- `kill dummy`：kill.c:32-34 NPC 会 kill_ob 还手（`看起来修炼傀儡想杀死你！` attack.c:118），kill 关系下不自动收场 → **可持续挂机不打断**；创伤判定依旧 0>armor 恒假，无任何伤害风险。傀儡 kee=100 万且 heal_up 每轮 +33，实际打不死。
- 结束手段：`surrender`（对方非 kill 你时有效，score≥50 则 -50，cmds/std/surrender.c:11-28）；kill 态下 surrender 无效；走出房间/断线也会解除（feature/attack.c:126-131、obj/user.c:103）。
- **战斗中不能学/练**：learn 27-28、selflearn 22-23、practice 13-14、study 15-16、exercise 13-14、respirate 14-15、meditate 13 全部 is_fighting 拒绝 → 打傀儡与学习只能交替进行。

## 5. 长时间自动会话的限制

| 限制 | 数值/规则 | 出处 |
|---|---|---|
| 反机器人 | 连续**完全相同**输入行：repeat_cnt>30 即第 **32** 条相同行 → `侮天鬼王突然在一阵烟雾中出现。`/`侮天鬼王喝道：你是机器人!!! 连我也看不惯了，滚吧!!!` → 强制 quit；计数 nosave，重登清零；插入任何不同行即清零 | feature/alias.c:3,17-28 |
| 发呆踢线 | 1200 秒（20 分钟）无输入 → `对不起，您已经发呆超过 20 分钟了，请下次再来。` → quit；战斗不重置 idle，任何输入重置 | include/user.h:13、std/char.c:129-130、obj/user.c:81-87 |
| 断线超时 | net_dead 即停心跳并解除战斗，900 秒（15 分钟）后 `断线超过 15 分钟，自动退出这个世界。` → quit | obj/user.c:94-113、include/user.h:10 |
| busy | 仅 get/steal/suicide 等设 start_busy；busy 期间心跳不攻击（std/char.c:80-83）；被打中伤害>0 会打断 busy（combatd.c:431） | 各处 |
| quit 副作用 | 丢弃无 autoload 的随身物 | cmds/usr/quit.c:11-16 |

**挂机要点**：用 kill 态挂傀儡不需重复指令；若用 fight 态需反复 `fight dummy`（同一指令连发 31 条内必须夹杂不同指令，例如定期 `hp`/`l feed`），且任何输入同时防发呆。
