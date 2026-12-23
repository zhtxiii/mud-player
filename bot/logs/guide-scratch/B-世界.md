# B. 世界、区域与路线（以代码为准）

> 依据：只读扫描 `mudlib/d/**` 与 `mudlib/u/**` 全部房间/NPC 代码（脚本在 `bot/logs/guide-scratch/`：`extract_rooms.py`、`extract_npcs.py`、`extract_actions.py`、`graph3.py`，数据在 `rooms.json`、`npc_stats.json`、`moves.json`、`routes_final.json`）。所有房间名、人名、出口方向均照原文件引用（原文为繁体者保留繁体）。未在代码中读到的一律标【未核实】。参考了旧 world_graph.json 仅用于交叉核对，最终以代码为准。
>
> 术语约定：`ACT` 表示该移动不是普通出口，而是房间代码里的 `add_action` 命令（如 `climb chain`、`hold vine`）；`PUZ` 表示需要先做机关动作才会临时打开的出口。ES2 的门（`create_door`）未加 `DOOR_CLOSED` 时默认可通行；加了的需要 `open` 后再走。

---

## 1. 区域总览

| 区域 | 目录 | 实际房间数 | 房间里的主要地名 | 一句话说明 | 从城隍庙出发（方向序列，分段可换行） | 危险度 |
|---|---|---|---|---|---|---|
| 雪亭镇 | d/snow | 36 | 雪亭镇街道2/4/5/6、广场、黄土小径、青石官道 | 新手村，钱庄/客栈/药铺/当铺/武馆齐全 | 出庙即达（`west` 到广场） | 低（疯狗主动攻击） |
| 野羊山 | d/goathill | 15 | 山路8/10/6/7/9、山路转角、峡谷、岩洞 | 山地土匪区+岩蛭洞穴，小土地庙有隐士 | `west north north north north north north` 到山路8 | 中（土匪主动攻击） |
| 青石村 | d/green | 39 | 三叉路口、石板路、采石场、迷阵、石室 | 小山村+八卦迷阵+绝尘子石室 | `west north north north north north east` 到石板路2 | 低-中（迷阵困人） |
| 老松林 | d/oldpine | 41 | 林间小路、林间空地、松树林、老松寨、瀑布 | 松林+随机迷宫+土匪寨+瀑布密道 | `south east east south south southeast east` 到林间空地 | 高（强盗、毒蛇、迷路） |
| 泓水诸镇（绮云镇/卧龙岗/日照山） | u/cloud | 51 | 卧龙岗、绮云镇、江北/江南渡口、泓水、日照山 | 泓水北岸大市镇+南岸去山烟寺的通道 | `south west south southeast southup southdown southeast southeast` 到绮云镇 | 中（卧龙岗强盗） |
| 乔阴县城一带 | d/choyin | 62 | 乔阴县城北/南/东门、福林大街、树王坟、桐柏山、云梦大泽 | 大县城+城外山水（书生、丐帮在城中） | `south west south southeast southup southdown southeast southeast south south east south east south south south south south south south south east` 到县城北门（约22步） | 中-高（云梦大泽巨蟒500k、官兵1M） |
| 灵心观（茅山派） | d/temple | 27 | 灵心观前/广场/大殿、石英岩石阶 | 山上道观，茅山派总坛 | `south east east east eastup northup eastup northup east north north north` 到大殿 | 低 |
| 山烟寺 | d/sanyen | 18 | 山烟寺山门/寺门/大雄宝殿、塔林、隧道 | 佛寺，玄智和尚坐镇 | 从绮云镇走渡口过江最短（见 §2） | 低 |
| 晚月庄 | d/latemoon | 74 | 晚月庄大厅、湘园、二楼、竹林、蜿蜒小径 | 舞派「晚月庄」大宅+园林 | `south west south southeast southup southdown southeast southeast south south east south east west×7` 到大厅（约21步） | 低（庄内高手如云但多为 friendly） |
| 水烟阁 | d/waterfog | 27 | 水烟阁正门/正厅、白石阶梯、葬剑亭 | 「武者同盟」总舵 | `south west west west west north west northwest west northup northup eastup northup northup westup northup north` 到正门（17步） | 低 |
| 黄石隘口/天驼关 | d/canyon | 27 | 碎石小路、黄石隘口、天驼关、军营 | 雪亭镇↔京师的关隘+驻军+迷境 | `south west west west west southwest` + `climb chain` 到隘口尾（7步） | 中（爬索扣血、官兵900k） |
| 傅家坡村/玉螺湖 | d/village | 26 | 黄土大道、青石小路、玉螺湖、忘情谷、财主家 | 天驼关外的村子+湖底冰龙洞 | 过天驼关后 `south×8` 到三叉路口3 | 中（水下白鳞冰龙1M×6） |
| 京师 | d/city | 54 | 天桥、午门、神武门、祭坛、尚书府、太白酒楼 | 帝都，商店最全，振远总局 | `south west west west west southwest` + `climb chain` + 天驼关 + 黄土大道 + 北驿道（约20步到十字路口2） | 低 |
| 黑松淳于堡 | d/chuenyu | 37 | 黑松山、黑松淳于、黑松阁、地牢 | 反派堡垒（淳于怀太），**本版无法步行进入** | 无路（见 §4 孤岛） | （极高但进不去） |
| 阴间（酆都） | d/death | 12 | 鬼门关、奈何桥、酆都城门 | 死后世界，死亡后传送至此 | 死亡自动到达（DEATH_ROOM） | 特殊 |
| 巫师区 | d/wiz | 4 | 巫师会客室/交谊厅、法院 | 玩家只能进会客室 | 饮风客栈 `open door` 后 `northwest` | 无 |
| 乱葬岗 | d/graveyard | 2 | 黄土小径、乱葬岗 | **孤岛**，无路可达 | — | — |

非地图目录：`d/skill`（47个技能文件）、`d/force`（3个练功文件）、`d/npc`（散装NPC）、`u/cp`（4个NPC，其中 `u/cp/chater2` 生成于京师北驿道2）、`d/jail`（1房，牢房，无入口）。

---

## 2. 主要路线表

> 方向序列用代码原词（`southup`、`eastup` 等）。`climb` 类动作见 §3 对应房间的写法与条件。已抽查：canyon/road 铁索、sanyen 隧道、各城门与金门/拱门/垂花门、waterfog 阶梯链、jitan/weapon_storage/road6 机关——见 §3 标注。

### 2.1 雪亭镇内部（从城隍庙 d/snow/temple.c，出口 `south`、`west`）

| 目的地 | 方向序列 | 途经 |
|---|---|---|
| 广场 | `west` | 城隍庙→广场 |
| 饮风客栈 | `west` `west` | 广场→客栈 |
| 安记钱庄 | `west` `north` `west` | 广场→雪亭镇街道2→钱庄 |
| 打铁铺子 | `west` `north` `north` `west` | 街道2→街道→打铁铺 |
| 桑邻药铺 | `west` `north` `north` `north` `west` | 街道→街道5→药铺 |
| 丰登当铺 | `west` `north` `north` `north` `east` | 街道5 东侧 |
| 雪亭驿 | `west` `north` `north` `north` `north` `west` | 街道3 西侧 |
| 书院 | `south` `west` `west` `south` | 街道6→街道4→书院 |
| 淳风武馆大厅 | `west` `north` `east` `east` `east` | 街道2 东→大门→教练场→大厅 |
| 兵器储藏室 | `west` `north` `east` `east` `north` | 教练场 北 |
| 山坳（北郊十字路口） | `west` `north` `north` `north` `north` `north` | 街道3 北出镇 |
| 青石官道（sroad4，往京师/黄石隘口） | `south` `west` `west` `west` `west` | 城隍庙→黄土小径3→街道6→街道4→青石官道2→青石官道 |

