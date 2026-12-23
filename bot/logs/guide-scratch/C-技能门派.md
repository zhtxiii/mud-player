# C. 技能、门派与师父 —— 事实清单（以代码为准）

- 依据：MUD-ES2/mudlib 源码逐文件阅读（2026-12），未运行任何 mudlib 程序，未登录角色。
- 路径约定：以下相对路径均以 `mudlib/` 为根。`SKILL_D(x)` = `/daemon/skill/ + x`（include/globals.h:37）；`CLASS_D(x)` = `/daemon/class/ + x`（globals.h:36）；`FORCE` = `/std/force`（globals.h:60）；`F_MASTER` = `/std/char/master.c`（globals.h:94）。
- 搜索方式（供复核）：`grep -rn "create_family" mudlib --include="*.c"`；`grep -rn "inherit SKILL_D\|inherit SSERVER\|inherit FORCE" mudlib --include="*.c"`；技能文件清单 = `ls daemon/skill/*.c`（70 个）；功能文件 = grep `exert_function_file|perform_action_file|cast_spell_file|conjure_magic_file|scribe_spell_file`；师父 NPC 加载点 = grep `CLASS_D(...)` 于 `d/**` 的 `"objects"` 映射。
- 游戏内技能中文名：`to_chinese()` 依赖 `CHINESE_D` 字典（adm/daemons/chinesed.c:84-88），其存档 `data/chinese.o` 在本库中不存在（data/ 下只有 login、user），**字典为空**；技能的中文名实际来自各技能文件内的提示语原文（繁体照录）。凡文件内没有名字提示的，标【未核实】。

---

## 1. 技能系统核心机制

### 1.1 数据结构（feature/skill.c）

| 项 | 规则 | 依据 |
|---|---|---|
| 原始等级 skills | `set_skill(skill,val)`；必须存在 SKILL_D 文件否则报错 | feature/skill.c:13-21 |
| 学习点 learned | 每次进步累加；升级时清零 | feature/skill.c:146-154 |
| 技能映射 skill_map | `map_skill(种类, 特殊技能)`；`enable` 写入 | feature/skill.c:38-54 |
| **有效等级** | `query_skill(s)` = 临时加值 `apply/s` + **基础原始值的一半** + **映射技能原始值全额**；`query_skill(s,1)` 为原始值 | feature/skill.c:63-78 |
| 死亡惩罚 | 所有技能 -1；若 learned 超过 (lvl+1)²/2 则只清 learned 不降级；清空映射 | feature/skill.c:85-109 |
| 升级条件 | learned > (原始等级+1)² → 等级+1、learned=0、提示「你的「X」进步了！」、调用 `skill_improved` | feature/skill.c:149-155 |
| **灵性惩罚** | 若正在学的技能门数 `sizeof(learned) > spi`，每次进步量除以 `(门数 - spi)`（学得比灵性多则进度变慢，无硬上限） | feature/skill.c:139-144 |
| 潜能 | 登录时 potential=99（adm/daemons/logind.c:345）；战斗命中失败等情形 `potential+1`（combatd.c:394-404），杀人得潜在（combatd.c:678-682, 714-719）；`learn`/`selflearn` 每次耗 1 点 `learned_points`，`learned_points >= potential` 时拒绝 | cmds/std/learn.c:87-89、cmds/std/selflearn.c:32-34 |

`skill_improved` 副作用（满 10 级且属性低于 等级/4 时 +2）：

| 技能 | 属性 | 依据 |
|---|---|---|
| unarmed 拳脚 | str 膂力+2（提示「你的膂力提高了」） | daemon/skill/unarmed.c:10-17 |
| force 内功 | con 体质+2 | daemon/skill/force.c:15-23 |
| literate 读书识字 | int 悟性+2 | daemon/skill/literate.c:9-16 |
| music 音律 | spi 灵性+2 | daemon/skill/music.c:11-19 |
| stormdance 七宝天岚舞 | per 容貌+2 | daemon/skill/stormdance.c:55-64 |
| six-chaos-sword | 每级 bellicosity+100，逢 10 级 +1000（「一股恶气冲上心头」） | daemon/skill/six-chaos-sword.c:88-96 |
| nine-moon | 每级 bellicosity+200，逢 10 级 +2000 | daemon/skill/nine-moon.c:100-109 |
| tao-mystery | 每级 bellicosity+100（无提示） | daemon/skill/tao-mystery.c:15-18 |

### 1.2 指令路由（指令 → 函数 → 文件）

| 指令 | 语法 | 路由 | 关键条件 | 依据 |
|---|---|---|---|---|
| enable | `enable <种类> <技能名>|none`；`enable ?` 列种类；无参数列当前 | 写 skill_map，`reset_action()` | 种类必须在 valid_types；`SKILL_D(技能)->valid_enable(种类)` 必须为真；改 magic/force/spells 分别清 atman/force/mana 从头再练（「灵力必须重新锻炼」等） | cmds/std/enable.c:7-22, 66-112 |
| exert | `exert <功能> [对象]` | 先查 `query_skill_mapped("force")` 的 `SKILL_D(内功)->exert_function_file(func)` → `文件->exert(me,target)`；**失败再回退基础 `force`**（`/d/force/`+func） | busy 中不可用；用特殊内功成功后 `improve_skill(特殊内功,1,weak)`（weak=只加 learned 不升级）；用基础 force 功能则 `improve_skill("force",1,0)`（可升级） | std/skill.c:61-79；cmds/std/exert.c:15-36 |
| perform | `perform [<种类>.]<招式> [对象]`；缺省种类=武器 `skill_type`，空手=unarmed | `SKILL_D(mapped)->perform_action_file(action)` → `文件->perform(me,target)`；失败回退基础技能文件 | busy 中不可用；成功 `improve_skill(...,1,1)` | std/skill.c:81-98；cmds/std/perform.c:19-40 |
| cast | `cast <咒文> [on 目标]` | `SKILL_D(mapped spells)->cast_spell_file(spell)`（空格转下划线）→ `文件->cast(me,target)` | 需先 enable spells；`no_magic` 房间禁用 | cmds/std/cast.c:14-35；std/skill.c:100-111 |
| conjure | `conjure <神通> [on 目标]` | `SKILL_D(mapped magic)->conjure_magic_file` → `文件->conjure` | 需先 enable magic | cmds/std/conjure.c:12-33；std/skill.c:113-124 |
| scribe | `scribe <符> on <物品> [for 对象]` | `SKILL_D(mapped spells)->scribe_spell_file` → `文件->scribe(me,ob,arg)`；另耗 kee 伤口 1、sen 30 | 需先 enable spells；sen≥30 | cmds/std/scribe.c:11-44；std/skill.c:126-135 |
| enforce | `enforce <点数>|none` | 设 `force_factor`（每击附内力点数） | 上限 `query_skill("force")/2`；需已 enable 内功 | cmds/std/enforce.c:13-23 |
| enchant | `enchant <灵力点数>` | 设 `mana_factor`（魔法武器导引灵力） | 上限 `atman/50+1` | cmds/std/enchant.c:9-18 |
| practice | `practice <种类>` | 对 enable 的映射技能：`valid_learn` + `practice_skill`（自扣资源）→ `improve_skill(技能, 基础/5+1, 基础<=特殊 ? weak : 0)`。**只有基础技能原始值 > 特殊技能原始值时练习才能升级（"青出于蓝"），否则只积累 learned** | 战斗中不可；特殊与基础都要 ≥1 级 | cmds/std/practice.c:13-38 |
| learn | `learn <技能> from <人>` | 见 §3.1 | 战斗中不可；师父技能须高于你 | cmds/std/learn.c:24-131 |
| study | `study <物品>` | 读物品 `"skill"` 映射；需 literate≥1 | 见 §2.8 | cmds/std/study.c:11-53 |
| selflearn | `selflearn <技能>` | 仅 dodge/force/sword/blade/staff/parry/unarmed 七种；原始 ≥40 级；耗 gin 300/int；经验门槛 level³/10 > combat_exp 则无获；`improve_skill(技能, random(int+level))`（可升级） | 潜能限制同 learn | cmds/std/selflearn.c:13-60 |
| exercise | `exercise [耗气量]` | 内力 `force += 耗气*(force原始+con)/300`；force 超 max_force×2 时涨 `max_force+1`，上限 `(force原始+有效force/5)*10` | 需先 enable 内功；sen、gin 均 ≥70% | cmds/std/exercise.c:13-63 |
| meditate | `meditate [耗神量]` | 法力 `mana += 耗神*(spells原始+int)/300`；max_mana 上限 `spells原始*10` | cmds/std/meditate.c:13-53 |
| respirate | `respirate [耗精量]` | 灵力 `atman += 耗精*(magic原始+spi)/300`；max_atman 上限 `magic原始*10` | cmds/std/respirate.c:13-53 |

