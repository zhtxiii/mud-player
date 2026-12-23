# E. 核心数值与战斗规则（以代码为准）

来源库：`mudlib`（ES2 改版「新东方故事Ⅱ 天朝帝国」，FluffOS）。
所有路径相对 `mudlib/`；行号以工作区当前文件为准。游戏内提示语一律照原文引用（繁体保留）。
标注【未核实】= 代码里读不到/推不出；标注【已注释掉/未启用】= 代码存在但被注释或不生效。

心跳间隔：`bin/config.ES2:146` `heartbeat interval msec : 1000` → heart_beat 每 1 秒一次。
对象 reset 周期：`mudlib/adm/etc/config.ES2:65` `time to reset : 1800`（30 分钟）。

---

## 1. 新人物创建（adm/daemons/logind.c）

流程（logind.c）：英文名 → 确认新建 → 中文名 → 密码两次 → email → 性别 → 进入世界。

| 项目 | 代码事实 | 依据 |
|---|---|---|
| 英文名 | 3–12 个小写字母，仅 `a`–`z` | logind.c:451 `if( (strlen(id) < 3) \|\| (strlen(id) > 12 ) )`；455–459 逐字符检查 |
| 中文名 | 1–6 个中文字（UTF-8 汉字范围校验），不能用控制字元 | logind.c:485 `if( chars < 1 \|\| chars > 6 )`；471 `if( name[i]<=' ' )` |
| 禁用名 | 「你」「我」「他」「她」「它」「安尼席洛特尔」 | logind.c:10–13 `banned_name` |
| 密码 | 至少 5 字元，`crypt()` 存哈希；输入不回显 | logind.c:247 `if( strlen(pass)<5 )`；252 `ob->set("password", crypt(pass,0) )` |
| 性别 | `m/M`→「男性」，`f/F`→「女性」，无第三选项 | logind.c:297–300 |
| 初始称号 | 「普通百姓」 | logind.c:343 |
| 初始潜能 | `potential = 99` | logind.c:345 |
| 初始天赋 | 八项**全部固定 30**（`10 + random(21)` 已注释掉） | logind.c:347–354 `user->set("str", 30/*10 + random(21)*/)` 等 |
| 重掷标记 | `gift_tag = 1` | logind.c:355 |
| 食水 | 创建时直接吃满喝满：`set("food", max_food_capacity())` | logind.c:357–358 |
| 频道 | 默认只开 `chat` | logind.c:360 |
| 衣物 | 自动发一件 `/obj/cloth` 并穿上 | logind.c:394–396 |
| 年龄起点 | 14 岁。`age = 14 + age_modify + mud_age/86400`，`age_modify` 全库无处赋值（恒 0） | obj/user.c:60；birthday 只记出生时刻 logind.c:344 |
| 起始房间 | `/d/snow/inn`（雪亭镇客栈），**不是**山烟寺。鬼魂连线进 `/d/death/gate`。玩家 `startroom` 属性优先 | include/login.h:12–14；logind.c:405–416 |
| 还阳房间 | `REVIVE_ROOM = /d/snow/temple`（山烟寺） | include/login.h:14 |

**「十四岁全 30，十五岁再分配一次」成立**（doc/help/whatsnew:1–2 与代码一致）：
重掷条件 logind.c:381–391 —— `if ( user->query("gift_tag") ) if ( user->query("age") >= 15 )`，八项各 `10 + random(21)`（即 10~30 均匀随机，每人独立），随后 `delete("gift_tag")`（只掷这一次，之后永不重掷）。15 岁需要在线累计满 86400 秒（见 §4 年龄）。

**天赋品级**：`cmds/usr/score.c:56` `if( wizardp(me) || (int)ob->query("age") >= 18 )` —— 满 18 岁（或巫师查看）才显示八项天赋数值；`display_attr`（score.c:138–143）只显示数字和颜色（后天加成黄色/低于先天青色）。`gift_ranking` 数组「下下之选…上上之选」（score.c:8–9）**已定义但未使用**（原调用被注释，score.c:68–75）→ 游戏中【看不到】品级文字。

---

## 2. 八项天赋：公式与全库用途

定义在 `feature/attribute.c`（生效值 = 基础值 + 加成）：

| 天赋 | 函数 | 公式（原式） | 行号 |
|---|---|---|---|
| 膂力 str | query_str | `query("str") + query("force_factor") + query_temp("apply/strength")` | attribute.c:5–9 |
| 胆识 cor | query_cor | `query("cor") + query("bellicosity") / 50 + query_temp("apply/courage")` | attribute.c:11–15 |
| 悟性 int | query_int | `query("int") + query_temp("apply/intelligence")` | attribute.c:17–21 |
| 灵性 spi | query_spi | `query("spi") + query_temp("apply/spirituality")` | attribute.c:23–27 |
| 定力 cps | query_cps | `query("cps") + query("force_factor") / 2 + query_temp("apply/composure")` | attribute.c:29–33 |
| 容貌 per | query_per | `query("per") + query_temp("apply/personality")` | attribute.c:35–39 |
| 根骨 con | query_con | `query("con") + query_temp("apply/constitution")` | attribute.c:41–45 |
| 福缘 kar | query_kar | `query("kar") + query_temp("apply/karma")` | attribute.c:47–51 |

注意：膂力受「运内力强度 force_factor」加成，定力受其一半加成；胆识受杀气/50 加成。

全库实际调用点（grep `query_*(`，排除定义与 score 显示；原始键 `query("con")` 等另计）：