注：雪亭镇南向主干是 `sroad1(雪亭镇街道6)` — `south` 到 **u/cloud/dragonhill/nroad（黄土路2）**，这是去卧龙岗/绮云镇的路；`eroad1(黄土小径3)` 北回城隍庙、西进镇子；`eroad3(山路11)` 东接青石官道4（灵心观）、南进老松林；`sroad4(青石官道)` 西南接黄石隘口碎石小路（去京师方向）。

### 2.2 城际路线（脚本最短路，均从城隍庙/雪亭镇出发起算）

| 从 → 到 | 方向序列 | 备注 |
|---|---|---|
| 城隍庙 → 卧龙岗（u/cloud/dragonhill/hummock） | `south` `west` `south` `southeast` `southup` | 街道6→黄土路2→北坡→岗顶；岗上有强盗 |
| 城隍庙 → 绮云镇（u/cloud/entrance） | 上接 `southdown` `southeast` `southeast` | 共8步；南坡→黄土路→绮云镇 |
| 城隍庙 → 水烟阁正门 | `south` `west` `west` `west` `west` `north` `west` `northwest` `west` `northup` `northup` `eastup` `northup` `northup` `westup` `northup` `north` | 青石官道3→官道7→6→5→白石阶梯5→7→1(阶梯)→3→半山亭→6→水烟阁前→正门 |
| 城隍庙 → 灵心观大殿 | `south` `east` `east` `east` `eastup` `northup` `eastup` `northup` `east` `north` `north` `north` | 山路11→青石官道4→石英岩石阶×4→观前→广场→大殿 |
| 城隍庙 → 老松林林间空地 | `south` `east` `east` `south` `south` `southeast` `east` | 山路11→林间小路3→2→6→空地 |
| 城隍庙 → 野羊山山路8 | `west` `north` `north` `north` `north` `north` `north` | 山坳 北 |
| 城隍庙 → 青石村石板路2 | `west` `north` `north` `north` `north` `north` `east` | 山坳 东 |
| 城隍庙 → 晚月庄大厅 | `south` `west` `south` `southeast` `southup` `southdown` `southeast` `southeast` `south` `south` `east` `south` `east` `west` `west` `west` `west` `west` `west` `west` `west` | 经绮云镇西街→碎石小径（碎石小径处 `open west` 过拱门）→晚月庄大门→前庭→大厅 |
| 城隍庙 → 山烟寺大雄宝殿 | 两条路：① 经渡口：绮云镇 `sroad1 south` 江北渡口 `south` 泓水北侧 `south` 江心 `south` 泓水南侧 `south` 江南渡口 `south` 山脚小路 `southup` 盘山小径 `west` 盘山小径3 `south` 盘山小径2 `southwest` 山路5 `west` 山路4 `north` 山门 `north` 前广场 `north` 寺门 `north` 石板大道 `north` 大雄宝殿（`open door south` 出金门）；② 晚月庄后门→山路12→…→小径4→`east` 隧道→隧道口→山烟寺山门 | 全程约31步；①更常用 |
| 城隍庙 → 乔阴县城北门 | `south` `west` `south` `southeast` `southup` `southdown` `southeast` `southeast` `south` `south` `east` `south` `east` `south` `south` `south` `south` `south` `south` `south` `south` `east` | 经绮云镇→日照山山脚小路 `east` 即县城北门（约22步） |
| 城隍庙 → 京师十字路口2 | `south` `west` `west` `west` `west` `southwest` + `climb chain` + `southwest` `south`×12 | 碎石小路爬铁索下黄石隘口→隘口小路→中道→关外小路→天驼关→谷地2→黄土大道2(村)→三叉路口3→北驿道2→北驿道→京师北门→大栅栏→十字路口2（共约20步） |
| 城隍庙 → 黄石隘口尾 | `south` `west` `west` `west` `west` `southwest` + `climb chain` | 爬索扣 gin20/kee30/sen10（见 §3 canyon） |
| 城隍庙 → 玉螺湖畔 | 过关后 `south`×8 到三叉路口3，`west` 青石小路7 `west` 青石小路5 `southdown` 瓜地 `northwest` 青石小路6 `west` 玉螺湖畔 | 湖心 `west`（需 paddle 回） |
| 城隍庙 → 忘情谷外 | 三叉路口3 `west` 小路7 `west` 小路5 `north` 小路4 `west` 青石小路2 + `pushaside grass`（西口开5秒）+ `west` 忘情谷外2 `north` 忘情谷外 | 或从水下岩洞 `westup`（极危险） |

### 2.3 城际互达（要点）

| 从 → 到 | 路线要点 |
|---|---|
| 乔阴县城 ↔ 山烟寺 | 北门 `west`（山脚小路）`southup`（盘山小径）`west`（盘山小径3）`south`（盘山小径2）`southwest`（山路5）`west`（山路4）`north`（山门）`north north north north north`（前广场→寺门→石板大道→大雄宝殿，出殿 `open door` `south`）——共11步 |
| 晚月庄 ↔ 山烟寺 | 经渡口：大厅 `east`×7 到十字路口 `south`×7（街道7→江北渡口→泓水北侧→江心→泓水南侧→江南渡口→山脚小路）再按上行进寺；或走庄后：前庭→湘园→晚月庄后门→山路12→蜿蜒小径2→小径3→蜿蜒小径→小径4→`east` 隧道→隧道口→山烟寺山门 |
| 晚月庄 ↔ 绮云镇 | 大厅 `east east east`（前庭→大门→碎石小径，大门处拱门 DOOR_CLOSED）再 `east`×4 过绮云镇街道/街道3/街道5到十字路口 |
| 绮云镇 ↔ 山烟寺 | 渡口过江（步行可过，见 §3 cloud） |
| 乔阴县城 ↔ 京师 | 北门→卧龙岗→绮云镇→渡口→山烟寺是东线；西线：县城北门只有 west 出口，回程靠卧龙岗；京师↔雪亭镇走天驼关（北驿道↔黄土大道2↔天驼关↔隘口） |
| 京师 → 雪亭镇 | 十字路口2 `north` 大栅栏 `north` 北门 `north` 北驿道 `north` 北驿道2 `north` 三叉路口3(村) `north` 黄土大道2 `north` 天驼关谷地2…`northeast`?（实际：谷地2 `north` 谷地 `north` 关外小路 `north` 隘口中道 `north` 隘口小路2 `north` 隘口小路 `northeast` 隘口尾 + `climb` 上碎石小路 `northeast` 青石官道 `east` 官道2 `east` 街道4…） |

### 2.4 路口/岔道提示

