# A-源码挖掘-加速杠杆（於兰天武练功计划）

子代理报告（2026-11-29 18:50 落盘）。证据全部来自源码，标注 `文件:行号`。路径相对 `C:\Users\project\mud\MUD-ES2\mudlib`。

## 1. 永久属性提升（结论：可刷，机制是"技能升级回调"，但对本角色大多已死路）

全库 grep `add("str"/"cps"/"cor"/"con"/"int"/"per"/"spi"` 只命中技能升级回调，**没有任何物品/丹药/食物永久加属性**。触发点：每次技能升级调用 `feature/skill.c:154` `SKILL_D(skill)->skill_improved(this_object())`；升级判定 `feature/skill.c:174-176`（学习点数累积制）。

| 属性 | 技能 | 条件 | 证据 |
|---|---|---|---|
| str+2 | unarmed | s%10==9 且 str < s/4 | daemon/skill/unarmed.c:10-15 |
| int+2 | literate | s%10==9 且 int < s/4 | daemon/skill/literate.c:11-16 |
| con+2 | force | s%10==9 且 con < s/4 | daemon/skill/force.c:17-23 |
| cps+2 | celestial | s%10==9 且 cps < s/4（学它需杀气≥技能×50） | daemon/skill/celestial.c:9-14, 31-38 |
| spi+2 | music | s%10==9 且 spi < s/4 | daemon/skill/music.c:4-10 |
| per+2 | stormdance | 仅女性、spi≥20 | daemon/skill/stormdance.c:32-38 |

- s 为升级后等级（9,19,29,39...）。**对本角色（重掷后 str24/int24/con17/cps22）：**
  - literate→int：int 24 需 s/4 > 24 → s ≥ 97，教师上限 60 → **死路，勿浪费潜能**
  - unarmed→str：str 24 需 s ≥ 97 → 死路
  - force→con：con 17 需 s ≥ 69，基本内功教师上限 20 → 死路
  - celestial→cps：需拜於兰天武为师 + 杀气 ≥ 技能×50 → 远期评估
- 结论：**属性泵对本角色基本无效**，重掷的损失无法用技能回调补回（除杀气路线）。

## 2. 装备 apply 加成（防具可买；攻击类装备不存在）

- 机制：feature/equip.c:27-35（armor_prop → temp "apply/..."）；apply/dodge 进闪避等级 → DP（feature/skill.c:68-72, combatd.c:175-184）。
- 玩家可买（万晓生 d/city/npc/weaponor.c:21-34 / 李掌柜 d/city/npc/shoer.c:21-27）：
  - **象皮战靴 armor15 dodge+5，12000 文**（d/city/npc/obj/xiang_boot.c:13-14）——决斗前值得买（DP ↑ → 到达窗口前被击中概率 ↓）
  - 鹿皮小靴 armor2 dodge+1，2000 文
  - 紫铜战盔 armor30 dodge-8，10000 文（dodge-8 拉低 DP，慎用）
- **全库没有玩家可获得、提供 apply/attack 或 apply/damage 的装备**。
- 武器店货单：无情剑 init_sword(45) 24000 文、多情刀 35、天魔杵 50、烟雨鞭 28、**长剑 init_sword(25) 仅 400 文**（obj/weapon/longsword.c:16,21）。

## 3. 读书/研究系统（有书但不卖；2 本 parry 书值得蹲）

- `cmds/std/study.c:8-53`：需物品有 skill 映射、literate≥1、exp≥exp_required；每次 improve_skill(skill, literate/5+1)。
- 值得蹲的书：**过招要旨（parry，exp 15000 起、上限 50）**：d/oldpine/cave5.c:53 固定刷新；刘老农携带 d/chuenyu/npc/oldliu.c:40。**悟疾风劲竹书（parry，exp 20000、上限 50）**：d/canyon/bamboo/obj/slipcase.c:18。→ exp 到 15000/20000 时去读，招架 50 = 决斗防御大补。
- 旧书（force 0→10）：乞丐/拾荒者携带（d/snow/npc/beggar.c:24）——入门内功免费来源（我们已过此阶段）。
- selflearn 需等级 ≥40 且 exp ≥ level³/10（cmds/std/selflearn.c:25,39-41）——意义有限。

## 4. 药品/恢复（药铺无加速药；真正的恢复引擎是 exert）

- 杨掌柜只卖金疮药（eff_kee+20，2000 文，仅治伤上限）和蛇药——都不加速练功。
- **exert 系列（基本内功即可用）**：`exert recover`（20 内力 → kee + force/3+10，d/force/recover.c:21-40）、`exert regenerate`（gin）、`exert refresh`（sen）；封山派 `exert heal`（50 内力治内伤，需 force ≥ max_force+50，daemon/class/swordsman/fonxanforce/heal.c:9-37）。
- 内力来源：exercise.c:37-61（kee → force，force 超 max×2 时 max+1，上限 (force技能+force/5)×10）。
- 注意：kee→force→kee 的循环是净损耗（转换效率 <1），exert 用于"急需时应急"，不是永动。

## 5. 杀气 bellicosity（+1/NPC 击杀；six-chaos-sword 可速刷）