| 天赋 | 用途 | 依据（原式） |
|---|---|---|
| str | 每次命中的基础加伤 | combatd.c:316 `damage_bonus = me->query_str();` |
| str | 武器技能对拼（如铁砂掌类） | daemon/skill/ts-fist.c:87、spicyclaw.c:80 `if( random(damage_bonus/2) > victim->query_str() )` |
| str（原始值） | 负重上限 | adm/daemons/chard.c:41–42 `ob->set_max_encumbrance( my["str"] * 5000 );`（用原始 str，非 query_str） |
| str（原始值） | 体重（影响食水容量） | race/human.c:80 `set_weight(BASE_WEIGHT + (my["str"] - 10)* 2000)`，BASE_WEIGHT=40000（human.c:4） |
| cor | 每拍主动出手判定 | combatd.c:485–486 `random( (int)victim->query("cps") * 3 ) < ((int)me->query("cor") + (int)me->query("bellicosity") / 50)` |
| cor | 比武指令回合数 | feature/attack.c:59–70（biwu_ob 按 query_cor 比值分回合）；cmds/std/biwu.c:78–79 |
| cor | 拜师门槛（个别门派） | daemon/class/swordsman/master.c:73–74 `query_cor() < 20 \|\| query_cps() < 20` 拒收；u/cloud/npc/b_header.c:64 `query_cor() < 25` |
| int | 向 NPC 学武的花费与收益 | cmds/std/learn.c:80 `gin_cost = 150 / ob->query("int") + 150 / me->query("int")`；121 `improve_skill(skill, random(me->query("int")+…))` |
| int | 自学/研读 | selflearn.c:30 `gin_cost = 300 / query("int")`、44；study.c:39 |
| int | 战斗中涨经验/技能的概率项 | combatd.c:257–259 `random(gin*100/max_gin + int) > 50`（闪避方）、391–392 `… > 30`（命中方）、266 `random(my["int"]) > 15`（NPC 打不中） |
| spi | 学技能太多时的惩罚分母 | feature/skill.c:140–142 `if( sizeof(learned) > spi ) amount /= sizeof(learned) - spi;` |
| spi | 冥思/打坐收益 | meditate.c:35–36、respirate.c:37–38（/300 公式里的 `query("spi")`） |
| spi | 个别武功伤害 | daemon/class/taoist/sword.c:41,49 |
| cps | 挨打时不让对方轻易出招 | combatd.c:485（上式，防守方 cps×3） |
| cps | 还击概率 | combatd.c:451 `random(my["cps"]) < 5` → 攻击者露破绽 |
| cps | 杀气发作阈值 | feature/attack.c:269 `random(bellicosity / 40) > cps` |
| per | 看人时被杀气重的人瞪 | cmds/std/look.c:219 `random(bellicosity/10) > per` → 瞪你 + berserk |
| con（原始值） | 精气神自然恢复速度 | feature/damage.c:192/198/204 `my["con"] / 3 + …` |
| con（原始值） | 练内功收益 | exercise.c:42–43 `/300` 公式里的 `query("con")` |
| con（原始值） | 昏迷多久醒 | damage.c:112 `call_out("revive", random(100 - query("con")) + 30)` |
| con（原始值） | 内功升级反哺体质 | daemon/skill/force.c:19–23 `if( s%10==9 && con < s/4 ) add("con", 2)`（「由於你的内功修炼有成，你的体质改善了。」） |
| kar | 个别任务/奇遇 | d/latemoon/room/npc/old.c:63 `iNeiLiTrans * query_kar()/30`；u/cloud/npc/god.c:123 `random(50+query_kar())>65` —— 主线玩法里几乎用不到，玩家提升福缘的实际收益【未核实】 |

---

## 3. 精/气/神上限、负重、食水（adm/daemons/race/human.c）

`setup_human`（chard.c:16–19 对人类与「赛亚人」调用；新玩家没有 race 时自动设为「人类」，chard.c:11–14）：

上限公式（human.c:59–77；`userp(ob)` 玩家**永远重算**，NPC 只在未定义时设）：

| 项 | 年龄段 | 公式（原式） |
|---|---|---|
| max_gin（精上限） | ≤14 | `100` |
| | 15–20 | `100 + (my["age"] - 14) * 20`（每年 +20，20 岁达 220） |
| | 21–30 | `220` |
| | 31–60 | `220 - (my["age"] - 30) * 5`（每年 −5，60 岁 70） |
| | >60 | `70` |
| max_kee（气上限） | ≤14 | `100` |
| | 15–20 | `100 + (my["age"] - 14) * 20` |
| | >20 | `220`（不衰减） |
| max_sen（神上限） | ≤30 | `100` |
| | >30 | `100 + (my["age"] - 30) * 5`（每年 +5，不封顶） |

能量加成（human.c:65,71,76）：
`if( my["max_atman"] > 0 ) my["max_gin"] += my["max_atman"] / 4;`
`if( my["max_force"] > 0 ) my["max_kee"] += my["max_force"] / 4;`
`if( my["max_mana"] > 0 ) my["max_sen"] += my["max_mana"] / 4;`
→ 内力强度每 4 点折 1 点气上限，灵力折精上限，法力折神上限。

NPC 年龄缺省 `my["age"] = random(30) + 15`（human.c:48，15–44 岁）；玩家年龄由 update_age 维护（§4）。

负重与食水：
- 最大负重：chard.c:41–42 `set_max_encumbrance( my["str"] * 5000 )`（克；原始膂力 ×5 公斤）。
- 体重：human.c:80 `40000 + (str-10)*2000` 克。
- 食物/饮水容量：feature/damage.c:172–174 `max_food_capacity() { return query_weight() / 200; }`（饮水同式）→ 膂力 30 的人：体重 80000 克 → 容量 400。
- 超重后果：走不动 `over_encumbranced()` → cmds/std/go.c:39–41「你的负荷过重，动弹不得。」

上限重算时机：setup（每次连线 chard.c setup_char）→ 年龄变化与内力强度增长后，上限在**下次登录/重建时**刷新【未核实是否有中途刷新点】。

---

## 4. 心跳、恢复、年龄（std/char.c、feature/damage.c）

heart_beat（std/char.c:56–131，每 1 秒一次）：