- `d/snow/sroad1`（雪亭镇街道6）：`north` 回广场、`south` 去卧龙岗、`east` 去城隍庙方向、`west` 去书院——四岔。
- `d/snow/eroad3`（山路11）：`east` 灵心观官道、`south` 老松林、`west` 回镇——三岔。
- `d/snow/sroad4`（青石官道）：`southwest` 碎石小路（京师方向）极易走错——去绮云镇应走 `sroad1 south`，不是这里。
- `u/cloud/dragonhill/nroad`（黄土路2）：雪亭镇↔绮云镇唯一通道，`southeast` 上北坡。
- `u/cloud/sroad1`（绮云镇街道7）：`south` 江北渡口；过江链 `south`×4 到江南渡口。
- `d/choyin/solidpath1`（土路2）：`north` 荒野小径（云梦大泽方向，**危险**）、`south` 青石小路10（青石峪/桐柏山）、`west` 东城门——三岔。
- `d/village/road2`（三叉路口3）：`north` 黄土大道2（天驼关/京师）、`south` 北驿道2（京师）、`west` 青石小路7（村）——三岔。
- `d/canyon/canyon4`（隘口中道）：`east` 军营入口、`south` 关外小路（天驼关/京师）——军营里全是 peaceful 官兵，最高 900k，勿动手。
- `d/latemoon/sroad5`（小径4）：`north` 蜿蜒小径（晚月庄后门方向）、`east` 隧道（山烟寺）。

---

## 3. 分区详情

### 3.1 雪亭镇（d/snow）

**设施**

| 设施 | 房间（文件） | 找谁/怎么用 |
|---|---|---|
| 钱庄 | 安记钱庄 d/snow/bank.c | 老板 安惜迩(annihir)；柜牌：只提供「兑换(convert)钱币」。**无存取款功能** |
| 客栈 | 饮风客栈 d/snow/inn.c | 店小二(waiter)：`list` 看 `dagger / wineskin / dumpling / chicken leg`（牛皮酒袋 value 20，装红酒15口）。**本房 valid_startroom**；地上有 coin×99；二楼客房 客房2/4/5，二楼有 rat×6；`northwest` 木门（DOOR_CLOSED，`open door`）通巫师会客室 |
| 药铺 | 桑邻药铺 d/snow/herbshop.c | 杨掌柜(herbalist yang)：`list` 买 `medicine(金创药)`、`snake drug`；`ask yang about 治伤/疗伤/开药` 可免费治轻伤（eff_kee≥95%才拒） |
| 打铁铺 | 打铁铺子 d/snow/smithy.c | 王铁匠(smith)【未核实卖货：无 vendor_goods】 |
| 当铺 | 丰登当铺 d/snow/hockshop.c | 柜上有木牌(sign)；铺内竟有 丐帮帮主 陆得财（CLASS_D beggar master）；东侧储藏室2 |
| 驿站 | 雪亭驿 d/snow/postoffice.c | 杜宽(post_officer) friendly |
| 书院 | 书院 d/snow/school.c | 魏无极(teacher) peaceful，literate 60；`recognize_apprentice` 要求 marks/魏无极（先交游） |
| 打水 | 无专用水源房 | 【未核实】镇内未发现 fillwater/井 动作；饮水靠买 wineskin |

**师父/门派（雪亭镇=封山剑派·淳风武馆）**

| 师父 | id | 位置 | 文件 | 说明 |
|---|---|---|---|---|
| 柳淳风 | master swordsman / swordsman | 淳风武馆大厅 d/snow/schoolhall.c | daemon/class/swordsman/master.c | combat_exp 1,000,000；本房 valid_startroom |
| 李火狮 | trainer / lee | 教练场 d/snow/school2.c | d/snow/npc/fist_trainer.c | heroism，exp 3,000；封山剑派弟子可学（recognize_apprentice 查 family/family_name=="封山剑派"） |
| 魏无极 | teacher / wey | 书院 d/snow/school.c | d/snow/npc/teacher.c | 读书识字（literate），需 marks/魏无极 |

**重要 NPC**

| NPC | id | 位置 | attitude | combat_exp | 备注 |
|---|---|---|---|---|---|
| 庙祝 | keeper | 城隍庙 | friendly | — | 起始房，no_fight |
| 安惜迩 | annihir | 钱庄 | friendly | 200,000 | pursuer；被攻击会用 sword.counterattack / drainerbolt / feeblebolt——**别打** |
| 刘安禄 | liu anru / liu | 武馆大门 d/snow/school1.c | heroism→aggressive | 20,000→50,000 | `ask liu about …` 揭穿后变「血手刘三」（野羊山寨二寨主）攻击全场并掉 blade_book（刀谱） |
| 杨掌柜 | herbalist yang | 药铺 | friendly | 1,300 | 卖药/疗伤 |
| 疯狗 | crazy dog | d/snow/sroad4 青石官道 | **aggressive** | 100 | 全区唯一主动攻击 |
| 野狗 | dog | d/snow/eroad2 黄土小径2 | — | — | ×2 |
| 醉汉 | drunk | d/snow/mstreet2 | heroism | 100 | 有一段灌酒剧情【未核实细节】 |
| 旅客 | traveller | 客栈×2、广场×3 | friendly | 600 | |

**特殊房间**：城隍庙 no_fight；兵器储藏室机关（`push shelf` 累计3次 → 地板打开 10 秒，`down` 进 地下密室2 secret_storage，内有 牛皮盾，密室 `up` 回）；巫师会客室（普通玩家只能原路返回，west 仅巫师）。

### 3.2 野羊山（d/goathill）

- 入口：山坳(d/snow/crossroad) `north` → 山路8(mroad1) → `north` 山路10 → `northeast` 山路6 → `northup` 山路转角。
- 山路转角(mroad4)：土匪爪牙×3 **aggressive** 6,000、土匪首领(bandit_leader) **aggressive** 14,000。
- 山路6 `east` → 小土地庙(temple1)：黄霸 friendly 150,000【未核实可否学艺，无 recognize_apprentice】。
- 山路7 `east` 岩石坡；山路9 `north` 峡谷 → 峡谷2 → 峡谷3 → 岩洞(岩蛭×2 1,000)、岩洞2(肥岩蛭 3,000+岩蛭×3)、岩穴(大岩蛭×2 4,000+巨岩蛭×2 10,000)、岩洞3 死路。
- 危险度：中。主动攻击的只有土匪系；岩蛭不主动。

### 3.3 青石村（d/green）

- 入口：山坳 `east` → 石板路2(path6) → 石板路(path5) → 小路2(path4，东为 沈记商行) → 三叉路口2(path3) → 三叉路口(path2，西 土地庙) → 小路(path1) → 小路的尽头(path0) → 洞口(cave0) → 黑暗山洞2(cave1) → 黑暗山洞(cave2) → 山路(mpath0) → 山路3 → 山路2 → 山路尽头(entrance)。
- 山路尽头：`north` 石室2(outdoor，`enter` → 石室大厅)、`east` 迷阵7(eight0)。
- **迷阵（eight0-7）**：八间幻景房（绿野/群山/环水/寒风/雷电/火光/湖泊/长天），出口互相缠绕；**绝地**(closed) `push` → 回 山路尽头（脚本已验证 do_push 目标 d/green/entrance）。
- 石室大厅(cavehall)：**valid_startroom**；绝尘子(master outer，exp 2,000,000)——juechen 一系师父；南 石室2。
- 石室(stoneroom) `south` 溪水边(water)：`search` 有发现【未核实产物】。
- 商店：沈记商行(shop0) 沈万年 friendly 30【未核实货单：无 vendor_goods】。
- 打水：**工作站2(station0) 有 `fillwater` 动作**（采石工×3）；工作站(station1) 在采石场空地北侧。
- 村民：村长 friendly 500、工匠 100、老婆婆/老公公 friendly、小孩×2。
- 危险度：低-中（迷阵绕人、山洞黑）。

