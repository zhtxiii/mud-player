# HH-演示清单-2：门派功夫演示核对表（纯代码核对版）

依据 2026-12-23 对 `MUD-ES2/mudlib` 的逐文件阅读。每条后面括号是 `文件:行`（相对 mudlib）。
两个技能目录：`SKILL_D(x) = /daemon/skill/x`（include/globals.h:37），`d/skill/` 下的同名文件**不被引用**（旧拷贝）。
运功入口 `cmds/std/exert.c:21-33`：先调已配内功的 `exert_function`，失败再回退 `SKILL_D("force")`；
招式入口 `cmds/std/perform.c:15-40`：`perform <种类>.<招式>`，省略种类时拿武器按武器技能、空手按 unarmed；
施法入口 `cmds/std/cast.c`：`cast <咒文> [on <目标>]`，须 `enable spells`；`conjure` 同理须 `enable magic`。
练习 `cmds/std/practice.c:17-30`：只能练 enable 过的特殊功夫，涨 `基本技能/5+1` 点。
学习 `cmds/std/learn.c:54-64`：非嫡传弟子且对方 family/privs != -1 时必须对方有 `recognize_apprentice`；
非嫡传弟子受 `std/char/master.c:4-25` 的「只能教到 3×你的等级」限制。NPC 带 `assign_apprentice("弟子",0)` 会把 privs 从 -1 覆盖成 0，等于**只肯教自己的嫡传弟子**（见於兰天武、陈天星）。
拜师 `cmds/std/apprentice.c:85-89` 调 NPC 的 `attempt_apprentice`；对方没写这个函数就没反应。
enable 强制项 `cmds/std/enable.c:10-25,94-100`：换内功会 `me->set("force",0)`（内力清零），换咒文系清法力，换法术系清灵力。

## 一、天邪派（水烟阁）

师父文件：`daemon/class/fighter/master.c`（萧辟尘）、`daemon/class/fighter/champion.c`（於兰天武）。都在 `d/waterfog/guildhall.c:27-31`（水烟阁正厅）随刷；正厅入口 `d/waterfog/entrance.c:29-37`：手持兵刃会被「水烟阁武士喝道：慢著，进水烟阁，先放下你的兵刃！」拦住。
另有同文件拷贝 `d/latemoon/room/npc/aaa.c`（於兰天武复制品），没有被任何房间引用，是死文件。

| | 萧辟尘 | 於兰天武 |
|---|---|---|
| id | `master fighter`, `master`, `fighter` (master.c:10) | `master champion`, `champion`, `master` (champion.c:8) |
| 称号 | 小天邪；天邪派第16代弟子 (master.c:12,61) | 大天邪·水烟阁传功使；第15代 (champion.c:9-10,48) |
| 拜师 | `apprentice master fighter` → 「我天邪派门规甚严，……且发个誓(swear)来。」(master.c:83-84)；必须一字不差 `swear 守门规` (master.c:97)，否则「你发的是什麽鬼誓，别以为我没听到！」(master.c:102) | inquiry 拜师：「凡是想拜我为师的，得接我三招不死，你想试试(accept test)？」(champion.c:38-40)；`accept test` 连接三招 (COMBAT_D do_attack)，气<0 依次回「连第一招都撑不过，真是自不量力....」「便是有这许多不怕死的家伙....」「可惜，难道老夫一身武功竟无传人....」，全接住则「今日老夫终於觅得一个可造之才！」并 recruit (champion.c:81-119) |
| 收徒 | recruit 不改 class、不设 privs 覆盖（master.c:107-111），故可被同门再学 | recruit 只走默认流程；privs=0（champion.c:49），**只有他嫡传弟子能 learn** |
| 学(learn)门 | privs=-1，全派都可学，受 3× 规则 | — |