1. `eff_kee/eff_sen/eff_gin < 0` → `die()`（char.c:65–69）。
2. `kee/sen/gin < 0` → 活着则 `unconcious()`（char.c:72–77）。
3. `is_busy()` → 只 `continue_action()`，**不攻击**（char.c:80–84）。
4. wimpy 逃命判定（char.c:86–92，见 §6）。
5. `attack()` —— 每拍都有机会出手（char.c:94）。
6. `tick`：setup 时 `tick = 5 + random(10)`（char.c:50）；每拍 `tick--`，归零后重置并执行 `update_condition()` + `heal_up()`（char.c:103–106）→ **恢复/状态结算每 5~14 秒一次**。
7. 完全无事（无战斗、非在线玩家、房间无活人玩家）时 `set_heart_beat(0)` 关心跳（char.c:111–120）。
8. 玩家每 tick `update_age()`（char.c:124–127）。
9. `query_idle > IDLE_TIMEOUT` → `user_dump(DUMP_IDLE)`（char.c:129–130）。

heal_up（feature/damage.c:176–231）每 tick：
- `water -= 1`、`food -= 1`（187–188）。
- **缺水即停**：`if( my["water"] < 1 && userp(this_object()) ) return update_flag;`（190）→ 精气神全停。
- 恢复量（192/198/204）：`gin += con/3 + atman/10`、`kee += con/3 + force/10`、`sen += con/3 + mana/10`（注意：气靠**内力**回、神靠**法力**回、精靠**灵力**回）。
- 当前值追上状态值后，状态值每 tick +1 爬向上限（195/201/207）→ 受伤只能靠静养。
- **缺食即停**：`if( my["food"] < 1 && userp(this_object()) ) return update_flag;`（210）→ 灵力/内力/法力全停。
- 能量回复（212–228）：`atman += query_skill("magic",1)/2`、`force += query_skill("force",1)/2`、`mana += query_skill("spells",1)/2`。
- 战斗中恢复：damage.c:181 `// if( this_object()->is_fighting() ) return -1;` 【已注释掉】→ **战斗中也恢复**。
- 饿/渴**不会掉血或饿死**：heal_up 及全库无饥饿伤害代码【未核实任何饥饿致死机制】。吃喝动作战斗中有 2 秒 busy（feature/food.c:29、liquid.c:54）。

年龄（obj/user.c:54–61）：
`set("age", 14 + (int)query("age_modify") + ((int)query("mud_age") / 86400));`
`mud_age` 只累计在线秒数（58）→ **在线满 24 小时 = 1 岁**；不在线不长岁。`age_modify` 无处赋值。
老死：全库无年龄致死代码；>60 岁只有精上限降到 70（human.c:64）【不会老死】。

精神/法力与正午：adm/daemons/natured.c:65–83，正午（event_noon）户外玩家：没学 spells → `set("mana", 0)`「你觉得一阵晕眩，好像有一股能量从身上被人吸走了。」；spells<25 → `mana = mana * skill / 25`。

---

## 5. 内力 / 灵力 / 法力

技能有效等级（feature/skill.c:63–78）：`query_skill(skill)`（不带 raw）= `apply/skill + skills[skill]/2 + skills[mapped]`；`query_skill(skill,1)` 为原始等级。

| 指令 | 花费 | 收益（原式） | 上限提升 | 依据 |
|---|---|---|---|---|
| exercise（练内功） | 气 ≥10，`receive_damage("kee", kee_cost)` | `force_gain = kee_cost * (query_skill("force",1) + query("con")) / 300` | `force > max_force*2` 时判定：`max_force >= (query_skill("force",1) + query_skill("force")/5) * 10` → 瓶颈（「…似乎内力修为已经遇到了瓶颈」），否则 `max_force + 1`，并把 force 重置为 max_force | cmds/std/exercise.c:24–64 |
| meditate（冥思） | 神 ≥10，`receive_damage("sen", sen_cost)` | `mana_gain = sen_cost * (query_skill("spells") + query("spi")) / 300` | `mana > max_mana*2` 时：`max_mana >= query_skill("spells",1) * 10` → 瓶颈，否则 `max_mana + 1` | cmds/std/meditate.c:19–53 |
| respirate（打坐） | 精 ≥10，`receive_damage("gin", gin_cost)` | `atman_gain = gin_cost * (query_skill("magic") + query("spi")) / 300` | `atman > max_atman*2` 时：`max_atman >= query_skill("magic",1) * 10` → 瓶颈，否则 `max_atman + 1` | cmds/std/respirate.c:21–55 |

三者共同限制：战斗中禁用（exercise.c:13–14 等）；气/神/精须 ≥70% 才能开工（exercise.c:31–35 等）。

exert（用内功特异功能，cmds/std/exert.c:21–33）：
- 用本门内功的功能成功后 `if( random(120) < query_skill("force") ) improve_skill(force, 1, 1)`（24–25）；用公共 force 功能 `skill = query_skill("force",1) * 4; if( random(skill) < query_skill("force",1) ) improve_skill("force",1,0)`（28–30）。
- 通用三式（daemon/skill/force.c:9–12 把功能映射到 `/d/force/<func>`，实际载入 `recover.c`；`d/force/recover.d` 是旧版遗留【未启用】）：

| 功能 | 花费 | 效果 | 依据 |
|---|---|---|---|
| recover（运气） | 内力 20 | 回气 `heal = min(query_skill("force")/3+10, eff_kee-kee)` | d/force/recover.c:11–32 |
| regenerate（恢复） | 内力 20 | 回精，同式（`force/3+10`） | d/force/regenerate.c:11–29 |
| refresh（提神） | 内力 20 | 回神，同式 | d/force/refresh.c:11–29 |
| （战斗中用） | — | 附加 1 秒 busy `if( me->is_fighting() ) me->start_busy(1)` | 各文件末行 |