enable 可用槽位（enable.c:7-22）：unarmed 拳脚、sword 剑法、blade 刀法、stick 棍法、staff 杖法、throwing 暗器、force 内功、parry 招架、dodge 轻功、magic 法术、spells 咒文、move 行动、array 阵法、whip 鞭法。注意：**stick（棍法）槽位存在但全库没有 stick 技能文件**；**iron-cloth（铁布衫）不在槽位表中**，导致 `jin-gang`（金刚不坏功，valid_enable 只接受 "iron-cloth"）无法被 enable（daemon/skill/jin-gang.c:5 与 enable.c:7-22 不匹配）。

战斗侧：`reset_action()` 用映射技能的 `query_action` 生成攻击描述（feature/attack.c:202-215）；force 生效条件 `force_factor>0 且 force>force_factor`，调 `SKILL_D(mapped force)->hit_ob`（adm/daemons/combatd.c:318-328）；战斗中 dodge/parry/attack_skill 的 improve 点见 combatd.c:261、301、390-404。

---

## 2. 技能总表（daemon/skill/ 共 70 个，逐个读过）

说明列：「槽位」= valid_enable 允许的 enable 种类（无此函数的技能不能被 enable 为特殊技能，但作为基础技能照常生效）；「练习」= practice_skill 资源消耗；「学」= valid_learn 条件。`inherit FORCE` 的技能是内功（/std/force 的 hit_ob 附内力伤害）。

### 2.1 基础技能（无任何函数，纯骨架）

| 文件 | id | 类别 | 依据 |
|---|---|---|---|
| axe.c | axe 斧法 | 兵刃 | 仅 `inherit SKILL` |
| blade.c | blade 刀法 | 兵刃 | 仅 `inherit SKILL` |
| dagger.c | dagger 匕首 | 兵刃 | 仅 `inherit SKILL` |
| dodge.c | dodge 轻功 | 轻功 | 另有 `query_dodge_msg`（dodge.c:7-19） |
| fork.c | fork 叉 | 兵刃 | 仅 `inherit SKILL` |
| hammer.c | hammer 锤 | 兵刃 | 仅 `inherit SKILL` |
| move.c | move 行动 | 轻功类槽位 | 仅 `inherit SKILL` |
| parry.c | parry 招架 | 防御 | `query_parry_msg`（parry.c:7-23） |
| perception.c | perception 听风辨器之术 | 知识/辅助 | 仅 `inherit SKILL`；名字线索 doc/skill/perception |
| staff.c | staff 杖法 | 兵刃 | 仅 `inherit SKILL` |
| stealing.c | stealing 偷窃 | 其他 | 仅 `inherit SKILL`；NPC 飞贼(u/cloud/npc/thief.c)有 40 级 |
| sword.c | sword 剑法 | 兵刃 | 仅 `inherit SKILL` |
| throwing.c | throwing 暗器 | 兵刃 | 仅 `inherit SKILL` |
| unarmed.c | unarmed 拳脚 | 拳脚 | `skill_improved` 加 str（unarmed.c:10-17） |
| whip.c | whip 鞭法 | 兵刃 | 仅 `inherit SKILL` |

### 2.2 通用法术/内功骨架与知识技能

| 文件 | id | 中文名(代码出处) | type | 学/练 | 特殊 | 依据 |
|---|---|---|---|---|---|---|
| force.c | force 内功 | 内功 | martial | 无限制 | `exert_function_file`→`/d/force/`+func（recover/refresh/regenerate）；满10级 con+2 | force.c:8-23 |
| magic.c | magic 法术 | 法术 | **knowledge** | — | 是灵力(respirate)与 conjure 的基础槽 | magic.c:5-7 |
| spells.c | spells 咒文 | 咒文 | **knowledge** | — | meditate 基础槽、cast/scribe 槽 | spells.c:5-8 |
| literate.c | literate 读书识字 | 读书识字 | knowledge | — | 满十级 int+2；study 的前置与效率 | literate.c:7-16 |
| chanting.c | chanting 诵经 | 【未核实】(文件无名字提示) | knowledge | — | 山烟寺/日陀罗系 NPC 有 | chanting.c:4-6 |
| buddhism.c | buddhism 大乘佛法 | 大乘佛法 | knowledge | bellicosity>100 拒：「你的杀气太重，无法修炼大乘佛法」 | lotusforce/essencemagic 的前置 | buddhism.c:12-18 |
| taoism.c | taoism 天师正道 | 天师正道 | knowledge | 同上（「无法修炼天师正道」）；practice 恒拒「法术类技能必须用学的或是从实战中获取经验」 | necromancy 前置 | taoism.c:12-24 |
| tao-mystery.c | tao-mystery 小天魔道 | 小天魔道 | knowledge | practice 恒拒 | 每级 bellicosity+100；magic-array 前置 | tao-mystery.c:11-18 |
| music.c | music 音律 | 音律之学 | knowledge | — | 满十级 spi+2；mysterrier 前置 | music.c:6-19 |
| instruments.c | instruments 乐器 | 【未核实】 | knowledge | — | 仅骆云舟有 70 级 | instruments.c:4-6 |
| iron-cloth.c | iron-cloth 铁布衫 | 铁布衫 | martial | — | absorb_msg 硬功文案；`learn_bonus()=10` 等；**不在 enable 槽位表** | iron-cloth.c:15-30 |