萧辟尘 set_skill (master.c:38-52)：unarmed100 sword60 blade40 throwing40 force100 parry60 dodge60 literate60 perception80 / six-chaos-sword80 celestial100 celestrike100 stormdance50 pyrobat-steps50；map_skill (54-59)：sword/parry→six-chaos-sword，force→celestial，unarmed→celestrike，dodge/move→pyrobat-steps。战斗 (31-36)：80% 触发 consider + exert powerup/recover；consider (113-138) 空手对空手会 unwield、对手有兵刃自己没兵刃就「……在下空手接招未免不敬。」wield sword。
於兰天武 set_skill (champion.c:51-62)：force100 unarmed100 sword80 blade80 parry100 dodge80 throwing50 / celestial100 celestrike100 spring-blade80 pyrobat-steps90；map_skill (64-67)：force→celestial，unarmed→celestrike，blade→spring-blade，dodge→pyrobat-steps。战斗只有 powerup/recover (43-47)。武器妖刀狗屠 (champion.c:71, houndbane.c:10)。

### 天邪神功 celestial（exert 表）

valid_enable force；learn：`杀气 < 等级×50` → 「你的杀气不够，无法领悟更高深的天邪神功。」；practice：只能用学的 (daemon/skill/celestial.c:6-22)。skill_improved：每逢 9 级且 cps<等级/4 时 cps+2「由於你苦练天邪神功，你的定力提高了」(celestial.c:29-38)。

| 键入 | 条件/花费 | 效果 | busy | 原话 |
|---|---|---|---|---|
| `exert powerup` | 只对自己「你只能用天邪神功提升自己的战斗力。」；force≥100 否则「你的内力不够。」；已在运功中拒绝「你已经在运功中了。」(fighter/celestial/powerup.c:11-22) | 扣 force100，杀气+100+force等级/2，apply/attack、apply/dodge 各 +force等级/3，持续 force等级 秒后移除「你的天邪神功运行完毕，将内力收回丹田。」 | 战斗中 3 | 「$N微一凝神，运起天邪神功，全身骨节发出一阵爆豆般的声响！」 |
| `exert powerfade` | force≥100；杀气≤0 拒「你现在毫无杀气。」(powerfade.c:11-21) | 扣 force100、**伤神100**，杀气 −100−force等级/3；若在战斗中且 random(force等级)<cps×3 会把自己弄晕（unconcious）(powerfade.c:31-33) | 无 | 「$N微一凝神，运起天邪神功，放慢呼吸，开始收敛自己的杀气 ....」 |
| `exert roar` 天邪虎啸 | 只能战斗中「天邪虎啸只能在战斗中使用。」；force≥150 (roar.c:13-16) | 扣 force150、伤气10；对房内每个活物：resist 判定 `force等级/2+random(force等级/2) < 对方cps×2`；伤害 = force等级 − 对方max_force/10，伤神，对方 force<force等级×2 再伤神/2 的内伤；被震到的人对你 fight/kill (roar.c:22-44) | 5 | 「$N深深地吸一口气，开始发出有如猛虎般的啸声！」；受震者见「你觉得眼前一阵金星乱冒，耳朵痛得像是要裂开一样！」 |
| `exert recover / refresh / regenerate` | 通用，所有内功都行；force≥20 | 见「机制」：补 kee/sen/gin = force等级/3+10 (d/force/recover.c:20-35 等) | 战斗中 1 | recover「$N深深吸了几口气，脸色看起来好多了。」refresh「$N微一凝神，缓缓地吸了口气，看起来有精神多了。」regenerate「$N深深地吸了口气，手脚活动了几下，看起来有活力多了。」 |

### 外功表（萧辟尘/於兰天武教）

| 功夫 | 配在 | 师父等级 | 学习条件（原话） | practice |
|---|---|---|---|---|
| six-chaos-sword 六阴追魂剑 | sword+parry (daemon/skill/six-chaos-sword.c:59-62) | 萧辟尘80 | max_force<100：「你的内力不够，没有办法练六阴追魂剑。」(45-50)；必须持剑「你必须先找一把剑才能练剑法。」(52-54) | 30气+5内力，「你按著所学练了一遍六阴追魂剑法。」(69-78) |
| celestrike 天邪掌法 | unarmed (68) | 萧/於/陈天星 100/100/80 | 持兵器：「练天邪神掌必须空手。」(58-59)；celestial<20：「你的天邪神功火候不足，无法练天邪掌法。」(60-62)；max_force<100「你的内力太弱，无法练天邪掌法。」(63-64) | 30气+5内力 (75-84) |
| spring-blade 春风快意刀 | blade+parry (spring-blade.c:41-44) | 於80·陈剑秋120·陈天星150 | 无 | 40气；无刀「你必须先找一把刀，才能练刀法。」(51-62) |
| pyrobat-steps 火蝠身法 | dodge+move (21-24) | 於90 | 无 | 30气「你的体力太差了，不能练火蝠身法。」(36-42) |
| stormdance 七宝天岚舞 | dodge (14) | 萧50 | 非「女性」：「七宝天岚舞只有女性才能练。」；spi<20「你的灵性不够，没有办法练七宝天岚舞。」(16-23) | 30神「你的精神太差了，不能练七宝天岚舞。」(31-37) |