内力在战斗里的作用（adm/daemons/combatd.c:319–329 + std/force.c）：
- 开关：`enforce <n>`（cmds/std/enforce.c:19）`pts > query_skill("force") / 2` 拒绝 → `force_factor` 上限为有效内功等级的一半。
- 触发条件：`if( my["force_factor"] && (my["force"] > my["force_factor"]) )`（combatd.c:319–320）→ 调内功 `hit_ob(me, victim, damage_bonus, force_factor)`；每次命中先扣内力。
- 公共内功 hit_ob（std/force.c:5–37）：`me->add("force", -factor)`；`damage = force/20 + factor - victim force/25`；负值时若攻击者空手且 `random(victim force) > me force/2` → **内力反震**，攻击者自己 `receive_damage("kee", damage*2)` + `receive_wound("kee", damage)`（提示「$N受到$n的内力反震，闷哼一声。」等）；正伤再扣 `apply/armor_vs_force`（33）。

---

## 6. 战斗全流程

### 6.1 fight 与 kill

| | fight | kill |
|---|---|---|
| 发起 | 对玩家需**对方也下 fight** 才开打（fight.c:28–39，提示「如果你愿意和对方进行比试，请你也对…下一次 fight 指令。」）；对会说话的 NPC 走 `accept_fight`（fight.c:41–48）；对不会说话的生物 = 直接开打且对方以 kill 模式回击（fight.c:52–56） | 单方面立即成立；NPC 立刻 kill 回来（kill.c:32–34）；对玩家只 fight_ob 并红字提示「如果你要和…性命相搏，请你也对这个人下一次 kill 指令。」（kill.c:35–39） |
| 内部区别 | 只进 enemy 列表（attack.c:36–44 fight_ob） | 额外进 killer 名单（attack.c:113–121 kill_ob），对方见到「看起来…想杀死你！」 |
| 后果 | 双方都非 kill 模式时，一次命中且伤害 >0 后自动分出胜负：互相 remove_enemy + 承让语（combatd.c:429–440 `winner_msg`）；空手 fight **不会伤到状态值**（见 6.4） | 打到死为止；`remove_enemy` 对 kill 对象无效（attack.c:150–156）；命中可造成永久伤；死亡触发 killer_reward |
| NPC accept_fight（std/char/npc.c:26–63） | 精/气/神均 ≥90% 才接受；attitude=friendly 拒绝（「…怎麽可能是…的对手？」），aggressive/killer 或正在打时答应（「哼！出招吧！」），其余「既然…赐教，…只好奉陪。」 | |

另有 `biwu` 指令（cmds/std/biwu.c + feature/attack.c:48–110）：按双方 cor 比值分配出招回合数，循环互殴直到一方 kee≤0，败方 `set("kee",1)` 并说「阁下武功不凡，佩服佩服！」——不出人命。

### 6.2 每拍顺序与出手

heart_beat 顺序（char.c）：判死 → 判昏迷 → busy 则跳过攻击 → wimpy 逃跑 → `attack()`。
- `attack()`（attack.c:223–236）：`clean_up_enemy()` 清掉不同房间/已死（且非 kill 模式）的敌人（123–134）；`select_opponent()`：`random(MAX_OPPONENT=4)`（attack.c:8,144–146）→ **1~4 个敌人时随机选一个打**。
- 出手判定（combatd.c fight 469–498）：
  - 对方 busy 或已昏 → 必出手，TYPE_QUICK（479–483）。
  - 否则 `random(victim.cps * 3) < (me.cor + me.bellicosity/50)` → TYPE_REGULAR 出手（485–489）。
  - 否则进入 **guarding**：`guarding=1`，显示注视语（guard_msg，combatd.c:12–18，如「$N注视著$n的行动，企图寻找机会出手。」），本拍不出手（492–497）。
- **guarding 的回报（还击）**：combatd.c:446–461 —— TYPE_REGULAR 攻击打空（damage<1）且对方在 guarding → 对方 `guarding=0`，`random(攻方cps) < 5` 时「$N一击不中，露出了破绽！」并以 TYPE_QUICK 反击；否则「$N见$n攻击失误，趁机发动攻击！」以 TYPE_RIPOSTE 反击。
- 类型常量（include/combat.h:6–8）：TYPE_REGULAR=0、TYPE_RIPOSTE=1、TYPE_QUICK=2；只有 REGULAR 能触发还击（quick/riposte 链不循环）。
- **busy**：busy 期间完全不攻击不移动（char.c:80–84；go.c:40–42「你的动作还没有完成，不能移动。」），且被 dp/pp ÷3。来源：吃/喝 2 秒（food.c:29、liquid.c:54）、拿东西（get.c:48,98）、偷窃（steal.c:41,101）、exert 恢复类战斗中 1 秒、自杀倒计时（suicide.c:43）等。

### 6.3 命中判定（adm/daemons/combatd.c do_attack 197–462）

战力函数 skill_power（combatd.c:165–190）：
```
level = query_skill(skill) (+ apply/attack 或 apply/defense)
level==0 → return combat_exp / 2
power = level*level*level / 3 / max_sen * sen    （sen 为当前神）
return power + combat_exp
```
→ 等级立方主导，神越满越强，实战经验兜底。

流程：
1. 攻击技能 = 武器 `skill_type`（剑/刀等）或 `unarmed`（232–233）；命中部位从 `limbs` 随机（human 16 部位，human.c:33–37）——部位只影响描述，无部位加成。
2. `ap = skill_power(攻, attack_skill)`；`dp = skill_power(守, "dodge")`；**被定住时 `dp /= 3`**（243）。
3. 闪避判定：`if( random(ap + dp) < dp )`（251）→ 闪开。
4. 招架判定（276–289）：
   - 守方持械：`pp = skill_power(守, "parry")`，攻方空手则 `pp *= 2`；
   - 守方空手：攻方持械 → `pp = 0`（后兜底为 1，几乎必中）；双方空手 → `pp = skill_power(守, "unarmed")`；
   - **被定住时 `pp /= 3`**（286）；
   - 判定 `if( random(ap + pp) < pp )` → 招架住。
5. 都没挡住 → 结算伤害。

### 6.4 伤害计算（305–371）