### 3.4 老松林（d/oldpine）

- 入口：山路11(eroad3) `south` → 林间小路3(npath1) → `south` 林间小路2 → `southeast` 林间小路6 → `east` 林间空地(clearing)。
- 林间空地：`climb pine` → 大松树上2(tree1) → `up` 大松树上(tree2) → `up` 大松树顶(tree3，看风景)；地面另有 西/北/东 三条小路。
- 东线：林间小路4(epath1) `east` 小石桥(epath2) `east` 林间小路(epath3，疯老头子 40,000)。
- **小石桥密道**：`hold vine`（或 `grab vine`）——dodge 判定 `random(dodge)<5` 失败坠入 **瀑布前**(waterfall)；成功荡进 **秘密通道入口**(passage)。
- 密道：passage `north` 秘密通道(secrectpath1) `north` 秘密通道2(path3，`climb` → 大青石上 stone，石上有 **金银花蛇 aggressive 30,000，带 snake_poison**)；stone `climb` → 山洞群(cave1-5，**每次 reset 出口随机**)；山洞4(cave5) `eastdown` 回瀑布前；洞内骸骨 `bury skeleton`：kar 判定 >25 时掉落 招式书(parrybook)，随后自己摔下山洞。
- 瀑布前 `south` 山涧之中(riverbank2) `south` 山涧之中2(riverbank1)：`climb` 上 山壁窄穴2(cliff1)；`south` **水潭**(lake)：**黑冠巨蟒×5 aggressive 250,000**。cliff1 `climb` → 悬崖边(cliffside)/riverbank1；悬崖窄穴(cliff2) ↔ cliffdown ↔ epath3 一带。
- 松树林(pine1-7)与老松寨(keep1-3)：**出口每次 reset 随机**（如 pine1 的 south/north/east 都是 `pine+random`）。寨子：秘密入口(keep1，土匪喽罗×4 aggressive 3,600) ← 松树林4 西；keep2/keep3 老松寨（土匪首领×3 14,000、**常老大 aggressive 260,000**）。南线：空地 `north` 林间小路5(spath1，土匪爪牙×3 aggressive 6,000) → 下坡道3 → 下坡道 → 下坡道2(死路)。
- 危险度：高。主动攻击：土匪全系、狼狗(10,000)、金银花蛇（毒）。

### 3.5 泓水诸镇（u/cloud）

**卧龙岗**（雪亭镇↔绮云镇通道）：雪亭镇街道6 `south` 黄土路2 → `southeast` 卧龙岗北坡 → `southup` 卧龙岗（**卧龙岗强盗×2，attitude heroism，exp 10,000**——代码原文如此）→ `southdown` 南坡 → `southeast` 黄土路 → `southeast` 绮云镇。

**绮云镇**（全镇一环+四市场）：

| 店 | 房间 | 主人 | 货单（vendor_goods 原文） |
|---|---|---|---|
| 兵器屋 | u/cloud/weapony.c | 兵器贩子 friendly 20,000 | whip / sword(长剑) / blade / dart / leather shield / sixhammer / thin sword / dagger |
| 药店 | u/cloud/drugstore.c（no_fight） | 伙计(heroism 100) | medicine(金创药) / snake drug |
| 书局 | u/cloud/bookstore.c | 书商 | literate book（读书识字书） |
| 布庄 | u/cloud/tailory.c | 裁缝 | cloth |
| 杂货铺 | u/cloud/zaihuoy.c | 杂货贩 | rope(绳子) / bag / dust |
| 镇北肉铺 | u/cloud/butchery.c | 郑屠夫 heroism 2,500 | beef / hind / tail / fragment / dog meat |
| 香茗坊 | u/cloud/tearoom.c | 茶博士 friendly 5 | 【未核实】vendor_goods 被注释；二楼弈者下棋。**valid_startroom** |
| 镖局 | u/cloud/biaoju.c | 陈剑秋(b_header，振远镖局镖头，可 `apprentice` 收徒 class=guardman) exp 1,000,000；趟子手 10,000 | **valid_startroom** |
| 赌场 | u/cloud/duchang(2).c | 宝官 | 二楼 `bet` 赌博 |
| 怡红院 | u/cloud/jiyuan(2).c | 鸨母；二楼 李师师(girl，friendly，literate 100，可教读书) | — |
| 红娘庄 | u/cloud/marry_room.c | 媒婆 | 结婚/解除婚约【未核实流程】 |
| 张百万家 | u/cloud/m_house.c | 张百万 friendly 10,000；青衣家丁×2 heroism 2,000；外院保镖×5 heroism 10,000 | 张家花园有 飞贼 heroism 3,000 |
| 斋院 | u/cloud/monky.c | 化缘和尚 friendly 10,000、乞丐×2 | — |
| 场院 | u/cloud/god1/god2.c | 朱鸿雪 peaceful 1,000,000 | 【未核实身份】 |
| 棺材铺 | u/cloud/woodboxy.c | 林三爷 heroism 2,000、伙计×8 | — |

**渡口与过江**：绮云镇街道7(cross 南) `south` **江北渡口**(u/cloud/dukou，船夫 heroism 1,500：`ask boater about 过江/摆渡` 答「交五两银子」；`give boater` 钱后获得临时小船) → `south` 泓水北侧 → `south` **江心** → `south` 泓水南侧 → `south` **江南渡口** → `south` 山脚小路。**静态出口全通，直接步行即可过江**（船是可选捷径，非必需——northriver.c 里船只是把已存在的 south 出口再开一次）。

**日照山（sunhill）**：山脚小路(road1) `east` **乔阴县城北门**、`southup` 盘山小径(road2) → `west` 盘山小径3(road3) → `south` 盘山小径2(road4) → `southwest` **山路5**（= d/sanyen/sroad1，进山烟寺）。

### 3.6 乔阴县城一带（d/choyin）

**城内**（北门 n_gate `south` 进福林大街）：