说明：six-chaos-sword 每升1点杀气+100、逢10级再+1000 并提示「你突然觉得一股恶气冲上心头，只觉得想杀人....」(86-92)。celestrike 七式（大天罗式×2、小天罗式、雪阳三连月、灵动五方鼓、风雷七星断、气撼九重天）(5-54)。six-chaos-sword 六式（群魔乱舞 damage170/dodge50、厉鬼缠身、百鬼夜行、饿鬼拦路、鬼影幢幢、秋坟鬼唱）(7-43)。spring-blade 七式（春风拂人醉 damage200/dodge70、远山伴人痴、飞花逐人香、柳叶随人笑、倩影惹人怜、芦雪碎人影、彩蝶灼人衣）(5-34)。pyrobat-steps 5 条 dodge_msg（「可是$p侧身一让，使出「寒蝠掠江」，$N这一招扑了个空。」等）(14-20)。stormdance 5 条（「但$n一式「蕙芳下凡」随著轻轻一叹，顺著$N的招式飘出六尺之外！」等）(6-12)；每逢9级 per<等级/4 时 per+2「由於你勤练舞技，你的容貌提高了」(39-49)。**天邪派没有任何 perform**（fighter 目录下无 perform 文件）。

## 二、绝尘派

师父 `daemon/class/juechen/master.c`（绝尘子），刷在 `d/green/cavehall.c:15-18`（石室大厅）。id：`master outer`/`master`/`outer` (master.c:7)。
拜师 (72-97)：① title != “普通百姓” → 当场 chat「(称号)(绰号)(名字)要叛师！！！」并 kill_ob；② spi<24 → 「入我派者，需有慧根。…的资质不宜！」；③ combat_exp<100000 → 「…似乎尚缺江湖历练，不宜投入绝尘门下。」。收徒后 class="taoist" (99-103)。
set_skill (42-56)：force120 dodge100 parry120 unarmed80 sword100 staff100 literate120 tao-mystery120 perception100 magic150 spells150 juechen-force120 magic-array120 jingang-staff100；map_skill (58-60)：staff→jingang-staff，spells→magic-array，force→juechen-force。战斗 (33-40)：40% cast dun / cast saveme + 说话「你为何无故滋事，误我清修！」「贫道向以遁世为乐，你何苦如此相逼？」。带金刚杖(78)与紫金冠(帽,spells+5/int+3) (juechen/jingang_staff.c, hat.c)。
同目录 `d/green/npc/master.c`（龙若法王「master neon」，绝尘派法师）**编译即坏**：line 61 `map_skill("spells",magic-array);` 少引号，且没有任何房间加载它——不可作为师父。
**绝尘派没有 perform。** 绝尘心法没有 exert_function_file（daemon/skill/juechen-force.c 全文只有 practice 拒语「绝尘心法只能用学的或是从运用(exert)中增加熟练度。」），只能用三个通用运功。

### 奇门遁甲之术 magic-array（cast 表）

valid_enable spells；type knowledge；learn：tao-mystery ≤ magic-array → 「你的小天魔道修为不够，无法领悟更高深的奇门遁甲之术。」(daemon/skill/magic-array.c:10-15)；practice 拒「法术类技能必须用学的或是从实战中获取经验。」(21-24)。tao-mystery 小天魔道每升 1 点杀气 +100 (tao-mystery.c:10-13)。