```
damage = query_temp("apply/damage");
damage = (damage + random(damage)) / 2;                  // 武器/装备给的底伤
if( action["damage"] ) damage += action["damage"] * damage / 100;   // 招式百分比
damage_bonus = me->query_str();                          // 膂力（含 enforce 加成）
// force_skill hit_ob（内功附伤，std/force.c）
if( action["force"] ) damage_bonus += action["force"] * damage_bonus / 100;
// 武功 hit_ob、武器/怪物 hit_ob 叠加
if( damage_bonus > 0 ) damage += (damage_bonus + random(damage_bonus))/2;
// 实战经验减伤：
defense_factor = victim.combat_exp;
while( random(defense_factor) > attacker.combat_exp ) { damage -= damage/3; defense_factor /= 2; }
damage = victim->receive_damage("kee", damage, me);
```
护甲与永久伤（373–381）：
`if( (me->is_killing(victim) || weapon) && random(damage) > query_temp("apply/armor") )`
→ `receive_wound("kee", damage - apply/armor)`。
**解读：只有「kill 模式」或「持武器」才可能伤到状态值（eff_）；空手 fight 只扣当前气；护甲值直接抵消 wound 量。**
伤害描述分级 damage_msg（combatd.c:45–110，如瘀伤 <10「结果只是轻轻地碰到，比拍苍蝇稍微重了点。」…≥240「结果只听见「砰」地一声巨响，$n像一捆稻草般飞了出去！！」）。

receive_damage / receive_wound（feature/damage.c:12–53）：wound 扣 `eff_type`，并把当前值压到新 eff；当前值 ≤−1 触发昏迷（char.c:72），eff ≤−1 触发死亡（char.c:65）。

### 6.5 战斗中经验/技能成长（combatd.c 各 +1 点）

前提：`!userp(me) || !userp(victim)`（389）——**玩家 vs 玩家不涨**。

| 情形 | 条件（原式） | 收益 | 行号 |
|---|---|---|---|
| 打中（攻方） | `ap < dp && random(gin*100/max_gin + int) > 30` | combat_exp+1；potential+1（若 `pot - learned < 100`）；improve attack skill | 390–398 |
| 被打中（守方） | `random(max_kee + kee) < damage` | combat_exp+1；potential+1（同上限） | 399–405 |
| 闪掉攻击（守方） | `dp < ap && (!userp(victim)||!userp(me)) && random(gin*100/max_gin + int) > 50` | combat_exp+1；improve dodge | 257–262 |
| 招掉攻击（守方） | 同上式（用 pp 场景） | combat_exp+1；improve parry | 297–302 |
| NPC 打不中 | `ap < dp && !userp(me)` 且 `random(int) > 15` | NPC exp+1；`improve_skill(attack_skill, random(int))` | 264–268 |

improve_skill 机制（feature/skill.c:126–156）：累加 `learned`；`learned > (level+1)^2` 时升级并清零 learned，提示「你的「…」进步了！」；学得太杂（`sizeof(learned) > spi`）收益除以 `(数量 − 灵性)`。

### 6.6 昏迷与死亡

昏迷 unconcious（feature/damage.c:91–113）：
- 触发：任一当前值 <0（char.c:72–77）。
- 击倒者得 `winner_reward`（= 调 `defeated_enemy`，combatd.c:647–650；核心库无默认奖励，个别 NPC 自定义）。
- 「你的眼前一黑，接著什麽也不知道了....」；`disable_player(" <昏迷不醒>")`；精气神清 0；屏蔽全部消息；`announce`「$N脚下一个不稳，跌在地上一动也不动了。」（combatd.c:636–638）。
- 醒来：`call_out("revive", random(100 - query("con")) + 30)`（112）→ 30~(129−con) 秒后醒，醒时自动移出尸体/他人身上（115–119）。
- 巫师 `env/immortal` 免疫（96）。

死亡 die（feature/damage.c:130–162）：
- 触发：任一 eff 值 <0（char.c:65–69）；昏迷者被 kill 模式敌人继续打也会走到 die（die 先 revive(1) 再死，134）。
- 流程：清全部状态 → 广播「$N死了。」（combatd.c:633–635）→ `killer_reward` → 尸体（CHAR_D make_corpse，chard.c:47–90：随身物品与穿着全部进尸体；鬼魂死则物品散落一地）→ 清 killer/敌人 → 玩家：精气神与 eff 全设 1、`ghost=1`、移到 `/d/death/gate`；NPC：直接 destruct。

killer_reward（combatd.c:652–751）全表：

| 对象 | 内容 | 行号 |
|---|---|---|
| 杀死**玩家** | 杀手 PKS+1；传闻频道「%s被%s杀死了。」 | 669, 686–688 |
| 被杀玩家 | 清状态；**杀气清零** `set("bellicosity", 0)`；`combat_exp -= exp/10`；删全部 vendetta；thief 减半；`potential += (learned - potential)/2`（潜能余额减半）；`skill_death_penalty()` | 670–683 |
| 杀死 NPC | 杀手 MKS+1；若在做悬赏任务且杀对目标：exp/pot/score 各得 `bonus/2 + random(bonus/2)`（quest_factor 十分比；score 为负则反号；潜能余额上限 100）；tfinished 轮转 | 690–736 |
| 杀气 | `killer->add("bellicosity", bls * (userp(killer) ? 1 : 10))`，bls：杀玩家=10、杀 NPC=1 → 玩家杀玩家 +10 杀气，杀 NPC +1；NPC 杀人 ×10 | 739–740 |
| 记仇 | 若死者有 `vendetta_mark`：杀手 `vendetta/<mark> +1` → 同 mark 的 NPC 见面即杀（attack.c:262–265 → combatd.c start_vendetta 604 kill_ob） | 742–743 |
| 弑同门师父 | 杀死自己 family 师父（generation+1）→ `betrayer -1`、称号改「普通百姓」、逐出门派 | 746–750 |

skill_death_penalty（feature/skill.c:85–109）：每项技能**降 1 级**；例外：若该项 `learned > (level+1)*(level+1)/2`（已攒过半经验），改为清空 learned（经验作废但等级不动）。