| 设施/地点 | 房间 | 内容 |
|---|---|---|
| 福林大街 | n_street1 / n_street2(福林大街3) / n_street3(福林大街5) | n_street1：卖饼大叔(cake_vendor，`list` 买 big cake)+**丐帮帮主 陆得财**(beggar master，exp 1,000,000)；n_street3：卖包子的(dumpling_seller) |
| 福林酒楼 | hotel1/2/3 | 一楼 汤掌柜 peaceful 1,000+武官 250,000；二楼 贵公子+仆役×3；三楼客房 水烟阁武士×3 20,000 |
| 树王坟2 | tree_tomb | 高台+树洞(hole)+小庙(shrine)；**hole 无任何进入动作**【树王坟内部不可进】 |
| 南门广场 | s_street1 | 卖糖葫芦的(cucurbit_seller)、卖包子的；**井边 `drink` 直接 +20 水** |
| 火龙将军庙 | dragon_temple + altar（火龙将军庙2） | 两层都 **no_fight**；庙祝是 乾瘪老太婆(crone)：`list` 买 `amulet`、`red guay`；上层 valid_startroom，有功德箱 |
| 县府衙门 | court1 | 衙役×4 heroism 8,000、带刀侍卫×2 **heroism 1,000,000**； drum 击鼓【未核实】 |
| 城门 | n_gate/s_gate/e_gate | 守城官兵×2 peaceful 100,000（garrison，vendetta authority）；n_gate 另有 孤魂野鬼×1；各城门出城方向的出口大多被注释——**县城对外仅北门西、南门南、东门东三条路** |
| 西大街 | w_street3/2/4 | w_street3 `west` 西大街2 …；**w_street1（西大街，有立狮）是孤立房间，无入口** |
| 十字路口3 | crossroad | `south` 南门、`north` 县府衙门、`east` 承安街2 |

**城外**：
- 南门 `south` 土路(spath) → `south` 砾石路(rockroad) → `southup` **绝壁**(guyehill)：`climb tree` → 树冠(craneroom，仙鹤×4 peaceful 1,000,000)；`hold vine`——dodge 判定 `random(dodge)<30` **失败坠入寒谷(hollow)**（无伤害扣血，落谷底），成功进半山腰山洞(halfhole，内有 goldenrope 金绳)。
- 寒谷 hollow→hollow1→hollow2→**寒谷尽头(hollow3)**：一株 寒谷幽兰(orchid)，`get orchid` 后 `interject orchid` → 飘落**晚月庄竹林3**（单向传送）。寒谷一带 no_magic。
- 土路(spath `north` 南门；另一头 rockroad `north` 土路2 solidpath1)：土路2 `north` 荒野小径(solidpath2) `northeast` **云梦大泽**(cloudpool)：**黑冠巨蟒×4 aggressive 500,000**——新手禁地。土路2 `south` 青石小路10(rockpath2) → `southup` 青石小路9 → `southup` **青石峪**(rockyu)：**「老者」(old man)** 在此一带游荡（random_move；身上 9 粒仙豆，低血自动吞豆回满；**死后会“复活”且 combat_exp 增加**——赛亚人彩蛋，d/choyin/npc/oldman.c；未设 attitude）；`southup` **桐柏山**(tongbhill，仅 northdown 回)。
- 竹林(fence)：西 草堂(club，no_fight，pray/dancing/scratch 三动作)；`eastup` 青石峪。
- 曼雩台2(entrance)：**valid_startroom**；**书生师父 骆云舟**(master scholar，exp 1,000,000)。出口只有 `west` 曲桥4（通南门广场）；代码里 `east` 去桃林的出口**被注释**，valid_leave 里对 east 的放行是死代码——**桃林2(taolin) 实际无法进入**。
- 曲桥：bridge1-5（游客×4 friendly 5,000、书生×2、昭仪+丫鬟）。
- 神秘洞穴(lionroom)：**护草神兽 aggressive 100,000**；入口唯一：w_street1 `lift statue`（累计 lift_trigger + str/5 ≥ 10 成功，掉进洞）；洞内 `smell` → **u/cloud/biaoju 镖局**（单向密道）。因 w_street1 无入口，此链在游戏中【不可达】。
- 县衙深处(yamen_yard/yamen/yamen_iner)：**无入口**（court1 没有 north 出口）【孤岛】。大堂有 程不平 friendly 5,000,000、带刀侍卫×2 1,000,000、衙役( yamen_po)×8 500,000。

### 3.7 灵心观（茅山派，d/temple）

- 登山：山路11 `east` 青石官道4(temple/sroad) → `eastup` 石英岩石阶(ladder5) → `northup` 阶5(ladder4) → `eastup` 阶4(ladder3) → `northup` 阶3(ladder2) → `east` 阶2(ladder1) → `north` 灵心观前(entrance) → `north` 灵心观广场(square) → `north` 灵心观大殿(temple1，红漆木门不闭)。
- 大殿(temple1)：**valid_startroom**；真武大帝金身；**林忌(master taolord，茅山派掌门，exp 1,000,000)**、僵尸侍者(trainer 14,000)、僵尸护法(tfighter 50,000)——两个僵尸是茅山派弟子 NPC，inquiry 只答自己人。
- 练功房(trainroom)：清虚(peaceful 10,000)、明心(heroism 5,000)——茅山派中人。
- 厢房 restroom1：老道士 peaceful 2,500（可挂单休息）；天井2：玄和 heroism 1,000。
- 藏经楼：青石小径(road2) `enter` → 经楼2(book_room1) → `up` 经楼3(book_room2，张天师画像)。**`enter` 有 valid_leave 限制：family/family_name 必须==「茅山派」**，否则“一道无形的墙挡住了门口”。门口石碑刻「非茅山弟子 不得进入」。
- 后殿2(temple2) 的红漆木门带 DOOR_CLOSED（从回廊7 north 进后殿2 需 open）。
- broom1(经楼)/broom2(书库)：无入口【孤立，疑似旧版残留】。

### 3.8 山烟寺（d/sanyen）

- 路线（自绮云镇）：街道7 `south` 江北渡口 → `south` 泓水北侧 → `south` 江心 → `south` 泓水南侧 → `south` 江南渡口 → `south` 山脚小路 → `southup` 盘山小径 → `west` 盘山小径3 → `south` 盘山小径2 → `southwest` 山路5(sroad1) → `west` 山路4(sroad2) → `north` 山烟寺山门(gate) → `north` 山烟寺前广场(front_yard) → `north` 山烟寺寺门(door) → `north` 石板大道(road1) → `north` **大雄宝殿**(temple)。
- 大雄宝殿：**valid_startroom**；**玄智和尚(master bonze，exp 1,000,000)**；`south` 金门 **DOOR_CLOSED**（出殿要 `open door`）。桑邻药铺杨掌柜自述“年轻时曾跟山烟寺的玄智和尚学医”。
- 流云轩(heal_room)：药僧 heroism 1,800——疗伤处【未核实 heal 动作细节】。
- 后殿(back_temple，药师如来)、塔林(tower，扫地僧 200)、庭园(跛僧人 friendly 4,000)、香积厨(烧饭僧 1,100)、药圃、石板小径(僧人 6,000)、前广场/山门(知客僧×2 friendly 2,000)、石板大道（**独眼头陀 heroism 60,000**）。
- **隧道**：山烟寺山门 `west` 隧道口(tunnele) → `west` 隧道(tunnel) → `west` **小径4**（= d/latemoon/sroad5，进晚月庄方向）。
- 危险度：低（佛门；独眼头陀 heroism 只是侠义，非主动）。

### 3.9 晚月庄（d/latemoon）