| 键入 | 花费 | 效果 | 原话 |
|---|---|---|---|
| `cast dun`（对自己） | mana80+神30 (juechen/magic-array/dun.c:20-23) | random(spells)<30 失败「你失败了。」；成功把自己传送到 /d/snow/temple（城隍庙,d/snow/temple.c:7）(dun.c:64) | 「$N口中喃喃地念著咒文，忽然大喝一声“疾！”」+黑气/金光/火焰/长虹/大雾 五选一 (25-53) |
| `cast dun on <目标>` | mana200+神80 (dun.c:73-75)；目标 busy 中则拒「(他)正自顾不暇，放胆进攻吧。」(67-69) | random(spells)<40 失败；命中判定 ap=spells³/10×当前神/100 vs 对方 combat_exp (dun.c:106-113)；成功定身 busy = mana/200 + mana×mana_facter/50 − 对方max_mana/100（下限0）+2 (114-121) | 同上五选一「只见一道黑气罩在$n身上！」等；失败追加「但是$n纵身一跃，脱离了围困。」并自己 busy1 |
| `cast saveme` | mana100+神60 (saveme.c:12-18)；非战斗拒「只有战斗中才能召唤天将！」(9-11) | random(spells)<60 失败「但是什麽也没有发生。」；成功召 /obj/npc/heaven_soldier（天）助战 (saveme.c:22-29) | 「$N喃喃地念了几句咒语。」 |

jingang-staff 金刚杖法：valid_enable staff+parry；learn：str+max_force/10<50 → 「你的膂力还不够，也许该练一练内力来增强力量。」；practice 60气且须持杖「你必须先找一根木杖或者是类似的武器，才能练杖法。」（jingang-staff.c / cloudstaff.c 同式）。

## 三、步玄派

师父 `daemon/class/scholar/master.c`（骆云舟，`master scholar`/`master`）。刷在 `daemon/class/scholar/entrance.c:23-25`（曼雩台2，valid_startroom=1，存盘点）；`d/choyin/entrance.c` 是同一房间的复制品（bridge5 的 east 指向它，内容一致）。
拜师 (63-77)：无 marks/桃林 → 「你还是先走一趟东边的桃林吧。」并 set marks/书生=1 放行；有 marks/桃林 → recruit 并清 marks。出口 valid_leave (34-41)：没 marks/书生 时「东行的道路被骆云舟挡住了.」；放行后 east 会 set taolin_steps=3。
桃林 `daemon/class/scholar/taolin.c`：read note 看缺字诗，`go <方向>` 对 3 次即出（走对 steps-1，走错 steps+3，≤1 时成功 set marks/桃林 并送回曼雩台）(86-115)。字条 11 句及答案见攻略07（与代码 Note_Msg 表 18-30 一致）。
set_skill (39-51)：dodge100 force80 instruments70 literate150 move100 music100 parry90 perception80 sword100 unarmed60 mysterrier120 mystforce100 mystsword100；map_skill (52-56)：move/dodge→mysterrier，force→mystforce，sword/parry→mystsword。战斗 (33-37)：30% exert recover + perform move.hasten。武器风泉之剑（被打死会变风泉剑灵 NPC 续战，windspring.c:23-38）。

| 功夫 | 配在 | 等级 | 学习条件（原话） | practice |
|---|---|---|---|---|
| mystforce 步玄心法 | force (mystforce.c:5) | 100 | 无 | 拒：「步玄心法只能学，或是从运用(exert)中增加熟练度。」(9-12)；**无专用运功**（exert hook 被注释，14-18），只有通用三式 |
| mystsword 小步玄剑 | sword+parry (mystsword.c:50-53) | 100 | mystforce<30「你的步玄心法火候还不够。」(37-38)；max_force<100「你的内力不够，没有办法练小步玄剑。」(40-41)；须持剑 (43-45) | 30气+5内力「你按著所学练了一遍小步玄剑。」(60-69)；四式：暮雪三叹/处子弄笛/阳谷白练/薰容逐电 (7-31) |
| mysterrier 步玄七诀 | dodge+move (mysterrier.c:13-16) | 120 | 所配内功非 mystforce：「步玄七诀必须配合步玄心法使用。」(20-21)；music < 七诀/2：「你的音律之学修为不够，无法领悟更高深的步玄七诀。」(22-23) | 20气+20神「你的气或神不够，不能练步玄七诀。」(33-41)；dodge_msg 5 条（「$n身影一转，轻易地避开了这一招。」等）(5-11) |
| music 音律 / instruments 乐器 | knowledge | 100/70 | 无 | 不可练；music 每逢9级 spi<等级/4 时 spi+2「由於你学习音律之学有成，你的灵性提高了」(music.c:9-19) |