### 6.7 杀气 bellicosity 全解

| 效果 | 条件（原式） | 依据 |
|---|---|---|
| 提高有效胆识 | `query_cor = cor + bellicosity/50 + …` | feature/attribute.c:13 |
| 更容易主动出手 | `random(cps*3) < cor + bellicosity/50` | combatd.c:486 |
| 走路撞见就发疯（berserk） | `random(bellicosity / 40) > cps` → auto_fight berserk | feature/attack.c:269 |
| 被看一眼就打 | 别人 look 你时 `random(bellicosity/10) > 看的人 per` → 「…突然转过头来瞪你一眼。」+ berserk | cmds/std/look.c:217–222 |
| berserk 实际后果（start_berserk） | 先显示「$N用一种异样的眼神扫视著在场的每一个人。」；`force > (random(bel)+bel)/2` 则忍住；`bellicosity > score` → **kill_ob**「…看你实在很不顺眼，去死吧。」，否则 fight_ob「…正想找人打架，陪我玩两手吧！」 | combatd.c:520–558 |
| 被杀清零 | `victim->set("bellicosity", 0)` | combatd.c:672 |
| 官府可控诉杀气 | `random(bellicosity) > random(800)+800` → crime_lv+2、bel−200（fighter 且 bel<1000 豁免） | d/choyin/npc/judgeman.c:226–240 |
| 上限/自然衰减 | **无上限、无自然衰减代码**【未核实任何衰减】；个别武功能加（nine-moon.c:97–99 +2000/+200、tao-mystery.c:11 +100、six-chaos-sword.c:89–91 +1000/+100）；佛/道技能升级时若杀气 >100 有反应（daemon/skill/buddhism.c:11、taoism.c:11） | — |
| score 显示 | 「杀 气： %d」 | cmds/usr/score.c:127 |

### 6.8 逃命 wimpy

- 设定：`wimpy <0–80>`（cmds/usr/wimpy.c:16–20）写的是 `set("wimpy", …)` —— **但心跳读的是 `env/wimpy`**（char.c:87）→ **wimpy 指令实际不生效**，必须用 `set wimpy <数值>`（cmds/usr/set.c:43 `me->set("env/" + term, data)`）。
- 触发（char.c:86–92）：`kee*100/max_kee <= wimpy || sen… || gin…` → `GO_CMD->do_flee`：提示「看来该找机会逃跑了...」，**随机挑一个出口**逃跑（cmds/std/go.c:88–110）。逃跑即走出房间；clean_up_enemy 会把不同房间的敌人清出列表（非 kill 模式）。

### 6.9 组队

feature/team.c 仅有跟随/解散逻辑（follow_me 26–39、add_team_member 41–57）；combatd.c 与 attack.c 中**无任何 query_team 引用** → **组队不影响经验分配，各打各的**【未核实任何队伍经验分成机制】。队长逃路时队员按 move 技能判定跟随（team.c:32）。

---

## 7. 死后：鬼魂与还阳（d/death/ 全读）

**鬼魂状态**：名字带前缀 `(鬼气) `（feature/name.c:83）；who/rank 显示「【 鬼  魂 】」（adm/daemons/rankd.c:7）；只有鬼魂或有 `apply/astral_vision` 者看得见你（std/char.c:143–147）；**不能吃**（feature/food.c:14–15「你已经是鬼了，不能吃东西！」）、**不能喝**（feature/liquid.c:38–39「你已经是鬼了，不能喝东西！」）；死亡不掉尸体，随身物直接散落（chard.c:52–58）。仍可移动、说话。

**地图与流程**（`/d/death/`，鬼魂死后落在鬼门关）：

```
奈何桥南 bridge1 ←— 奈何桥2 bridge(4只阴鬼牙将) ←— 鬼门关 gate(白无常) → 酆都城门 gateway(黑无常) → 鬼门大道2 road1 → 鬼门大道 road2 →(连向北走5次)→ 路的尽头 road3(死路)
road1 西 = 小店 inn1（还阳点）；road1 东 = 黑店 inn2（只有墙上留言）
gateway 南 = 拦回：「没有回头路了!」（gateway.c valid_leave）
```

| 还阳方式 | 步骤 | 依据 |
|---|---|---|
| 白无常（gate 房） | 站着别动：每 5 秒播一段对话（「喂！新来的，你叫什么名字？」→「咦？阳寿未尽？怎么可能？」→「罢了罢了，你走吧。」共 5 段 25 秒），播完自动 `reincarnate()` 并送回 `/d/snow/temple` | d/death/npc/wgargoyle.c:15–26,36–51 |
| 黑无常（gateway 房） | 同上流程；**但对活人**（非鬼）会喊「喂！阳人来阴间做什么？」并动手（54–58）。白无常无此检查（活人也会被送回）【行为如此，未核实是否有意】 | d/death/npc/bgargoyle.c:54–66 |
| 小店自问自答 | 到 road1 西的小店，`ask <自己的id> about 回家` → 「你走上前去, 低声的向那个长得跟你一样的人询问回家的事.」→ 眼前一黑 → reincarnate + 送到 `/d/snow/temple` | d/death/inn1.c:33–60（`sscanf(str,"%s about %s")`、`tmp1==name && tmp2=="回家"`） |
| 黑店墙（inn2） | 只是提示（wall 文案暗示问「你自己」） | d/death/inn2.c:14–25 |

阴鬼牙将（bridge 上 4 只，d/death/npc/hell_guard.c）：`is_ghost()=1`、`vendetta_mark "hell"`、exp 400000 —— 鬼魂 新人打不过，走 bridge 是死路（bridge1 只有北出口），**正常还阳走 gate 白无常或绕 gateway→road1→小店**。

**reincarnate 后状态**（feature/damage.c:164–170）：`ghost=0`，`eff_gin/eff_kee/eff_sen` 全部回满上限；但**当前值仍是死时的 1** → 还阳后要慢慢恢复（或吃药/内功）。

---

## 8. 犯罪与官府

