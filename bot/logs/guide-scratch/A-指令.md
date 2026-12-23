# A. 指令与环境设置 事实清单（以代码为准）

调查对象：`/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib`（东方故事Ⅱ改版，FluffOS 驱动）。
本文所有事实均来自逐文件阅读源码；引用的提示语保持原文（繁体）。行号为该文件内行号。
所有 `cmds/std/*.c`（52 个）与 `cmds/usr/*.c`（24 个）均已逐个读过。

---

## 0. 指令是怎么被解析的

| 环节 | 事实 | 依据 |
|---|---|---|
| 命令入口 | 所有玩家输入经 `command_hook()`：先试「输入词=出口方向」直接移动，再查指令目录，再试 emote（EMOTE_D），最后试频道（CHANNEL_D）；都失败返回 0（显示"什么?"类驱动默认提示） | `feature/command.c:20-62` |
| 玩家指令搜索路径 | `PLR_PATH = ({"/cmds/std/", "/cmds/usr/"})`；查找顺序是**先 `/cmds/usr/` 后 `/cmds/std/`**（`find_command` 用 `while(i--)` 从路径数组末尾向前查） | `include/command.h:9`、`adm/daemons/cmd_d.c:26-40` |
| NPC 指令路径 | `NPC_PATH = ({"/cmds/std/"})`，NPC 只挂 std 指令 | `include/command.h:10` |
| 巫师路径 | immortal=`/cmds/imm/,usr,std`；wizard/apprentice 另加 `/cmds/wiz/`；arch、admin 再加 `/cmds/arch/`、`/cmds/adm/` | `include/command.h:3-8`、`feature/command.c:94-116` |
| 物品/人的指代 | 指令参数用 `present(arg, 环境/身上)` 解析；可用的 id 来自对象 `set_name(中文名, ({id 列表}))`（中英文均可），`parse_command_id_list()` 返回该列表；`query_temp("apply/id")`（易容等）会整体覆盖 id | `feature/name.c:8-13,15-36,38-47` |
| 序号指代（同名第 N 件） | 由驱动层 parse_command 处理，mudlib 内没有相关代码；本仓库 fluffos_src 为空，无法核实其行为 | 【未核实】 |
| 数量写法 | `get/give/drop/put` 支持 `<数量> <物品>`（如 `drop 3 coin`），仅对可分堆物品（`query_amount()`）有效；`get all`、`drop all`、`put all in <容器>`、`wear all`、`remove all`、`wield all` 支持 all | `cmds/std/get.c:31-68`、`drop.c:17-45`、`put.c:25-50`、`give.c:24-52`、`wear.c:16-24`、`remove.c:16-22`、`wield.c:14-22` |
| `get x from y` | y 为活物时需巫师等级高于对方，否则「你的巫师等级必须比对方高，才能搜身。\n」 | `cmds/std/get.c:22-27` |
| 历史/重复 | 历史 buffer 10 条（`HISTORY_BUFFER_SIZE`），`!` 重复上一条，`!n` 取前 n 条 | `feature/alias.c:5,30-42` |
| **防机器人** | `MAX_REPEAT = 30`：与上一条输入完全相同的连续输入，`repeat_cnt` 递增，**超过 30 次（第 31 次）**时：显示「侮天鬼王突然在一阵烟雾中出现。」和「侮天鬼王喝道：你是机器人!!! 连我也看不惯了，滚吧!!!」，然后强制 `command("quit")` 下线（quit 对玩家会丢下所有非 autoload 物品） | `feature/alias.c:3,17-28`、`cmds/usr/quit.c:20-25` |
| 个人 alias | `alias <词> <替换>`；替换串可用 `$1..$n` 与 `$*`；无参列出全部；`alias <词>` 删除；上限 `MAX_ALIASES = 40`，超出报「您设定的 alias 太多了，请先删掉一些不常用的。」；不能把 `alias` 本身设为别名 | `cmds/usr/alias.c:25-32`、`feature/alias.c:4,49-55,62-74` |
| 全局 alias（所有人生效） | `l`→look；`n/e/w/s`→go north/east/west/south；`nu/eu/wu/su/nd/ed/wd/sd/ne/se/nw/sw/u/d`→对应 go 方向；`i`→inventory；`tt`→team talk；行首 `'`→say | `adm/daemons/aliasd.c:3-40` |
| 动作忙 | `start_busy()` 期间多数指令被拒（各指令自查 `is_busy()`）；busy 由 heart_beat 递减 | `feature/action.c:5-36` |

---

## 1. 移动与查看

| 指令 | 语法（按 main 实际解析） | 作用 | 前提/限制 | 原文提示 | help |
|---|---|---|---|---|---|
| go | `go <方向>`；方向词本身可直接当指令（不带参数时先查房间 exits） | 移动；战斗中移动=逃跑文案 | 负荷超重、busy 拒绝；`valid_leave()` 可拦 | 「你要往哪个方向走？」「你的负荷过重，动弹不得。」「你的动作还没有完成，不能移动。」「这个方向没有出路。」「无法移动。」战斗中「往X落荒而逃了。」 | 有，准确 |
| （方向直走） | `north/south/.../up/down/out/enter` 等 | 出口方向词无需 go；中文名见 go.c default_dirs 表（北/南/东/西/上/下/外/里等） | 同上 | 同上 | 无（go 的 help 说明） |
| look | `look [<物品>|<生物>|<方向>]`；无参看房间 | 看房间/物品/人/出口对面房间；看人显示年龄、相貌(per 分档)、师门关系、eff_kee 状态条、身上装备；商贩身上显示货物表 | **风险**：看杀气高的活物可能触发其对你 berserk：`random(bellicosity/10) > per` 时「XX突然转过头来瞪你一眼。」 | 「你要看什麽？」「你的四周灰蒙蒙地一片，什麽也没有。」 | 有，准确 |
| id | `id`（身上物品）/ `id here`（房内所有东西的英文 id） | 列出名称与英文 id 对照 | 无 | 「你身上携带物品的别称如下(右方) :」「在这个房间中, 生物及物品的(英文)名称如下 :」 | 有，准确 |
| open / close | `open|close <门名|方向>`（按门名或 id 或方向匹配） | 开/关门 | 需房间有门 | 「你要打开什麽？」「$N将X打开。」「你要关闭什麽？」「$N将X关上。」 | 有，准确 |
| inventory (i) | `inventory`；别名 i（全局 alias） | 列身上物品与负重百分比 | 无 | 「目前你身上没有任何东西。」「你身上带著下列这些东西(负重 %d%%)：」 | 有，准确 |
| follow | `follow <某人>` / `follow none` | 跟随/停止跟随 | 对象须是房内 character | 「指令格式：follow <某人>|none。」「跟随自己？」「$N决定开始跟随$n一起行动。」 | 有，准确 |
| team | `team` / `team with <某人>` / `team dismiss` / `team talk <讯息>` / `team form <阵法>` | 队伍管理；form 由领队发动阵法（须学过该阵法技能，`SKILL_D(arg)->form_array`） | with 需双方互下；非领队不能邀请 | 「你现在并没有参加任何队伍。」「如果你愿意加入，请用 team with %s。」「只有队伍领袖可以邀请别人加入。」「你必须是一个队伍的领袖才能组织阵形。」「这种阵形你没学过。」 | 有，准确；tt=team talk（全局 alias） |
| save（见系统节） | — | 在 `valid_startroom` 房间 save 会把这里设为出生点 | — | 「当你下次连线进来时，会从这里开始。」 | — |