### perform move.hasten 玄羽乱舞（scholar/mysterrier/hasten.c）

| 键入 | 条件 | 花费 | 效果 | busy | 原话 |
|---|---|---|---|---|---|
| `perform move.hasten`（`perform dodge.hasten` 同效，两栏都 map 到 mysterrier） | 只能战斗中「「玄羽乱舞」只能在战斗中使用。」(12-13)；kee<70「你的气不够！」(15)；force−max_force<70「你的真气不够！」(16-17)（先打坐把内力打到超过上限） | 先 0，之后每绕一圈扣 10气+10内力 (37-38) | 次数 = mysterrier/20+2，上限 7 (22-23)；每圈自动选敌 COMBAT_D->fight 真打一次 (35) | 3 | 开场 HIY「$N使出步玄七诀第一式「玄羽乱舞」，身法陡然加快！」；绕圈 CYN「$N迅捷无伦地在$n身旁绕了一圈 ...」；没敌可绕时「$N的身形转了几转，倏地停住了脚步。」、打不中「但是$N找不到机会出手！」 |

## 四、振远镖局

### 陈剑秋「霹雳刀」 `u/cloud/npc/b_header.c`

id：`master guardman`/`guardman`/`master` (b_header.c:8)；刷在 `u/cloud/biaoju.c:15-17`（镖局）。振远镖局第1代镖头 (28)。
拜师 (62-74)：cor<25 → 「走镖危险甚大，依我看…似乎不宜冒这份险？」；否则「很好，…本镖局不会亏待你的。」recruit。收徒后 class="guardman" (76-80)。
set_skill (38-45)：unarmed60 parry100 dodge60 blade100 force20 literate40 spring-blade120；map_skill：blade→spring-blade (47)。**没有配内功、没有内功绝艺——本门弟子学不到任何内功特殊技**（他只有基础 force 20）。战斗 AI 被注释 (33-36)。武器霜月刀 (moon_blade.c:9)。
忘忧草换荐信 (82-111)：必须 family=振远镖局；给他忘忧草（名字须是「忘忧草」）且草的 master_id 是你 → 「$N大喜过望，：“好，好，我这就给你写信。”」→ 交给你信件（「师叔：小徒在我这里学满，欲求教于您老，敬请收纳他为徒。侄：剑秋 敬上」letter.c）。草来自 `d/choyin/lionroom.c` 神秘洞穴的护草神兽（lion.c:37-47 死时掉 master_id=凶手 id 的草）；在洞穴 `smell grass` 会直接把你送到镖局（lionroom.c:33-49）。

### 陈天星（京师振远总局总镖头） `d/city/npc/chen.c`

id：`master chen`/`master` (chen.c:8)；刷在 `d/city/biaoju.c`（振远总局）。**可收徒——攻略07写错了**：他没写 attempt_apprentice（`apprentice` 无反应），但 `accept_object`(68-87) 收信件：id=letter 且 letter.master_id == 你 → 「果然是剑秋侄儿推荐来的。我收你啦。」recruit，class="guardman"、称号「振远镖局第一代弟子」(89-95)。拿别人/伪造的信会被拆穿（「陈天星狐疑地望着$N，说这是你的嘛？」）。
set_skill (46-55)：force100 unarmed100 **blade150** parry100 dodge80 celestial80 celestrike80 **spring-blade150** pyrobat-steps70；map_skill (57-61)：force→celestial，unarmed→celestrike，blade/parry→spring-blade，dodge→pyrobat-steps。inquiry：天邪神掌「那是我和於兰天武交换武功学的」。
= 想演示天邪 exert 又不想拜水烟阁的话，走信件拜陈天星即可（celestial 80 够配 exert，学要杀气）。

### 短歌刀法 shortsong-blade（没人教）

valid_enable blade+parry；learn 无条件；practice 40气须持刀（daemon/skill/shortsong-blade.c:51-63）。七式全是《短歌行》：对酒当歌/人生几何/譬如朝露/去日苦多/慨当以慷/忧思难忘/何以解忧 (4-35)。文件里还有 4 条 parry_msg（唯有杜康/青青子衿/悠悠我心/但为君故）+4 条 unarmed_parry_msg（沉吟至今/呦呦鹿鸣/山不厌高/天下归心）(76-98)——**死代码**：combatd.c:295 只调 SKILL_D("parry") 的基础 4+2 条（「只听见「锵」一声，被$p格开了。」等，daemon/skill/parry.c:3-11）。带刀侍卫（d/choyin/npc/magistra.c:31 shortsong-blade 150）无 recognize_apprentice，学不到。