- 增长：combatd.c:739-740 杀 NPC +1（杀玩家 +10）；死亡清零（672）。
- 效果：feature/attribute.c:12-15 `query_cor() = cor + bellicosity/50` → **50 杀气 = +1 胆识**。
- 速刷路线：**six-chaos-sword（六阴追魂剑）每次升级 +100 杀气、逢十级 +1000**（daemon/skill/six-chaos-sword.c:87-92）；valid_learn 仅需 max_force ≥ 100 + 持剑，**无门派限制**（33-47）；可 practice（kee30+force5/次）。教师：d/canyon/npc/general.c:53（85 级）、d/snow/npc/annihir.c:67（100 级）——**是否收徒未验证**。
- 到 20 级 ≈ 3900 杀气 = **+78 胆识**（远超重掷损失）——若教师收徒，这是决斗攻速的完整解药。
- 验证任务：派测试角色去问 general/annihir 能否拜师/学艺（recruit_apprentice 条件）。

## 6. 任务系统（完整可行，当前最快 exp/pot 泵 + 杀气同刷）

- 接任务：朱鸿雪（u/cloud/god2.c 场院前厅），exp > 1000 即可（god.c:84-89）。带过期任务回去：kee 减半（god.c:95-108）。
- 档位按 exp：god.c:65-77 → exp 2600 用 qlist2000（quest/qlist2000.c）：目标全是弱 NPC（野狗/乞丐/李火狮/玄真/芳绫/贵公子/船夫/药僧...），exp_bonus 20-50、pot_bonus 10-40、时限 100-600 秒。
- 奖励结算：击杀目标瞬间自动完成（combatd.c:694-737），exp = bonus/2 + random(bonus/2) ≈ 15-25，pot 同，pot 池上限 100。失败惩罚仅 kee 减半。
- 每次击杀 +1 杀气（任务即杀气泵）。qlist NPC 无 vendetta_mark（无卫兵报复标记，grep 未命中）。
- 风险：必须用 kill（致命）；李火狮级会还手（unarmed mapped）；跑图时间计入时限。
- **接任务的精确指令待实测**（god.c 的触发是 ask/talk——实地侦察确认）。

## 7. 武器（决斗胜负与 damage 无关；匕首 skill_type 陷阱已澄清）

- 切磋结束：combatd.c:431-440 第一记 damage>0 即结束——damage 大小不影响胜负概率。
- **匕首 skill_type="dagger"**（std/weapon/dagger.c:17）：无 dagger 技能时 AP = combat_exp/2（combatd.c:186-187）——匕首命中靠 exp/2（低），但 init_dagger(4) 伤害最小 → **内伤最小 → 比试目标不锁死**。这正是"比试用匕首"的正确理由：不是攻击无效化，而是最小内伤。
- 徒手永不内伤（combatd.c:373-379 wound 需 is_killing 或 weapon）→ 刷怪唯一无锁死方式。
- 特殊武器：obj/weapon/*.c 无 hit_ob/毒；商店名武器只改 damage。决斗无需特采武器。

## 8. 封山剑法特殊技（3 perform + 1 exert，vs 於兰天武 100% 失败）

- counterattack（封字诀）：exp > 对方/2 才成功——2600 vs 1M 恒失败。
- swordjab（逐字诀）：exp > 对方×2/3 恒失败，且每次自扣 eff_kee 10。
- fakefault（缺字诀）：恒失败设陷阱；未来 exp 追平后是杀招。
- exert heal：force - max_force ≥ 50 时治内伤 10+force/5。
- 结论：现在不用；exp 追平后 fakefault 可作决斗杀招（远期）。

## 9. 其他经验/潜能来源

- combat_exp/potential 的 add 全库仅 combatd（战斗+任务）、obj/user.c:24-29（**reset 每 800 秒 pot+1 ≈ 4.5/h 挂机**）、void_sense（需佛门 magic）。
- 战斗 exp 双路径再确认：combatd.c:390-397 攻击方 ap<dp 时 exp+1+pot+1；400-404 受击方 random(max_kee+kee)<damage 时 exp+1+pot+1。

## 10. 钱

- 当铺卖物 = value×80%（std/room/hockshop.c:99）；全库唯一 sell 通道。
- 挣钱=杀 NPC 摸尸（店主级 50 两银+300 文，但战斗力/报复未验证）；杨掌柜 80 文（低风险）。

## 行动建议（按性价比）

1. **任务链（最高优先）**：朱鸿雪接任务 → kill 弱 NPC → 15-25 exp + 5-20 pot/次 + 1 杀气，失败仅 kee 减半。需要给调度程序加 quest/kill 块（先实测接任务指令）。
2. **比试武器维持匕首**（最小内伤），刷怪维持徒手——源码级确认现有架构正确。
3. exp 15000/20000 时读两本 parry 书（招架 50 = 决斗防御大补，免费）。
4. 买象皮战靴（12000 文，dodge+5）在决斗前。
5. **验证 six-chaos-sword 教师**（general/annihir 是否收徒）——若可学，杀气+78 胆识 = 决斗攻速完整解药。
6. exert heal 用于比试目标的内伤恢复？——不可（heal 是治自己）。