- 入口：绮云镇街道(wroad0) `west` 碎石小径(entrance，彩衣少女×2 heroism 1,000，文件 u/cloud/npc/lm_guard.c) → `west` 晚月庄大门(gate)：**拱门 DOOR_CLOSED——在碎石小径 `open west`（或在晚月庄大门侧 `open east`）** → `west` 晚月庄前庭(front_yard) → `west` **晚月庄大厅**(latemoon1)。
- 大厅：**valid_startroom**；**蓝止萍(master dancer，exp 1,000,000)**、仆役×2；`north` 傍厅(latemoon3，蓝雨梅 60,000)、`west` 大厅后院。
- 内院与内厅：大厅后院(latemoonc) → 南 内厅穿堂(latemoon4) → 仪门(twoc) → 后厅(lcenter)、大饭厅(eat1)、夹道2(→客房6/上等厢房)、东/西厢房走道 → 东厢房(瑷伦 peaceful 3,000,000)、西厢房(安妮儿 peaceful 5,000,000)；内厅2(latemoon2，昭蓉 200,000)、内厅4(corridor7，虞琼衣 40,000，**垂花门 south DOOR_CLOSED**) → 内厅穿堂2(flower1) → 沐浴更衣室(bathroom1，**no_fight**) → 小花池(bathroom，`take` 洗澡)：**凤凰(phoenix，friendly，50,000,000)**、金仪彤 70,000。**阮欣郁(5,000,000) 看见男性闯更衣室会撒粉下 rose_poison 并踢回内厅穿堂2**。
- 后院西侧：后院走道(latemoon7) → `south` **密室**(latemoon8)：`dancing yu-fong` → 内厅3密室(miroom，蓝筱薇 200,000)；`dancing out` → **竹林3**（单向出庄密道；男耗 sen 100/女 50）；`search bed`（需 mark/dance-book）得舞曲谱。后院走道 `west` 后院书房(昭仪)。
- 二楼：西厢房走道2 `southup` 二楼走廊 → 佛堂门前 → **佛堂(uproom)：人灵「区冥」friendly 50,000,000**；翠湘阁(莫欣芳 200,000)、缀芳阁(邢千慧 250,000，`ponder`)；前堂楼 → 观景台(uplook，`jump` 跳回前院；楼门 DOOR_CLOSED)。
- 湘园（前庭 `south` 前院 → `south` 月洞门 → `south` 翠嶂）：沁芳桥/沁芳亭(袭人)/翠嫣桥/朱栏板桥/长廊曲洞/湘园小径/桂花园(采花少女×4 friendly 20,000)/甬路/暖香榭(美珊)/□香榭(小白兔×2)/紫翎小轩(上官钰翎 80,000)/甬路2 → **晚月庄后门(moondoor)** → `south` 山路12 → `southeast` 蜿蜒小径2 → `east` 小径3 → `east` 蜿蜒小径 → `south` 小径4 → `east` **隧道**（山烟寺方向）。
- 竹林(bamboo+竹林2/4/5/6)：出口全部指向竹林内部——**只能进不能出**【单向口袋】。
- 危险度：低，但庄内随手一个丫鬟都是十万级，**不要动手**。

### 3.10 水烟阁（d/waterfog，武者同盟）

- 登阁：青石官道3(snow/sroad5) `west` 青石官道7 → `northwest` 青石官道6 → `west` 青石官道5 → `northup` 白石阶梯5 → `northup` 白石阶梯7 → `eastup` 白石阶梯 → `northup` 白石阶梯3 → `northup` **水烟阁半山亭**(clifftop：水烟阁司事 60,000、**天邪虎 friendly 1,000,000**) → `westup` 白石阶梯6 → `northup` 水烟阁前(frontyard) → `north` **水烟阁正门**(entrance，武士×2 20,000) → `north` **水烟阁正厅**(guildhall)。
- 正厅：**valid_startroom**；牌牌写明「加入(join)武者同盟」；**萧辟尘(master fighter，exp 1,000,000)、於兰天武(champion，1,000,000)、潘军禅(executioner，friendly 1,000,000)**。
- 侧厅/二楼：东花厅→东侧厅→二楼东侧厅(east_2f，红衣武士×2 100,000)→**聆啸厅(forehall)：南危水 800,000、陈坚石 360,000、颜违 270,000**；西花厅→西侧厅2→西侧厅；厨房4（大灶）、柴房、仆役卧室。
- 葬剑亭(swordtomb)：山坡小径(wpath1-5) 一线：水烟阁前 `west` 山坡小径2 → `west` 山坡小径 → `north` 白石阶梯4 → `north` 白石阶梯2 → `north` 白石阶梯8 → `west` **葬剑亭**（两丈多高的石碑）。
- 危险度：低。

### 3.11 黄石隘口/天驼关（d/canyon）

- 雪亭镇青石官道(sroad4) `southwest` **碎石小路**(road)：`climb chain`（攀铁索）下 **黄石隘口尾**(canyon1)——固定扣 gin20/kee30/sen10，扣到负值也只是照样移动（不即死但极易重伤）；canyon1 `climb chain` 可原路爬回。
- 隘口链：canyon1 `southwest` 隘口小路(canyon2) → `south` 隘口小路2(canyon3) → `south` **隘口中道**(canyon4)：`east` **军营入口**(camp1)；`swear`（对空骂）→ 兵器库(blackmarket，后备兵 50,000)；`south` **关外小路**(canyon5，铁门 item_desc 自述“现在已经高高的抬起”——**无实体门，直接过**) → `south` 天驼关谷地(canyon6) → `south` 谷地2(canyon7) → `south` 黄土大道2(= d/village/road1，京师方向)。
- **军营**（全是 peaceful，勿惹）：camp1 入口(小兵×2 60,000) → camp2 营火区（**set("resource/water",1)**，可补水）→ camp3/4 小兵营帐(40,000) → camp5/6 小队长营帐(80,000/大队长 120,000) → camp7 副将营帐(**李信 400,000**) → camp8 将军营帐(**严廷殷 900,000、赫造基 300,000**)。
- 危险度：中（爬索扣血、官兵强）。

### 3.12 傅家坡村/玉螺湖（d/village）

- 天驼关谷地2 `south` **黄土大道2**(road1) → `south` **三叉路口3**(road2，商人×2 friendly 80,000)：`south` 北驿道2（京师）、`north` 回天驼关、`west` 青石小路7 进村。
- 村：青石小路7(road3) → 青石小路5(road4，西 农舍、southdown 瓜地) → 青石小路4(road5，北 花园3) → **青石小路2(road6)：`pushaside grass` 打开向西的口（5 秒后自动合上），`west` → 忘情谷外2**；农舍→农舍后院(农妇)；瓜地(melonfarm `pick` 摘西瓜；瓜棚 瓜农×3 friendly 8,000 卖 water melon)；花园3(采花妞×5)；**刘家小房2(home，刘老农 peaceful 10,000——「娟儿」任务 NPC，杀他女儿他会变身 apply combat_exp 1,000,000 追杀)**。
- 玉螺湖：青石小路6(road7) `west` **玉螺湖畔**(lakeside，渔夫×3 friendly 20,000)：`paddle` 到 **玉螺湖**(lake)；湖中 `dive` → **水下岩洞2**(lakebottom1) → `westup` **水下岩洞**(lakebottom2)：**白鳞冰龙×6 aggressive 1,000,000** → `westup` 忘情谷外(valley1) → 北 忘情谷外2(valley2，`east` 回青石小路2)。
- 财主家：青石小路8(road9) `east` 财主家前院 → 东房(关公神龛)/南房(lordhouse3：`take_out book N` 机关——正确顺序 9、3、11 时 key 累计【未核实最终奖励/出口】)。
- 稻田(field)、青石小路3/8。
- 危险度：中（湖底冰龙）。