## 五、武馆/封山剑派与雪亭镇诸师

### 柳淳风（淳风武馆大厅，d/snow/schoolhall.c:15-18；门派=封山剑派） `daemon/class/swordsman/master.c`

id：`master swordsman`/`swordsman`/`master` (8)。拜师 (71-83)：cor<20 或 cps<20 → 「学剑之人必须胆大心细，依我看…的资质似乎不宜？」。class="swordsman"。
set_skill (38-49)：unarmed40 parry120 dodge80 sword150 force40 literate60 fonxanforce60 fonxansword150 liuh-ken60 chaos-steps100 spider-array85；map_skill (51-54)：unarmed→liuh-ken，sword/parry→fonxansword，dodge→chaos-steps。战斗 (33-36)：60% perform sword.counterattack。武器玄苏剑（blackthorn）。

### 封山派内功 fonxanforce — exert heal（swordsman/fonxanforce/heal.c）

| 键入 | 条件 | 花费 | 效果 | 原话 |
|---|---|---|---|---|
| `exert heal` | 战斗中拒「战斗中运功疗伤？找死吗？」(9-11)；force−max_force<50「你的真气不够。」(13-15)；eff_kee<max_kee/2「你已经受伤过重，只怕一运真气便有生命危险！」(16-19) | force 50 | receive_curing("kee", 10+force等级/5)，**并把 force_factor 清 0**（heal.c:29-31） | 「你全身放松，坐下来开始运功疗伤。」旁人见「…坐下来运功疗伤…吐出一口瘀血，脸色看起来好多了。」 |

### 封山剑法 fonxansword — perform 三式（swordsman/fonxansword/）

| 键入 | 条件/花费 | 效果 | busy | 原话 |
|---|---|---|---|---|
| `perform sword.counterattack` 「封」字诀 | 目标在战斗中 (counterattack.c:11-17)；目标已定身则拒「…目前正自顾不暇，放胆攻击吧！」 | random(我方combat_exp)>对方/2 时定对方 fonxansword/20+2 拍 | 自己 1 | 「$N使出封山剑法「封」字诀，连递数个虚招企图扰乱$n的攻势，」+「结果$p被$P攻了个措手不及！」/「可是$p看破了$P的企图，并没有上当。」 |
| `perform sword.fakefault` 「缺」字诀 | 同上；已在运功中拒「你已经在运用中了。」(fakefault.c:26-27) | 卖破绽：自己 apply/attack −skill×3、apply/dodge +(12−skill)×5；skill=(300−sword等级)/20 夹在 2..10；skill 秒后还一击（attack +amount×3+(12−amount)×10、damage +(12−amount)×3）并吃对方一记反击 (fakefault.c:8-25,41-55) | 失败时 1 | 「$N剑招陡变，空门大开，诱使$n进招，」/「可是$n看破了$N的企图，并没有上当。」/反击时「$N突然对$n发出奋力一击！」 |
| `perform sword.swordjab` 「逐」字诀 | 同上 (swordjab.c:11-15) | random(exp)>对方×2/3 时连击 1+random(3) 次（do_attack） | 无 | 「$N使出封山剑法「逐」字诀，剑法一紧，剑光罩向$n，」+「$p已显吃力。」/「$p从容化解」；**代码直接 add("eff_kee",-10) 扣自己 10 有效气**（swordjab.c:29，疑似笔误） |

其余武馆功夫：liuh-ken 柳家拳法（unarmed；「练柳家拳法必须空手。」；practice 30气，四式古松挂月/傲雪冬梅/孤崖听涛/荒山虎吟）；chaos-steps 倒乱七星步（dodge+move；max_force<50「你的内力不够，没有办法练倒乱七星步。」；30气+3内力；7 条 dodge_msg「$n一招「天玑离枢」轻轻巧巧地避了开去。」等）；spider-array 灵蛛剑阵（配 array；`team form` 组阵须正好 8 人「灵蛛剑阵共需八人，少一个多一个都不行。」，成功「$N率领众人四下站定八个方位，组成了「灵蛛剑阵」！」，spider-array.c:9-17；无法 practice）。