核心机制两个：`vendetta_mark`（私仇）与乔阴县的 `crime_lv`/`thief` 官府系统。**没有全局 wanted 通缉名单**（grep "wanted" 无功能代码）。

### 8.1 记仇 vendetta_mark
- 杀死带 `vendetta_mark` 的 NPC → 杀手 `vendetta/<mark>` +1（combatd.c:742–743）。
- 同 mark 的任何 NPC 在 init 时发现你有记录 → `auto_fight(vendetta)` → `kill_ob`（feature/attack.c:262–265、combatd.c:584–604）→ 见面直接杀，无提示对话。
- 玩家死亡清空自身 vendetta（combatd.c:675）。
- 有 mark 的 NPC：守城官兵「authority」（d/jail/cityguard.c:15、d/city/npc/guard.c、obj/npc/garrison.c）、阴鬼牙将「hell」（d/death/npc/hell_guard.c:29）、乔阴官兵（d/choyin/npc/cityguard.c）等 → **杀官兵 = 所有官兵永久见你即杀**，玩家死后才消。

### 8.2 偷窃与贼
- 偷窃失败 `thief +1`（cmds/std/steal.c:102）；thief>10 称号「【 惯 窃 】」（rankd.c:20）。
- 巡捕撞见 thief：`random(10)<7` → 「闹了半天原来…是个贼啊! 我走一趟吧!」→ `crime_lv +3`、thief −1、上铐（yamen_po.c:130–139）。
- `marks/强盗`（野羊寨 gangster 任务留下，u/cloud/npc/gangster.c:91）：巡捕 `random(10)<9` → 「光天化日之下，你居然也敢行凶杀人？」→ `crime_lv +5`（yamen_po.c:141–151）。
- thief 消除：玩家死亡减半（combatd.c:676–677）；每次对象 reset −1（obj/user.c:28–29）；县官 charge 时扣 1（judgeman.c:186–190）。

### 8.3 巡捕（d/choyin/npc/yamen_po.c）
- 「慕容/西门/…巡捕」，exp 500000，`pursuer=1`，沿 BigWay 15 个房间巡逻（19–35）。
- 县官 chat 时扫全服嫌犯并派巡捕抓（judgeman.c test_crime 142–168）。
- 上铐 `being_caught=1`：**不能 go**（「嘿嘿, 还想往哪逃?!」，269–276）；**quit 80% 失败**（`is_fighting() && random(20)<16` 放走，否则「…无法退出!」，278–291）。
- 贿赂 `bribe <巡捕> with <数量> <货币>`：总价值 ≥100000 → 放人 + `crime_lv −3`；不足 → 「你这是什么意思?......谁稀罕你的钱?!」+ `crime_lv +1`（326–368）。
- 被押回县衙 → 程不平 `settle_lawsuit`（judgeman.c:79–140）：打 `crime_lv*10` 大板，每板对精/气/神各 `receive_damage + receive_wound`，伤量 `10 - max_atman/100`（气用 max_force、神用 max_mana，负则 0）；三项状态值全破 → 昏迷退堂 + crime_lv−1；完事丢在 court1。crime_lv 残留会再被抓。
- 杀巡捕：凶手 `crime_lv +5`（yamen_po.c die 293–323；增援呼叫代码已注释掉 303–321）。

### 8.4 县官控诉 charge（d/choyin/npc/judgeman.c:171–281）
`charge <玩家id> with <案由>`，案由与判据：

| 案由 | 判据（原式） | 结果 |
|---|---|---|
| steal | 目标有 thief | thief−1、`crimer_lv`+3（注：**键名写错为 crimer_lv**，bug） |
| kill | 目标有 marks/强盗 | 强盗−1、`crimer_lv`+5（同 bug） |
| MKS | `(MKS - combat_exp/20) > random(800)+800` | crime_lv+3、MKS−100 |
| PKS | `random(PKS)` 非零 | crime_lv+8、PKS−1 |
| 杀气 | `random(bellicosity) > random(800)+800` | crime_lv+2、bellicosity−200 |
| crime | 有 crime_lv 即成立 | 直接抓 |

诬告累计 >3 次 → 告状者自己 crime_lv+2 被打（272–279）。控诉成立时有一行调试乱码 `say("hdjdjhjfdhsjfhjdshjfhdsjhfjsdhfj")`（249）【原样保留的 bug】。

### 8.5 监狱
- `d/jail/` 只有官兵 NPC（cityguard.c），无牢房。
- 真正的关押房在阴间目录里：`d/death/block.c`「空房间3」=「离岛管训所」，**只放行 look/help**，房间自述：「想离开的话只要断线超过 15 分钟即可」（block.c:1–26）；`d/death/jail.c`「绿岛」空房无出口（1–13）。
- 进去方式由巫师/任务代码 move 决定【常规玩法无自动入狱代码——犯罪后果是挨板子/被杀，不是坐牢】。

---

## 9. 存档与离线