### 3.13 京师（d/city）

- 唯一陆路入口：傅家坡三叉路口3 `south` **北驿道2**(nroad2) → `south` **北驿道**(nroad1) → `south` **京师北门**(northdoor) → `south` **大栅栏**(street16) → `south` **十字路口2**(street7)。北门/东一门等城门代码里写了“无官府通令不得出入”的 valid_leave，但检查的方向是 `out`，而实际出口名是 `north/south`，**该检查形同虚设；东/西/南门的 `out` 出口干脆被注释掉了**——城里各城门是死胡同。
- `nroad1 do_yell` 会设 `exits/up=__DIR__"room"`，而 **d/city/room.c 不存在**——`yell` 后的 `up` 是坏出口【已核实文件缺失】。
- 城内：大栅栏 → 天桥(bridge：卖艺壮汉卖 金创药、卖饼大叔、卖包子的、广告 post) → 校武场(jiaowu) → 午门(wumen)；十字路口2 东 西街、南 祭坛、北 大栅栏；**祭坛(jitan) 机关：`turn button forward`×1 → `turn button backward`×3 → `press button` → 地板开 `down` 露密道 3 秒**（`down` 进 **地下密室**(midao1)，密室 `up` 回；超时自动关闭）。神武门(shenwumen) 通东街2/西街3。
- 商店：

| 店 | 房间 | 主人 | 货单 |
|---|---|---|---|
| 京师武器店 | d/city/weapon.c | 万晓生 friendly 120,000 | 紫铜战盔(armor1) / rain whip / cool sword(无情剑?) / duoqing blade / demon staff / leather shield |
| 旺金钱庄 | d/city/bank.c（no_fight no_magic） | 黑你没商量 friendly 100,000 | 兑换钱币（convert） |
| 太白酒楼 | d/city/jiulou.c | 店小二 | cake / fish / wine |
| 四喜绸缎庄 | d/city/cloth.c | 老板娘 friendly 300,000 | lady dress / green cloth / color cloth |
| 李记鞋店 | d/city/boots.c | 李掌柜 friendly 220,000 | deer boots / elephant boots / flower boots |
| 振远总局 | d/city/biaoju.c（**valid_startroom**） | **陈天星(chen，振远镖局总镖头，exp 1,000,000，`apprentice` 收徒 class=guardman)** | — |

- 尚书府（东街 street3 `east`）：大门(武士×1) → 庭院 → 客厅(**庾子建 peaceful 400,000**) → 花园/内宅(庾清尘 70,000)/厨房/小径×2(家丁 2,000)/客房/小路3/废屋/小屋(小木门 west DOOR_CLOSED，屋内有杀气【未核实内容】)。东街 street3 `climb` → **院墙**(wall)：`jump` 可跳向 废屋/东街。
- 废园(feiyuan)：`find` 在草丛找东西（token 任务【未核实】）。
- 相国府：**只有大门一间房**（xiangguo/gate），府内不存在【未完成区域】。
- 危险度：低（守城兵 100,000×3 peaceful；路人 30,000 friendly）。

### 3.14 黑松淳于堡（d/chuenyu）——孤岛

- **结论：全 mudlib 没有任何房间/动作通往 chuenyu**（全库 grep 只有 `d/village/npc/oldliu.c` 提到它）；它自己 `croad1 south` 单向出到傅家坡黄土大道2。本版**无法步行进入**（疑似旧「娟儿」任务残区）。
- 内部结构（供考古）：黑松山脚 `up` 山腰 `up` 花岗石街 `east` 铁索桥(`climb` 回山脚；紫衣家丁×2) → `east` 花岗石街2 → `up` **黑松淳于**(gate_castle：**combat_exp<2000 者在门口自动被“杀气”弹回街2**) → `north` 夹道(trap_castle，城门 DOOR_CLOSED)：**进门后每 15 秒万箭穿心，一次扣 kee/eff_kee 35-45** → 东西两侧城堡(爬墙进东/西花园：**巨型犬×3 killer 20,000**) → 黑松阁东/西厅 → 卧室/膳房（**人皮酒袋**×3！）→ **黑松阁正厅(center)：`pull rope` 踩翻板掉进地牢隧道(tunnel1，扣 5-15 kee)** → 隧道1-6/刑房×2(老兵 40,000)/地牢(dungeon)：**淳于怀太 killer 10,000**、娟儿(xiaojuan2)。
- 村落带：山脚乡田 → 路口 → 黄土大道 →（出界）黄土大道2；青石小路 → 刘家小房(刘老农)/花园2/草坪/厨房2。

### 3.15 阴间（d/death）

- 死亡后到达 **鬼门关**(gate；`include/login.h` 定义 DEATH_ROOM="/d/death/gate")。鬼门关 `north` 酆都城门(黑无常 peaceful 20,000) → `north` 鬼门大道2(road1)：`west` **小店(inn1)——`ask` 有 redirect_ask，目标是 d/snow/temple（活人复活回城隍庙的机制）**；`east` 黑店(inn2)；继续 `north` 鬼门大道 → 路的尽头(road3，代码注释“还没想到”)。鬼门关 `south` 奈何桥2(鬼差×4 400,000) → 奈何桥1。
- 特殊房：离岛管训所(block)、绿岛(jail)——处刑用。

### 3.16 巫师区（d/wiz）

- 饮风客栈 `open door`（northwest 木门）→ `northwest` **巫师会客室**(entrance，no_fight no_magic；NPC「故事」friendly 200,000)：`west` 仅 wizardp 可过；`southeast` 回客栈。
- 交谊厅(hall1)、工作进度简报室(jobroom)、法院(courthouse，**审判官 exp 9,000,000**；玩家被检举为机器人时送入)。

### 3.17 禁止战斗(no_fight)/禁魔法(no_magic)房间一览

- no_fight：城隍庙、雪亭镇钱庄、京师钱庄、京师 weapons?（无）——完整列表：`d/snow/temple.c`、`d/snow/bank.c`、`d/city/bank.c`、`d/choyin/dragon_temple.c`、`d/choyin/altar.c`、`d/choyin/club.c`、`d/chuenyu/sunnyroad.c`、`d/latemoon/room/bathroom1.c`、`d/snow/workplace.c`（work 打工房）、`u/cloud/drugstore.c`、`d/wiz/entrance.c`、`d/wiz/courthouse.c`。
- no_magic：choyin 三处（火龙将军庙×2、草堂）+ 寒谷(hollow/hollow3) + 神秘洞穴(lionroom) + chuenyu/sunnyroad + 两家钱庄 + wiz 两房。

### 3.18 有效起始房（valid_startroom，可在该处存为重生点）

`d/snow/inn.c 饮风客栈`、`d/snow/schoolhall.c 淳风武馆大厅`、`d/sanyen/temple.c 大雄宝殿`、`d/temple/temple1.c 灵心观大殿`、`d/waterfog/guildhall.c 水烟阁正厅`、`d/latemoon/latemoon1.c 晚月庄大厅`、`d/green/cavehall.c 石室大厅`、`d/choyin/entrance.c 曼雩台2`、`d/choyin/altar.c 火龙将军庙2`、`d/city/biaoju.c 振远总局`、`u/cloud/tearoom.c 香茗坊`、`u/cloud/biaoju.c 镖局`。