### 其他雪亭镇/绮云镇之师

| 谁 | 文件/在哪 | 会什么 | 门 |
|---|---|---|---|
| 李火狮（拳法教练） | d/snow/npc/fist_trainer.c，武馆教练场 (school2.c) | liuh-ken20 unarmed30 dodge30 | recognize：family=封山剑派 才教，否则「对不起，这位…您不是我们武馆的弟子。」+「李火狮不愿意教你拳法。」；accept_fight 同规矩（「馆主吩咐过，不许和来这里的客人过招。」） |
| 魏无极（教书先生） | d/snow/npc/teacher.c（school.c 书院用 teacher，teacher1 是未用复制品） | literate60 | 先给 ≥500 文钱（5两银）：「很好，从今天起你随时可以来问我有关读书识字(literate)的任何问题。」；没交钱认不出你：「咦？我不记得收过你这个学生啊....」(52-77) |
| 李师师（名妓） | u/cloud/npc/girl.c，怡红院二楼 (u/cloud/jiyuan2.c:11) | literate100（全游戏可学最高之外，骆云舟 150 更高） | 送**不是钱**的东西（钱→「我对钱没兴趣！」）；男性且 per≥25 否则「我对您没兴趣！」；收下说「能做相公的老师，真是三生有幸。」；此后 learn 放行 (33-66) |
| 逄义、柳绘心、紫衣童子、带刀侍卫、刘老农、老者、瑷伦以外所有带武 NPC | 各 npc 文件 | — | 无 recognize_apprentice 且非你的嫡传师父 → learn 一律被拒（learn.c:61 调不到就返回 0）。攻略07里「逄义（同门长辈）」**实际教不了** |

## 六、其他门派的功夫速览（演示备用）

| 门派/师父 | 文件 | 状态 | 绝艺与指令 |
|---|---|---|---|
| 晚月庄 蓝止萍（d/latemoon/latemoon1.c） | daemon/class/dancer/master.c | 可拜，只收女 | stormdance100 tenderzhi100（「柔虹指是只有女子才能练的武功。」）iceforce100 snowwhip90（「寒雪鞭法」max_force<150 拒）；exert chillgaze 意寒睨（战斗中，force50+神20，伤对方神 = force_factor×2 − max_force/15；dancer/iceforce/chillgaze.c）；无 perform |
| 晚月庄瑷伦（东厢，d/latemoon/room/npc/elon.c） | 同上目录 | 可拜：exp≥10万、女、普通百姓、`accept test` 接三鞭 | whip150 throwing150 dodge150 unarmed150 force150 iceforce130 stormdance130 tenderzhi130 snowwhip130——**女号最佳基本功师父** |
| 花紫会 陆得财（d/choyin/n_street1.c） | daemon/class/beggar/master.c | 可拜，身上钱<100 文（「我们花紫会只收化子」） | spicyclaw100 油流麻香手、serpentforce100 伏蛟功（唯一能 practice 的内功：须有水，「伏蛟功只能在有水的地方练。」30气+10内力）；无专用 exert/perform |
| 山烟寺 玄智和尚（d/sanyen/temple.c） | daemon/class/bonze/master.c | 可拜，须先剃度（ask 剃度→kneel）男 | lotusforce100 莲华心法（buddhism 须≥它）：exert heal（同封山式）、exert lifeheal（替人疗伤）；essencemagic100 八识神通：conjure drift_sense/heart_sense/void_sense；cloudstaff100；无 perform |
| 逍遥派 逍遥子 | daemon/class/ninja/master.c | **代码完好可拜**（per≥25、literate≥50、普通百姓；杀已入门者），但**没有被任何房间加载** | wu-shun120 小无相功（literate 须≥它）、linbo-steps150 凌波微步（literate<60 拒）、ts-fist120 天山折梅手；均无 exert/perform |
| 日陀罗寺龙若法王 | daemon/class/lama/master.c | 收徒整段被注释（114-136），也没加载 | cloudstaff/lotusforce/buddhism/essencemagic 各100 |
| 月牙神教金□、鬼笠馆早川直义 | assassin/ronin master.c | attempt_apprentice 注释掉、没加载 | 金□有 spicyclaw100/serpentforce100（早川的被注释） |
| 游牧 yirong 易容 | daemon/skill/yirong.c → nomad/yirong/yirong.c | valid_enable move；perform_action_file 存在但**没人会这技能**（全库无 set_skill("yirong")） | `perform yirong` 化装成 env/yi_target 的 id/name（若能学到） |