---

## 2. 物品与钱

| 指令 | 语法 | 作用 | 前提/限制/代价 | 原文提示 | help |
|---|---|---|---|---|---|
| get | `get <物品>` / `get <数量> <物品>` / `get <物品> from <容器|人>` / `get all` | 捡起/取出 | `no_get` 拒绝（「这个东西拿不起来。」）；busy 时逐件；战斗中 all 被拒；战斗中拿东西 busy 1 | 「你要捡起什麽东西？」「这里没有这样东西。」「你附近没有这样东西。」「那里面没有任何东西。」「Ok。」 | 有，基本准确（help 未写数量/all 用法） |
| drop | `drop <物品>` / `drop <数量> <物品>` / `drop all` | 丢下 | `no_drop` 拒绝（可给自定义文案）；**不值钱的物品丢下即销毁**：「因为这样东西并不值钱，所以人们并不会注意到它的存在。」 | 「你要丢弃什麽东西？」「这样东西不能随意丢弃。」 | 有，准确 |
| give | `give <物品> to <某人>` 或 `give <某人> <物品>` | 给物/给钱 | `no_drop` 拒绝；NPC 须 `accept_object()` 同意否则「你只能把送给其他玩家操纵的人物。」；**给带 value 的 NPC 的物品直接销毁**（视为卖钱/收下） | 「你要给谁什麽东西？」「这里没有这个人。」「这样东西不能随便给人。」 | 有，准确 |
| put | `put <物品> in <容器>` | 放入容器 | `no_drop` 物品拒绝 | 「你要将什麽东西放进哪里？」（提示语与功能不符，写的是「你要给谁什麽东西？」） | 有 |
| wear | `wear <装备>` / `wear all` | 穿防具 | `female_only` 物品男性被拒：「这是女人的衣衫，你一个大男人也想穿，羞也不羞？」 | 「你要穿戴什麽？」「你已经装备著了。」 | 有，准确 |
| remove | `remove <装备>` / `remove all` | 脱防具 | 须已 worn | 「你要脱掉什麽？」「你并没有装备这样东西。」 | 有，准确 |
| wield | `wield <武器>` / `wield all` | 持武器 | 须未装备 | 「你要装备什麽武器？」「你已经装备著了。」 | 有，准确 |
| unwield | `unwield <武器>` | 放下武器 | 须已 wielded | 「你要脱掉什麽？」「你并没有装备这样东西作为武器。」 | 有，准确 |
| buy | `buy <某物> from <某人>` | 向 NPC 购物（货表见 `vendor_goods`，`list` 显示）；**向玩家 buy 只发一句话不交易** | 价钱=物品 `value`；`can_afford` 检查金/银/铜，找不开报错；钱不够拒绝 | 「指令格式：buy <某物> from <某人>」「你要跟谁买东西？」「$N想向$n购买「X」。（对玩家）」「你没有足够的零钱，而对方也找不开...。」「你的钱不够。」 | 有，准确 |
| steal | `steal <物品> from <人物>` | 偷窃（可指定物，否则随机拿一件） | no_fight 房间拒绝；偷巫师被禁；成功率 sp=stealing技能×5+福缘×2−thief×20（战斗中减半）；dp=对方神×2+物重/25（对方战斗中或物品已装备 ×10）；3 秒后结算；失败可能被发现→被打/加 thief 计数；成功涨 stealing 技能 | 「指令格式：steal <物品> from <人物>」「你已经在找机会下手了！」「玩家不能偷巫师身上的东西。」「你不动声色地慢慢靠近X，等待机会下手 ...」「得手了！」「糟糕！你失手了！」「太可惜了，你下手的目标已经走了。」 | 有，准确 |
| 钱币面值 | 黄金 base_value=10000（两）、银子=100（两）、钱=1（文）、一千两银票=100000（张） | — | 银票 id 为 thousand-cash_money，**不在 can_afford/pay_money 的结算范围**（只认 gold/silver/coin_money），不能直接付款 | — | `obj/money/*.c`、`feature/finance.c:12-35,37-80` |

---

## 3. 沟通