| 事项 | 代码事实 | 依据 |
|---|---|---|
| 手动存档 | `save`：若当前房间 `valid_startroom` → 把 startroom 改成这里（「当你下次连线进来时，会从这里开始。」）；同时存 link 与 body | cmds/usr/save.c:14–25 |
| 起始房回落 | startroom 失效时自动回 `/d/snow/inn` 并重写 startroom | logind.c:407–416 |
| quit | **非巫师把身上所有非 autoload 物品丢在地上**（`DROP_CMD->do_drop`），然后存档退出 | cmds/usr/quit.c:20–24,52 |
| 自动存档 | 无定时自动存档【全库无周期 save 调用】；只有创建时（logind.c:377–378）与 quit 时存。断线超时走 command("quit") → 会存档 | obj/user.c:79,86 |
| 断线 | net_dead：关心跳、删 link、**解除所有战斗**、置 netdead、`call_out("user_dump", 900, DUMP_NET_DEAD)`；同 ID 重登可接回（logind.c:141–151） | obj/user.c:94–113 |
| 断线超时 | `NET_DEAD_TIMEOUT = 900` 秒（15 分钟）→ command("quit")，房间提示「…断线超过 15 分钟，自动退出这个世界。」 | include/user.h:10；obj/user.c:73–80 |
| 发呆超时 | `IDLE_TIMEOUT = 1200` 秒（20 分钟）→「对不起，您已经发呆超过 20 分钟了，请下次再来。」+「一阵风吹来，将发呆中的…化为一堆飞灰，消失了。」→ quit | include/user.h:13；obj/user.c:81–87；char.c:129–130 |
| 自杀 | `suicide` 无参数只输出英文 "You commit suicide."（**「重新投胎」分支未实现**）；`suicide -f`：验证密码 → 10 秒倒计时 busy（每 5 秒提示「你还有 N 秒的时间可以後悔。」）→ 删除两个存档文件 →「好吧，永别了:)。」 | cmds/std/suicide.c:12–24,39–73 |
| 潜能自然回复 | 用户对象 reset 时 `potential - learned_points < 100` 则 +1（每 30 分钟可 +1，与 config `time to reset: 1800` 对应） | obj/user.c:24–30；adm/etc/config.ES2:65 |
| 存档位置 | `data/user/<首字母>/<id>.o` | obj/user.c:33–41 |

---

## 10. 防机器人（feature/alias.c）

- `#define MAX_REPEAT 30`（alias.c:3）。
- 判定（alias.c:17–24）：输入与上一条**完全相同**则 `repeat_cnt++`，超过 30 次（即第 31 次）触发：
  「侮天鬼王突然在一阵烟雾中出现。」
  「侮天鬼王喝道：你是机器人!!! 连我也看不惯了，滚吧!!!」
  随后直接 `command("quit")` —— **踢下线**，无其他处罚。输入任何不同内容即清零计数。

---

## 附：游戏内帮助与代码不符清单

| # | 帮助怎么说 | 代码实际 | 依据 |
|---|---|---|---|
| 1 | score 帮助：「限定只有在综合评价达到 100 以上的玩家…才看得到天赋」（cmds/usr/score.c:175–176） | 条件是 `wizardp(me) \|\| age >= 18`，与评价无关；品级文字（下下之选…上上之选）定义了但从未显示 | score.c:56,8–9,68–75 |
| 2 | help health：「人物在战斗状态下精、气、神的恢复都会暂停」 | 战斗中恢复**开着**（`is_fighting` 早退已注释掉） | damage.c:181；char.c:111 |
| 3 | help health：「精力的多寡影响气与神的恢复速度」 | 气回复用 `con/3 + force/10`，神用 `con/3 + mana/10`——靠的是内力/法力与根骨，不是精力 | damage.c:192–204 |
| 4 | help stats：「精气神的上限只会随人物的种族、年龄变化」 | 还各加 `max_atman/4`、`max_force/4`、`max_mana/4` | human.c:65,71,76 |
| 5 | help attitude：杀死 friendly 杀气×2；aggressive 杀人杀气加倍；killer 杀气×2 并「会杀死任何昏倒在他面前的人」 | 杀气只分杀玩家 +10/杀 NPC +1（杀手再按 NPC×10）；attitude 只影响 accept_fight 台词与 aggressive 自动攻击；**没有**任何 attitude 乘数或杀死昏倒者的代码 | combatd.c:740；attack.c:266；npc.c:44–53 |
| 6 | help combat：「使用 kill…会惹来官府的围捕」 | 无全局官府通缉；只有乔阴县巡捕系统（thief/强盗/charge/crime_lv）与 vendetta_mark 私仇 | §8 全部 |
| 7 | help combat：「kill…会一直战斗到一方死亡为止( quit 也没用 )」 | 玩家被 kill 时仍可 quit（quit 会丢光物品）；被巡捕铐住才 80% 禁止 quit | quit.c:20–24；yamen_po.c:278–291 |
| 8 | wimpy 命令帮助：「设定当气剩下百分之多少时开始逃跑」 | 写入 `wimpy` 键，心跳读 `env/wimpy` → **wimpy 指令无效**，要用 `set wimpy <n>` | wimpy.c:19；char.c:87；set.c:43 |
| 9 | help gift：「胆识高的人攻击次数较多」「膂力强的人容易损坏武器、误伤旁观者」 | 每拍只有一次出手判定（char.c:94 → combatd fight）；无武器损耗、无误伤旁观代码【未找到】 | attack.c:223–236 |
| 10 | help newbie/任务描述常把山烟寺（temple）当新手起点 | 新玩家落在雪亭镇客栈 `/d/snow/inn`；temple 是还阳复活点 | login.h:12,14 |
| 11 | help stats：「正午未学法术者法力全部散失」 | 属实：没学 spells 清零并提示「…好像有一股能量从身上被人吸走了。」；spells<25 保留 `mana*skill/25` | natured.c:65–83 |
| 12 | doc/help/whatsnew：「十四岁统一天赋全 30，十五岁再分配一次」 | 属实，且重掷每人独立 `10 + random(21)`，只此一次 | logind.c:347–355,381–392 |

## 未核实/无法确定项汇总

1. heart_beat 间隔以 `bin/config.ES2:146`（1000ms）为准，但若实际启动用其他 config 则不同【未核实启动配置】。
2. 精气神/内力上限在本次连线中途是否会因年龄或 max_force 增长即时刷新（代码只在 setup_human 处计算）【未核实】。
3. 福缘（kar）在常规玩法中的实际收益极少（仅个别任务）【未核实更多用途】。
4. 组队经验分成：无任何代码实现【未核实】。
5. 「重新投胎」式自杀（suicide 不带 -f）无实现分支【未核实】。
6. `d/force/recover.d`（旧版按比例耗内力）未被引用【未启用】。
7. 巡捕 charge 中 `crimer_lv` 键名 bug 与调试乱码输出，为原码原样【未核实是否有意】。
8. 白无常对活人也执行送回流程（无 is_ghost 检查）【未核实是否有意】。