## 七、基本技能：能教到最高的师父（可教学者）

剑 sword 柳淳风150（封山）｜刀 blade 陈天星150（信件）｜杖 staff 绝尘子100/玄智100｜鞭 whip 瑷伦150（女）｜锤/斧/匕/叉 无师（hammer/axe/dagger/fork 无人 set_skill 且无人可教）｜暗器 throwing 瑷伦150（女）/蓝止萍100｜拳脚 unarmed 瑷伦150（女）/萧辟尘100｜招架 parry 绝尘子120/柳淳风120｜轻功 dodge 瑷伦150（女）/骆云舟·陆得财·蓝止萍·绝尘子100｜行动 move 骆云舟100（唯一有 move 高手）｜内功 force 瑷伦150（女）/绝尘子120｜听风辨器 perception 绝尘子·蓝止萍100｜读书 literate 骆云舟150/绝尘子120/李师师100｜偷窃 stealing 陆得财40（须先穷）｜音律 music 骆云舟100｜乐器 instruments 骆云舟70｜天师正道 taoism 林忌100｜大乘佛法 buddhism 玄智100｜法术 magic 绝尘子150｜咒文 spells 绝尘子150｜诵经 chanting 玄智100｜小天魔道 tao-mystery 绝尘子120。
（逍遥子未加载故不计；数字都来自各 master 文件 set_skill。）

## 八、攻略（07/08/06）与代码不符处

1. **陈天星可以拜**（07 第22行、第五节、08 第31行都说「拜不进去」）：他虽无 attempt_apprentice（apprentice 无回应），但有 accept_object 信件收徒链：杀护草神兽→忘忧草→陈剑秋写荐信→交陈天星即 recruit（chen.c:68-95、b_header.c:82-111、lion.c:37-47）。且他是 blade150/spring-blade150/celestial80 的最佳刀法师父。
2. **逄义教不了**（07 第44行说同门可向他学）：d/snow/npc/mercenary.c 无 recognize_apprentice、无 family，learn.c:61 直接拒绝。柳绘心正确（同样教不了，07 的结论碰巧对）。
3. 於兰天武**只教自己的嫡传弟子**（champion.c:49 assign_apprentice("弟子",0) 把 privs 覆盖成 0），同门（萧辟尘弟子）向他 learn 会被 learn.c:61 拒——07 表格把他当普通教头没提这一限制；同理陈天星只教自己收的人，陈剑秋的弟子不能找他学。
4. 07「天邪神功的招式（exert）：powerup、powerfade、roar」正确，但漏了 powerfade **伤神 100 且战斗中可能把自己震晕**（powerfade.c:31-33），演示时要用满神的角色。
5. 08 第65行「shortsong-blade（招式是《短歌行》…）」正确，补充：它的招架台词是死代码（combatd 只用基础 parry 的 4+2 条），演示招架时不会出现「唯有杜康」等句。
6. 08 第51行基本技能表没提 move：能教行动(move)的只有骆云舟 100（mysterrier 也配在 move 上）；basic move 谁都只有 0。
7. 08 第103行「wu-shun 也没人教」对，但漏了逍遥子本人可拜（只是没被放进世界）；若把 ninja/master 装进房间，逍遥派立即可玩（per≥25、literate≥50、普通百姓）。
8. 07 第24行说骆云舟是「曼雩台2」且为存盘点：房间有两份（/d/choyin/entrance.c 与 /daemon/class/scholar/entrance.c，内容相同），bridge5 走的是 d/ 副本、桃林出口回 daemon/ 副本，都生效，不影响。
9. 绝尘派读法补充：d/green/npc/master.c（龙若法王 master neon）因 map_skill 少引号编译不过，且无房间引用——攻略未提，注意别把它当第二绝尘师父。
10. 06-战斗与本次核对一致，无发现错误；补充一条：招架台词固定出自基础 parry 技能（combatd.c:295），不会随 enable 的招架功夫变化。