### 2.3 门派武功（martial 特殊技能）

「胜/负」列格式：练习消耗。所有刀剑杖鞭类练习都要求手持对应武器。

| 文件 | id | 中文名(出处) | 槽位 | 学(valid_learn) | 练习(practice_skill) | 特殊功能 | 依据 |
|---|---|---|---|---|---|---|---|
| bloodystrike.c | bloodystrike | 密宗大手印 | unarmed | 必须空手 | kee 30 + 内力 5 | 6 招 action；learn_bonus=50 | bloodystrike.c:39-66,68-69,83-88 |
| celestrike.c | celestrike | 天邪神掌 | unarmed | 空手；**celestial≥20**；max_force≥100 | kee 30 + 内力 5 | 7 招 action | celestrike.c:48-60,62-78 |
| chaos-steps.c | chaos-steps | 倒乱七星步 | dodge+move | max_force≥50 | kee 30 + 内力 3 | dodge_msg | chaos-steps.c:24-44 |
| fall-steps.c | fall-steps | 秋风步 | dodge+move | max_force≥50 | kee 30 + 内力 3 | effective_level=15 等（未被引擎调用，见下注） | fall-steps.c:27-46 |
| linbo-steps.c | linbo-steps | 凌波微步 | dodge+move | **literate≥60**（「文学素养不够」） | gin 10 + sen 10，**内力 +3**（不耗反赚） | linbo-steps.c:26-46 |
| notraces.c | notraces | 踏雪无痕 | dodge+move | max_force≥50 | kee 30 + 内力 3 | notraces.c:20-40 |
| pyrobat-steps.c | pyrobat-steps | 火蝠身法 | dodge+move | 无 | kee 30 | pyrobat-steps.c:35-46 |
| mysterrier.c | mysterrier | 步玄七诀 | dodge+move | **必须 enable 步玄心法(mystforce)**；music ≥ mysterrier/2 | kee 20 + sen 20 | perform→CLASS_D("scholar")/mysterrier/：hasten（「玄羽乱舞」，kee70+真气70，2~7 连击，busy 3） | mysterrier.c:17-31,40-49; class/scholar/mysterrier/hasten.c |
| cloudstaff.c | cloudstaff | 【未核实】(文件名即 id；练习提示只说「杖法」；doc 无) | staff+parry | str + max_force/10 ≥ 50 | 需持杖；kee 60 | cloudstaff.c:35-63 |
| jingang-staff.c | jingang-staff | 【未核实】(文案与 cloudstaff.c 完全相同) | staff+parry | 同上 | 同上 | jingang-staff.c 全文 |
| liuh-ken.c | liuh-ken | 柳家拳法 | unarmed | 空手 | kee 30 | liuh-ken.c:24-42 |
| meihua-shou.c | meihua-shou | 一剪梅花手 | unarmed | 空手 | kee 30 | meihua-shou.c:41-56 |
| spicyclaw.c | spicyclaw | 油流麻香手 | unarmed | 空手；max_force≥80 | kee 25 + 内力 3 | hit_ob：damage_bonus≥100 时按对手 str 判定碎骨额外伤 | spicyclaw.c:44-70,72-88 |
| ts-fist.c | ts-fist | 天山折梅手 | unarmed | 空手；max_force≥80 | kee 25 + 内力 3 | hit_ob 类似，5 种文案 | ts-fist.c:60-88 |
| tenderzhi.c | tenderzhi | 柔虹指 | unarmed | **仅女性**；空手 | sen 30 + 内力 10 | action 用「右手食指/左手中指」当 weapon | tenderzhi.c:33-60 |
| deisword.c | deisword | 蝶恋花剑法 | sword+parry | max_force≥50；持剑 | kee 30 + 内力 3 | perform→CLASS_D("legend")/deisword/ —— **该目录不存在**（见 §2.5）；effective_level=13 等 | deisword.c:36-51,54-57 |
| fonxansword.c | fonxansword | 封山剑法 | sword+parry | max_force≥50；**必须 enable 封山派内功(fonxanforce)**；持剑 | kee 30 + 内力 3 | perform→class/swordsman/fonxansword/：counterattack「封」字诀(定身 busy)、fakefault「缺」字诀(卖破绽反击)、swordjab「逐」字诀(连击+自损 eff_kee10) | fonxansword.c:34-52; fonxansword/*.c |
| mystsword.c | mystsword | 小步玄剑 | sword+parry | **mystforce≥30**；max_force≥100；持剑 | kee 30 + 内力 5 | 无 perform 目录 | mystsword.c:38-68 |
| six-chaos-sword.c | six-chaos-sword | 六阴追魂剑 | sword+parry | max_force≥100；持剑 | kee 30 + 内力 3 | 每级加杀气（见 §1.1）；无 perform | six-chaos-sword.c:63-97 |
| nine-moon.c | nine-moon | 九阴赤炼剑法 | sword+parry | **仅女性**；max_force≥50；**必须 enable "nine-moon-force" —— 该技能文件不存在**；持剑 | kee 30 + 内力 5 | perform→CLASS_D("ninemoon")/ninemoonsword/ —— **目录不存在** | nine-moon.c:46-72,96-106 |
| scratching.c | scratching | 天师剑法 | sword+parry | max_force≥80 | 持剑；kee 30 + 内力 5 | scratching.c:41-73 |
| snowshade-sword.c | snowshade-sword | 雪影剑法 | sword+parry | max_force≥50；**必须 enable 天山雪影心法(snowshade-force)**；持剑 | kee 30 + 内力 3 | snowshade-sword.c:35-60 |
| snowwhip.c | snowwhip | 寒雪鞭法 | whip | max_force≥150；持鞭 | kee 30 + 内力 5 | snowwhip.c:39-63 |
| shortsong-blade.c | shortsong-blade | 【未核实】(招式为《短歌行》诗句；练习提示只说「刀法」) | blade+parry | 无 | 持刀；kee 40 | shortsong-blade.c:26-40 |
| spring-blade.c | spring-blade | 【未核实】(练习提示只说「刀法」；NPC 文件称「春风快意刀」见 d/city/npc/chen.c:23) | blade+parry | 无 | 持刀；kee 40 | spring-blade.c:32-46 |
| stormdance.c | stormdance | 七宝天岚舞 | dodge | **仅女性**；spi≥20 | sen 30 | 满十级 per+2 | stormdance.c:19-41,55-64 |
| spider-array.c | spider-array | 灵蛛剑阵 | array | 无 valid_learn | 无练习 | `form_array`：`enable array spider-array` 后由队长组队 8 人成阵（人数≠8 拒：「灵蛛剑阵共需八人」） | spider-array.c:5-14 |

内功（`inherit FORCE`）：

| 文件 | id | 中文名(出处) | 学 | 练习 | exert 目录 | 特殊 | 依据 |
|---|---|---|---|---|---|---|---|
| celestial.c | celestial | 天邪神功 | **bellicosity ≥ celestial×50**（「你的杀气不够」） | 恒拒「只能用学的，或是从运用(exert)中增加熟练度」 | CLASS_D("fighter")/celestial/：powerup(内力100，攻/防+skill/3 持续 skill 秒，busy3)、powerfade(内力100+sen100，压杀气100+skill/3，战斗中或昏迷)、roar「天邪虎啸」(内力150+kee10，busy5，全场按 cps 判定伤 sen) | 满十级 cps+2 | celestial.c:8-32; class/fighter/celestial/*.c |
| bolomiduo.c | bolomiduo | 婆萝蜜多心经(练习提示) | 无 | 恒拒 | CLASS_D("lama")/polomiduo/ —— **目录不存在**（daemon/class/lama/ 只有 master.c） | effective_level=15 等 | bolomiduo.c:5-19 |
| fonxanforce.c | fonxanforce | 封山派内功(练习提示) | 无 | 恒拒 | CLASS_D("swordsman")/fonxanforce/：heal(需真气≥max+50，非战斗，回复 kee) | — | fonxanforce.c:5-19 |
| iceforce.c | iceforce | 意寒功(练习提示；doc/skill/iceforce 称「意寒神功」) | 无 | 恒拒 | CLASS_D("dancer")/iceforce/：chillgaze「意寒睨」(内力50+sen20，busy4，战斗中伤 gin) | 自带 hit_ob：命中有概率冻伤 `iceshock` | iceforce.c:5-19,21-35 |
| gouyee.c | gouyee | 谷衣心法(掌门 inquiry) | **max_mana ≥ gouyee×5**（「你的魔力不够」） | 恒拒 | CLASS_D("taoist")/gouyee/：concentrate「灵神诀」(内力30+sen10→法力+10+force/5)、heal(真气50疗伤) | — | gouyee.c:5-17; class/taoist/gouyee/*.c |
| juechen-force.c | juechen-force | 绝尘心法(练习提示) | 无 | 恒拒 | **无 exert 目录**（仅基础 /d/force 功能可用） | — | juechen-force.c:5-16 |
| lotusforce.c | lotusforce | 莲华心法 | **buddhism ≥ lotusforce** | 恒拒 | CLASS_D("bonze")/lotusforce/：heal(真气50)、lifeheal(真气150 替他人疗伤) | — | lotusforce.c:5-21 |
| mystforce.c | mystforce | 步玄心法(练习提示) | 无 | 恒拒 | exert_function_file **整段被注释掉** | — | mystforce.c:5-14 |
| qidaoforce.c | qidaoforce | 棋道(练习提示) | 无 | 恒拒 | CLASS_D("scholar")/qidaoforce/ —— **目录不存在**；effective_level=30 等 | — | qidaoforce.c:5-20 |
| serpentforce.c | serpentforce | 伏蛟功(练习提示) | 无 | **只能在有水的地方练**（`resource/water`），kee30+内力10 | CLASS_D("beggar")/serpentforce/ —— **目录不存在** | — | serpentforce.c:5-26 |
| snowshade-force.c | snowshade-force | 天山雪影心法(练习提示) | 无 | 恒拒 | 无 exert 目录 | — | snowshade-force.c:5-14 |
| wu-shun.c | wu-shun | 小无相功(文件注释) | **literate 有效值 ≥ wu-shun**（「文学素养不够」） | 恒拒 | exert_function_file 注释掉（指向不存在的 xiaoyao 目录） | — | wu-shun.c:6-20 |
| jin-gang.c | jin-gang | 金刚不坏功(练习提示) | 无 | 恒拒「金刚不坏功只能用学的」 | — | valid_enable 只认 **"iron-cloth"**，但该槽位不在 enable 表中 → **实际无法 enable**；absorb/bounce_ratio 等未被引擎调用 | jin-gang.c:4-14 |

法术系（cast/conjure/scribe 载体）：

| 文件 | id | 中文名 | type | enable 槽 | 学 | 功能文件 | 依据 |
|---|---|---|---|---|---|---|---|
| essencemagic.c | essencemagic | 八识神通(valid_learn 提示) | knowledge | magic | **buddhism≥10 且 buddhism>essencemagic** | conjure：drift_sense「游识神通」(灵力75+精30，传送到玩家身边)、heart_sense「心识神通」(灵力50+神30，救人 revive)、void_sense「空识神通」(灵力50+精50，潜能±) | essencemagic.c:6-14; class/bonze/essencemagic/*.c |
| necromancy.c | necromancy | 茅山道术(practice 提示) | knowledge | spells | **taoism ≥ necromancy/2** | cast：animate(驱尸50法力)、drainerbolt(紫电25法力/神20，吸血回复)、feeblebolt(25/10 伤神)、netherbolt(25/10 伤气)、invocation(召唤100法力/神60)；scribe：haunt「僵尸追魂符」(20法力)、earth-warp「阴界传送符」(90法力，把自己丢进 DEATH_ROOM 并 drop all) | necromancy.c:8-28; class/taoist/necromancy/*.c |
| magic-array.c | magic-array | 奇门遁甲之术(valid_learn 提示) | knowledge | spells | **tao-mystery > magic-array** | cast：dun(遁术：对己80法力/神30 逃往 /d/snow/temple；对敌200法力/神80 定身)、saveme(100法力/神60 召天将) | magic-array.c:6-19; class/juechen/magic-array/*.c |

知识类 practice 说明：taoism/tao-mystery/magic-array 的 practice_skill 一律返回「法术类技能必须用学的或是从实战中获取经验。」（taoism.c:16-19 等）。

其他知识：yirong.c — id `yirong`（易容，type knowledge），valid_enable 只认 **"move"**，perform 指向 `/daemon/class/nomad/yirong/yirong`（`perform yirong.<arg>`；按 target 化装，随机>35 成功，2 秒后还原）。**全库没有任何 NPC/玩家途径 set_skill("yirong")** → 学不到。yirong.c:6-12,15-32; class/nomad/yirong/yirong.c。

### 2.5 死技能 / 断链汇总（代码事实）

| 技能 | 问题 | 依据 |
|---|---|---|
| nine-moon 九阴赤炼剑法 | valid_learn 要求 enable 的 `nine-moon-force` 不存在；perform 目录 `CLASS_D("ninemoon")` 不存在；无人教授 | nine-moon.c:56,98-100 |
| deisword 蝶恋花剑法 | perform 目录 `CLASS_D("legend")` 不存在；无人教授 | deisword.c:54-56 |
| bolomiduo 婆萝蜜多心经 | exert 目录 `CLASS_D("lama")/polomiduo/` 不存在；无人教授 | bolomiduo.c:15-17 |
| jin-gang 金刚不坏功 | 槽位 "iron-cloth" 不在 enable.c:7-22 的表里，无法启用；无人教授 | jin-gang.c:5 |
| yirong 易容 | 全库无人会，学不到 | grep `set_skill("yirong"` 无结果 |
| qidaoforce / serpentforce / mystforce / wu-shun / juechen-force / snowshade-force | 无各自 exert 目录或被注释 → 只能用 /d/force 的 recover/refresh/regenerate 三个基础功能 | 对应文件 exert_function_file |
| 老墨经「域摩经」(d/oldpine) | study 目标技能 `phantomforce` 无技能文件 → study 必失败 | d/oldpine/obj/book.c:19-24; grep `daemon/skill/phantomforce` 无 |
| steal/dagger/axe/fork/hammer | 无人教授（只有少数 NPC 自带 dagger/axe/fork/hammer） | grep 统计 |
| `effective_level()/learn_bonus()/practice_bonus()/black_white_ness()/bounce_ratio()` | 多个技能文件定义了这些函数，但 **cmds/feature/adm/std 全目录 grep 无任何调用** → 本版本不起作用（遗留代码） | grep 输出为空 |

### 2.6 d/skill/ 与 d/force/

- `d/skill/*.c`（34 个）是 daemon/skill 的**旧副本**（剑、force、literate 等 23 个文件内容有差异），**没有任何代码引用 d/skill 作为技能库**（SKILL_D 只指向 /daemon/skill）；只有 4 个子目录被旧 exert 逻辑引用之外，实际 exert 目录用的是 `d/force/`（recover、refresh、regenerate）与 `d/skill/{celestial,gouyee,necromancy}` —— 但注意：**celestial 的 exert 实际指向 CLASS_D("fighter")/celestial/，gouyee 指向 CLASS_D("taoist")/gouyee/，necromancy 指向 CLASS_D("taoist")/necromancy/**，d/skill 下的同名目录在本版本**不被引用**（d/skill/celestial/powerup.c 与 class/fighter/celestial/powerup.c 数值不同：前者加 attack/dodge/damage 各 skill/2，后者只加 attack/dodge skill/3——**实际生效的是后者**）。
- /d/force/ 三个基础 exert：recover（内力20→气，回复量 force/3+10）、refresh（内力20→神）、regenerate（内力20→精）；战斗中使用 busy 1（d/force/recover.c:8-31 等）。这呼应 exert 命令的“基础 force 回退”。

### 2.7 study 秘籍一览（物品内 "skill" 映射）

| 物品 | 技能 | exp 要求 | max_skill | 位置/来源 | 文件 |
|---|---|---|---|---|---|
| 「白杨经」 | magic | 0 | 20 | 乔阴县 | d/choyin/obj/magic_book.c 等 |
| 魔法入门 | magic | 100 | 20 | 茅山观/u/cloud | d/temple/obj/magic_book.c |
| 符咒简介 | spells | 100 | 20 | 茅山观/u/cloud | d/temple/obj/spells_book.c |
| 从寿衣撕下的布条 | spells | 0 | 40 | 乔阴县 | d/choyin/obj/cloth_piece.c |
| 旧书 | force | 0 | 10 | 通用/雪山 | obj/old_book.c、d/snow/obj/old_book.c |
| 玉佩 | force | 100 | 40 | 绝尘派石室 | d/green/obj/jade.c |
| 残破刀谱 | blade | 1000 | 40 | 雪山 | d/snow/obj/blade_book.c |
| 残破剑谱 | sword | 1000 | 40 | u/cloud | u/cloud/obj/sword_book.c |
| 古剑 | sword | 2500 | 50 | 峡谷 | d/canyon/npc/obj/old_sword.c |
| 过招要旨 | parry | 2000 | 60 | 老松镇/村/春牛镇 | d/chuenyu/npc/obj/parrybook.c 等 |
| 悟疾风劲竹书 | parry | 20000 | 50 | 峡谷竹林 | d/canyon/npc/obj/parry_book.c |
| 舞曲谱 | music / stormdance | 5000 | 60 / 10 | 晚月庄 | d/latemoon/obj/book.c、d/latemoon/npc/obj/book.c |
| 丝罗巾 | move | 5000 / 3 | 50 / 40 | 晚月庄 | d/latemoon/obj/hankie.c、dance_book.c |
| 寒雪鞭法(书) | snowwhip | 1000 | 20 | 晚月庄 | d/latemoon/room/npc/obj/whip_book.c |
| 柳家拳法要旨 | liuh-ken | 0 | — | obj/example（示例目录） | obj/example/book.c |
| 域摩经 | phantomforce（不存在） | 1000000 | 40 | 老松镇 | d/oldpine/obj/book.c |
| 说文解字 | literate | 0 | 30 | u/cloud | u/cloud/obj/literate_book.c |
| 书/书1（随机名） | literate / dodge / unarmed | 0-100 | 50/80/80 | 乔阴县 NPC | d/choyin/npc/obj/book*.c |

study 消耗公式：`sen 消耗 = sen_cost + sen_cost*(difficulty-int)/20`，每次 `improve_skill(literate/5+1)`；combat_exp < exp_required 或技能 > max_skill 无效（cmds/std/study.c:31-52）。

---

## 3. 门派与师父

### 3.1 师徒机制

| 环节 | 规则 | 依据 |
|---|---|---|
| 建立门派 | NPC 用 `create_family(门派名, 代数, 头衔)`，privs=-1（全权） | feature/apprentice.c:37-50 |
| 拜师 | `apprentice <对象>`：对方须有 "family"；NPC 侧回应 `attempt_apprentice`；双向 pending 后行礼 | cmds/std/apprentice.c:26-86 |
| 收徒 | `recruit <对象>`（玩家收徒要求：本人 title==「普通百姓」且 combat_exp≥20000 且 age≥18；且必须有 family 映射，普通玩家通常没有 → 玩家互收实际上两条互相矛盾，近乎不可用） | cmds/std/recruit.c:30-34; feature/apprentice.c:56-57 |
| 入门身份 | `recruit_apprentice` 设 generation=师父代数+1、title=「<门派名>第X代弟子」 | feature/apprentice.c:52-68（头衔拼接 27-33） |
| 判定嫡传 | learn 时 `is_appr_of`：master_id 相符 **且 generation = 师父 generation+1**，否则拒绝（「看起来要杀死$N」） | cmds/std/learn.c:134-145 |
| 谁能教你 | ①你的师父；②同门派(privs=-1)的 create_family NPC；③`recognize_apprentice` 认可你的人；④配偶(持婚约) | cmds/std/learn.c:53-64 |
| **非嫡传上限** | F_MASTER 师父对同门非嫡传弟子：`师父技能 ≤ 你的技能×3` 时拒教（「我只能教你这些粗浅的本门功夫」） | std/char/master.c:21-31 |
| learn 消耗 | gin = 150/师int + 150/己int（首学新技能 ×2，且技能以 0 级起）；师父耗 sen=gin/5+1（**仅玩家师父真扣**）；武学经验门槛：martial 类且 `己技能³/10 > combat_exp` 时学不进去；每次 `improve_skill(技能, random(int + combat_exp/(1000+combat_exp/1000)))` | cmds/std/learn.c:80-129 |
| 逐出（expell） | privs=-1 的同门长辈或直系师父可执行；后果：**删除 family 与 title、score=0、全部技能减半** | cmds/std/expell.c:25-47 |
| 叛师（拜别家） | 拜入不同 family：message「决定背叛师门」、**score=0、betrayer+1**；**技能不减半** | cmds/std/apprentice.c:45-56; cmds/std/recruit.c:55-62 |
| **叛师后续限制** | F_MASTER 师父教叛徒时：只能教到 `师父该技能 - betrayer×20` 级（提示「神色间似乎对$n不是十分信任」） | std/char/master.c:8-19 |
| 玩家自创门派 | 仅巫师用 obj/token.c（seal/assign/modify）建门派、任命掌门 | obj/token.c:100-160 |

### 3.2 门派总表

「可拜师」= NPC 文件被房间加载且有 attempt_apprentice/recruit 途径。「未加载」= NPC 文件存在但没有任何房间的 objects 引用（grep `CLASS_D(...)`/路径无果）。

| 门派 | 职业 class | 掌门 | 所在(房间文件/房名) | 可拜师？ | 入门条件 | 入门后 class |
|---|---|---|---|---|---|---|
| 天邪派 | fighter | 萧辟尘「小天邪」(master fighter) | d/waterfog/guildhall.c「水烟阁正厅」 | ✔ 发誓 | `apprentice 萧辟尘` → 须再输入 `swear 守门规`（**逐字匹配**，其他誓言被斥「你发的是什麽鬼誓」）；另同厅 於兰天武（15 代传功使）`accept test` 接三招不死即收 | fighter（萧）；champion 未改 class |
| 山烟寺 | bonze | 玄智和尚「住持」(master bonze) | d/sanyen/temple.c「大雄宝殿」 | ✔ 剃度 | 先 ask 玄智 about 剃度/出家（仅男性；女拒「请□到尼庵去剃度吧」）→ `kneel` 剃度改名（法名前缀 空明圆净虚悟方渡慧法 随机）并 class=bonze → 再 apprentice，方收徒 | bonze |
| 晚月庄 | dancer | 蓝止萍「回音仙子」(master dancer) | d/latemoon/latemoon1.c「晚月庄大厅」 | ✔ 仅女性 | 性别=女性，其余无硬门槛（per>25 且 age<20 只多一句暧昧台词）；每日「已收十个弟子」上限（见 3.3 注：计数有 typo 实不生效） | dancer |
| 封山剑派 | swordsman | 柳淳风「风雨双侠」(master swordsman) | d/snow/schoolhall.c「淳风武馆大厅」 | ✔ | `query_cor()≥20 且 query_cps()≥20`（cor=cor+杀气/50，cps=cps+运内力/2，feature/attribute.c:11-14,29-32；提示「学剑之人必须胆大心细」） | swordsman |
| 花紫会 | beggar | 陆得财「黑水伏蛟」(beggarhead) | d/choyin/n_street1.c「福林大街」（chat 随机游走） | ✔ 身无分文 | `me->can_afford(100)` 为真即拒（「我们花紫会只收化子」）——须买不起 100 文钱 | beggar |
| 茅山派 | taoist | 林忌「六指真人」(master taolord) | d/temple/temple1.c「灵心观大殿」 | ✔ 仅男性 | 「贫道是出家人，不便收女徒」；「每日三个弟子」上限（同 typo 实不生效） | taoist |
| 绝尘派 | taoist | 绝尘子「祖师」(master outer) | d/green/cavehall.c「石室大厅」 | ✔ | ①title 必须「普通百姓」，否则 **chat 宣告叛师并杀之**；②spi≥24（「入我派者，需有慧根」）；③combat_exp≥100000（「似乎尚缺江湖历练」） | taoist |
| 步玄派 | scholar | 骆云舟「掌门人」(master scholar) | d/choyin/entrance.c「曼雩台2」 | ✘（任务断链） | 须 marks/桃林（走出桃林迷宫所得）；无此标记则被指「先走一趟东边的桃林」并记 marks/书生=1。**但 loaded 版本曼雩台2 的 east 出口被注释掉**（d/choyin/entrance.c:20 `/* "east" : __DIR__"taolin",*/`），桃林（d/choyin/taolin.c）不可达 → **本版本实际无法拜入**（除非存档已带 marks/桃林） | scholar |
| 振远镖局 | guardman | 陈天星「刀拳双绝」(master chen) | d/city/biaoju.c「振远总局」 | ✔（两条路） | ①直接拜 u/cloud/npc/b_header.c 陈剑秋「霹雳刀」（u/cloud/biaoju.c 加载）：`query_cor()≥25`；②给陈剑秋「忘忧草」（d/choyin/obj/grass.c，须已入镖局）得「信」(letter) → 交给陈天星收徒，title=「振远镖局第一代弟子」 | guardman |
| 逍遥派 | fighter（!） | 逍遥子「笑红尘」(master happyman) | **未加载**（无任何房间引用 class/ninja/master） | ✘ | （代码里：per≥25、literate≥50、title 普通百姓否则杀；但这些内容不可达） | fighter |
| 日陀罗寺 | lama | 龙若法王 (master lama) | **未加载** | ✘ | attempt/收徒整段被注释（lama/master.c:70-155 在 `/* */` 内）；技能 bolomiduo 的 exert 目录也缺失 | — |
| 鬼笠馆浪人 | — | 早川直义 (master ronin) | **未加载** | ✘ | attempt_apprentice 整段被注释（ronin/master.c:55-76） | — |
| 月牙神教 | — | 金□ (mastress assassin) | **未加载** | ✘ | attempt_apprentice 整段被注释（assassin/master.c:54-76） | — |
| 东方神教 | — | 安妮儿(教主，latemoon/room/npc/annihi.c，加载于 latemoon/room/westroom.c「西厢房」)、朱鸿雪(教主，u/cloud/npc/god.c，加载于 u/cloud/god2.c「场院前厅」) | 已加载 | ✘ | 二人均无 F_MASTER/attempt_apprentice/recruit 途径 → **无入门途径**，其武功只可远观 | — |
| （天山派） | — | 梦玉楼（latemoon/room/npc/tguest.c， guest2.c 加载） | 已加载 | ✘ | 无入门途径（孤客 NPC） | — |
| （nomad） | — | daemon/class/nomad/ 只有 yirong 功能文件，无师父 | — | ✘ | — | — |

### 3.3 各门派师父与所教技能（set_skill 原值照录）

**天邪派（水烟阁）**
- 萧辟尘（16 代「弟子」，天邪派掌门）：unarmed100、sword60、blade40、throwing40、force100、parry60、dodge60、literate60、perception80、六阴追魂剑80、天邪神功100、天邪神掌100、七宝天岚舞50、火蝠身法50（daemon/class/fighter/master.c:38-52）
- 於兰天武「大天邪」（15 代「弟子」，传功使，daemon/class/fighter/champion.c）：force100、unarmed100、sword80、blade80、parry100、dodge80、throwing50、celestial100、celestrike100、spring-blade80、pyrobat-steps90；拜师=`accept test` 接他三招（champion.c:81-118）。同文件副本 d/latemoon/room/npc/aaa.c（同一 NPC 复制版，未加载）。
- 潘军禅「书剑侠」（执法使，fighter/executioner.c）：**无 F_MASTER，不收徒**（celestial100/celestrike100/six-chaos-sword100/pyrobat-steps100）。
- 同派可学的 create_family NPC：仅上述三人（d/waterfog/npc/ 的 elder5-7/guard/watcher/elite_guard 均**无 create_family**，学不了）。

**山烟寺**
- 玄智和尚：staff100、unarmed80、force100、dodge30、literate60、chanting100、parry50、magic100、云梯杖法(cloudstaff)100、莲华心法(lotusforce)100、大乘佛法(buddhism)100、八识神通(essencemagic)100（daemon/class/bonze/master.c:45-62）。收徒上限 10 人/次+typo bug（见下）。d/sanyen/npc/ 的和尚们（独眼头陀 monk.c lotusforce90、跛僧人 cripple.c、小沙弥等）**均无 create_family**，不能学。

**晚月庄**（蓝止萍 + 众多同门 create_family NPC，均可向同门学）
- 蓝止萍：unarmed40、sword70、throwing100、force30、parry70、dodge100、literate100、perception100、whip100、七宝天岚舞100、柔虹指100、意寒功(iceforce)100、寒雪鞭法90（daemon/class/dancer/master.c:51-64）。战斗技能含 use_poison（玫瑰毒 rose_poison，dancer/master.c:122-135）与 chillgaze。
- 同门（创建 family 者）：瑷伦「开山祖师」gen0（room/npc/elon.c，东厢房；accept test 三鞭、仅女、exp≥10万、title 非普通百姓即杀；徒儿 title 设「晚月庄第一代弟子」）：unarmed150、dodge150、sword120、force150、parry120、whip150、iceforce130、throwing150、stormdance130、tenderzhi130、snowwhip130；蓝筱薇 gen2（miroom2.c）、昭蓉 gen2（latemoon2.c）、邢千慧 gen2（uproom3.c）、莫欣芳 gen2（uproom2.c）、曲馥琪 gen2（kitchen.c）、苗郁淑 gen3（lcenter.c）、金仪彤 gen3（bathroom.c）、蓝雨梅 gen3（latemoon3.c）、蓝小蝶 gen3（**未加载**）、袭人 gen4（park/pavilion1.c）、惜春/圆春 gen4（room4.c/lcenter.c）、美珊 gen4（park/moon4.c）、芳绫 gen5（latemoon6.c）、无名老妇 gen1「前辈」（lstudio.c：stormdance70/tenderzhi70/snowwhip60/dodge70）。凤姐/娟姐/颜慧如（fong/jane/sell/sell1.c）**未加载**。
- 注：「apprentice_available」计数 bug——attempt 检查 `apprentice_available`，扣减却写 `add("apprentice_availavble", -1)`（拼写 availavble），计数永不减少 → **每日限额实际不生效**（bonze/master.c:18,116,141；dancer/master.c:24,91,119；taoist/taolord.c:46,86,110 同病；蓝止萍另在 reset() 里直接置回 10）。

**封山剑派**
- 柳淳风：unarmed40、parry120、dodge80、sword150、force40、literate60、封山派内功60、封山剑法150、柳家拳法60、倒乱七星步100、灵蛛剑阵85（daemon/class/swordsman/master.c:38-49）。
- 同门：逄义（d/snow/npc/mercenary.c，封山剑派 13 代：fonxansword80/fonxanforce80/liuh-ken80/chaos-steps70 等；可雇为佣兵 employment 一天百两）；柳绘心（d/snow/npc/girl.c，**family_name=「封山剑派北宗」**——与本派不同名，按 learn.c 规则**互不能教**）；李火狮拳法教练（d/snow/npc/fist_trainer.c，recognize_apprentice 只认「封山剑派」：liuh-ken20/unarmed30）；教书先生魏无极（d/snow/npc/teacher.c、teacher1.c：**付 500 文学费**（accept_object，`ob->value()>=500`）记 marks/魏无极 后认你为徒，教 literate60）。

**花紫会**
- 陆得财：unarmed80、staff90、blade70、throwing60、force100、parry60、dodge100、perception80、stealing40、油流麻香手100、伏蛟功100（daemon/class/beggar/master.c:48-62）。伏蛟功的 exert 目录缺失（§2.5）。

**茅山派**
- 林忌：literate70、magic40、force30、spells100、天师剑法(scratching)100、unarmed30、sword40、parry40、dodge40、谷衣心法60、天师正道100、茅山道术100（daemon/class/taoist/taolord.c:57-71）。draw talisman（scribe 僵尸追魂符/阴界传送符）为本派独门。
- 同门：僵尸侍者 trainer（d/temple/npc/trainer.c，6 代：unarmed100、sword100、parry80、dodge80、spells60、magic60、force50、gouyee60、taoism60、necromancy60、scratching20）、僵尸护法 tfighter（d/temple/npc/tfighter.c，6 代：sword100、parry100、dodge100、unarmed50、spells60、gouyee60、taoism70、necromancy60、literate50）。二人均在灵心观大殿加载。

**绝尘派**
- 绝尘子：force120、dodge100、parry120、unarmed80、sword100、staff100、literate120、小天魔道120、perception100、magic150、spells150、绝尘心法120、奇门遁甲120、金刚杖法(jingang-staff)100（daemon/class/juechen/master.c:42-56）。
- 另有 d/green/npc/master.c 龙若法王「法师」（绝尘派 gen0：magic-array100、jingang-staff120、wu-shun120、tao-mystery100 等）——**未加载**。

**步玄派**
- 骆云舟：dodge100、force80、instruments70、literate150、move100、music100、parry90、perception80、sword100、unarmed60、步玄七诀120、步玄心法100、小步玄剑100（daemon/class/scholar/master.c:39-51）。战斗里用 perform move.hasten。
- 紫衣童子（d/choyin/npc/lboy.c，platform.c 加载）：mysterrier150/dodge150——无 family、无 recognize_apprentice → **学不了**。

**振远镖局**
- 陈天星：force100、unarmed100、blade150、parry100、dodge80、celestial80、celestrike80、spring-blade150、pyrobat-steps70（d/city/npc/chen.c:48-57）。
- 陈剑秋（镖头，1 代，u/cloud/npc/b_header.c）：unarmed60、parry100、dodge60、blade100、force20、literate40、spring-blade120；cor≥25 可直接拜。趟子手（u/cloud/npc/bfighter.c，2 代「趟子手」，同 family）。
- 镖局门下学天邪系武功（celestial/celestrike）正是陈天星 inquiry 所说「那是我和於兰天武交换武功学的」。

**逍遥派／日陀罗寺／鬼笠馆浪人／月牙神教／东方神教／天山派**：见 §3.2 —— 掌门未加载或无收徒代码，当前不可加入；其 NPC（逍遥子 ninja/master.c、龙若法王 lama/master.c、早川直义 ronin/master.c、金□ assassin/master.c、朱鸿雪/安妮儿、梦玉楼）技能详见上列各文件。

### 3.4 不属于门派的授业 NPC（能真正学到东西的）

| NPC | id | 位置 | 教什么 | 条件 | 文件 |
|---|---|---|---|---|---|
| 魏无极（教书先生） | teacher / wey | 雪山（d/snow/npc/teacher.c 与 teacher1.c 两份） | literate 60 级 | 给他 ≥500 文价值的钱（accept_object），记 marks/魏无极 | teacher.c:31-77 |
| 李火狮（拳法教练） | trainer / lee | 淳风武馆（d/snow/npc/fist_trainer.c） | 柳家拳法 20、unarmed 30、dodge 30 | 仅「封山剑派」门下（recognize_apprentice） | fist_trainer.c:16-44 |
| 李师师（名妓） | girl | 怡红院（u/cloud/npc/girl.c） | literate 100 | 送她一件**非钱**的信物（accept_object 且 per≥25、男性）记 marks/李师师 | girl.c:39-66 |
| 紫衣童子 | boy | 乔阴县 platform（d/choyin/npc/lboy.c） | （mysterrier150/dodge150）| **学不了**：无 family、无 recognize_apprentice | lboy.c |
| 陈剑秋 | master guardman | u/cloud/biaoju.c | 见 §3.3 | cor≥25 | b_header.c:65-82 |

其余有 set_skill 的散 NPC（刘老农、瓜农、老板娘、黑你没商量、水烟阁武士、山烟僧人、尚书府护院/庾子建 等）**均无 family 与 recognize_apprentice，learn 一律被拒**（learn.c:53-64），只是自带技能的活基因库。

### 3.5 特殊职业能力（代码中的）

- dancer（晚月庄）：蓝止萍战斗中 `use_poison` 给对手 `apply_condition("rose_poison", 20)`（dancer/master.c:122-135）；玩家入门后 **无**任何代码赋予玩家用毒（grep `rose_poison` 仅此与 condition 文件）——「dancer 会用毒」只是该 NPC 的能力。
- bonze：剃度改名机制（bonze/master.c:91-112）；accept_fight 拒斗（僧人「不敢违反清规」）。
- 茅山派 taoist：scribe 画符（僵尸追魂符、阴界传送符，class/taoist/necromancy/{haunt,earth-warp}.c）。
- 天邪派：powerup/powerfade/roar（§2.3）。
- 山烟寺：conjure 三神通 + lifeheal 渡人。
- 振远镖局 guardman：无专属功能文件（class guardman 无目录）。
- nomad：只有 yirong 功能（无人可学）。

---

## 4. 游戏内帮助与代码不符清单

| # | 帮助怎么说 | 代码实际 | 依据 |
|---|---|---|---|
| 1 | `apprentice` 指令帮助：「你已经有了师父，又背叛师门投入别人门下，**所有技能会减半**，并且评价会降到零」（cmds/std/apprentice.c:98-99） | 叛师只 `score=0`、`betrayer+1`，**不减技能**；技能减半只在**被逐出(expell)**时发生 | apprentice.c:45-56; expell.c:38-47 |
| 2 | doc/help/force 列出通用内功功能 slowpoison / break / roar / transfer / heal / mobilize / depoison（doc/help/force） | 全库 grep 无这些 exert 文件；基础内功只有 recover/refresh/regenerate；roar 仅天邪神功、heal 仅封山/莲华/谷衣；transfer/mobilize/depoison/slowpoison/break **不存在** | d/force/、daemon/class/** 目录清单 |
| 3 | doc/help/skill：「当进步点数达到升级标准时**并不会提升等级**，只有经由研读或师父学习才能提升等级」 | practice 在「基础原始等级 > 特殊原始等级」时 weak_mode=0，**练习可以直接升级**特殊技能 | cmds/std/practice.c:34 + feature/skill.c:149-155 |
| 4 | enable 帮助说种类含 stick 棍法 | 槽位存在但无任何 stick 技能文件 | enable.c:11; ls daemon/skill |
| 5 | jin-gang「金刚不坏功」按其 valid_enable 应配 iron-cloth（铁布衫）使用 | enable 槽位表无 iron-cloth，**无法启用** | jin-gang.c:5; enable.c:7-22 |
| 6 | 蓝止萍/玄智/林忌说「今天已收 N 个弟子，不想再收徒了」 | 计数器 key 拼写错误（apprentice_availavble），**限额永不触发** | dancer/master.c:24,91,119 等 |
| 7 | doc/help/martial：「使用(内力)在兵刃上时只有三分之一的效果」 | 未找到对应代码（combatd 中 force_factor 不分空手/兵刃走同一 hit_ob；L363 的 `damage -= damage/3` 是别的扣减）→ 【未核实】 | combatd.c:318-328,363 |
| 8 | 招生文案「老纳今天已经收了十个弟子」等按日恢复 | 代码无按日恢复逻辑（蓝止萍靠 reset() 置回，其余 NPC 无 reset） | 同 #6 |

---

## 5. 【未核实】与存疑清单

1. cloudstaff / jingang-staff / shortsong-blade / spring-blade / instruments / chanting / perception 的规范中文名——文件内无名称提示（perception 名称来自 doc/skill/perception「听风辨器之术」，仅线索）。
2. to_chinese 字典文件缺失（data/chinese.o 不存在）——实际运行时技能列表显示的是英文 id 还是需另行补字典，取决于运行环境是否另备 data（本库内无）。
3. doc/help/martial 的“兵刃只发挥三分之一内力”未见对应实现。
4. `valid_effect()`（std/skill.c:25-28）与技能文件中的空实现：全库无调用方，用途不明（遗留）。
5. obj/example/book.c（柳家拳法要旨）在示例目录，是否有房间加载未逐一核实。
6. 振远镖局 忘忧草→信 的链条完整存在（d/choyin/lionroom.c、d/choyin/npc/{lion,crone,visitor}.c），未逐房验证可达性。
7. d/latemoon/room/npc/killer.c、fireangel.c、yuchoun.c、tenlon.c、shinyu.c、shaoin.c、statue.c 等带武功的 NPC 无 family，不可为师；其房间加载情况未全部核实（不影响结论）。
8. 「步玄派无法拜入」基于 loaded 版本 east 出口被注释；若运行环境另改了房间文件则不成立。
9. 林忌的 `apprentice_available=3` 与台词一致，但同样受 typo bug 影响（实际不限 3 人）。
10. 忘忧草任务（lionroom）只读了文件头，未追踪完整解谜流程。