### 3.19 门与钥匙

本版**没有钥匙系统**（全库无 locked 道具），门全部是 `create_door` 开合门：
- DOOR_CLOSED（需 `open`）：雪亭客栈→巫师会客室 木门；灵心观后殿2 红漆木门；山烟寺大雄宝殿 金门；晚月庄大门 拱门；晚月庄 禁闭房 铜门、内厅4 垂花门、观景台 楼门、缀芳阁 木门；淳于堡 夹道 城门、大堂? （choyin/yamen 铜钉大门、尚书府小屋 小木门、京师各城门 城门）。
- 无锁但写明的门：灵心观 厢房/练功房/回廊2 木门、广场 红漆木门、大殿 红漆木门（默认开）。

---

## 4. 孤岛区域与坏出口

### 4.1 完全连不上主世界的区域（无任何进入路径）

| 区域 | 房间数 | 证据 |
|---|---|---|
| **黑松淳于堡 d/chuenyu** | 37 | 全库 grep 无外部引用；croad1→village/road1 只出不进 |
| **黄石穿林/梦幻迷境/竹林道 d/canyon**（stone_forest1-3、fantasy1、bamboo1-3、train、dream/evil tmp） | 10 | 无任何房间指向 stone_forest1；stone_forest1→隘口小路只出不进；dream/evil 是“整修中” |
| **乱葬岗 d/graveyard** | 2 | 无外部引用 |
| **茅山经楼 broom1/broom2**（d/temple） | 2 | 无外部引用（与可进的 经楼2/3 book_room 是两套文件） |
| **药铺密室 d/snow/herbshop1** | 1 | 无外部引用（雪亭镇的机关密室是 weapon_storage→secret_storage，另一套） |
| **乔阴县衙内院/大堂/内厅 yamen_yard/yamen/yamen_iner** | 3 | court1 只有 south 出口；铜钉大门 DOOR_CLOSED 但没有进门的那一端 |
| **树王坟内部 tomb1-3**（d/choyin） | 3 | tree_tomb 的树洞(hole) 只有 item_desc，无 add_action；tomb1 `up` 回 tree_tomb 只是回程 |
| **神秘洞穴 lionroom + 西大街1 w_street1**（d/choyin） | 2 | w_street1 无入口（西大街链到 w_street3 断开）；lift 石狮的入口房间本身进不去 |
| **云台 platform、石室3 stonehole、丹炉 stove**（d/choyin） | 3 | 无入口（stove 只有 `out` 回桐柏山） |
| **桃林2 taolin**（d/choyin） | 1 | 曼雩台2 的 east 出口被注释，valid_leave 放行是死代码 |
| **老松林松树林/山洞随机迷宫 + 老松寨**（pine1-7、cave1-5、keep1-3、cliffside 等） | 约20 | 这些房间的出口在 `reset()` 里用 `random()` 重掷，静态图不可达；游戏内**能走**，但每步方向随机 |
| **京师地下密道 midao1** | 1 | 仅祭坛机关开启时可达（本表列为 PUZ，非死岛） |

### 4.2 单向口袋（能进不能出 / 能出不能进）

- 晚月庄竹林(bamboo+竹林2/4/5/6)：入口=晚月庄密室 `dancing out` 或 寒谷尽头 `interject orchid`；竹林内出口全指向竹林内部，**无出口**。
- 乔阴 寒谷(hollow 链)：`hold vine` 失败坠入；可沿 hollow1→hollow3 逛，但回到绝壁只能……【未核实：hollow 各房无回岩壁出口，hollow3 interject 出去；hollow→hollow1 无向上出口——疑似只能 interject 离开】。
- 老松林 瀑布后密道：passage 可原路 `south` 穿水帘回瀑布前，**双向**。
- d/death/spath1：`east` 出（到酆都城门），无入口。
- u/cloud/duchang2 赌场二楼：`down` 回，双向。

### 4.3 坏出口（指向不存在的文件）

静态出口 552 房全部解析，**指向不存在文件的只有 1 处**：
- `d/city/nroad1.c` 的 `do_yell`：`set("exits/up", __DIR__"room")` —— `d/city/room.c` 不存在（yell 之后 `up` 会报错）。

---

## 5. 游戏时间与天气（adm/daemons/natured.c）

- 时间刻度：`TIME_TICK = time()*60`，**1 现实秒 = 1 游戏分钟**；一天 1440 游戏分钟 = 24 现实分钟。
- 昼夜 8 相位（/adm/etc/nature/day_phase）：微曦 240'、日出 120'、上午 180'、**正午 180'**、午后 180'、傍晚 180'、夜晚 120'、午夜 240'；每相位开始向所有玩家广播 time_msg，室外房间 long 里带 desc_msg（如“夜幕笼罩着大地”）。
- **事件只有 event_noon 被实现**：正午时对室外、有 mana 的玩家结算——spells<25 级者法力按比例蒸发（“你觉得你的法力开始消失了”），无 spells 技能者 mana 清零并扣神。**对普通行走/战斗无影响**。
- 文件里定义了 weather_msg（五种云况）但 natured 本体没有任何天气切换逻辑；`query_day_phase`/`outdoor_room_description` 被 std/room 调用。除上述外【未核实其他 daemon 是否使用天气】。

---

## 6. 未核实项清单（写攻略时不要当事实用）

1. 各师父的门派收徒条件细节（join 流程、费用）——只核实了 recognize_apprentice/apprentice 的存在与 family 名（封山剑派/茅山派/振远镖局等）。
2. 青石村 沈记商行、雪亭 打铁铺 的货品（无 vendor_goods，可能有其他售货方式）。
3. 黄霸（野羊山小土地庙，150k）、朱鸿雪（绮云场院，1M）、天邪虎（1M）的身份与可否拜师。
4. 财主家 take_out book 9/3/11 机关的最终奖励（lordhouse3.c 后半只看到 key 计数）。
5. 废园 find → token 的任务链；京师 marks/京师、marks/令牌 的发放（城门检查是死代码，但标记在任务里可能有用）。
6. 山烟寺 流云轩 药僧的疗伤动作细节；香积厨/晚月庄厨房的食物获取动作。
7. 城隍庙 符纸(paper_seal)/香(denotation) 的用途；庙祝 keeper 的功能。
8. 淳风武馆书房 昭仪、晚月庄各处 NPC 的任务线；醉汉 灌酒剧情。
9. 竹林道 train 房 search_case（洞内石室）的用途（该岛本就进不去）。
10. 泓水行船实际效果（船夫 marks/船夫 的临时出口与静态出口重复，疑为冗余代码）。
11. 冰龙洞/水下岩洞是否需要憋气类技能（代码只有 dive 动作，无 swim 判定）。
12. 天气系统是否另有 daemon 引用 weather_msg。
13. u/cp 的 chater/drooler/teller 具体对白功能（chater2 生成于北驿道2）。
14. 老松林 随机迷宫的实际通过率/出口重掷频率（reset 时机由驱动决定）。
15. 京师 northdoor 的出城限制是否因方向名不匹配而完全失效（代码推断如此，未实际运行验证）。