| 指令 | 语法 | 作用 | 前提/限制 | 原文提示 | help |
|---|---|---|---|---|---|
| say (') | `say <讯息>`；行首 `'` 由全局 alias 转为 say | 房内说话；气低于 max/5 时词语间插 " ... " | 无 | 「你说道：」「自言自语不知道在说些什麽。」 | 有，准确 |
| tell | `tell <某人> <讯息>`；`tell <人>@<mud> <讯息>` 跨 mud | 私聊；对方 temp reply 记下你 | 找不到人：「没有这个人....。」 | 「你告诉X：」「X告诉你：」 | 有，准确 |
| reply | `reply <讯息>` | 回给最近 tell 你的人 | 「你要回答什麽？」「刚才没有人和你说过话。」「刚才和你说话的人现在无法听见你，或者已经离开游戏了。」 | 「你回答X：」 | 有，准确 |
| whisper | `whisper <某人> <讯息>` | 房内耳语（含 NPC） | 对象须房内 character | 「你要对谁耳语些什麽？」「你在X的耳边悄声说道：」 | 有，准确 |
| emote | `emote <动作词>` | 房内自由动作；玩家文案前加 `->` | 无 | 「你看起来表情丰富。」「你X」 | 有，准确 |
| u_emote | `u_emote <动作词>` | **改版**：发到【闲聊】频道给全 mud；无参数时向闲聊频道发送一段乱码字节串（`\077\064\106...`） | 无 | 「【闲聊】」前缀 | help 是从 emote.c 复制的旧文，与实际行为不符（见 §12） |
| semote | `semote` | 列出全部系统 emote 名 | 无 | 无特殊文案 | 有，准确 |
| ask | `ask <某人> about <某事>` | 打听。无 topic 或空 topic 且 NPC 有 `inquiry` 表时列出可打听项（含固定三项『这里』『名字』『传闻』）；topic 走 `INQUIRY_D->parse_inquiry`（name/names 名字、here 这里、rumors 传闻），再查 NPC `inquiry/<topic>`（字符串或数组），否则按 attitude 回应或摇头 | 对象须房内 character；听不懂的（can_speak=0）有专门文案 | 「你要问谁什麽事？」「这里没有这个人。」「你可以打听这些事情：※『这里』…」「$N向$n打听有关『X』的消息。」 | 有，准确 |
| shout | `shout <讯息>` | 全 mud 喊话 | **非巫师被拒**：「目前暂不开放玩家 shout。」 | 同左 | 有，但**与代码不符**（help 说所有人能听到） |
| to | `to <指令>` | 帮助称可多行输入后执行指令 | **main() 函数体已被注释掉，指令无效**（直接 return 1） | 无 | 有，但**与代码不符** |
| 编辑器 | 由 `edit()` 启动（留言板 post 等） | 逐行输入；`.` 结束、`~q` 取消、`~e`（内建列编辑器占位，实际为空操作） | — | 「结束离开用 '.'，取消输入用 '~q'，使用内建列编辑器用 '~e'。」「输入取消。」 | `feature/edit.c:3-23` |

---

## 4. 战斗

| 指令 | 语法 | 作用 | 前提/限制 | 原文提示 | help |
|---|---|---|---|---|---|
| kill | `kill <人物>` | 开打（真打） | no_fight 房间拒绝；对象须活物；对自己：「用 suicide 指令会比较快:P。」；对玩家须对方也 kill 才性命相搏（对方收到红字提示） | 「这里不准战斗。」「你想杀谁？」「这里没有这个人。」「看清楚一点，那并不是活物。」「X！今日不是你死就是我活！」 | 有，准确 |
| fight | `fight <人物>` | 切磋（只耗体力） | no_fight（巫师除外）；已在打：「加油！加油！加油！」；对玩家须双方都下 fight；NPC 可拒绝（accept_fight） | 「这里禁止战斗。」「你想攻击谁？」「X已经无法战斗了。」「你不能攻击自己。」 | 有，准确 |
| biwu | `biwu <玩家>` | 玩家对玩家比武模拟（按胆识决定出手轮数，双方互打，一方 kee/eff_kee 归零即停，不死人） | **只能对玩家**：「不要和npc比武哦。」；须双方互下 biwu；no_fight 房间拒绝；代码里「想比武得去校武场啊。」一段已注释掉 | 「你想攻击谁？」「看清楚一点，那并不是生物。」「疯了？自己怎么和自己比武？」「由於对方是由玩家控制的人物，你必须等对方同意才能进行比试。」「$N拱了拱手，说：“阁下武功不凡，佩服佩服！“」 | **无 help** |
| surrender | `surrender` | 投降退出战斗 | 须在战斗中；对方若对你 kill（is_killing）则求饶失败；成功扣评价 50（不足则清 0） | 「投降？现在没有人在打你啊....？」「$N说道：「不打了，不打了，我投降....。」」 | 有，但 help 未提扣 50 点评价（代码 `surrender.c:22-25`） |
| wimpy | `wimpy [0-80]` | 设定逃跑线（气/神/精任一低于该百分比时 heart_beat 自动往随机出口逃） | **陷阱：指令写入键 `"wimpy"`，而逃跑判定读的是 `"env/wimpy"`，所以 wimpy 指令实际不生效；要生效需 `set wimpy N`** | 「你现在的当「气」低於 %d% 时就会尝试逃跑。」「Ok.」 | 有，但**与代码不符**（见 §12）；`cmds/usr/wimpy.c:19` vs `std/char.c:86-92` |
| exert | 见武功节 | — | — | — | — |

战斗成长数据：`ap < dp` 时攻方 combat_exp+1，且 potential−learned_points<100 时 potential+1；受击方也可能 combat_exp+1（`adm/daemons/combatd.c:389-405`）。杀玩家记 PKS、杀 NPC 记 MKS；玩家死亡：combat_exp−10%、杀气清 0、潜能回收一半、`skill_death_penalty()`（`combatd.c:672-686`）。

---

## 5. 武功与成长（重点数值）

### 5.1 底层规则（feature/skill.c）

| 规则 | 内容 | 依据 |
|---|---|---|
| 等级→点数 | 升级条件：`learned[skill] > (level+1)^2`；即从 n 级升 n+1 级需累计 (n+1)² 点；升级清点数并提示「你的「X」进步了！」 | `feature/skill.c:149-155` |
| 生效等级 | `query_skill(skill)`（不带 raw）= `apply/临时加成 + 原始等级/2 + enable 映射的特殊技能原始值`。**skills 指令显示的是原始等级，战斗等实际用的是生效值** | `feature/skill.c:63-78` |
| 多门惩罚（灵性） | 已学门数（learned 的键数）超过灵性 spi 时，每次获得点数 `amount /= (门数 − spi)`（整除后若为 0 按 1 计）——学越多涨越慢 | `feature/skill.c:139-144` |
| 死亡技能惩罚 | 每项技能：若已攒点数 > (level+1)²/2 → 清点数保等级；否则等级−1（低于 0 删除技能） | `feature/skill.c:85-109` |
| 潜能机制 | 潜能 potential 是 learned_points 的上限：初始 99；战斗中和 user 物件 reset 时（potential−learned_points<100）各 +1；任务奖励封顶 100+learned_points；learn/selflearn 消耗方式是 learned_points+1/次 | `adm/daemons/logind.c:345`、`adm/daemons/combatd.c:389-405`、`obj/user.c:26-30`、`cmds/std/learn.c:120` |

### 5.2 learn（向师父学）

- 语法：`learn <技能> from <某人>`（`cmds/std/learn.c:24-25`）。战斗中被拒：「临阵磨枪？来不及啦。」
- 门派限制：不是对方弟子时，需对方与你同门派且对方 `family/privs==-1`，否则走 `recognize_apprentice()` 放行；**持「你和X的婚约」(marrycard) 可向配偶学**（`learn.c:37-64`）。
- 师徒代次检查 `is_appr_of`：`family/master_id` 必须相等，且你的代数=师父代数+1，否则显示「$n看起来要杀死$N」（`learn.c:134-145`）。
- 拒学（prevent_learn，`std/char/master.c:4-27`）：
  - 叛过师（betrayer>0）且你的技能 ≥ 师父技能−betrayer×20：「师父能教你的都教了，其他的你自己练吧。」
  - 同门但非其嫡传弟子且师父技能 ≤ 你×3：「虽然你是我门下的弟子，可是并非我的嫡传弟子 ....」「我只能教你这些粗浅的本门功夫，其他的还是去找你师父学吧。」
- 师父无此技能：「这项技能你恐怕必须找别人学了。」；你≥师父：「这项技能你的程度已经不输你师父了。」；对方设 env/no_teach：「但是X现在并不准备回答你的问题。」
- **消耗**：精 gin_cost = 150/师父悟性 + 150/自己悟性；新技能（0 级）×2（并 set_skill 0）；师父是玩家时每次扣其神 gin_cost/5+1（NPC 师父不掉神）。
- **消耗潜能**：每次成功 learned_points+1；`learned_points >= potential` 时拒绝：「你的潜能已经发挥到极限了，没有办法再成长了。」
- **经验门槛**（martial 类技能）：`我技能³/10 > combat_exp` 时学到不东西：「也许是缺乏实战经验，你对X的回答总是无法领会。」（精照扣）
- **收获**：`improve_skill(skill, random(悟性 + combat_exp/(1000+combat_exp/1000)))`；成功文案「你听了X的指导，似乎有些心得。」
- 自己精不足：精全部耗光且学不到：「你今天太累了，结果什麽也没有学到。」

### 5.3 study（读书/秘笈）

- 语法：`study <物品>`（物品须带 `skill` 映射：name/exp_required/sen_cost/difficulty/max_skill）。战斗中拒绝：「你无法在战斗中专心下来研读新知！」
- 文盲拒绝：「你是个文盲，先学学读书识字(literate)吧。」（`study.c:24-25`）
- **识字(literate)的影响**：每次所得点数 = `literate原始等级/5 + 1`（`study.c:54`）。
- 消耗神 = `sen_cost + sen_cost × (difficulty − 悟性int)/20`；神不够：「你现在过於疲倦，无法专心下来研读新知。」
- 实战经验 < exp_required：「你的实战经验不足，再怎麽读也没用。」；技能 > max_skill：「你研读了一会儿，但是发现上面所说的对你而言都太浅了，没有学到任何东西。」
- 成功：「你研读有关X的技巧，似乎有点心得。」

### 5.4 practice（练特殊技能）

- 语法：`practice <技能种类>`；**无参数时转调 enable**（`practice.c:16`）。种类必须是 enable 指定的映射键（`query_skill_mapped`），否则「你只能练习用 enable 指定的特殊技能。」
- 前提：映射技能≥1（「你好像还没「学会」这项技能吧？最好先去请教别人。」），基本技能≥1（「你对这方面的技能还是一窍不通，最好从先从基本学起。」），`valid_learn` 通过。
- **消耗**：由各技能 daemon 的 `practice_skill()` 定义（例如雪影剑法：气 30 + 内力 3，文案「你的内力或气不够，没有办法练习雪影剑法。」，`daemon/skill/snowshade-sword.c`）；基础技能（sword/blade 等）的 daemon 没有定义 practice_skill，练之必败：「你试著练习X，但是并没有任何进步。」
- **收获**：`improve_skill(特殊技能, 基本技能原始等级/5 + 1, weak)`；weak 标志 = 基本技能 ≤ 特殊技能时为 1——**weak 模式下玩家只攒点数不升级**，即特殊技能无法靠 practice 超过基本技能（`practice.c:34` + `feature/skill.c:134,149`）。成功显示（黄色）「你的X进步了！」

### 5.5 selflearn（自学）

- 语法：`selflearn <技能>`。**只允许 dodge/force/sword/blade/staff/parry/unarmed 七种**，否则「这项技能不能通过自学取得进步！」（`selflearn.c:18-20`）
- 门槛：该技能原始等级 ≥ 40，否则「你得有「X」的入门知识才行。」（printf 无换行，小瑕疵）
- 消耗：精 = 300/悟性；潜能 learned_points+1（上限判定同 learn：「你的潜能已经发挥到极限了，没有办法再成长了。」）
- 经验门槛：`等级³/10 > combat_exp` →「也许是缺乏实战经验，结果是一无所获。」
- 收获：`random(悟性 + 当前等级)` 点；「你苦思冥想，似乎有些心得。」

### 5.6 exercise / meditate / respirate（气→内力、神→法力、精→灵力）

| 指令 | 门槛 | 消耗 | 收获 | 上限 |
|---|---|---|---|---|
| exercise `exercise <耗气量>` | 须先 enable 内功（否则「你必须先用 enable 选择你要用的内功心法。」）；≥10；气足；神≥max 的 70%；精≥max 的 70% | 气 | `内力增量 = 耗气 × (force原始等级 + 根骨con) / 300`；<1 则「但是当你行功完毕，只觉得全身□麻。」 | 内力>max_force×2 时结算：若 `max_force ≥ (force原始等级 + 生效force/5) × 10` →「…似乎内力修为已经遇到了瓶颈。」（源码此句末尾有一个乱码残留字「薄」）；否则 max_force+1「你的内力增强了！」并把内力压回 max_force |
| meditate `meditate <耗神量>` | ≥10；神足；气≥70%；精≥70% | 神 | `法力增量 = 耗神 × (spells生效等级 + 灵性spi) / 300`；<1 →「但是当你睁开眼睛，只觉得脑中一片空白。」 | 法力>max_mana×2 时：若 `max_mana ≥ spells原始等级×10` →「…似乎魔力的提升已经到了瓶颈。」；否则 max_mana+1「你的魔力提高了！」 |
| respirate `respirate <耗精量>` | ≥10；精足；气≥70%；神≥70% | 精 | `灵力增量 = 耗精 × (magic生效等级 + 灵性spi) / 300`；<1 →「但是你一不小心却睡著了。」 | 灵力>max_atman×2 时：若 `max_atman ≥ magic原始等级×10` →「…似乎灵力的修行已经遇到了瓶颈。」；否则 max_atman+1「你的道行提高了！」 |

依据：`cmds/std/exercise.c:16-64`、`meditate.c:13-53`、`respirate.c:14-55`。三者战斗中均拒绝（「战斗中不能练内功，会走火入魔。」「战斗中冥思——找死吗？」「战斗也是一种修行，但不能和灵力的修行同时进行。」）。
**注意：三者 help 均写「[耗费量，预设值 30]」，代码实际无默认值，不给数字会被拒（「你要花多少气练功？」等）。**

### 5.7 enable（指定使用技能）

- 语法：`enable`（列出当前映射与有效等级）/ `enable ?`（列出 13 个可映射种类）/ `enable <种类> <技能>|none`。
- 种类表（`enable.c:7-22`）：unarmed 拳脚、sword 剑法、blade 刀法、stick 棍法、staff 杖法、throwing 暗器、force 内功、parry 招架、dodge 轻功、magic 法术、spells 咒文、move 行动、array 阵法、whip 鞭法。
- 规则：目标技能须会（「你不会这种技能。」），基础种类也须会（「你连「X」都没学会，更别提Y了。」），`valid_enable` 校验（「这个技能不能当成这种用途。」）；映射到基础技能本身被拒：「「X」是所有Y的基础，不需要 enable。」；`enable <种类> none` 取消映射。
- **对内力/法力/灵力的影响**：换 magic → atman 清 0「你改用另一种法术系，灵力必须重新锻炼。」；换 force → force 清 0「你改用另一种内功，内力必须重新锻炼。」；换 spells → mana 清 0「你改用另一种咒文系，法力必须重新修炼。」（`enable.c:100-112`）
- 列表显示格式：「以下是你目前使用中的特殊技能。」每行 `  种类(英文)： 技能名  有效等级：N`（有效等级=生效值，见 5.1）。

### 5.8 abandon / enchant / enforce / exert / perform / cast / conjure / scribe

| 指令 | 语法 | 作用与规则 | 依据 |
|---|---|---|---|
| abandon | `abandon <技能英文名>` | 彻底删除该技能及其积累点数（help 说明删除后从 0 重练，且提示灵性/门数问题） | `cmds/std/abandon.c:7-13`；`feature/skill.c:23-34` |
| enchant | `enchant <灵力点数>` | 设 `mana_factor`（score 中法力栏的 (+N)）；上限 = `atman/50 + 1`，超出：「你的灵力不足，发不出那麽强的威力。」；负数：「灵力点数必须是正数。」（注意判断顺序：先查上限后查负数） | `cmds/std/enchant.c:9-17` |
| enforce | `enforce <几点内力>|none` | 设 `force_factor`（内力栏 (+N)）；须先 enable 内功（「你必须先 enable 一种内功。」）；上限 = `生效force等级/2`（「你只能用 none 表示不运内力，或数字表示每一击用几点内力。」） | `cmds/std/enforce.c:9-25` |
| exert | `exert <功能> [<对象>]` | 用内功特异功能：先调所 enable 内功的 `exert_function`，失败再调基础 force 的；基础 force 提供三件（`/d/force/`）：`regenerate` 恢复精（耗内力 20，回复量 force/3+10，上限 eff_gin）、`recover` 恢复气（同式）、`refresh` 恢复神（同式）；成功有概率涨 force 技能点 | `cmds/std/exert.c:15-36`、`d/force/*.c` |
| perform | `perform [<武功种类>.]<招式> [<对象>]` | 用外功招式：`X.Y` 指定种类；否则用所持武器 skill_type 或 unarmed；先查 enable 映射技能的 `perform_action`，再查基础武功 daemon | `cmds/std/perform.c:13-40`；help 里 "perfrom" 是原文拼写错误 |
| cast | `cast <咒文> [on <目标>]` | 施展 spells 系咒文；no_magic 房间拒绝（「这里不准念咒文。」）；须 enable 咒文系（「你请先用 enable 指令选择你要使用的咒文系。」）；空格转 `_` | `cmds/std/cast.c:14-35` |
| conjure | `conjure <法术> [on <目标>]` | 施展 magic 系法术；「这里无法使用神通。」；须 enable 法术系 | `cmds/std/conjure.c:12-33` |
| scribe | `scribe <符咒> on <物品> for <对象>` | 画符（消耗神 30 + 受 1 点气创伤）；须 enable 咒文系；**for 部分实际是必需的**（sscanf 3 段），但错误提示只写「指令格式：scribe <符咒> on <物品>」 | `cmds/std/scribe.c:15-36` |
| attach | `attach`（无参数） | 使用身上的 sheet（符纸）触发其功能；目前只支持 `do_scribe_haunt` 一种，其他「你不会这种符啊！」；无 sheet：「有没有搞错？你没有sheet啊。」 | `cmds/std/attach.c:23-41` |
| chant | `chant` | **空指令**：main 直接 return 1，无任何效果（未启用的占位） | `cmds/std/chant.c:5-8` |

---

## 6. 门派

| 指令 | 语法 | 规则（代码为准） | 原文提示 | help |
|---|---|---|---|---|
| apprentice | `apprentice [cancel]|<对象>` | 拜师须双方动作配对（对方 pending/recruit 你即成礼）；对师父使用=请安；**背叛师门改投他派：score 清 0、betrayer+1，技能不减半**（betrayer 影响 learn 上限 −20/次，见 §5.2）；对象无门派：「X既不属於任何门派，也没有开山立派，不能拜师。」 | 「指令格式：apprentice [cancel]|<对象>」「你想拜谁为师？」「你必须先把X弄醒。」「拜自己为师？好主意....不过没有用。」「$N恭恭敬敬地向$n磕头请安，叫道：「师父！」」「恭喜您成为X的第N代弟子。」 | 有，但「背叛师门…所有技能会减半」与代码不符（减半在被开除时，见 expell） |
| recruit | `recruit [cancel]|<对象>` | 收徒须双方配对；**玩家收徒条件（按字面代码）：`title == "普通百姓"` 且 `combat_exp ≥ 20000` 且 `age ≥ 18`**，任一不满足即「你似乎不够收徒的条件哦。。」（title 判断形似写反——拜师后 title 会变成门派头衔，玩家一旦入派反而不满足；照录待实测） | 「指令格式：recruit [cancel]|<对象>」「你想收谁作弟子？」「收自己为弟子？好主意....不过没有用。」 | 有，简略 |
| expell | `expell <某人>` | 开革弟子：只能是玩家；开革者须 `family/privs==-1`（掌门级）同派，或对方是你的嫡传弟子；效果：删除 family/title、score=0、**所有技能等级减半（整除）** | 「你要将谁逐出师门？」「你要开革「谁」？」「你只能开革玩家所扮演的人物。」「这个人不是你的弟子。」「你被师父开除出师门了！」 | 有，准确 |
| nick | `nick <绰号>` / `nick none` | 设绰号（显示为「「绰号」姓名」）；上限 50 字节；支持 `$BLK$/$RED$/…/$HIW$/$NOR$` 颜色变量，结尾自动加 NOR | 「你要替自己取什麽绰号？」「你的绰号太长了…」「Ok.」 | 有，准确 |
| （叛师另一途） | kill 师父 | 杀死自己师父（family/master_id 匹配且代数+1）：betrayer−1、title 设回「普通百姓」、family 清空 | — | `adm/daemons/combatd.c:744-750` |
| skills（查他人） | `skills [<某人>]` | 可查有师徒关系者（我徒弟/我师父）或配偶（持 marrycard）的技能；其余「只有巫师或有师徒关系的人能察看他人的技能。」；enable 中的技能前有 `□` 标记；格式 `中文名 (english) - 等级描述 原始等级/点数` | 同左 | 有，准确 |

---

## 7. 系统指令

| 指令 | 语法 | 作用/规则 | 原文提示 | help |
|---|---|---|---|---|
| save | `save` | 存人物档；在 `valid_startroom` 房间会同时把出生点设在这里 | 「档案储存完毕。」「储存失败。」「当你下次连线进来时，会从这里开始。」 | 有，准确 |
| quit | `quit` | 存档并下线；**玩家下线时身上所有非 autoload 物品被逐一 drop 在原地**（巫师除外） | 「欢迎下次再来！」「X离开游戏。」 | 有，但 help 未提丢物品 |
| passwd | `passwd` | 交互改密：输旧密码→新密码→再输一次 | 「为了安全起见，请先输入您原来的密码：」「密码错误！」「密码变更成功。」「对不起，您输入的密码并不相同，继续使用原来的密码。」 | 有，准确 |
| suicide | `suicide [-f]` | **只有 -f 有实现**：验证密码后进入 10 次 busy 倒计时（约 10 秒，期间显示「你还有 N 秒的时间可以後悔。」），到时删除存档销毁人物并写日志 `static/SUICIDE`；不带参数只打印「You commit suicide.」**并无“重新投胎”功能**（help 声称有） | 「自杀有两种，您是要永远死掉还是重新投胎？」「你决定要自杀了，如果三分钟内不後悔，就真的永别了。」（文案说三分钟，实际 10 秒级倒计时） | 有，**与代码不符** |
| title | `title` | 显示阶级+头衔（只读，不能自己设） | 无错误文案 | 有，准确 |
| score | `score [对象(巫师)]` | 显示年龄/天赋/精气象神灵内法/攻防/杀人数/杀气/潜能(剩余+百分比)/实战经验/评价；**天赋显示条件=看的人是巫师或被看者 age≥18**（help 说的“评价 100+”是旧版） | 「只有巫师能察看别人的状态。」 | 有，**天赋条件与代码不符** |
| hp | `hp [对象(巫师)]` | 精气象灵内法条、食物饮水、潜能剩余、经验 | 同上 | 有，准确 |
| skills | `skills [<某人>]` | 见 §6 | — | 有，准确 |
| who | `who [-l|-i|-w]` | 列在线者；-l 详细（**耗神 30**：「你的精神太差了，没有办法得知其他玩家的详细资料。」）；-i 英文 id；-w 只列巫师 | 「指令格式：who [-l|-i|-w]」 | 有，基本准确（-l 耗神未提） |
| finger | `finger [名字]` | 无参列全部在线（耗神 50）；带名列个人（耗神 15）；巫师不扣 | 「你的精神无法集中。」 | 有，耗神未提 |
| set / unset | `set <变数> [值]`（缺省值 "YES"，数字串转 int）/ `unset <变数>` | 环境变量管理，见 §8 | 「你设的环境变数太多了，请先用 unset 删掉几个吧。」「只有巫师能用这个设定。」「设定环境变数：X = Y」 | 有，准确 |
| alias | 见 §0 | — | — | 有，准确 |
| describe | `describe <描述>` | 设 look 自己时的 long；≤8 行 | 「指令格式：describe <描述>」「请将您对自己的描述控制在八行以内。」 | 有，准确 |
| quest | `quest` | 显示当前任务与剩余时间（任务来自朱鸿雪，见 §9） | 「你现在没有任何任务！」「你现在的任务是X『Y』。」「但是你已经没有足够的时间来完成它了。」 | 有（极简） |
| time | `time` | 显示游戏时间（CHINESE_D chinese_date） | 「现在是X。」 | 有，准确 |
| uptime | `uptime` | 开机时长（文案仍叫「东方故事Ⅱ已经执行了X」） | 同左 | 有 |
| version | `version` | 驱动版本 `__VERSION__` | — | 有 |
| help | `help <主题>` | 先找指令文件内 help()，再查 `help_search_path`，再查 `/doc/help/ /doc/skill/ /doc/efuns/ /doc/applies/`；无参显示 topics | 「没有针对这项主题的说明文件。」「有这个指令存在，但是并没有详细的说明文件。」 | 有 |
| 发呆踢人 | — | idle 超 `IDLE_TIMEOUT`=1200 秒（20 分钟）自动 quit：「对不起，您已经发呆超过 20 分钟了，请下次再来。」房间看到「一阵风吹来，将发呆中的X化为一堆飞灰，消失了。」 | `include/user.h:7,13`、`obj/user.c:73-88`、`std/char.c:129-130` | — |

---

## 8. 环境变量（env/*）

设置：`set <变量> [值]`（缺省 "YES"；最多 20 个，`MAX_ENV_VARS`，`cmds/usr/set.c:3,40-41`）；`invisibility`、`immortal` 为巫师限定（`set.c:16,43-44`）。删除：`unset <变量>`。全部经 `me->set("env/<名>", 值)` 存储并随人物存档。

| env 键 | 作用 | 读取处（行号） | 备注 |
|---|---|---|---|
| wimpy | 自动逃跑阈值%（气/神/精任一 ≤ 值% 时往随机出口逃） | `std/char.c:86-92` | **wimpy 指令写的是另一个键**（`cmds/usr/wimpy.c:19`），生效须 `set wimpy N`；NPC 大量使用此键 |
| brief | 移动后只显示房间 short，不自动 look | `feature/move.c:88-93` | 无预设值，set brief YES 开启 |
| no_teach | （设在自己身上）别人不能向你 learn | `cmds/std/learn.c:93-95` | 文案「但是X现在并不准备回答你的问题。」 |
| combat | 值为 "verbose" 时战斗输出伤害细节 | `adm/daemons/combatd.c:418` | **仅巫师**（wizardp(me) 判断） |
| invisibility | 隐身等级，等级≤其 wiz_level 的人看不见 | `std/char.c:133-149` | 巫师限定（set.c） |
| immortal | 巫师不死不耗（receive_damage/receive_wound 直接 return） | `feature/damage.c:96,135` | 巫师限定 |
| msg_home / msg_dest / msg_mout / msg_min / msg_clone | 巫师 home/dest/goto/clone 的进出消息自定义 | `cmds/wiz/home.c:14`、`cmds/wiz/dest.c:29`、`cmds/imm/goto.c:34,41`、`cmds/wiz/clone.c:39` | 巫师指令用 |
| yi_target | 易容术指定模仿对象 id | `daemon/class/nomad/yirong/yirong.c:23` | 游牧派技能 |

除此之外全库无其他 env 键被读取（grep `query("env/` 全量核对过）。

### 分页 more

`start_more()`（`feature/more.c:5-32`）：每页 23 行；按键：**ENTER** 下一页、**b** 上一页（回退 46 行）、**q** 离开；提示语原文：
`== 未完继续 N% == (ENTER 继续下一页，q 离开，b 前一页)`
使用处：who、finger、board 的 read、help 文件浏览等（`start_more` 调用点）。

---

## 9. 频道

`adm/daemons/channeld.c:6-28` 定义全部频道：

| 频道 | 输入词 | 显示 | 玩家可用 |
|---|---|---|---|
| chat | `chat <讯息>` | HIC「【闲聊】X：Y」 | 是 |
| rumor | `rumor <讯息>` | HIM「【谣言】某人：Y」（anonymous，发信者匿名） | 是 |
| es | `es <讯息>` | HIR「【东方故事】X：Y」，intermud 转发（GCHANNEL，filter MUDLIB=="Eastern Stories"） | 代码上无 wiz_only（玩家可发），是否连通取决于跨 mud 服务【未核实是否启用】 |
| sys / wiz / gwiz / twiz | `sys/`… | 【系统】【巫师】【网际巫师】【台湾巫师】 | 否（wiz_only） |

规则：
- 说话自动加入收听列表（channeld.c:51-56）；`tune <频道>` 只能**关闭**：「关闭 X 频道。」；对未收听频道 tune 显示「要打开某个频道只要用该频道说话即可。」（`cmds/usr/tune.c:18-26`）——help 里“反之打开”与代码不符。
- 无参数 `tune` 列出当前收听：「你现在收听的频道：X, Y。」/「你现在并没有收听任何频道。」
- 重复相同频道发言被拒：「用交谈频道说话请不要重复相同的讯息。」（channeld.c:47-49）

---

## 10. 留言板

通用板 `std/bboard.c`（`BULLETIN_BOARD`，挂在房间里的物品，输入即生效）：

| 指令 | 语法 | 规则/原文 |
|---|---|---|
| post | `post <标题>` | 进入逐行编辑器，`.` 结束；「留言请指定一个标题。」；完成「留言完毕。」；容量 `capacity` 满时自动砍旧帖（保留后半，`bboard.c:87-89`） |
| read | `read <编号>|new|next` | 「指令格式：read <留言编号>|new|next」「留言板上目前没有任何留言。」「没有这张留言。」；读后记录未读时间 |
| discard | `discard <编号>` | 只能删自己（按作者姓名比对）或 admin：「这个留言不是你写的。」；成功「删除第 N 号留言....Ok。」 |
| （看板） | look 板子 | short 显示「[ N 张留言，M 张未读 ]」；long 列表格式 `[编号] 标题 作者 (时间)` |

现有板（`obj/board/*.c`）：一般用途 common_b（/d/snow/inn）、武者 fighter_b（武馆）、剑士 swordsman_b（/d/snow/schoolhall）、茅山派 taoist_b（/d/temple/temple1）、缘法轮 bonze_b（/d/sanyen/temple）、沐花镜屏 dancer_b（/d/latemoon/latemoon1）、意见反应 query_b（/d/wiz/entrance）、巫师板 wizard_b 与巫师工作进度 wizard_j（jboard，/d/wiz，用 project/report/terminate 指令，管理员性质）。容量均 30（common_b set capacity 30）。

---

## 11. 房间/NPC 挂的常用指令（不在 cmds 目录）

### 11.1 钱庄 convert（`std/room/bank.c`；实例：/d/city/bank.c 旺金钱庄、/d/snow/bank.c 安记钱庄）

- 语法：`convert <数量> <货币> to <货币>`；简写 `convert <数量> gold`（默认换银）、`convert <数量> silver`（默认换钱）、`convert gold/silver`（1 个）。比率按 base_value（金 10000 / 银 100 / 钱 1）。
- 拒绝文案：「指令格式：convert <数量> <货币种类> to <货币种类>」「你想兑换哪一种钱？」「你身上没有这种货币。」「兑换货币一次至少要兑换一个。」「你身上没有那麽多X。」「这种东西不值钱。」「这些X的价值太低了，换不起。」
- **deposit 函数体为空**（`bank.c:79-81`），存钱功能未实现；钱庄 sign 文案只承诺 convert。

### 11.2 商店（feature/vendor.c + 各商贩 NPC）

- `list`：NPC 里 `add_action("do_vendor_list","list")`（约 25 个商贩，如 /d/city/npc/vendor.c:33、/d/city/npc/weaponor.c:49、/d/city/npc/clother.c:63 等）；货单格式「你可以购买下列这些东西：名称(id)： 价格」（价格按 value 自动换算 两黄金/两银子/文钱，`vendor.c:28-35`）。看商贩 NPC（look）也会附货单（`cmds/std/look.c:211-213`）。
- `buy <物> from <商贩>`：见 §2；价格=物品 value，**无加价**（vendor.c:5-13）。
- 卖出/典当：当铺 `std/room/hockshop.c`：
  - `value <物品>`：估价，「X价值Y。如果你要典当(pawn)，可以拿到Z及一张当票。如果卖断(sell)，可以拿到W。」
  - `pawn <物品>`：得 value×60/100，物品销毁；`sell <物品>`：得 value×80/100，物品销毁。钱以银/铜找付（`pay_player`）。
  - 拒绝：「你要拿什麽物品给当铺估价？」「这是「钱」，你没见过吗？」「这样东西不值钱。」

### 11.3 朱鸿雪的 quest（`u/cloud/npc/god.c:54-170`；另一同名 NPC `u/cloud/npc/goddd.c:58`）

- 在其房间 `quest` 领任务；`combat_exp <= 1000` 被拒：「就凭你这种小角色也想? 还不快滚!」
- 任务按经验档位表选（1000/1500/2000/3000/5000/8000/10000/13000/17000/22000/40000/50000/60000/80000/100000，更高档 200000 以上已注释掉）；难度微调用 tfinished：成功+1（>9 归 0），失败归 0（≤−10 再−1）；`num += tfinished/3` 左右偏移档位。
- 任务类型：杀（「替我杀了『X』。」）/寻（「找回『X』给我。」），限时=quest.time 秒，提示「朱鸿雪沉思了一会儿，说道：请在N内」。
- **杀类任务完成在 combatd**：杀掉名字匹配目标且未超时→「恭喜你！你又完成了一项任务！」奖励=exp/pot/score 各一半基准+random 一半，再乘 quest_factor/10，文案「你被奖励了：N点实战经验/N点潜能/N点综合评价」（`combatd.c:690-735`）。
- **过期惩罚**：再来领新任务时气减半（`set kee, kee/2+1`），「真没用！不过看在你还回来见我的份上，就在给你一次机会．」。
- **交物领奖（accept_object）整段已注释掉**（god.c:192-250），“寻物”任务目前无交还奖励途径（只能等过期）。

### 11.4 渡船/探险动作

- 北驿道 `/d/city/nroad1.c:25-33`：`yell`（喊船）设 exits/up 到 `__DIR__"room"`，**该文件 /d/city/room.c 不存在**（喊了也走不了，加载失败→「无法移动。」）【未启用/残缺】。
- 玉螺湖 `/d/village/lake.c`：`paddle <boat|船>`（划回岸边）、`dive`（潜入湖底）；湖畔 `/d/village/lakeside.c:34`：`paddle`。
- 其余探险动作动词与所在房间（清单）：

| 动作 | 房间（short） |
|---|---|
| climb | d/canyon/road.c 碎石小路、d/canyon/canyon1.c 黄石隘口尾、d/choyin/guyehill.c 绝壁、d/oldpine/clearing.c 林间空地、d/oldpine/cliff1.c 山壁上的窄穴2、d/oldpine/cliff2.c 山壁上的窄穴、d/oldpine/cliffdown.c 悬崖边、d/oldpine/riverbank1.c 山涧之中2、d/chuenyu/rope_bridge.c 铁索桥、d/chuenyu/east_castle.c / west_castle.c 黑松城堡东西侧、d/chuenyu/east_garden.c / west_garden.c 东西花园 |
| push | d/snow/weapon_storage.c 兵器储藏室、d/chuenyu/tunnel4.c 地牢2、d/green/closed.c 绝地、d/village/lordhouse3.c 财主家南房 |
| pull | d/chuenyu/center.c 黑松阁正厅（roping） |
| jump | d/city/wall.c 院墙（`jump in`/`jump out`） |
| dive/paddle | d/village/lake.c、lakeside.c（玉螺湖） |
| search | d/canyon/bamboo/train.c 洞内石室、d/green/water.c 溪水边、d/latemoon/latemoon2.c 内厅2 等 |
| yell | d/city/nroad1.c 北驿道（见上，残缺） |
| take/move/press/turn/touch/pick/hold/hang/tie/scratch/swear/ponder/interject/pushaside/take_out/fillwater | 各谜题房间：d/latemoon/latemoon2.c、d/city/jitan.c 祭坛、d/latemoon/upstar/uproom3.c 缀芳阁、d/choyin/platform.c 云台、d/choyin/hollow3.c 寒谷尽头、d/choyin/club.c 草堂、d/village/road6.c 青石小路2、d/canyon/canyon4.c 隘口中道、d/green/station0.c 等 |
| go（自定义拦路） | d/canyon/bamboo/bamboo3.c 竹林道、d/choyin/npc/yamen_po.c、d/city/npc/guard.c 等 NPC 的 valid_leave/accept 拦截 |

注：**没有找到任何 `swim` 指令实现**（全库 grep `add_action.*"swim"` 与 swim 字符串均无）——游泳入水在代码里不存在，相关描述只是房间文案。

---

## 12. help()/doc 说明与代码不符清单（另立一节便于核对）

| # | 帮助怎么说 | 代码实际 | 依据 |
|---|---|---|---|
| 1 | exercise/meditate/respirate help：「[耗费量，预设值 30]」 | 无默认值，必须给数字 | exercise.c:20-22、meditate.c:15-17、respirate.c:17-19 |
| 2 | shout help：所有人听见 | 玩家被拒「目前暂不开放玩家 shout。」 | shout.c:6-8 |
| 3 | to help：多行输入再执行指令 | main() 函数体被注释掉，指令无效 | to.c:8-9 |
| 4 | suicide help：`suicide`=重新投胎 | 只实现了 `-f`；无参只是打印 "You commit suicide." | suicide.c:12-25 |
| 5 | score help：评价 100+ 才能看到天赋 | 条件实为 `wizardp(me) || age>=18` | score.c:56 |
| 6 | apprentice help：背叛师门“所有技能会减半，评价降零” | 背叛：score=0、betrayer+1（learn 上限−20/次）；技能减半只发生在被 expell 时 | apprentice.c:50-51、expell.c:43-47、std/char/master.c:5-16 |
| 7 | tune help：指定频道「反之打开」 | 只能关闭；打开靠对该频道说话 | tune.c:18-26、channeld.c:51-56 |
| 8 | wimpy help/指令：设定逃跑线 | 写入键 `"wimpy"`，判定读 `"env/wimpy"`，**指令无效**，需 `set wimpy N` | wimpy.c:19 vs std/char.c:87 |
| 9 | scribe 报错文案「scribe <符咒> on <物品>」（help 写 for 可选） | `for <对象>` 是必需参数 | scribe.c:19-21 |
| 10 | u_emote help（复制自 emote）：房内动作 | 实为发到【闲聊】频道，全 mud 可见；无参数时发乱码串 | u_emote.c:10,18 |
| 11 | give 帮助/put 报错文案细节 | put 无参数时错误文案写成「你要给谁什麽东西？」；give 的 `give all <人>` 分支永不命中（arg 已被 sscanf 拆掉） | put.c:17-18、give.c:17-19,45 |
| 12 | 文案“三分钟内不後悔”（suicide -f） | 实际 10 次 busy 倒计时（约 10 秒） | suicide.c:41-58 |
| 13 | recruit 条件按代码为 title==普通百姓 且 exp≥20000 且 age≥18 | 入派后 title 变门派头衔即不再满足——形似逻辑写反，照录供实测 | recruit.c:30-34、feature/apprentice.c:27-33 |
| 14 | who/finger help 未提消耗 | who -l 耗神 30、finger 耗神 50/15 | who.c:36-40、finger.c:12-25 |
| 15 | quit help 未提 | 玩家 quit 时丢下全部非 autoload 物品 | quit.c:20-25 |

其他“未启用”备注：chant.c 空指令；to.c 禁用；deposit 空函数；god.c accept_object 注释掉；北驿道 yell 目标房间缺失；cmds/std/scribe.b 为旧版备份（rehash 只收 `.c`，不可调用）；u/cloud/npc/tea_waiter.c 的 list 已注释掉；更高经验档任务（200000+）已注释掉。

---

## 13. 巫师专用指令目录（玩家不可用）

玩家路径只有 `/cmds/std/`、`/cmds/usr/`（include/command.h:9），以下目录玩家全部不可达：

| 目录 | 文件 |
|---|---|
| cmds/adm | dump.c profile.c shutdown.c |
| cmds/arch | callouts.c chinese.c cleanup.c poss.c possess.c promote.c purge.c reboot.c reclaim.c rehash.c wizlock.c |
| cmds/debug | dbxframe.c dbxwhere.c |
| cmds/imm | cd.c edemote.c goto.c ls.c mem.c more.c pwd.c status.c where.c |
| cmds/wiz | call.c cat.c clone.c config.c cost.c cp.c dest.c edit.c ff.c halt.c home.c ilist.c info.c localcmds.c mkdir.c mudlist.c mv.c qload.c relive.c rm.c rmdir.c smash.c snoop.c summon.c tail.c test.c ulist.c update.c whoami.c wizlist.c |

---

## 14. 未核实/存疑汇总

1. 【未核实】同名物品的序号指代（如 "sword 2"）——由驱动 parse_command 完成，mudlib 与本仓库 fluffos_src（空目录）中无法核实。
2. 【未核实】es/twiz/gwiz 等跨 mud 频道与 tell@/finger 远端是否实际连通（取决于 intermud 服务）。
3. 【未核实】recruit 的 title 条件（§12 #13）是否为有意设计。
4. 【未核实】exercise 内力瓶颈文案在源文件里带一个乱码残留字符（UTF-8 转换残留），游戏中实际显示待登录确认（本次未运行游戏）。
5. 【未核实】各门派 NPC 的 recognize_apprentice/accept_object/attempt_apprentice 具体放行条件（按门派分散在 daemon/class/*，未逐一展开）。
6. 所有数值公式（learn/study/practice/selflearn/exercise/meditate/respirate/enchant/enforce/quest 奖励）均为源码直读，但未实际运行验证取整与随机分布。
