# 於兰天武 —— 证据索引

生成时间：2026-12-23 12:44:04（`python -X utf8 bot/tx_index.py`，只读扫描；2026-12-05 起在 Linux 上运行，路径按脚本位置推算）。

目标（用户 2026-11-27）：打败於兰天武，不作任何作弊；用户 13:50 补充：不限 24 小时，取高胜率的办法。
允许且仅允许：读代码；在留下记录的前提下修改关键的源代码错误。本目录中与源代码有关的只有一处，见下。

## 角色与程序

- 角色：顾星尘（id `xingchen`），2026-11-27 09:28 新建；12:42 改投封山剑派（背离振远镖局，游戏记为叛师一次）。
- 程序（`bot/`）：`tx_run.py` 训练调度（2026-12-05 起；`tx_sched.py` 是 2026-11-27 的旧调度，保留不用），`tx_duel.py` 一次来访的切磋，`tx_keep.py` + `run/start-long.sh`（Windows 上是 `run\start-long.ps1`）脱离会话的守护进程，`tx_watch.py` 看门；2026-12-05 17:39 起服务器与训练由用户级 systemd 单元管理（模板与安装脚本在 `run/systemd-user/`），辅助工具在 `bot/tools/`；运行日志 `bot/logs/xingchen/long.out`，状态 `status.txt`，逐项活动 `run_events.log`。全部是对 127.0.0.1:4000 的普通 telnet 客户端，只发普通游戏指令；存档文件只被读取和复制。迁移到 Linux、调度器重写与重新推算的决斗计划见 `E-迁移Linux与调度器重写-20261205.txt`，比试的逐拍模拟是 `tx_duel.py` 的 `bout_chance`，`model/duel_sim.py` 只是它的命令行。
- 离线检查：`tx_test_sched.py`、`tx_test_bout.py`、`tx_test_walk.py`。

## 当前状态（status.txt）

```
15:18:23 loop
exp=190770 pot=49 kee=307/307 gin=100% water=96 force=34/350 sword=91 F=123 parry=65 base_force=27 celestial=0 attack_level=168 attack_power=1771270 cap=124 farm=0/0 online=238.3h room=张百万家2
```

## 源代码

仓库 `MUD-ES2` 当前未提交的改动（`git status --short`；两个 `D` 是稀疏检出本来就排除的 Windows 非法路径；2026-12-05 迁移到 Linux 后没有再改动 mudlib）：

- `M mudlib/adm/daemons/combatd.c`
- ` M mudlib/adm/daemons/ftpd.c`
- ` M mudlib/adm/daemons/logind.c`
- ` M mudlib/adm/obj/master.c`
- `M  mudlib/adm/simul_efun/message.c`
- ` M mudlib/adm/simul_efun/path.c`
- ` M mudlib/cmds/std/enable.c`
- ` M mudlib/cmds/std/get.c`
- ` M mudlib/cmds/std/learn.c`
- ` M mudlib/cmds/std/unwield.c`
- ` M mudlib/cmds/usr/id.c`
- ` M mudlib/cmds/usr/inventory.c`
- `M  mudlib/cmds/usr/score.c`
- ` M mudlib/d/canyon/bamboo/train.c`
- ` M mudlib/d/canyon/camp7.c`
- ` M mudlib/d/canyon/npc/adviser.c`
- ` M mudlib/d/canyon/npc/general.c`
- ` M mudlib/d/choyin/entrance.c`
- ` M mudlib/d/choyin/npc/cityguard.c`
- ` M mudlib/d/choyin/npc/crone.c`
- ` M mudlib/d/choyin/npc/obj/chest.c`
- ` M mudlib/d/choyin/npc/obj/cloth_piece.c`
- ` M mudlib/d/choyin/npc/obj/denotation.c`
- ` M mudlib/d/choyin/obj/chest.c`
- ` M mudlib/d/choyin/obj/cloth_piece.c`
- ` M mudlib/d/choyin/obj/denotation.c`
- ` M mudlib/d/choyin/obj/red_guay.c`
- ` M mudlib/d/city/jitan.c`
- ` M mudlib/d/death/inn1.c`
- ` M mudlib/d/force/recover.c`
- ` M mudlib/d/force/refresh.c`
- ` M mudlib/d/force/regenerate.c`
- ` M mudlib/d/goathill/npc/bandit_leader.c`
- ` M mudlib/d/green/npc/s.c`
- ` M mudlib/d/green/npc/shen.c`
- ` M mudlib/d/green/npc/shen1.c`
- ` M mudlib/d/green/npc/woman1.c`
- ` M mudlib/d/green/npc/woman2.c`
- ` M mudlib/d/jail/cityguard.c`
- ` M mudlib/d/latemoon/entrance.c`
- ` M mudlib/d/latemoon/gate.c`
- ` M mudlib/d/latemoon/latemoon7.c`
- ` M mudlib/d/oldpine/cliffdown.c`
- ` M mudlib/d/oldpine/cliffside.c`
- ` M mudlib/d/oldpine/epath2.c`
- ` M mudlib/d/oldpine/keep2.c`
- ` M mudlib/d/oldpine/npc/bandit_chief.c`
- ` M mudlib/d/oldpine/npc/bandit_leader.c`
- ` M mudlib/d/oldpine/npc/obj/bamboo_pipe.c`
- ` M mudlib/d/oldpine/npc/obj/book.c`
- ` M mudlib/d/oldpine/obj/bamboo_pipe.c`
- ` M mudlib/d/oldpine/obj/book.c`
- ` M mudlib/d/sanyen/kitchen.c`
- ` M mudlib/d/sanyen/npc/bonze.c`
- ` M mudlib/d/sanyen/npc/cripple.c`
- ` M mudlib/d/sanyen/npc/greeting.c`
- ` M mudlib/d/sanyen/npc/work_bonze.c`
- ` M mudlib/d/skill/celestial.c`
- ` M mudlib/d/skill/celestial/powerup.c`
- ` M mudlib/d/skill/celestrike.c`
- ` M mudlib/d/skill/fonxanforce.c`
- ` M mudlib/d/skill/fonxansword.c`
- ` M mudlib/d/skill/force.c`
- ` M mudlib/d/skill/force/recover.c`
- ` M mudlib/d/skill/force/refresh.c`
- ` M mudlib/d/skill/force/regenerate.c`
- ` M mudlib/d/skill/gouyee.c`
- ` M mudlib/d/skill/gouyee/concentrate.c`
- ` M mudlib/d/skill/necromancy/earth-warp.c`
- ` M mudlib/d/skill/snowshade-force.c`
- ` M mudlib/d/snow/npc/keeper.c`
- ` M mudlib/d/snow/npc/obj/agaric.c`
- ` M mudlib/d/snow/npc/obj/ebony_lotus.c`
- ` M mudlib/d/snow/npc/obj/ice_lotus.c`
- ` M mudlib/d/snow/npc/old_farmer.c`
- ` M mudlib/d/snow/npc/worker.c`
- ` M mudlib/d/snow/obj/ebony_lotus.c`
- ` M mudlib/d/snow/obj/ice_lotus.c`
- ` M mudlib/d/snow/school1.c`
- ` M mudlib/d/snow/school2.c`
- ` M mudlib/d/snow/weapon_storage.c`
- ` M mudlib/d/temple/npc/taoist.c`
- ` M mudlib/d/temple/trainroom.c`
- ` M mudlib/d/village/npc/woman1.c`
- `M  mudlib/d/waterfog/guildhall.c`
- ` M mudlib/d/waterfog/npc/elder5.c`
- ` M mudlib/d/waterfog/npc/elder6.c`
- ` M mudlib/d/waterfog/npc/elder7.c`
- ` M mudlib/d/waterfog/npc/servant.c`
- ` M mudlib/daemon/class/bonze/essencemagic/heart_sense.c`
- ` M mudlib/daemon/class/bonze/lotusforce/heal.c`
- ` M mudlib/daemon/class/bonze/lotusforce/lifeheal.c`
- ` M mudlib/daemon/class/dancer/master.c`
- ` M mudlib/include/net/ftpdsupp.h`
- ` M mudlib/log/static/CRASHES`
- ` M mudlib/obj/example/drooler.c`
- ` M mudlib/obj/mailbox.c`
- ` M mudlib/u/cp/chater.c`
- ` M mudlib/u/cp/drooler.c`
- ` M mudlib/u/cp/teller.c`
- `?? mudlib/log/static/CALL_PLAYER`

- `mudlib/d/waterfog/guildhall.c`：2026-11-27 应用户要求补上三个 NPC 路径里缺的斜杠（目标达成之后、本目标之前的修改）。
- `mudlib/adm/simul_efun/message.c`：2026-11-27 12:08 修复 `tell_room` 省略 `exclude` 时的运行期错误——断线玩家因此永远不会被自动存盘退出。只影响断线处理，对战斗没有任何影响。记录见 `B-修复-断线玩家无法自动退出.txt`，原文件与 diff 在 `bugfix-tell_room/`。
- 其余 mudlib 代码与存档都没有改动过。

## 本目录的文件

| 文件 | 大小 | 修改时间 | SHA-256（前 16 位） |
|---|---:|---|---|
| `00-起步.txt` | 7983 | 2026-11-27 09:29:36 | 039846fd0ac9cf5f |
| `B-修复-断线玩家无法自动退出.txt` | 2554 | 2026-11-27 12:08:54 | 806be53b0de41097 |
| `B-赚钱-会话记录-122955.raw.log` | 93258 | 2026-11-27 14:48:48 | 8e1f894f31628d85 |
| `B-赚钱买水袋.txt` | 1153 | 2026-11-27 14:48:49 | 823dcca9a3862923 |
| `C-计划修正-训练经济与决斗风险.txt` | 4642 | 2026-11-27 19:19:40 | 7e353f9b38d27051 |
| `D-事件-24小时属性重掷已发生.txt` | 2010 | 2026-11-29 18:07:46 | 73412bb419f8a956 |
| `D-胜利.txt` | 107 | 2026-12-13 15:18:57 | 0246a3330490ff32 |
| `E-迁移Linux与调度器重写-20261205.txt` | 638917 | 2026-12-23 12:44:04 | 8e91595a97ad547a |
| `F-封山剑派阶段.txt` | 5942 | 2026-11-27 13:42:24 | 542671367d52f5e2 |
| `F-训练阶段.txt` | 202820 | 2026-11-30 05:43:20 | 665e89b475273769 |
| `G-正循环实测-20261221.txt` | 29852 | 2026-12-21 03:43:42 | a74ced39c63ebd2d |
| `H-副本入花紫会-20261221.txt` | 51309 | 2026-12-21 20:05:18 | d010ac7e3ca31ec5 |
| `K-副本训练阶段.txt` | 254495 | 2026-12-23 05:25:49 | 55e4bf7985b3144e |
| `L-副本比试柳淳风.txt` | 16623 | 2026-12-23 05:27:43 | cff128bf77533445 |
| `R-训练阶段.txt` | 11589685 | 2026-12-13 15:18:57 |  |
| `bootstrap/milestones.log` | 1067 | 2026-11-27 13:42:39 | 886b1fa2e6c62498 |
| `bootstrap/save-snapshots/J1_20261127-092929_xingchen.o` | 815 | 2026-11-27 09:29:34 | abca9a889585265b |
| `bootstrap/save-snapshots/K763_20261127-122829_xingchen.o` | 896 | 2026-11-27 12:28:33 | 9be4c56233562974 |
| `bootstrap/save-snapshots/K763_20261127-123125_xingchen.o` | 920 | 2026-11-27 12:31:30 | 748b6539b86c9899 |
| `bootstrap/save-snapshots/R763_20261127-120604_xingchen.o` | 901 | 2026-11-27 12:06:10 | 48ebb8658061276a |
| `bootstrap/save-snapshots/S0_20261127-093518_xingchen.o` | 869 | 2026-11-27 09:35:24 | 7e3572bd2e127035 |
| `bootstrap/save-snapshots/S0_20261127-124248_xingchen.o` | 949 | 2026-11-27 12:42:54 | 1c4ca037c50cd609 |
| `bootstrap/save-snapshots/S763_20261127-121851_xingchen.o` | 902 | 2026-11-27 12:18:57 | e6a433c3e013339b |
| `bootstrap/save-snapshots/S763_20261127-122113_xingchen.o` | 901 | 2026-11-27 12:21:18 | 4a0b074e6a30d22f |
| `bootstrap/save-snapshots/S763_20261127-122309_xingchen.o` | 901 | 2026-11-27 12:23:14 | c09eaddab6fe5cf1 |
| `bootstrap/save-snapshots/S915_20261127-124146_xingchen.o` | 930 | 2026-11-27 12:41:51 | df85e158cd94d155 |
| `bootstrap/save-snapshots/S915_20261127-124402_xingchen.o` | 949 | 2026-11-27 12:44:08 | 986cdd5861cb16b7 |
| `bootstrap/save-snapshots/S948_20261127-124742_xingchen.o` | 949 | 2026-11-27 12:47:47 | 5955d3f4eab1e182 |
| `bootstrap/save-snapshots/S948_20261127-125238_xingchen.o` | 981 | 2026-11-27 12:52:43 | 4ab09b1c7cc84835 |
| `bootstrap/save-snapshots/S951_20261127-125842_xingchen.o` | 1005 | 2026-11-27 12:58:47 | 12db9a7a741bdd26 |
| `bootstrap/save-snapshots/S951_20261127-130850_xingchen.o` | 1096 | 2026-11-27 13:08:56 | fca38825fd75150d |
| `bootstrap/save-snapshots/S958_20261127-134233_xingchen.o` | 1099 | 2026-11-27 13:42:39 | de7bc2f6a44a408a |
| `bootstrap/transcripts/J1_20261127-092929.txt` | 1749 | 2026-11-27 09:29:34 | e658d3dd28392ae9 |
| `bootstrap/transcripts/K763_20261127-122829.txt` | 1651 | 2026-11-27 12:28:33 | f9a03f059a133179 |
| `bootstrap/transcripts/K763_20261127-123125.txt` | 1748 | 2026-11-27 12:31:30 | 83b07b7fe74ed954 |
| `bootstrap/transcripts/R763_20261127-120604.txt` | 2087 | 2026-11-27 12:06:10 | ce37965d1224d58c |
| `bootstrap/transcripts/S0_20261127-093518.txt` | 1781 | 2026-11-27 09:35:24 | 34d4a2af0b8cc48b |
| `bootstrap/transcripts/S0_20261127-124248.txt` | 1934 | 2026-11-27 12:42:54 | fdf646959de08d68 |
| `bootstrap/transcripts/S763_20261127-121851.txt` | 1780 | 2026-11-27 12:18:57 | e86675b7020a297e |
| `bootstrap/transcripts/S763_20261127-122113.txt` | 1795 | 2026-11-27 12:21:18 | 906c4f8d66da707a |
| `bootstrap/transcripts/S763_20261127-122309.txt` | 1795 | 2026-11-27 12:23:14 | 2e8047d3c3cc3b07 |
| `bootstrap/transcripts/S915_20261127-124146.txt` | 1899 | 2026-11-27 12:41:51 | 871da7136fdcccdf |
| `bootstrap/transcripts/S915_20261127-124402.txt` | 1913 | 2026-11-27 12:44:08 | 39d391e6861ef78d |
| `bootstrap/transcripts/S948_20261127-124742.txt` | 1919 | 2026-11-27 12:47:47 | af730d80b57bcfcb |
| `bootstrap/transcripts/S948_20261127-125238.txt` | 1967 | 2026-11-27 12:52:43 | 444156d3204386fe |
| `bootstrap/transcripts/S951_20261127-125842.txt` | 2021 | 2026-11-27 12:58:47 | 8be80516f19d47d3 |
| `bootstrap/transcripts/S951_20261127-130850.txt` | 2170 | 2026-11-27 13:08:56 | 21c9105d88b539d4 |
| `bootstrap/transcripts/S958_20261127-134233.txt` | 2521 | 2026-11-27 13:42:39 | cdee155b062f3042 |
| `bugfix-score/C-修复-score指令崩溃.txt` | 2082 | 2026-11-28 16:55:32 | 9f36dca351574230 |
| `bugfix-score/score.c.fixed` | 7235 | 2026-11-28 16:54:57 |  |
| `bugfix-score/score.c.orig` | 6681 | 2026-11-28 16:55:16 |  |
| `bugfix-tell_room/debug.log.before-restart` | 13290 | 2026-11-27 12:08:38 |  |
| `bugfix-tell_room/message.c.before` | 1843 | 2026-11-27 12:08:29 |  |
| `bugfix-tell_room/message.c.diff` | 605 | 2026-11-27 12:08:54 | 5e0700ee85f3033b |
| `compile-warnings/C-修复-编译警告刷屏.txt` | 3950 | 2026-11-28 17:26:29 | ba93b343fa450beb |
| `compile-warnings/backup/adm/daemons/combatd.c` | 30387 | 2026-11-28 17:25:43 |  |
| `compile-warnings/backup/adm/daemons/ftpd.c` | 59620 | 2026-11-28 17:25:43 |  |
| `compile-warnings/backup/adm/daemons/logind.c` | 17467 | 2026-11-28 17:25:43 |  |
| `compile-warnings/backup/adm/obj/master.c` | 8967 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/adm/simul_efun/path.c` | 1211 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/std/enable.c` | 4582 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/std/get.c` | 3670 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/std/learn.c` | 6579 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/std/unwield.c` | 751 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/usr/id.c` | 1604 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/usr/inventory.c` | 1085 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/cmds/usr/score.c` | 7235 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/d/canyon/bamboo/train.c` | 1287 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/canyon/camp7.c` | 865 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/canyon/npc/adviser.c` | 2761 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/canyon/npc/general.c` | 3013 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/npc/cityguard.c` | 1131 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/npc/crone.c` | 1075 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/npc/obj/chest.c` | 359 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/npc/obj/cloth_piece.c` | 826 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/npc/obj/denotation.c` | 701 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/obj/chest.c` | 359 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/obj/cloth_piece.c` | 826 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/obj/denotation.c` | 701 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/choyin/obj/red_guay.c` | 389 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/city/jitan.c` | 3275 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/death/inn1.c` | 2422 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/force/recover.c` | 1095 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/force/refresh.c` | 1075 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/force/regenerate.c` | 1090 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/goathill/npc/bandit_leader.c` | 679 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/green/npc/s.c` | 3553 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/green/npc/shen.c` | 3374 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/green/npc/shen1.c` | 3314 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/green/npc/woman1.c` | 1201 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/green/npc/woman2.c` | 671 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/jail/cityguard.c` | 1131 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/latemoon/entrance.c` | 1068 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/d/latemoon/gate.c` | 861 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/d/latemoon/latemoon7.c` | 544 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/d/oldpine/cliffdown.c` | 1364 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/cliffside.c` | 910 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/epath2.c` | 2085 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/keep2.c` | 1784 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/npc/bandit_chief.c` | 1175 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/npc/bandit_leader.c` | 1124 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/npc/obj/bamboo_pipe.c` | 642 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/npc/obj/book.c` | 772 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/obj/bamboo_pipe.c` | 642 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/obj/book.c` | 772 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/oldpine/path3.c` | 1041 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/d/sanyen/kitchen.c` | 2387 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/sanyen/npc/bonze.c` | 746 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/sanyen/npc/cripple.c` | 1054 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/sanyen/npc/greeting.c` | 754 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/sanyen/npc/work_bonze.c` | 1084 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/celestial.c` | 832 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/celestial/powerup.c` | 1339 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/celestrike.c` | 2236 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/fonxanforce.c` | 325 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/fonxansword.c` | 2346 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/force.c` | 850 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/force/recover.c` | 469 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/force/refresh.c` | 478 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/force/regenerate.c` | 502 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/gouyee.c` | 829 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/gouyee/concentrate.c` | 820 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/necromancy/earth-warp.c` | 1552 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/skill/snowshade-force.c` | 325 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/npc/keeper.c` | 1499 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/npc/obj/agaric.c` | 529 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/npc/obj/ebony_lotus.c` | 554 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/npc/obj/ice_lotus.c` | 543 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/npc/old_farmer.c` | 666 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/d/snow/npc/worker.c` | 1747 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/obj/ebony_lotus.c` | 554 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/obj/ice_lotus.c` | 543 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/snow/school1.c` | 698 | 2026-11-28 17:25:11 |  |
| `compile-warnings/backup/d/snow/school2.c` | 782 | 2026-11-28 17:24:42 |  |
| `compile-warnings/backup/d/snow/weapon_storage.c` | 2133 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/temple/npc/taoist.c` | 1203 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/temple/trainroom.c` | 651 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/village/npc/woman1.c` | 1621 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/waterfog/npc/elder5.c` | 1502 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/waterfog/npc/elder6.c` | 1327 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/waterfog/npc/elder7.c` | 1079 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/d/waterfog/npc/servant.c` | 381 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/daemon/class/bonze/essencemagic/heart_sense.c` | 746 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/daemon/class/bonze/lotusforce/heal.c` | 848 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/daemon/class/bonze/lotusforce/lifeheal.c` | 968 | 2026-11-28 17:24:07 |  |
| `compile-warnings/backup/daemon/class/dancer/master.c` | 4292 | 2026-11-28 17:25:43 |  |
| `compile-warnings/backup/include/net/ftpdsupp.h` | 9538 | 2026-11-28 17:25:55 |  |
| `compile-warnings/backup/obj/example/drooler.c` | 6971 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/obj/mailbox.c` | 4879 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/u/cp/chater.c` | 9148 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/u/cp/drooler.c` | 6971 | 2026-11-28 17:24:08 |  |
| `compile-warnings/backup/u/cp/teller.c` | 8981 | 2026-11-28 17:24:08 |  |
| `copy-duel/bout_001_20261222-045926.txt` | 779 | 2026-12-22 04:59:26 | 8c3280bde87dd390 |
| `copy-duel/bout_001_20261223-052707.txt` | 1660 | 2026-12-23 05:27:07 | cbc7dd906b24ac72 |
| `copy-duel/bout_002_20261222-045931.txt` | 921 | 2026-12-22 04:59:31 | 1bd2e6354f84005b |
| `copy-duel/bout_002_20261223-052712.txt` | 799 | 2026-12-23 05:27:12 | 5432570343c6d806 |
| `copy-duel/bout_003_20261222-045937.txt` | 952 | 2026-12-22 04:59:37 | 86bfd6c86dfb9054 |
| `copy-duel/bout_003_20261223-052716.txt` | 686 | 2026-12-23 05:27:16 | bbe029cda6e0a320 |
| `copy-duel/bout_004_20261222-045944.txt` | 864 | 2026-12-22 04:59:44 | 88d83ec32f6ed6d6 |
| `copy-duel/bout_004_20261223-052724.txt` | 1467 | 2026-12-23 05:27:24 | 23c3cf1a8a0e3d53 |
| `copy-duel/bout_005_20261222-045953.txt` | 610 | 2026-12-22 04:59:53 | f08338fbd856f788 |
| `copy-duel/bout_005_20261223-052730.txt` | 926 | 2026-12-23 05:27:30 | 4931889f6e82b123 |
| `copy-duel/bout_006_20261222-050001.txt` | 1144 | 2026-12-22 05:00:01 | 487390aa7d5b3299 |
| `copy-duel/bout_006_20261223-052736.txt` | 1045 | 2026-12-23 05:27:36 | 8827e8867f08f99b |
| `copy-duel/bout_007_20261222-050005.txt` | 691 | 2026-12-22 05:00:05 | 27e0e03bd31d5117 |
| `copy-duel/bout_007_20261223-052740.txt` | 665 | 2026-12-23 05:27:40 | 0bc6bb59d8eaaa2e |
| `copy-duel/bout_008_20261222-050009.txt` | 601 | 2026-12-22 05:00:09 | 751772455c8bc899 |
| `copy-duel/bout_009_20261222-050015.txt` | 1213 | 2026-12-22 05:00:15 | 40fb8578151bb9cd |
| `copy-duel/bout_010_20261222-050019.txt` | 729 | 2026-12-22 05:00:19 | 0230201dd2f5e297 |
| `copy-duel/bouts.tsv` | 1801 | 2026-12-23 05:27:40 |  |
| `copy/check-20261221-042842.raw.log` | 2485 | 2026-12-21 04:28:48 | c64e490bc4d55d45 |
| `copy/create-20261221-040528.raw.log` | 4875 | 2026-12-21 04:05:32 | 922fe7fd70b747ef |
| `copy/save-after-join-20261221-044757.o` | 1452 | 2026-12-21 04:47:57 | d002960bcdacc157 |
| `copy/save-blade-20261222-152117.o` | 1529 | 2026-12-22 15:21:17 | 3e5949040fcfe78d |
| `copy/save-chaos-steps-20261222-174239.o` | 1632 | 2026-12-22 17:42:39 | 1ed0d55f6bb5091e |
| `copy/save-chaos-steps-20261222-174240.o` | 1632 | 2026-12-22 17:42:40 | 1ed0d55f6bb5091e |
| `copy/save-dodge-20261222-143553.o` | 1507 | 2026-12-22 14:35:53 | b1a11a0abb9d7029 |
| `copy/save-force-20261221-135809.o` | 1425 | 2026-12-21 13:58:09 | 1dc157b1429398f9 |
| `copy/save-force-20261221-212451.o` | 1499 | 2026-12-21 21:24:51 | cad08fb2f52c712c |
| `copy/save-force-20261221-212509.o` | 1499 | 2026-12-21 21:25:09 | b8057bf61fb161be |
| `copy/save-force-20261221-212534.o` | 1499 | 2026-12-21 21:25:34 | 790c996194f273c5 |
| `copy/save-force-20261221-212600.o` | 1499 | 2026-12-21 21:26:00 | 38cb2ff719b80a20 |
| `copy/save-force-20261221-214951.o` | 1497 | 2026-12-21 21:49:51 | 5db3ea62f54e4b90 |
| `copy/save-joined-20261222-174224.o` | 1600 | 2026-12-22 17:42:24 | 788ab4f22e45d942 |
| `copy/save-loop-20261221-163846.o` | 1430 | 2026-12-21 16:38:46 | a0e769017d0759bc |
| `copy/save-maxforce-20261221-204831.o` | 1446 | 2026-12-21 20:48:31 | 1bd2a632541100a1 |
| `copy/save-maxforce-20261221-215019.o` | 1499 | 2026-12-21 21:50:19 | c54ab81bc7508974 |
| `copy/save-maxforce-20261222-035841.o` | 1533 | 2026-12-22 03:58:41 | bb53a0b2544b73d2 |
| `copy/save-prepared-20261221-040533.o` | 1280 | 2026-12-21 04:05:33 | fa99260797d5e544 |
| `copy/save-serpentforce-20261221-201304.o` | 1434 | 2026-12-21 20:13:04 | 4cd955b97b790c62 |
| `copy/save-serpentforce-20261221-205445.o` | 1447 | 2026-12-21 20:54:45 | e140c40f24f27d05 |
| `copy/save-serpentforce-20261221-213821.o` | 1499 | 2026-12-21 21:38:21 | 422d81b054bf3335 |
| `copy/save-serpentforce-20261221-213919.o` | 1499 | 2026-12-21 21:39:19 | 890f9058f11e299a |
| `copy/save-serpentforce-20261221-215013.o` | 1500 | 2026-12-21 21:50:13 | dc3a8967fb982756 |
| `copy/save-serpentforce-20261221-224435.o` | 1504 | 2026-12-21 22:44:35 | fb5c35d1146f8335 |
| `copy/save-serpentforce-20261221-232721.o` | 1502 | 2026-12-21 23:27:21 | 897cc60daa1c86a2 |
| `copy/save-spicyclaw-20261221-203227.o` | 1445 | 2026-12-21 20:32:27 | 7e4df730066058eb |
| `copy/save-staff-20261222-154631.o` | 1554 | 2026-12-22 15:46:31 | 396ff08a69405f64 |
| `copy/save-throwing-20261222-174201.o` | 1581 | 2026-12-22 17:42:01 | 519d2c1798951c2e |
| `copy/session-20261221-040533.raw.log` | 13363 | 2026-12-21 04:05:53 | 2017c2281a1a1358 |
| `copy/session-20261221-040738.raw.log` | 10576 | 2026-12-21 04:08:55 | 4febab744ba49b15 |
| `copy/session-20261221-041627.raw.log` | 5692 | 2026-12-21 04:16:36 | dee29ade8accbb82 |
| `copy/session-20261221-041834.raw.log` | 127487 | 2026-12-21 04:20:38 | de6eae5173dcb271 |
| `copy/session-20261221-042403.raw.log` | 11646 | 2026-12-21 04:24:15 | 1a92304feec5c734 |
| `copy/session-20261221-043536.raw.log` | 13270 | 2026-12-21 04:35:51 | a3c2dc3e5b4f96d6 |
| `copy/session-20261221-043609.raw.log` | 104203 | 2026-12-21 04:43:34 | 9df049e6ebf5f4f1 |
| `copy/session-20261221-044437.raw.log` | 104663 | 2026-12-21 04:46:31 | 25a7982162d96134 |
| `copy/session-20261221-200103.raw.log` | 34559 | 2026-12-21 20:01:32 | 1a64f3fae5c541f2 |
| `copy/session-20261221-200307.raw.log` | 65827 | 2026-12-21 20:03:35 | 04cc1309ccc212e5 |
| `copy/session-20261221-200449.raw.log` | 203373 | 2026-12-21 20:05:18 | d57fb25a1f9cd274 |
| `duel-lab/abc/R-刷新员.txt` | 9479 | 2026-12-11 09:31:57 | 25bc4da2dc278c67 |
| `duel-lab/shijianbing/D-阵亡-第01场.txt` | 303 | 2026-12-10 23:21:58 | c3300c7e2267bb36 |
| `duel-lab/shijianbing/R-实验室.txt` | 147465 | 2026-12-11 00:08:08 | f27ca6f8593d7cf8 |
| `duel-lab/shijianbing/duel/bout_001_20261210-203640.txt` | 1115 | 2026-12-10 20:36:40 | 7f02f62fc5b7537a |
| `duel-lab/shijianbing/duel/bout_001_20261210-211355.txt` | 1418 | 2026-12-10 21:13:55 | 1599933a42ff1b39 |
| `duel-lab/shijianbing/duel/bout_001_20261210-211828.txt` | 803 | 2026-12-10 21:18:28 | 3132045f72973b2c |
| `duel-lab/shijianbing/duel/bout_001_20261210-214414.txt` | 1166 | 2026-12-10 21:44:14 | 93229245866e2f02 |
| `duel-lab/shijianbing/duel/bout_001_20261210-215219.txt` | 2271 | 2026-12-10 21:52:19 | c5568fe95151418f |
| `duel-lab/shijianbing/duel/bout_001_20261210-215542.txt` | 632 | 2026-12-10 21:55:42 | fa8dcc2b868b87d1 |
| `duel-lab/shijianbing/duel/bout_001_20261210-215923.txt` | 1338 | 2026-12-10 21:59:23 | 96ad5374cc860535 |
| `duel-lab/shijianbing/duel/bout_001_20261210-224927.txt` | 1279 | 2026-12-10 22:49:27 | 5b374064997fc6e1 |
| `duel-lab/shijianbing/duel/bout_001_20261210-225102.txt` | 1151 | 2026-12-10 22:51:02 | e2f09e31cd3d903f |
| `duel-lab/shijianbing/duel/bout_001_20261210-225818.txt` | 1085 | 2026-12-10 22:58:18 | 19b637dffc52fbc9 |
| `duel-lab/shijianbing/duel/bout_001_20261210-230735.txt` | 1271 | 2026-12-10 23:07:35 | 9add11c810d45f9f |
| `duel-lab/shijianbing/duel/bout_001_20261210-231245.txt` | 848 | 2026-12-10 23:12:45 | 2447c4aa76f15b01 |
| `duel-lab/shijianbing/duel/bout_001_20261210-233225.txt` | 1172 | 2026-12-10 23:32:25 | e8edea12e5ba4ce2 |
| `duel-lab/shijianbing/duel/bout_001_20261210-234420.txt` | 581 | 2026-12-10 23:44:20 | 0e62fa0bc41bf0e0 |
| `duel-lab/shijianbing/duel/bout_001_20261210-234804.txt` | 1333 | 2026-12-10 23:48:04 | 58efcee9acf4c4c3 |
| `duel-lab/shijianbing/duel/bout_001_20261211-000542.txt` | 1153 | 2026-12-11 00:05:42 | a30d9f68e5dd3b9d |
| `duel-lab/shijianbing/duel/bout_002_20261210-203711.txt` | 699 | 2026-12-10 20:37:11 | 55012676b5ef69f3 |
| `duel-lab/shijianbing/duel/bout_002_20261210-213347.txt` | 1631 | 2026-12-10 21:33:47 | 606326d8de099023 |
| `duel-lab/shijianbing/duel/bout_002_20261210-214445.txt` | 1256 | 2026-12-10 21:44:45 | 992e951a23d08bfe |
| `duel-lab/shijianbing/duel/bout_002_20261210-215611.txt` | 1577 | 2026-12-10 21:56:11 | b309738aa045cdc5 |
| `duel-lab/shijianbing/duel/bout_002_20261210-224959.txt` | 690 | 2026-12-10 22:49:59 | 588cd6e04b5f3216 |
| `duel-lab/shijianbing/duel/bout_002_20261210-230153.txt` | 1282 | 2026-12-10 23:01:53 | 54e1acea7fd16a32 |
| `duel-lab/shijianbing/duel/bout_002_20261210-230801.txt` | 794 | 2026-12-10 23:08:01 | 08ce1d7f8fca0b3c |
| `duel-lab/shijianbing/duel/bout_002_20261210-232158.txt` | 1069 | 2026-12-10 23:21:58 | f487aa554656a197 |
| `duel-lab/shijianbing/duel/bout_002_20261210-233700.txt` | 983 | 2026-12-10 23:37:00 | ab5d4e9b48c1dd22 |
| `duel-lab/shijianbing/duel/bout_002_20261210-234446.txt` | 1236 | 2026-12-10 23:44:46 | 187fcd14300b1106 |
| `duel-lab/shijianbing/duel/bout_002_20261210-234830.txt` | 808 | 2026-12-10 23:48:30 | cc091069268e0aba |
| `duel-lab/shijianbing/duel/bout_002_20261211-000615.txt` | 1328 | 2026-12-11 00:06:15 | 47bea92f339517a7 |
| `duel-lab/shijianbing/duel/bout_003_20261210-214514.txt` | 783 | 2026-12-10 21:45:14 | 942767c6b057910d |
| `duel-lab/shijianbing/duel/bout_003_20261210-215644.txt` | 2315 | 2026-12-10 21:56:44 | 569efb3c6bdc2626 |
| `duel-lab/shijianbing/duel/bout_003_20261210-230245.txt` | 769 | 2026-12-10 23:02:45 | e29b1d4d1d276f10 |
| `duel-lab/shijianbing/duel/bout_003_20261210-230826.txt` | 1155 | 2026-12-10 23:08:26 | 0e2b338b7136de8c |
| `duel-lab/shijianbing/duel/bout_003_20261210-234237.txt` | 587 | 2026-12-10 23:42:37 | 35b95068662efa63 |
| `duel-lab/shijianbing/duel/bout_003_20261211-000400.txt` | 1097 | 2026-12-11 00:04:00 | d88bcc2e5c5a9c23 |
| `duel-lab/shijianbing/duel/bout_003_20261211-000707.txt` | 918 | 2026-12-11 00:07:07 | 34b723c8f059edb2 |
| `duel-lab/shijianbing/train/milestones.log` | 2081 | 2026-12-11 00:08:06 | 0bc17b7351ca8bfa |
| `duel-lab/shijianbing/train/save-snapshots/R-death1_20261210-211429_shijianbing.o` | 1328 | 2026-12-10 21:14:34 | b4164ca186009cd9 |
| `duel-lab/shijianbing/train/save-snapshots/R-death2_20261210-213932_shijianbing.o` | 1323 | 2026-12-10 21:39:37 | 90d4b499c0e9006e |
| `duel-lab/shijianbing/train/save-snapshots/R-death3_20261210-232220_shijianbing.o` | 1327 | 2026-12-10 23:22:25 | 9235fab91f3d86d3 |
| `duel-lab/shijianbing/train/save-snapshots/R193501_20261210-211436_shijianbing.o` | 1329 | 2026-12-10 21:14:42 | 34f67dfc0d430a98 |
| `duel-lab/shijianbing/train/save-snapshots/R193502_20261210-213939_shijianbing.o` | 1324 | 2026-12-10 21:39:45 | f1e9859bb28b4917 |
| `duel-lab/shijianbing/train/save-snapshots/R193502_20261210-232231_shijianbing.o` | 1329 | 2026-12-10 23:22:38 | 4f04e7ac4cabdf5c |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-184214_shijianbing.o` | 1436 | 2026-12-10 18:42:20 | 8a82a972aacd8357 |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-185119_shijianbing.o` | 1435 | 2026-12-10 18:51:25 | ffc0ef85ff6352e3 |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-191643_shijianbing.o` | 1434 | 2026-12-10 19:16:50 | aec0fe0ce413f88c |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-195805_shijianbing.o` | 1434 | 2026-12-10 19:58:11 | 9877ebd56b9858c4 |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-210138_shijianbing.o` | 1435 | 2026-12-10 21:01:44 | 81651802ce93a319 |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-220315_shijianbing.o` | 1435 | 2026-12-10 22:03:21 | 5912257534d41524 |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261210-234247_shijianbing.o` | 1434 | 2026-12-10 23:42:54 | db16469ff46cdcab |
| `duel-lab/shijianbing/train/save-snapshots/R215000_20261211-000800_shijianbing.o` | 1436 | 2026-12-11 00:08:06 | 287b827c38b46f61 |
| `duel-lab/shijianbing/train/save-snapshots/R215001_20261210-214524_shijianbing.o` | 1434 | 2026-12-10 21:45:30 | b4a5632d1c65c2ca |
| `duel-lab/shijianbing/train/save-snapshots/R215001_20261211-000717_shijianbing.o` | 1435 | 2026-12-11 00:07:24 | c4c11e2b59a90978 |
| `duel-lab/shijianbing/train/save-snapshots/R215002_20261210-205513_shijianbing.o` | 1415 | 2026-12-10 20:55:20 | b1fedd4a1b085227 |
| `duel-lab/shijianbing/train/save-snapshots/R215002_20261210-225009_shijianbing.o` | 1435 | 2026-12-10 22:50:14 | 313a25886136932e |
| `duel-lab/shijianbing/train/save-snapshots/R215002_20261210-225112_shijianbing.o` | 1433 | 2026-12-10 22:51:18 | 025f0d2bec27a5bd |
| `duel-lab/shijianbing/train/save-snapshots/R215002_20261210-230835_shijianbing.o` | 1435 | 2026-12-10 23:08:43 | 9d2d18a93a2b25d6 |
| `duel-lab/shijianbing/train/save-snapshots/R215002_20261210-234543_shijianbing.o` | 1431 | 2026-12-10 23:45:48 | e9c0c79939082438 |
| `duel-lab/shijianbing/train/save-snapshots/R215002_20261211-000410_shijianbing.o` | 1434 | 2026-12-11 00:04:17 | 7c087951eede986b |
| `duel-lab/shijianbing/train/save-snapshots/R215003_20261210-215654_shijianbing.o` | 1435 | 2026-12-10 21:57:00 | 2468abd618ff22ca |
| `duel-lab/shijianbing/train/save-snapshots/R215004_20261210-230255_shijianbing.o` | 1435 | 2026-12-10 23:03:02 | 9864b89488143712 |
| `duel-lab/shijianbing/train/save-snapshots/R215005_20261210-215230_shijianbing.o` | 1433 | 2026-12-10 21:52:36 | f2775c0d0e80275d |
| `duel-lab/shijianbing/train/transcripts/R-death1_20261210-211429.txt` | 2148 | 2026-12-10 21:14:34 | 3c8488143c1d229f |
| `duel-lab/shijianbing/train/transcripts/R-death2_20261210-213932.txt` | 2062 | 2026-12-10 21:39:37 | fc15552b5c701dfc |
| `duel-lab/shijianbing/train/transcripts/R-death3_20261210-232220.txt` | 2247 | 2026-12-10 23:22:25 | 82708a7c362ef506 |
| `duel-lab/shijianbing/train/transcripts/R193501_20261210-211436.txt` | 2900 | 2026-12-10 21:14:42 | 6fbc509254b8d9eb |
| `duel-lab/shijianbing/train/transcripts/R193502_20261210-213939.txt` | 2808 | 2026-12-10 21:39:45 | 120b1622eb582a44 |
| `duel-lab/shijianbing/train/transcripts/R193502_20261210-232231.txt` | 3044 | 2026-12-10 23:22:38 | c180176b8b15b2e9 |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-184214.txt` | 3259 | 2026-12-10 18:42:20 | 89b5746cd00c015b |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-185119.txt` | 3189 | 2026-12-10 18:51:25 | d05f8bbc022bd380 |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-191643.txt` | 4034 | 2026-12-10 19:16:50 | 82af52c716488305 |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-195805.txt` | 3295 | 2026-12-10 19:58:11 | b3224fc00522fb85 |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-210138.txt` | 3232 | 2026-12-10 21:01:44 | a5c296d736fd9802 |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-220315.txt` | 3247 | 2026-12-10 22:03:21 | 36b2271e78db2e2a |
| `duel-lab/shijianbing/train/transcripts/R215000_20261210-234247.txt` | 3414 | 2026-12-10 23:42:54 | c276793e30c0e691 |
| `duel-lab/shijianbing/train/transcripts/R215000_20261211-000800.txt` | 3298 | 2026-12-11 00:08:06 | 87007323b9e9bb9f |
| `duel-lab/shijianbing/train/transcripts/R215001_20261210-214524.txt` | 3331 | 2026-12-10 21:45:30 | 4bf24e3e7b9d105e |
| `duel-lab/shijianbing/train/transcripts/R215001_20261211-000717.txt` | 3353 | 2026-12-11 00:07:24 | 68c7691ae7cb7f91 |
| `duel-lab/shijianbing/train/transcripts/R215002_20261210-205513.txt` | 4212 | 2026-12-10 20:55:20 | 915df69234eb1842 |
| `duel-lab/shijianbing/train/transcripts/R215002_20261210-225009.txt` | 3256 | 2026-12-10 22:50:14 | fdd8b175496f7fbb |
| `duel-lab/shijianbing/train/transcripts/R215002_20261210-225112.txt` | 3347 | 2026-12-10 22:51:18 | 69d618bf052537be |
| `duel-lab/shijianbing/train/transcripts/R215002_20261210-230835.txt` | 3401 | 2026-12-10 23:08:43 | ee23fce5cbc8a7d5 |
| `duel-lab/shijianbing/train/transcripts/R215002_20261210-234543.txt` | 3258 | 2026-12-10 23:45:49 | 9a90f763c566c944 |
| `duel-lab/shijianbing/train/transcripts/R215002_20261211-000410.txt` | 3342 | 2026-12-11 00:04:17 | 90a8edf52bbb4cab |
| `duel-lab/shijianbing/train/transcripts/R215003_20261210-215654.txt` | 3443 | 2026-12-10 21:57:00 | 267cf4ce85c594fc |
| `duel-lab/shijianbing/train/transcripts/R215004_20261210-230255.txt` | 3415 | 2026-12-10 23:03:02 | 9e7b4400826013c4 |
| `duel-lab/shijianbing/train/transcripts/R215005_20261210-215230.txt` | 3323 | 2026-12-10 21:52:36 | 40f435505eae1ec4 |
| `duel-lab/shijianding/D-阵亡-第01场.txt` | 202 | 2026-12-10 23:08:55 | d5ef3fa6c38fec3a |
| `duel-lab/shijianding/R-实验室.txt` | 172387 | 2026-12-11 09:09:33 | 062c0aa8b65251fb |
| `duel-lab/shijianding/duel/bout_001_20261210-203933.txt` | 894 | 2026-12-10 20:39:33 | 1010d5f47e2a901c |
| `duel-lab/shijianding/duel/bout_001_20261210-210509.txt` | 1176 | 2026-12-10 21:05:09 | 0470bb808d417229 |
| `duel-lab/shijianding/duel/bout_001_20261210-210759.txt` | 578 | 2026-12-10 21:07:59 | b7bc6bc30e324a18 |
| `duel-lab/shijianding/duel/bout_001_20261210-211557.txt` | 1355 | 2026-12-10 21:15:57 | e5095d4647d56ac7 |
| `duel-lab/shijianding/duel/bout_001_20261210-212629.txt` | 1379 | 2026-12-10 21:26:29 | 3565bd1c598d534e |
| `duel-lab/shijianding/duel/bout_001_20261210-214304.txt` | 845 | 2026-12-10 21:43:04 | deb2c895c95829da |
| `duel-lab/shijianding/duel/bout_001_20261210-215438.txt` | 885 | 2026-12-10 21:54:38 | 1cb52202f0b69074 |
| `duel-lab/shijianding/duel/bout_001_20261210-215851.txt` | 756 | 2026-12-10 21:58:51 | 9ef84e6bae88880c |
| `duel-lab/shijianding/duel/bout_001_20261210-225703.txt` | 744 | 2026-12-10 22:57:03 | 822cdd31aa066b35 |
| `duel-lab/shijianding/duel/bout_001_20261210-225850.txt` | 1146 | 2026-12-10 22:58:50 | a1b0eb90f237060f |
| `duel-lab/shijianding/duel/bout_001_20261210-230512.txt` | 1994 | 2026-12-10 23:05:12 | aa386c0a7c0a33da |
| `duel-lab/shijianding/duel/bout_001_20261210-232526.txt` | 1080 | 2026-12-10 23:25:26 | d9be5cff024120ae |
| `duel-lab/shijianding/duel/bout_001_20261210-233525.txt` | 790 | 2026-12-10 23:35:25 | 0214e0b0da066ebe |
| `duel-lab/shijianding/duel/bout_001_20261210-233808.txt` | 638 | 2026-12-10 23:38:08 | 03883e526abbe72d |
| `duel-lab/shijianding/duel/bout_001_20261210-234624.txt` | 1462 | 2026-12-10 23:46:24 | ba0219c15ea9d38f |
| `duel-lab/shijianding/duel/bout_001_20261211-000236.txt` | 587 | 2026-12-11 00:02:36 | 72702e296b955e0e |
| `duel-lab/shijianding/duel/bout_001_20261211-084507.txt` | 1181 | 2026-12-11 08:45:07 | 70e519a08370946c |
| `duel-lab/shijianding/duel/bout_001_20261211-084921.txt` | 1314 | 2026-12-11 08:49:21 | 62ee9e77a9995020 |
| `duel-lab/shijianding/duel/bout_001_20261211-085249.txt` | 751 | 2026-12-11 08:52:49 | 3afdcf397a62d59e |
| `duel-lab/shijianding/duel/bout_001_20261211-090027.txt` | 1699 | 2026-12-11 09:00:27 | 85968420297ba85d |
| `duel-lab/shijianding/duel/bout_001_20261211-090219.txt` | 987 | 2026-12-11 09:02:19 | dca08ce8613dc081 |
| `duel-lab/shijianding/duel/bout_001_20261211-090342.txt` | 669 | 2026-12-11 09:03:42 | fd8e5d978e5a8347 |
| `duel-lab/shijianding/duel/bout_001_20261211-090440.txt` | 1142 | 2026-12-11 09:04:40 | cfd535755fdcbe89 |
| `duel-lab/shijianding/duel/bout_001_20261211-090751.txt` | 1063 | 2026-12-11 09:07:51 | b20c212817e8b395 |
| `duel-lab/shijianding/duel/bout_001_20261211-090849.txt` | 712 | 2026-12-11 09:08:49 | 3420c2937bb43c75 |
| `duel-lab/shijianding/duel/bout_002_20261210-204040.txt` | 702 | 2026-12-10 20:40:40 | 5608e67c97ed5756 |
| `duel-lab/shijianding/duel/bout_002_20261210-211013.txt` | 1231 | 2026-12-10 21:10:13 | 426dbe6933fb5ae4 |
| `duel-lab/shijianding/duel/bout_002_20261210-211900.txt` | 887 | 2026-12-10 21:19:00 | c692670ed308bce9 |
| `duel-lab/shijianding/duel/bout_002_20261210-214001.txt` | 569 | 2026-12-10 21:40:01 | 9b3360c972361c44 |
| `duel-lab/shijianding/duel/bout_002_20261210-214336.txt` | 1348 | 2026-12-10 21:43:36 | d9de8eddb3c830ef |
| `duel-lab/shijianding/duel/bout_002_20261210-215718.txt` | 815 | 2026-12-10 21:57:18 | 6a99ad54fa05b5eb |
| `duel-lab/shijianding/duel/bout_002_20261210-230219.txt` | 885 | 2026-12-10 23:02:19 | 9a7833ff985dd4a8 |
| `duel-lab/shijianding/duel/bout_002_20261210-230855.txt` | 1090 | 2026-12-10 23:08:55 | a4acf03acefda3ac |
| `duel-lab/shijianding/duel/bout_002_20261210-232743.txt` | 748 | 2026-12-10 23:27:43 | 2534c79f038e649b |
| `duel-lab/shijianding/duel/bout_002_20261210-234137.txt` | 1390 | 2026-12-10 23:41:37 | 22d84082032cb19c |
| `duel-lab/shijianding/duel/bout_002_20261210-235555.txt` | 1021 | 2026-12-10 23:55:55 | a17edc7f4dc1f0ea |
| `duel-lab/shijianding/duel/bout_002_20261211-084540.txt` | 1177 | 2026-12-11 08:45:40 | 21f1060051b291cd |
| `duel-lab/shijianding/duel/bout_002_20261211-084946.txt` | 888 | 2026-12-11 08:49:46 | 4ed91f76c550c29b |
| `duel-lab/shijianding/duel/bout_002_20261211-085315.txt` | 821 | 2026-12-11 08:53:15 | b7d2bb78977df11a |
| `duel-lab/shijianding/duel/bout_002_20261211-090052.txt` | 987 | 2026-12-11 09:00:52 | c345da95fa2499f5 |
| `duel-lab/shijianding/duel/bout_002_20261211-090244.txt` | 1146 | 2026-12-11 09:02:44 | 2e7fa6847c7e9954 |
| `duel-lab/shijianding/duel/bout_002_20261211-090506.txt` | 924 | 2026-12-11 09:05:06 | 468611693bbc54db |
| `duel-lab/shijianding/duel/bout_002_20261211-090915.txt` | 739 | 2026-12-11 09:09:15 | aa32ffc07e8b85ff |
| `duel-lab/shijianding/duel/bout_003_20261210-211045.txt` | 1542 | 2026-12-10 21:10:45 | 4809d99e169c7ac1 |
| `duel-lab/shijianding/duel/bout_003_20261210-212408.txt` | 815 | 2026-12-10 21:24:08 | 2a2b39559da617b6 |
| `duel-lab/shijianding/duel/bout_003_20261210-214031.txt` | 968 | 2026-12-10 21:40:31 | e2a9f9e3de389bca |
| `duel-lab/shijianding/duel/bout_003_20261210-215325.txt` | 797 | 2026-12-10 21:53:25 | f140a9c7bbffec60 |
| `duel-lab/shijianding/duel/bout_003_20261210-215744.txt` | 635 | 2026-12-10 21:57:44 | 964e2454d7373e90 |
| `duel-lab/shijianding/duel/bout_003_20261210-230336.txt` | 1070 | 2026-12-10 23:03:36 | 8656cd434b89407c |
| `duel-lab/shijianding/duel/bout_003_20261210-234203.txt` | 927 | 2026-12-10 23:42:03 | 12e9ef30aeb6529c |
| `duel-lab/shijianding/duel/bout_003_20261210-235620.txt` | 741 | 2026-12-10 23:56:20 | 22d27859e467a1c8 |
| `duel-lab/shijianding/duel/bout_003_20261211-084606.txt` | 757 | 2026-12-11 08:46:06 | 7db1395a5234e428 |
| `duel-lab/shijianding/duel/bout_003_20261211-085012.txt` | 894 | 2026-12-11 08:50:12 | 7d7c752d255c9484 |
| `duel-lab/shijianding/duel/bout_003_20261211-090119.txt` | 1116 | 2026-12-11 09:01:19 | 97514cc010c49d05 |
| `duel-lab/shijianding/duel/bout_003_20261211-090653.txt` | 730 | 2026-12-11 09:06:53 | c3b55036a4def63c |
| `duel-lab/shijianding/train/milestones.log` | 2890 | 2026-12-11 09:09:31 | ccc8e1c4def80aff |
| `duel-lab/shijianding/train/save-snapshots/R-death1_20261210-210556_shijianding.o` | 1306 | 2026-12-10 21:06:00 | 4a99b7dd889f64a4 |
| `duel-lab/shijianding/train/save-snapshots/R-death2_20261210-230917_shijianding.o` | 1328 | 2026-12-10 23:09:22 | 3da5e88fee2fa0a2 |
| `duel-lab/shijianding/train/save-snapshots/R193501_20261210-210602_shijianding.o` | 1308 | 2026-12-10 21:06:08 | 20910c21c22fd6e1 |
| `duel-lab/shijianding/train/save-snapshots/R193504_20261210-230928_shijianding.o` | 1330 | 2026-12-10 23:09:34 | 70b3cad17d344b9e |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261210-184234_shijianding.o` | 1436 | 2026-12-10 18:42:40 | 91a7e7b5dd934ea2 |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261210-185119_shijianding.o` | 1435 | 2026-12-10 18:51:25 | 304d4842bd0cf1cc |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261210-190914_shijianding.o` | 1434 | 2026-12-10 19:09:20 | 147492de54209935 |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261210-195805_shijianding.o` | 1434 | 2026-12-10 19:58:11 | 0627decae9bcb6dc |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261210-205513_shijianding.o` | 1415 | 2026-12-10 20:55:20 | 37f3d2fd6264dc64 |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261211-083958_shijianding.o` | 1433 | 2026-12-11 08:40:04 | 37af97b1f089a355 |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261211-084054_shijianding.o` | 1434 | 2026-12-11 08:41:00 | 009dd4f3435fa2fb |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261211-085458_shijianding.o` | 1435 | 2026-12-11 08:55:04 | ff0c39075e980c11 |
| `duel-lab/shijianding/train/save-snapshots/R215000_20261211-090351_shijianding.o` | 1435 | 2026-12-11 09:03:57 | dd60a62b62e26d10 |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-215335_shijianding.o` | 1435 | 2026-12-10 21:53:41 | 59f2d304757dbb72 |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-215754_shijianding.o` | 1435 | 2026-12-10 21:58:00 | 2c5b77a88482b7af |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-220344_shijianding.o` | 1435 | 2026-12-10 22:03:50 | 3596171ac93618c9 |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-225713_shijianding.o` | 1413 | 2026-12-10 22:57:20 | 6afa3b7772f5e87e |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-233206_shijianding.o` | 1427 | 2026-12-10 23:32:13 | 521032a720c0758c |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-233646_shijianding.o` | 1431 | 2026-12-10 23:36:52 | af9dec8d1f261467 |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261210-234213_shijianding.o` | 1435 | 2026-12-10 23:42:20 | 47d501fbea59578a |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261211-000800_shijianding.o` | 1435 | 2026-12-11 00:08:06 | 993b77de60b42b44 |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261211-084703_shijianding.o` | 1413 | 2026-12-11 08:47:09 | ed6cab232532d020 |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261211-085358_shijianding.o` | 1435 | 2026-12-11 08:54:04 | e4a3a96e11f0ef3b |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261211-090254_shijianding.o` | 1433 | 2026-12-11 09:03:00 | 17c2d2dc54d569bb |
| `duel-lab/shijianding/train/save-snapshots/R215001_20261211-090801_shijianding.o` | 1433 | 2026-12-11 09:08:07 | 9b18182e60d189fa |
| `duel-lab/shijianding/train/save-snapshots/R215002_20261210-214041_shijianding.o` | 1434 | 2026-12-10 21:40:47 | 7107a60402b9e55b |
| `duel-lab/shijianding/train/save-snapshots/R215002_20261211-085202_shijianding.o` | 1433 | 2026-12-11 08:52:08 | 1c410922d24285ae |
| `duel-lab/shijianding/train/save-snapshots/R215002_20261211-090129_shijianding.o` | 1435 | 2026-12-11 09:01:35 | 61d0f06ab2d1d236 |
| `duel-lab/shijianding/train/save-snapshots/R215002_20261211-090703_shijianding.o` | 1435 | 2026-12-11 09:07:09 | 6f444ad6ae09f677 |
| `duel-lab/shijianding/train/save-snapshots/R215002_20261211-090925_shijianding.o` | 1435 | 2026-12-11 09:09:31 | 5c301cf459ab45a5 |
| `duel-lab/shijianding/train/save-snapshots/R215003_20261210-211054_shijianding.o` | 1435 | 2026-12-10 21:11:00 | f27dee295ee6f6cf |
| `duel-lab/shijianding/train/save-snapshots/R215003_20261210-212418_shijianding.o` | 1435 | 2026-12-10 21:24:24 | 36e6ef016be71658 |
| `duel-lab/shijianding/train/save-snapshots/R215003_20261210-230346_shijianding.o` | 1435 | 2026-12-10 23:03:52 | a8c267e110185140 |
| `duel-lab/shijianding/train/save-snapshots/R215003_20261210-235630_shijianding.o` | 1433 | 2026-12-10 23:56:37 | bc8159a40230f816 |
| `duel-lab/shijianding/train/transcripts/R-death1_20261210-210556.txt` | 2060 | 2026-12-10 21:06:00 | d6a641d2521ed6ae |
| `duel-lab/shijianding/train/transcripts/R-death2_20261210-230917.txt` | 2241 | 2026-12-10 23:09:22 | 3fa4451199f2a8ca |
| `duel-lab/shijianding/train/transcripts/R193501_20261210-210602.txt` | 2879 | 2026-12-10 21:06:08 | 3bf2fdf6eec9a998 |
| `duel-lab/shijianding/train/transcripts/R193504_20261210-230928.txt` | 2960 | 2026-12-10 23:09:34 | 540d61aa067a2951 |
| `duel-lab/shijianding/train/transcripts/R215000_20261210-184234.txt` | 3262 | 2026-12-10 18:42:40 | 3f21ff949ffdac10 |
| `duel-lab/shijianding/train/transcripts/R215000_20261210-185119.txt` | 3189 | 2026-12-10 18:51:25 | 9d36c093761b1234 |
| `duel-lab/shijianding/train/transcripts/R215000_20261210-190914.txt` | 3325 | 2026-12-10 19:09:20 | 2281c45a5d1e3e2a |
| `duel-lab/shijianding/train/transcripts/R215000_20261210-195805.txt` | 3201 | 2026-12-10 19:58:11 | 1e5d52380960e7ba |
| `duel-lab/shijianding/train/transcripts/R215000_20261210-205513.txt` | 4212 | 2026-12-10 20:55:20 | e88e324e0003d048 |
| `duel-lab/shijianding/train/transcripts/R215000_20261211-083958.txt` | 3233 | 2026-12-11 08:40:04 | ad22d6aa2b26f178 |
| `duel-lab/shijianding/train/transcripts/R215000_20261211-084054.txt` | 3234 | 2026-12-11 08:41:00 | 11fa16a1b52d6f2c |
| `duel-lab/shijianding/train/transcripts/R215000_20261211-085458.txt` | 3294 | 2026-12-11 08:55:04 | 40ff7494af3ef92d |
| `duel-lab/shijianding/train/transcripts/R215000_20261211-090351.txt` | 3282 | 2026-12-11 09:03:57 | 13897e19044b26fb |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-215335.txt` | 3316 | 2026-12-10 21:53:41 | 594ea85f1281db5f |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-215754.txt` | 3409 | 2026-12-10 21:58:00 | 647ee592f6e5eb2e |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-220344.txt` | 3307 | 2026-12-10 22:03:50 | 61562987da98fdde |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-225713.txt` | 3375 | 2026-12-10 22:57:20 | 4380f0cd0397509a |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-233206.txt` | 3321 | 2026-12-10 23:32:13 | 710e63d2e27664e4 |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-233646.txt` | 3282 | 2026-12-10 23:36:52 | 75baaadf19177449 |
| `duel-lab/shijianding/train/transcripts/R215001_20261210-234213.txt` | 3443 | 2026-12-10 23:42:20 | 3546910fd10233b9 |
| `duel-lab/shijianding/train/transcripts/R215001_20261211-000800.txt` | 3298 | 2026-12-11 00:08:06 | 6459dff2651298b4 |
| `duel-lab/shijianding/train/transcripts/R215001_20261211-084703.txt` | 3277 | 2026-12-11 08:47:09 | 66bd29bb1c3f39bf |
| `duel-lab/shijianding/train/transcripts/R215001_20261211-085358.txt` | 3291 | 2026-12-11 08:54:04 | d73ed217a0dff301 |
| `duel-lab/shijianding/train/transcripts/R215001_20261211-090254.txt` | 3292 | 2026-12-11 09:03:00 | 0cad80e5bbe4244a |
| `duel-lab/shijianding/train/transcripts/R215001_20261211-090801.txt` | 3280 | 2026-12-11 09:08:07 | 061aa1d04132ac15 |
| `duel-lab/shijianding/train/transcripts/R215002_20261210-214041.txt` | 3317 | 2026-12-10 21:40:47 | f017985bb7f4f69a |
| `duel-lab/shijianding/train/transcripts/R215002_20261211-085202.txt` | 3295 | 2026-12-11 08:52:08 | bf3ca512bf479c2a |
| `duel-lab/shijianding/train/transcripts/R215002_20261211-090129.txt` | 3300 | 2026-12-11 09:01:35 | 734c68f07e8e3a8d |
| `duel-lab/shijianding/train/transcripts/R215002_20261211-090703.txt` | 3345 | 2026-12-11 09:07:09 | 885001df4d8dadff |
| `duel-lab/shijianding/train/transcripts/R215002_20261211-090925.txt` | 3408 | 2026-12-11 09:09:31 | 95d8639d2c2c4d42 |
| `duel-lab/shijianding/train/transcripts/R215003_20261210-211054.txt` | 3312 | 2026-12-10 21:11:00 | f2e23405c7b9faff |
| `duel-lab/shijianding/train/transcripts/R215003_20261210-212418.txt` | 3315 | 2026-12-10 21:24:24 | bf404435a49134a3 |
| `duel-lab/shijianding/train/transcripts/R215003_20261210-230346.txt` | 3403 | 2026-12-10 23:03:52 | c993445f3b874674 |
| `duel-lab/shijianding/train/transcripts/R215003_20261210-235630.txt` | 3404 | 2026-12-10 23:56:37 | afad05b0e6938f43 |
| `duel-lab/shijianji/D-胜利.txt` | 214 | 2026-12-11 09:25:35 | 8a3e043d87c82847 |
| `duel-lab/shijianji/D-阵亡-第01场.txt` | 404 | 2026-12-11 09:26:39 | 8e8760785b7453cb |
| `duel-lab/shijianji/D-阵亡-第02场.txt` | 101 | 2026-12-11 09:18:23 | c6a7af4062f4c447 |
| `duel-lab/shijianji/R-实验室.txt` | 242884 | 2026-12-11 09:27:15 | 3a7d97739c7a1269 |
| `duel-lab/shijianji/duel/bout_001_20261210-203747.txt` | 954 | 2026-12-10 20:37:47 | 287e9ee870a16873 |
| `duel-lab/shijianji/duel/bout_001_20261210-204925.txt` | 855 | 2026-12-10 20:49:25 | 417fb115123c3e42 |
| `duel-lab/shijianji/duel/bout_001_20261210-205216.txt` | 863 | 2026-12-10 20:52:16 | e83c4d92f27f39e1 |
| `duel-lab/shijianji/duel/bout_001_20261210-211636.txt` | 954 | 2026-12-10 21:16:36 | 8a1def568ca78564 |
| `duel-lab/shijianji/duel/bout_001_20261210-215257.txt` | 1218 | 2026-12-10 21:52:57 | de55b7eb20821bb6 |
| `duel-lab/shijianji/duel/bout_001_20261210-225141.txt` | 1981 | 2026-12-10 22:51:41 | 2bb89f0fcdf67fe7 |
| `duel-lab/shijianji/duel/bout_001_20261210-230055.txt` | 641 | 2026-12-10 23:00:55 | b7a78413adba8885 |
| `duel-lab/shijianji/duel/bout_001_20261210-230702.txt` | 1442 | 2026-12-10 23:07:02 | d4223ea8b52cadfc |
| `duel-lab/shijianji/duel/bout_001_20261210-231443.txt` | 1578 | 2026-12-10 23:14:43 | 40cc212ea3d22b79 |
| `duel-lab/shijianji/duel/bout_001_20261210-232329.txt` | 1678 | 2026-12-10 23:23:29 | 48933e7fb95827ed |
| `duel-lab/shijianji/duel/bout_001_20261210-233733.txt` | 827 | 2026-12-10 23:37:33 | 8bf39c51694cbbc7 |
| `duel-lab/shijianji/duel/bout_001_20261210-234705.txt` | 596 | 2026-12-10 23:47:05 | 7564d4a81898b03d |
| `duel-lab/shijianji/duel/bout_001_20261210-235530.txt` | 748 | 2026-12-10 23:55:30 | 941af018b7b687ff |
| `duel-lab/shijianji/duel/bout_001_20261211-090947.txt` | 641 | 2026-12-11 09:09:47 | 770e72baecc61cba |
| `duel-lab/shijianji/duel/bout_001_20261211-091155.txt` | 623 | 2026-12-11 09:11:55 | a78b98e710a213a0 |
| `duel-lab/shijianji/duel/bout_001_20261211-091434.txt` | 1057 | 2026-12-11 09:14:34 | 07edce9a33918d5a |
| `duel-lab/shijianji/duel/bout_001_20261211-092211.txt` | 775 | 2026-12-11 09:22:11 | c4154d56e9016e24 |
| `duel-lab/shijianji/duel/bout_001_20261211-092423.txt` | 949 | 2026-12-11 09:24:23 | a3d8c00d07280b34 |
| `duel-lab/shijianji/duel/bout_001_20261211-092528.txt` | 617 | 2026-12-11 09:25:28 | 1246b07f8d6e3e28 |
| `duel-lab/shijianji/duel/bout_001_20261211-092639.txt` | 995 | 2026-12-11 09:26:39 | 9f3a253cbd27e763 |
| `duel-lab/shijianji/duel/bout_002_20261210-203857.txt` | 847 | 2026-12-10 20:38:57 | efa1e113e6662971 |
| `duel-lab/shijianji/duel/bout_002_20261210-205002.txt` | 1079 | 2026-12-10 20:50:02 | 623434334420f36e |
| `duel-lab/shijianji/duel/bout_002_20261210-212007.txt` | 807 | 2026-12-10 21:20:07 | 4b290a43878807a4 |
| `duel-lab/shijianji/duel/bout_002_20261210-230435.txt` | 944 | 2026-12-10 23:04:35 | e941bb04c5c03472 |
| `duel-lab/shijianji/duel/bout_002_20261210-231343.txt` | 1007 | 2026-12-10 23:13:43 | f1e6fabbb02da2a0 |
| `duel-lab/shijianji/duel/bout_002_20261210-231543.txt` | 809 | 2026-12-10 23:15:43 | 8df0a169314391b4 |
| `duel-lab/shijianji/duel/bout_002_20261210-232427.txt` | 1104 | 2026-12-10 23:24:27 | 852bf62cecc0edd7 |
| `duel-lab/shijianji/duel/bout_002_20261210-234732.txt` | 775 | 2026-12-10 23:47:32 | 8d94cc7e12046911 |
| `duel-lab/shijianji/duel/bout_002_20261211-000302.txt` | 572 | 2026-12-11 00:03:02 | 6bb5d0f79dab5394 |
| `duel-lab/shijianji/duel/bout_002_20261211-091021.txt` | 813 | 2026-12-11 09:10:21 | fbed8bb13001a679 |
| `duel-lab/shijianji/duel/bout_002_20261211-091221.txt` | 888 | 2026-12-11 09:12:21 | 96425a11b408c196 |
| `duel-lab/shijianji/duel/bout_002_20261211-091823.txt` | 1319 | 2026-12-11 09:18:23 | 44e04c92e5c11249 |
| `duel-lab/shijianji/duel/bout_002_20261211-092237.txt` | 793 | 2026-12-11 09:22:37 | 31c0b618706a56a2 |
| `duel-lab/shijianji/duel/bout_003_20261210-205034.txt` | 1736 | 2026-12-10 20:50:34 | ba04119d17cfce53 |
| `duel-lab/shijianji/duel/bout_003_20261210-213121.txt` | 2662 | 2026-12-10 21:31:21 | 15e27e332b6b8d8a |
| `duel-lab/shijianji/duel/bout_003_20261210-230604.txt` | 539 | 2026-12-10 23:06:04 | dc4a48f5a194d9e5 |
| `duel-lab/shijianji/duel/bout_003_20261210-231642.txt` | 1019 | 2026-12-10 23:16:42 | 5e0019e66af8ca69 |
| `duel-lab/shijianji/duel/bout_003_20261210-232452.txt` | 1153 | 2026-12-10 23:24:52 | 516632d8aed264ce |
| `duel-lab/shijianji/duel/bout_003_20261210-235012.txt` | 1062 | 2026-12-10 23:50:12 | 40ce65d5f856d02b |
| `duel-lab/shijianji/duel/bout_003_20261211-091047.txt` | 877 | 2026-12-11 09:10:47 | f6024be6a330b27d |
| `duel-lab/shijianji/duel/bout_003_20261211-091259.txt` | 1196 | 2026-12-11 09:12:59 | b3fe84dbd496fef3 |
| `duel-lab/shijianji/duel/bout_003_20261211-092302.txt` | 614 | 2026-12-11 09:23:02 | 9e82383a910c653c |
| `duel-lab/shijianji/duel/milestones.log` | 468 | 2026-12-11 09:26:32 | dd5981f9e5aa8bf7 |
| `duel-lab/shijianji/duel/save-snapshots/D-win_20261211-092423_shijianji.o` | 1457 | 2026-12-11 09:24:30 | b71e48502fe03be3 |
| `duel-lab/shijianji/duel/save-snapshots/D-win_20261211-092529_shijianji.o` | 1457 | 2026-12-11 09:25:35 | 95e69d9261bd68e5 |
| `duel-lab/shijianji/duel/save-snapshots/D215000_20261211-092416_shijianji.o` | 1457 | 2026-12-11 09:24:22 | 0ebbd586adeeec23 |
| `duel-lab/shijianji/duel/save-snapshots/D215000_20261211-092521_shijianji.o` | 1457 | 2026-12-11 09:25:27 | f95ea1835d6c2009 |
| `duel-lab/shijianji/duel/save-snapshots/D215000_20261211-092626_shijianji.o` | 1457 | 2026-12-11 09:26:32 | 517f66b77a8043ae |
| `duel-lab/shijianji/duel/transcripts/D-win_20261211-092423.txt` | 3780 | 2026-12-11 09:24:30 | e3155d31ce577213 |
| `duel-lab/shijianji/duel/transcripts/D-win_20261211-092529.txt` | 3777 | 2026-12-11 09:25:35 | d7163e446f0e4956 |
| `duel-lab/shijianji/duel/transcripts/D215000_20261211-092416.txt` | 3435 | 2026-12-11 09:24:22 | fb1ac7bada5d7033 |
| `duel-lab/shijianji/duel/transcripts/D215000_20261211-092521.txt` | 3438 | 2026-12-11 09:25:27 | 4fa802c5e8a80019 |
| `duel-lab/shijianji/duel/transcripts/D215000_20261211-092626.txt` | 3438 | 2026-12-11 09:26:32 | d313a2771cd43799 |
| `duel-lab/shijianji/train/milestones.log` | 2463 | 2026-12-11 09:27:14 | 3c653aaad7ded6cb |
| `duel-lab/shijianji/train/save-snapshots/R-death1_20261210-225203_shijianji.o` | 1306 | 2026-12-10 22:52:07 | 8cb8bcd8cb82b75b |
| `duel-lab/shijianji/train/save-snapshots/R-death2_20261211-091322_shijianji.o` | 1343 | 2026-12-11 09:13:26 | cae28690aab5b546 |
| `duel-lab/shijianji/train/save-snapshots/R-death3_20261211-091456_shijianji.o` | 1343 | 2026-12-11 09:15:01 | 8253062075a5f289 |
| `duel-lab/shijianji/train/save-snapshots/R-death4_20261211-091846_shijianji.o` | 1340 | 2026-12-11 09:18:50 | 44fec69d60de502a |
| `duel-lab/shijianji/train/save-snapshots/R-death5_20261211-092701_shijianji.o` | 1351 | 2026-12-11 09:27:05 | 871d9809c91b997f |
| `duel-lab/shijianji/train/save-snapshots/R174152_20261211-092113_shijianji.o` | 1344 | 2026-12-11 09:21:18 | d6340c9c27f697d8 |
| `duel-lab/shijianji/train/save-snapshots/R193501_20261211-092708_shijianji.o` | 1352 | 2026-12-11 09:27:14 | 8881f26914148ec6 |
| `duel-lab/shijianji/train/save-snapshots/R193502_20261210-225209_shijianji.o` | 1307 | 2026-12-10 22:52:16 | 4c5120ac25bf42b5 |
| `duel-lab/shijianji/train/save-snapshots/R193503_20261211-091333_shijianji.o` | 1345 | 2026-12-11 09:13:39 | 39655cdaad47b273 |
| `duel-lab/shijianji/train/save-snapshots/R215000_20261210-191639_shijianji.o` | 1432 | 2026-12-10 19:16:45 | 05ae09ffefee2a51 |
| `duel-lab/shijianji/train/save-snapshots/R215000_20261210-195805_shijianji.o` | 1432 | 2026-12-10 19:58:11 | fdae175eacd63705 |
| `duel-lab/shijianji/train/save-snapshots/R215000_20261210-204616_shijianji.o` | 1433 | 2026-12-10 20:46:22 | 4e4d9a7242931cb7 |
| `duel-lab/shijianji/train/save-snapshots/R215000_20261210-213225_shijianji.o` | 1434 | 2026-12-10 21:32:31 | e4f1d51dc40f8c56 |
| `duel-lab/shijianji/train/save-snapshots/R215000_20261210-231353_shijianji.o` | 1432 | 2026-12-10 23:14:00 | a0c5dc29fb6803d1 |
| `duel-lab/shijianji/train/save-snapshots/R215000_20261211-090819_shijianji.o` | 1413 | 2026-12-11 09:08:26 | c61ee13c19cdd6ca |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261210-204426_shijianji.o` | 1411 | 2026-12-10 20:44:32 | 60cbfe8727843b0e |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261210-205513_shijianji.o` | 1432 | 2026-12-10 20:55:19 | d1a2139a9ca2eea4 |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261210-220314_shijianji.o` | 1412 | 2026-12-10 22:03:20 | eed2366bd098e178 |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261210-233743_shijianji.o` | 1433 | 2026-12-10 23:37:49 | f51f82285412d642 |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261211-000801_shijianji.o` | 1433 | 2026-12-11 00:08:08 | b5a01fbc5965632d |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261211-092439_shijianji.o` | 1458 | 2026-12-11 09:24:45 | 5413b87b7c947cad |
| `duel-lab/shijianji/train/save-snapshots/R215001_20261211-092544_shijianji.o` | 1458 | 2026-12-11 09:25:50 | ccf85fab0ba987fe |
| `duel-lab/shijianji/train/save-snapshots/R215002_20261210-230614_shijianji.o` | 1432 | 2026-12-10 23:06:21 | a2795523f7f605eb |
| `duel-lab/shijianji/train/save-snapshots/R215002_20261210-231652_shijianji.o` | 1433 | 2026-12-10 23:16:59 | 19c3854a086b9f94 |
| `duel-lab/shijianji/train/save-snapshots/R215002_20261210-232502_shijianji.o` | 1433 | 2026-12-10 23:25:09 | d0427b0d4462cd69 |
| `duel-lab/shijianji/train/save-snapshots/R215002_20261211-091057_shijianji.o` | 1451 | 2026-12-11 09:11:03 | 4aa0193f8d294e92 |
| `duel-lab/shijianji/train/save-snapshots/R215002_20261211-092312_shijianji.o` | 1451 | 2026-12-11 09:23:18 | cb910199ea411e27 |
| `duel-lab/shijianji/train/save-snapshots/R215003_20261210-235022_shijianji.o` | 1432 | 2026-12-10 23:50:28 | 4559649ef8c634c9 |
| `duel-lab/shijianji/train/save-snapshots/R215004_20261210-213412_shijianji.o` | 1408 | 2026-12-10 21:34:18 | f31243f9a0ba5473 |
| `duel-lab/shijianji/train/save-snapshots/R215005_20261210-205043_shijianji.o` | 1433 | 2026-12-10 20:50:49 | 0a6d48e440e12dcd |
| `duel-lab/shijianji/train/transcripts/R-death1_20261210-225203.txt` | 2169 | 2026-12-10 22:52:07 | 78fe02cc61f29f0f |
| `duel-lab/shijianji/train/transcripts/R-death2_20261211-091322.txt` | 2056 | 2026-12-11 09:13:26 | 11cc0b7f64d1dda9 |
| `duel-lab/shijianji/train/transcripts/R-death3_20261211-091456.txt` | 2059 | 2026-12-11 09:15:01 | d3ae16f48b72a1d1 |
| `duel-lab/shijianji/train/transcripts/R-death4_20261211-091846.txt` | 2056 | 2026-12-11 09:18:50 | 0e52835346b5d78a |
| `duel-lab/shijianji/train/transcripts/R-death5_20261211-092701.txt` | 2057 | 2026-12-11 09:27:05 | e6b2af664b5c2e6a |
| `duel-lab/shijianji/train/transcripts/R174152_20261211-092113.txt` | 3044 | 2026-12-11 09:21:18 | 13f18b65d8a7ef40 |
| `duel-lab/shijianji/train/transcripts/R193501_20261211-092708.txt` | 3027 | 2026-12-11 09:27:14 | 9a8bbbb56fb774f3 |
| `duel-lab/shijianji/train/transcripts/R193502_20261210-225209.txt` | 3049 | 2026-12-10 22:52:16 | a72538611945fdbf |
| `duel-lab/shijianji/train/transcripts/R193503_20261211-091333.txt` | 3046 | 2026-12-11 09:13:39 | 72bf3d2fb3766a5e |
| `duel-lab/shijianji/train/transcripts/R215000_20261210-191639.txt` | 3175 | 2026-12-10 19:16:45 | 4b8ea5a4b2297106 |
| `duel-lab/shijianji/train/transcripts/R215000_20261210-195805.txt` | 3175 | 2026-12-10 19:58:11 | 90911a8c97c40852 |
| `duel-lab/shijianji/train/transcripts/R215000_20261210-204616.txt` | 3321 | 2026-12-10 20:46:22 | dfc5cab0fbdf2243 |
| `duel-lab/shijianji/train/transcripts/R215000_20261210-213225.txt` | 1208 | 2026-12-10 21:32:31 | da97af3a15fec107 |
| `duel-lab/shijianji/train/transcripts/R215000_20261210-231353.txt` | 3390 | 2026-12-10 23:14:00 | 178b4a563b818ca7 |
| `duel-lab/shijianji/train/transcripts/R215000_20261211-090819.txt` | 3390 | 2026-12-11 09:08:26 | 57235f8b9212e7d3 |
| `duel-lab/shijianji/train/transcripts/R215001_20261210-204426.txt` | 3287 | 2026-12-10 20:44:32 | 321dac30d83a8a09 |
| `duel-lab/shijianji/train/transcripts/R215001_20261210-205513.txt` | 3254 | 2026-12-10 20:55:19 | 0c30df4bf7c22501 |
| `duel-lab/shijianji/train/transcripts/R215001_20261210-220314.txt` | 3225 | 2026-12-10 22:03:20 | 22231633dedca9a1 |
| `duel-lab/shijianji/train/transcripts/R215001_20261210-233743.txt` | 3396 | 2026-12-10 23:37:49 | 1a81d7e41d2cf165 |
| `duel-lab/shijianji/train/transcripts/R215001_20261211-000801.txt` | 3971 | 2026-12-11 00:08:08 | e17d38c5af545a85 |
| `duel-lab/shijianji/train/transcripts/R215001_20261211-092439.txt` | 3456 | 2026-12-11 09:24:45 | 2774ecbae9e428f4 |
| `duel-lab/shijianji/train/transcripts/R215001_20261211-092544.txt` | 3459 | 2026-12-11 09:25:50 | 58d7ebbc75e34765 |
| `duel-lab/shijianji/train/transcripts/R215002_20261210-230614.txt` | 3396 | 2026-12-10 23:06:21 | 7eeedfae0e478995 |
| `duel-lab/shijianji/train/transcripts/R215002_20261210-231652.txt` | 3393 | 2026-12-10 23:16:59 | 884193b757759ae5 |
| `duel-lab/shijianji/train/transcripts/R215002_20261210-232502.txt` | 3366 | 2026-12-10 23:25:09 | a866a0a1468c8144 |
| `duel-lab/shijianji/train/transcripts/R215002_20261211-091057.txt` | 3287 | 2026-12-11 09:11:03 | a08f73f5caff45aa |
| `duel-lab/shijianji/train/transcripts/R215002_20261211-092312.txt` | 3386 | 2026-12-11 09:23:18 | fb71051f2eec29c7 |
| `duel-lab/shijianji/train/transcripts/R215003_20261210-235022.txt` | 3395 | 2026-12-10 23:50:28 | 230f87b1fd2de7dc |
| `duel-lab/shijianji/train/transcripts/R215004_20261210-213412.txt` | 3237 | 2026-12-10 21:34:18 | e1b10ea5f2eb0eb1 |
| `duel-lab/shijianji/train/transcripts/R215005_20261210-205043.txt` | 3252 | 2026-12-10 20:50:49 | dfdcf0e625b8fdb2 |
| `duel-lab/shijianwu/D-阵亡-第01场.txt` | 303 | 2026-12-10 23:40:40 | a9aa05a8f05e8fec |
| `duel-lab/shijianwu/R-实验室.txt` | 240157 | 2026-12-11 09:31:36 | 43054a6f7959d387 |
| `duel-lab/shijianwu/duel/bout_001_20261210-195049.txt` | 1732 | 2026-12-10 19:50:49 | a2128012bc00e3f9 |
| `duel-lab/shijianwu/duel/bout_001_20261210-204009.txt` | 824 | 2026-12-10 20:40:09 | 23580a03c52d6407 |
| `duel-lab/shijianwu/duel/bout_001_20261210-204411.txt` | 611 | 2026-12-10 20:44:11 | 65f7784d48c9a91b |
| `duel-lab/shijianwu/duel/bout_001_20261210-204646.txt` | 1082 | 2026-12-10 20:46:46 | 8fc34a8bed60746d |
| `duel-lab/shijianwu/duel/bout_001_20261210-210720.txt` | 776 | 2026-12-10 21:07:20 | c4abde878d9b95a4 |
| `duel-lab/shijianwu/duel/bout_001_20261210-210910.txt` | 1075 | 2026-12-10 21:09:10 | e36e0115b968d791 |
| `duel-lab/shijianwu/duel/bout_001_20261210-212233.txt` | 2372 | 2026-12-10 21:22:33 | 756418b40026ffa8 |
| `duel-lab/shijianwu/duel/bout_001_20261210-213046.txt` | 974 | 2026-12-10 21:30:46 | 4966f9e3e1e4189d |
| `duel-lab/shijianwu/duel/bout_001_20261210-215818.txt` | 590 | 2026-12-10 21:58:18 | f1b69471bf72d003 |
| `duel-lab/shijianwu/duel/bout_001_20261210-225746.txt` | 1408 | 2026-12-10 22:57:46 | fa0405a3acb5f962 |
| `duel-lab/shijianwu/duel/bout_001_20261210-231839.txt` | 638 | 2026-12-10 23:18:39 | 55b186739dd21b32 |
| `duel-lab/shijianwu/duel/bout_001_20261210-233358.txt` | 572 | 2026-12-10 23:33:58 | 905e88e07bd403d4 |
| `duel-lab/shijianwu/duel/bout_001_20261210-233840.txt` | 781 | 2026-12-10 23:38:40 | 01124bbfc5ca2c96 |
| `duel-lab/shijianwu/duel/bout_001_20261210-234040.txt` | 1867 | 2026-12-10 23:40:40 | 3e2b483fc62046e1 |
| `duel-lab/shijianwu/duel/bout_001_20261210-234347.txt` | 1580 | 2026-12-10 23:43:47 | d0afa1649aa88b31 |
| `duel-lab/shijianwu/duel/bout_001_20261210-235046.txt` | 1100 | 2026-12-10 23:50:46 | 3c5663f900ccd2ba |
| `duel-lab/shijianwu/duel/bout_001_20261210-235655.txt` | 865 | 2026-12-10 23:56:55 | 9d12a9d31153c042 |
| `duel-lab/shijianwu/duel/bout_002_20261210-204232.txt` | 1181 | 2026-12-10 20:42:32 | 51e2a5d5798c0cc2 |
| `duel-lab/shijianwu/duel/bout_002_20261210-204441.txt` | 1006 | 2026-12-10 20:44:41 | ce6aa284a374801c |
| `duel-lab/shijianwu/duel/bout_002_20261210-210942.txt` | 1092 | 2026-12-10 21:09:42 | 71f35ef1c3ee03d5 |
| `duel-lab/shijianwu/duel/bout_002_20261210-212448.txt` | 754 | 2026-12-10 21:24:48 | 34f47bde99c3466a |
| `duel-lab/shijianwu/duel/bout_002_20261210-214547.txt` | 1084 | 2026-12-10 21:45:47 | 557c73814858358f |
| `duel-lab/shijianwu/duel/bout_002_20261210-220014.txt` | 815 | 2026-12-10 22:00:14 | 5e06030f05debafa |
| `duel-lab/shijianwu/duel/bout_002_20261210-230310.txt` | 897 | 2026-12-10 23:03:10 | 70d9f24c3df2c259 |
| `duel-lab/shijianwu/duel/bout_002_20261210-231903.txt` | 852 | 2026-12-10 23:19:03 | 13152adad36e2e1c |
| `duel-lab/shijianwu/duel/bout_002_20261210-233427.txt` | 1081 | 2026-12-10 23:34:27 | 2049cb3e06dfe059 |
| `duel-lab/shijianwu/duel/bout_002_20261210-234551.txt` | 629 | 2026-12-10 23:45:51 | c956646d10b160de |
| `duel-lab/shijianwu/duel/bout_002_20261210-235112.txt` | 706 | 2026-12-10 23:51:12 | 4ef2440bd657f83a |
| `duel-lab/shijianwu/duel/bout_002_20261211-000204.txt` | 1003 | 2026-12-11 00:02:04 | 73cccd1152bd3938 |
| `duel-lab/shijianwu/duel/bout_003_20261210-204303.txt` | 799 | 2026-12-10 20:43:03 | 7186be1fd7780d52 |
| `duel-lab/shijianwu/duel/bout_003_20261210-204517.txt` | 1259 | 2026-12-10 20:45:17 | 4eaa13d5227ca4c4 |
| `duel-lab/shijianwu/duel/bout_003_20261210-211118.txt` | 1769 | 2026-12-10 21:11:18 | 375c7ac1125ec0e3 |
| `duel-lab/shijianwu/duel/bout_003_20261210-220205.txt` | 1280 | 2026-12-10 22:02:05 | 682e7daba78037a8 |
| `duel-lab/shijianwu/duel/bout_003_20261210-230952.txt` | 995 | 2026-12-10 23:09:52 | ad2866c1d09081f1 |
| `duel-lab/shijianwu/duel/bout_003_20261210-232644.txt` | 1697 | 2026-12-10 23:26:44 | 0d94df76ebd7ac44 |
| `duel-lab/shijianwu/duel/bout_003_20261210-234947.txt` | 1238 | 2026-12-10 23:49:47 | 67414941ced231bf |
| `duel-lab/shijianwu/duel/bout_003_20261210-235432.txt` | 1140 | 2026-12-10 23:54:32 | fd55cc70e50a62fe |
| `duel-lab/shijianwu/duel/bout_003_20261211-000757.txt` | 995 | 2026-12-11 00:07:57 | 0f05cbe448d81b8b |
| `duel-lab/shijianwu/train/milestones.log` | 1904 | 2026-12-11 09:31:34 | e1abd62d9d994a44 |
| `duel-lab/shijianwu/train/save-snapshots/R-death1_20261210-215132_shijianwu.o` | 1320 | 2026-12-10 21:51:37 | 1dcc742958abbf74 |
| `duel-lab/shijianwu/train/save-snapshots/R-death2_20261210-233449_shijianwu.o` | 1325 | 2026-12-10 23:34:54 | afadc3da23bf56f6 |
| `duel-lab/shijianwu/train/save-snapshots/R-death3_20261210-234102_shijianwu.o` | 1325 | 2026-12-10 23:41:07 | eba4b0f2ca7f8aea |
| `duel-lab/shijianwu/train/save-snapshots/R193501_20261210-215139_shijianwu.o` | 1321 | 2026-12-10 21:51:45 | 6c4e42ef941c72f3 |
| `duel-lab/shijianwu/train/save-snapshots/R193502_20261210-233500_shijianwu.o` | 1327 | 2026-12-10 23:35:07 | 9f071dd5d1925d8b |
| `duel-lab/shijianwu/train/save-snapshots/R193503_20261210-234122_shijianwu.o` | 1327 | 2026-12-10 23:41:28 | d2f49172601c11cb |
| `duel-lab/shijianwu/train/save-snapshots/R215000_20261210-191640_shijianwu.o` | 1432 | 2026-12-10 19:16:46 | ad054a4f27c145d6 |
| `duel-lab/shijianwu/train/save-snapshots/R215000_20261210-204313_shijianwu.o` | 1411 | 2026-12-10 20:43:19 | 32840bf6c8dc9232 |
| `duel-lab/shijianwu/train/save-snapshots/R215000_20261210-220314_shijianwu.o` | 1433 | 2026-12-10 22:03:20 | 2197724bd3a7c3b7 |
| `duel-lab/shijianwu/train/save-snapshots/R215000_20261211-093128_shijianwu.o` | 1430 | 2026-12-11 09:31:34 | d244347a49b48335 |
| `duel-lab/shijianwu/train/save-snapshots/R215001_20261210-210729_shijianwu.o` | 1431 | 2026-12-10 21:07:35 | 58eaca304e58f569 |
| `duel-lab/shijianwu/train/save-snapshots/R215001_20261210-220214_shijianwu.o` | 1412 | 2026-12-10 22:02:21 | 488da23527928f5b |
| `duel-lab/shijianwu/train/save-snapshots/R215001_20261210-231002_shijianwu.o` | 1411 | 2026-12-10 23:10:08 | a37da21a9d66c22b |
| `duel-lab/shijianwu/train/save-snapshots/R215001_20261210-233946_shijianwu.o` | 1429 | 2026-12-10 23:39:52 | a92b17b6dcd6e309 |
| `duel-lab/shijianwu/train/save-snapshots/R215002_20261210-195808_shijianwu.o` | 1410 | 2026-12-10 19:58:14 | e0cbf597844ddbdc |
| `duel-lab/shijianwu/train/save-snapshots/R215002_20261210-204527_shijianwu.o` | 1433 | 2026-12-10 20:45:33 | f5f31a1139a3ab94 |
| `duel-lab/shijianwu/train/save-snapshots/R215002_20261210-205512_shijianwu.o` | 1432 | 2026-12-10 20:55:18 | 1f03a4994b94b1b4 |
| `duel-lab/shijianwu/train/save-snapshots/R215003_20261210-212550_shijianwu.o` | 1414 | 2026-12-10 21:25:56 | 041671d9cd001268 |
| `duel-lab/shijianwu/train/save-snapshots/R215003_20261210-232654_shijianwu.o` | 1432 | 2026-12-10 23:27:00 | f71d065e16dc07de |
| `duel-lab/shijianwu/train/save-snapshots/R215003_20261210-234957_shijianwu.o` | 1433 | 2026-12-10 23:50:04 | 34a66915c860e5a9 |
| `duel-lab/shijianwu/train/save-snapshots/R215003_20261210-235442_shijianwu.o` | 1433 | 2026-12-10 23:54:49 | e920ce0055d6dc74 |
| `duel-lab/shijianwu/train/save-snapshots/R215003_20261211-000807_shijianwu.o` | 1431 | 2026-12-11 00:08:14 | 6379ddb69a8eb24e |
| `duel-lab/shijianwu/train/save-snapshots/R215005_20261210-211128_shijianwu.o` | 1431 | 2026-12-10 21:11:34 | fcb5f73b67d2e13a |
| `duel-lab/shijianwu/train/transcripts/R-death1_20261210-215132.txt` | 2052 | 2026-12-10 21:51:37 | cab08126e391a18d |
| `duel-lab/shijianwu/train/transcripts/R-death2_20261210-233449.txt` | 2237 | 2026-12-10 23:34:54 | 353538fe6aa46976 |
| `duel-lab/shijianwu/train/transcripts/R-death3_20261210-234102.txt` | 2234 | 2026-12-10 23:41:07 | 88e9bf8fa7b84c29 |
| `duel-lab/shijianwu/train/transcripts/R193501_20261210-215139.txt` | 2846 | 2026-12-10 21:51:45 | 654a2c98bce2d844 |
| `duel-lab/shijianwu/train/transcripts/R193502_20261210-233500.txt` | 3031 | 2026-12-10 23:35:07 | 5167ead549c49afb |
| `duel-lab/shijianwu/train/transcripts/R193503_20261210-234122.txt` | 2983 | 2026-12-10 23:41:28 | 79ad66e8ad8c8cfc |
| `duel-lab/shijianwu/train/transcripts/R215000_20261210-191640.txt` | 3178 | 2026-12-10 19:16:46 | ff6b5daf4c5227b5 |
| `duel-lab/shijianwu/train/transcripts/R215000_20261210-204313.txt` | 3232 | 2026-12-10 20:43:19 | b67067e6ec26d400 |
| `duel-lab/shijianwu/train/transcripts/R215000_20261210-220314.txt` | 3237 | 2026-12-10 22:03:20 | baa510d68bc60ac2 |
| `duel-lab/shijianwu/train/transcripts/R215000_20261211-093128.txt` | 3286 | 2026-12-11 09:31:34 | 50b0339485a89f2b |
| `duel-lab/shijianwu/train/transcripts/R215001_20261210-210729.txt` | 3249 | 2026-12-10 21:07:35 | ad6b0f123a4a8e63 |
| `duel-lab/shijianwu/train/transcripts/R215001_20261210-220214.txt` | 3378 | 2026-12-10 22:02:21 | 912dae8aeea52808 |
| `duel-lab/shijianwu/train/transcripts/R215001_20261210-231002.txt` | 3371 | 2026-12-10 23:10:09 | 2a1c433f1e935965 |
| `duel-lab/shijianwu/train/transcripts/R215001_20261210-233946.txt` | 3311 | 2026-12-10 23:39:52 | a9f28bc7fbf3a392 |
| `duel-lab/shijianwu/train/transcripts/R215002_20261210-195808.txt` | 5318 | 2026-12-10 19:58:14 | ecde120927316ba4 |
| `duel-lab/shijianwu/train/transcripts/R215002_20261210-204527.txt` | 3261 | 2026-12-10 20:45:33 | b528a229d793b06a |
| `duel-lab/shijianwu/train/transcripts/R215002_20261210-205512.txt` | 3248 | 2026-12-10 20:55:18 | f32c9aed6ff15f14 |
| `duel-lab/shijianwu/train/transcripts/R215003_20261210-212550.txt` | 3284 | 2026-12-10 21:25:56 | deaa9ea83c400c62 |
| `duel-lab/shijianwu/train/transcripts/R215003_20261210-232654.txt` | 3341 | 2026-12-10 23:27:00 | 226d76953d1857c5 |
| `duel-lab/shijianwu/train/transcripts/R215003_20261210-234957.txt` | 3343 | 2026-12-10 23:50:04 | cace0570e2dbcc30 |
| `duel-lab/shijianwu/train/transcripts/R215003_20261210-235442.txt` | 3396 | 2026-12-10 23:54:49 | c8f465549c77726a |
| `duel-lab/shijianwu/train/transcripts/R215003_20261211-000807.txt` | 4202 | 2026-12-11 00:08:14 | 52f9034c7bd8c46d |
| `duel-lab/shijianwu/train/transcripts/R215005_20261210-211128.txt` | 3262 | 2026-12-10 21:11:34 | 74d1040b5f9a1fe4 |
| `duel-lab/shijianyi/D-胜利.txt` | 107 | 2026-12-10 22:11:23 | 8a0182703dba45f7 |
| `duel-lab/shijianyi/D-阵亡-第01场.txt` | 101 | 2026-12-10 23:25:55 | 1ca8d6e9d85c6736 |
| `duel-lab/shijianyi/R-实验室.txt` | 103102 | 2026-12-11 00:08:14 | aacef5b7b83360ec |
| `duel-lab/shijianyi/duel/bout_001_20261210-184648.txt` | 1185 | 2026-12-10 18:46:48 | d3e8c5fe4cb017a8 |
| `duel-lab/shijianyi/duel/bout_001_20261210-190833.txt` | 1247 | 2026-12-10 19:08:33 | 8ad22ad623903e8c |
| `duel-lab/shijianyi/duel/bout_001_20261210-194914.txt` | 1780 | 2026-12-10 19:49:14 | 88f6c49ecd70bb5f |
| `duel-lab/shijianyi/duel/bout_001_20261210-201535.txt` | 1643 | 2026-12-10 20:15:35 | 16f13ef2f37e2442 |
| `duel-lab/shijianyi/duel/bout_001_20261210-201744.txt` | 1532 | 2026-12-10 20:17:44 | 622dfc2e53ce0087 |
| `duel-lab/shijianyi/duel/bout_001_20261210-202016.txt` | 1487 | 2026-12-10 20:20:16 | 64f6bc01c67b64b5 |
| `duel-lab/shijianyi/duel/bout_001_20261210-203327.txt` | 935 | 2026-12-10 20:33:27 | 2f216ac2312cd242 |
| `duel-lab/shijianyi/duel/bout_001_20261210-203826.txt` | 1019 | 2026-12-10 20:38:26 | 49db8f0d60781d56 |
| `duel-lab/shijianyi/duel/bout_001_20261210-210209.txt` | 856 | 2026-12-10 21:02:09 | d7c9e3bc2f78cc11 |
| `duel-lab/shijianyi/duel/bout_001_20261210-211156.txt` | 905 | 2026-12-10 21:11:56 | a24e80da279047c2 |
| `duel-lab/shijianyi/duel/bout_001_20261210-211517.txt` | 809 | 2026-12-10 21:15:17 | c5ed7be3b8f27a1e |
| `duel-lab/shijianyi/duel/bout_001_20261210-212715.txt` | 830 | 2026-12-10 21:27:15 | c2ded20155c9bf50 |
| `duel-lab/shijianyi/duel/bout_001_20261210-220047.txt` | 803 | 2026-12-10 22:00:47 | e28b2048c87db88a |
| `duel-lab/shijianyi/duel/bout_001_20261210-220239.txt` | 1119 | 2026-12-10 22:02:39 | a0416cf0ba03ae68 |
| `duel-lab/shijianyi/duel/bout_001_20261210-221116.txt` | 641 | 2026-12-10 22:11:16 | 41a54d98154a0a85 |
| `duel-lab/shijianyi/duel/bout_001_20261210-230023.txt` | 861 | 2026-12-10 23:00:23 | 0854c5149aace161 |
| `duel-lab/shijianyi/duel/bout_001_20261210-231517.txt` | 826 | 2026-12-10 23:15:17 | a98638b76ce34184 |
| `duel-lab/shijianyi/duel/bout_001_20261210-232129.txt` | 812 | 2026-12-10 23:21:29 | 8a14531027b04ab4 |
| `duel-lab/shijianyi/duel/bout_001_20261210-232401.txt` | 992 | 2026-12-10 23:24:01 | b25101fb00ecb6a0 |
| `duel-lab/shijianyi/duel/bout_001_20261210-234002.txt` | 735 | 2026-12-10 23:40:02 | 0588bbe446a4fe5c |
| `duel-lab/shijianyi/duel/bout_001_20261210-234312.txt` | 620 | 2026-12-10 23:43:12 | b64e36e5b7504d75 |
| `duel-lab/shijianyi/duel/bout_001_20261210-235228.txt` | 790 | 2026-12-10 23:52:28 | 86dcdc664f3a34ea |
| `duel-lab/shijianyi/duel/bout_001_20261211-000334.txt` | 1097 | 2026-12-11 00:03:34 | 4844be8d5c5c70e1 |
| `duel-lab/shijianyi/duel/bout_002_20261210-201604.txt` | 1277 | 2026-12-10 20:16:04 | 0bff8f23a4a03b56 |
| `duel-lab/shijianyi/duel/bout_002_20261210-201815.txt` | 1619 | 2026-12-10 20:18:15 | 5a99152c6f43d606 |
| `duel-lab/shijianyi/duel/bout_002_20261210-202847.txt` | 1296 | 2026-12-10 20:28:47 | 19981c9bf589aa10 |
| `duel-lab/shijianyi/duel/bout_002_20261210-203350.txt` | 830 | 2026-12-10 20:33:50 | 1a341bc876f39ef1 |
| `duel-lab/shijianyi/duel/bout_002_20261210-204335.txt` | 760 | 2026-12-10 20:43:35 | 9114db9243d44f1b |
| `duel-lab/shijianyi/duel/bout_002_20261210-210240.txt` | 781 | 2026-12-10 21:02:40 | a7318f9db9dd05a0 |
| `duel-lab/shijianyi/duel/bout_002_20261210-211228.txt` | 842 | 2026-12-10 21:12:28 | 9503e4f119b89dc7 |
| `duel-lab/shijianyi/duel/bout_002_20261210-212118.txt` | 1291 | 2026-12-10 21:21:18 | 5c3a6e5b15b9f2bb |
| `duel-lab/shijianyi/duel/bout_002_20261210-213006.txt` | 702 | 2026-12-10 21:30:06 | 9a7c79e350cb969c |
| `duel-lab/shijianyi/duel/bout_002_20261210-220113.txt` | 769 | 2026-12-10 22:01:13 | 67f5dd2c0fe4e493 |
| `duel-lab/shijianyi/duel/bout_002_20261210-230120.txt` | 942 | 2026-12-10 23:01:20 | 71a732fae0947743 |
| `duel-lab/shijianyi/duel/bout_002_20261210-232555.txt` | 1295 | 2026-12-10 23:25:55 | 0cd23dfa647980da |
| `duel-lab/shijianyi/duel/bout_002_20261210-234856.txt` | 1014 | 2026-12-10 23:48:56 | e44b6d0c25167a82 |
| `duel-lab/shijianyi/duel/bout_002_20261211-000641.txt` | 1759 | 2026-12-11 00:06:41 | d30f3c54f60fdd4c |
| `duel-lab/shijianyi/duel/bout_003_20261210-201634.txt` | 1541 | 2026-12-10 20:16:34 | 63c5190cc0a1f9d1 |
| `duel-lab/shijianyi/duel/bout_003_20261210-201843.txt` | 1368 | 2026-12-10 20:18:43 | b7433a4a053f1f10 |
| `duel-lab/shijianyi/duel/bout_003_20261210-203418.txt` | 800 | 2026-12-10 20:34:18 | 63e58ebfe4ca99b6 |
| `duel-lab/shijianyi/duel/bout_003_20261210-210426.txt` | 900 | 2026-12-10 21:04:26 | 832112a0e362092f |
| `duel-lab/shijianyi/duel/bout_003_20261210-211306.txt` | 1125 | 2026-12-10 21:13:06 | be1aaf8998a69ca3 |
| `duel-lab/shijianyi/duel/bout_003_20261210-212152.txt` | 745 | 2026-12-10 21:21:52 | c802d0a4098a86b4 |
| `duel-lab/shijianyi/duel/bout_003_20261210-215949.txt` | 593 | 2026-12-10 21:59:49 | f4d5962f6d8e76e8 |
| `duel-lab/shijianyi/duel/bout_003_20261210-220139.txt` | 1304 | 2026-12-10 22:01:39 | 796b721447178079 |
| `duel-lab/shijianyi/duel/bout_003_20261210-231408.txt` | 926 | 2026-12-10 23:14:08 | 537ad8f46abbe44e |
| `duel-lab/shijianyi/duel/bout_003_20261210-234922.txt` | 788 | 2026-12-10 23:49:22 | b23213faee8e0b9b |
| `duel-lab/shijianyi/duel/bout_003_20261211-000732.txt` | 566 | 2026-12-11 00:07:32 | 78fe0c3c2ab4ec9b |
| `duel-lab/shijianyi/duel/milestones.log` | 194 | 2026-12-10 22:11:23 | 1ed9d12f4a9580b6 |
| `duel-lab/shijianyi/duel/save-snapshots/D-win_20261210-221116_shijianyi.o` | 1439 | 2026-12-10 22:11:23 | 2ac377651e8b8af1 |
| `duel-lab/shijianyi/duel/save-snapshots/D215000_20261210-221109_shijianyi.o` | 1439 | 2026-12-10 22:11:15 | 2ac377651e8b8af1 |
| `duel-lab/shijianyi/duel/transcripts/D-win_20261210-221116.txt` | 3898 | 2026-12-10 22:11:23 | 12ee1762947dc4e9 |
| `duel-lab/shijianyi/duel/transcripts/D215000_20261210-221109.txt` | 3553 | 2026-12-10 22:11:15 | c4c05c678ff1152c |
| `duel-lab/shijianyi/train/milestones.log` | 2385 | 2026-12-11 00:08:12 | d89ee10bbc6a921d |
| `duel-lab/shijianyi/train/save-snapshots/R-death1_20261210-232618_shijianyi.o` | 1326 | 2026-12-10 23:26:23 | 812ffa32a8ea9962 |
| `duel-lab/shijianyi/train/save-snapshots/R174152_20261210-203200_shijianyi.o` | 1260 | 2026-12-10 20:32:06 | 74159757bf019907 |
| `duel-lab/shijianyi/train/save-snapshots/R193501_20261210-201918_shijianyi.o` | 1258 | 2026-12-10 20:19:24 | 472441ae112c78a0 |
| `duel-lab/shijianyi/train/save-snapshots/R193502_20261210-232629_shijianyi.o` | 1328 | 2026-12-10 23:26:35 | 4e4455162431a11c |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261210-184026_shijianyi.o` | 1434 | 2026-12-10 18:40:33 | fb3eac80b20122db |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261210-185119_shijianyi.o` | 1433 | 2026-12-10 18:51:25 | a527faaac3e66df0 |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261210-191743_shijianyi.o` | 1433 | 2026-12-10 19:17:48 | 08da0e7b6f3ab0ab |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261210-191934_shijianyi.o` | 1433 | 2026-12-10 19:19:40 | fa78627f4e62881b |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261210-221132_shijianyi.o` | 1440 | 2026-12-10 22:11:38 | 356e61dd00a0fbf4 |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261210-234012_shijianyi.o` | 1433 | 2026-12-10 23:40:19 | f12237f83933c4c7 |
| `duel-lab/shijianyi/train/save-snapshots/R215000_20261211-000805_shijianyi.o` | 1434 | 2026-12-11 00:08:12 | 76d9ecb8f1d06b21 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-191641_shijianyi.o` | 1413 | 2026-12-10 19:16:47 | 29a5628785d83427 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-195805_shijianyi.o` | 1432 | 2026-12-10 19:58:11 | abae6ad33521e681 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-203428_shijianyi.o` | 1433 | 2026-12-10 20:34:34 | 9417f5ab1c8514ef |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-205512_shijianyi.o` | 1434 | 2026-12-10 20:55:18 | aaf61529e074eb60 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-212201_shijianyi.o` | 1433 | 2026-12-10 21:22:07 | 47d9d1bc7b634b88 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-215959_shijianyi.o` | 1432 | 2026-12-10 22:00:06 | 208beb41d98f4f53 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-220356_shijianyi.o` | 1430 | 2026-12-10 22:04:03 | aa1a50c888383652 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-231527_shijianyi.o` | 1433 | 2026-12-10 23:15:34 | d83c5de0ca955ee5 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-232139_shijianyi.o` | 1433 | 2026-12-10 23:21:46 | b989b588d7d97073 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-234932_shijianyi.o` | 1433 | 2026-12-10 23:49:39 | 77ed5714c1431344 |
| `duel-lab/shijianyi/train/save-snapshots/R215001_20261210-235419_shijianyi.o` | 1429 | 2026-12-10 23:54:26 | d3f9566d3ec20cb0 |
| `duel-lab/shijianyi/train/save-snapshots/R215002_20261210-211316_shijianyi.o` | 1433 | 2026-12-10 21:13:22 | fa4a31d8758cacbc |
| `duel-lab/shijianyi/train/save-snapshots/R215002_20261210-220149_shijianyi.o` | 1433 | 2026-12-10 22:01:56 | 62ab3447a947aac6 |
| `duel-lab/shijianyi/train/save-snapshots/R215002_20261211-000742_shijianyi.o` | 1433 | 2026-12-11 00:07:48 | 9e74431ecd1ea86d |
| `duel-lab/shijianyi/train/save-snapshots/R215003_20261210-201644_shijianyi.o` | 1433 | 2026-12-10 20:16:50 | 921ddb4ff7ead719 |
| `duel-lab/shijianyi/train/save-snapshots/R215003_20261210-210436_shijianyi.o` | 1434 | 2026-12-10 21:04:41 | fbe71dae30d22b1a |
| `duel-lab/shijianyi/train/save-snapshots/R215004_20261210-231418_shijianyi.o` | 1411 | 2026-12-10 23:14:25 | 306544ea94fd78b0 |
| `duel-lab/shijianyi/train/transcripts/R-death1_20261210-232618.txt` | 2237 | 2026-12-10 23:26:23 | d87e3034db861aff |
| `duel-lab/shijianyi/train/transcripts/R174152_20261210-203200.txt` | 2611 | 2026-12-10 20:32:06 | 107466d4fa7da05c |
| `duel-lab/shijianyi/train/transcripts/R193501_20261210-201918.txt` | 2610 | 2026-12-10 20:19:24 | 85848958158bbfa6 |
| `duel-lab/shijianyi/train/transcripts/R193502_20261210-232629.txt` | 3035 | 2026-12-10 23:26:35 | 2ef50dfff7f6dd80 |
| `duel-lab/shijianyi/train/transcripts/R215000_20261210-184026.txt` | 3324 | 2026-12-10 18:40:33 | 0b9bdbd5dd0a492d |
| `duel-lab/shijianyi/train/transcripts/R215000_20261210-185119.txt` | 3258 | 2026-12-10 18:51:25 | c68a120a445b68b7 |
| `duel-lab/shijianyi/train/transcripts/R215000_20261210-191743.txt` | 3623 | 2026-12-10 19:17:48 | 3f8da341f8aac18d |
| `duel-lab/shijianyi/train/transcripts/R215000_20261210-191934.txt` | 3623 | 2026-12-10 19:19:40 | 67240c54d63a6d03 |
| `duel-lab/shijianyi/train/transcripts/R215000_20261210-221132.txt` | 3631 | 2026-12-10 22:11:38 | 67bbe884a627c306 |
| `duel-lab/shijianyi/train/transcripts/R215000_20261210-234012.txt` | 3402 | 2026-12-10 23:40:19 | 9b849995d9e91db0 |
| `duel-lab/shijianyi/train/transcripts/R215000_20261211-000805.txt` | 4590 | 2026-12-11 00:08:12 | ef245d437d8ed37a |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-191641.txt` | 3726 | 2026-12-10 19:16:47 | 2122355ea88c99ac |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-195805.txt` | 3350 | 2026-12-10 19:58:11 | 5de9cead4251cc4e |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-203428.txt` | 3259 | 2026-12-10 20:34:34 | 1b9597595067cef0 |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-205512.txt` | 3249 | 2026-12-10 20:55:18 | 8b2cdd5ff76f12f4 |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-212201.txt` | 3299 | 2026-12-10 21:22:07 | 4d5b052af6fe847c |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-215959.txt` | 3445 | 2026-12-10 22:00:06 | a0b3a10d7b44ea81 |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-220356.txt` | 3340 | 2026-12-10 22:04:03 | 9b7cf63a42f065f3 |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-231527.txt` | 3403 | 2026-12-10 23:15:34 | c028390aef5b9226 |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-232139.txt` | 3336 | 2026-12-10 23:21:46 | e8ac60a5aedbeafa |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-234932.txt` | 3397 | 2026-12-10 23:49:39 | 831ecd4d1e6025d0 |
| `duel-lab/shijianyi/train/transcripts/R215001_20261210-235419.txt` | 3269 | 2026-12-10 23:54:26 | 776ea5fb232a03f4 |
| `duel-lab/shijianyi/train/transcripts/R215002_20261210-211316.txt` | 3299 | 2026-12-10 21:13:22 | ca0d4ffd1087ef5e |
| `duel-lab/shijianyi/train/transcripts/R215002_20261210-220149.txt` | 3432 | 2026-12-10 22:01:56 | 7f68998ce1ccaff9 |
| `duel-lab/shijianyi/train/transcripts/R215002_20261211-000742.txt` | 3390 | 2026-12-11 00:07:48 | 106a8a6c13914b18 |
| `duel-lab/shijianyi/train/transcripts/R215003_20261210-201644.txt` | 3514 | 2026-12-10 20:16:50 | e97455e1b160d635 |
| `duel-lab/shijianyi/train/transcripts/R215003_20261210-210436.txt` | 3308 | 2026-12-10 21:04:41 | c22a9dd3237197b6 |
| `duel-lab/shijianyi/train/transcripts/R215004_20261210-231418.txt` | 3441 | 2026-12-10 23:14:25 | f79f7ec8057120f0 |
| `duel-lab/shiyana/D-阵亡-第01场.txt` | 202 | 2026-12-10 21:03:14 | 41966b4c9015bb0c |
| `duel-lab/shiyana/D-阵亡-第02场.txt` | 101 | 2026-12-10 20:51:13 | ca12f94e87fee373 |
| `duel-lab/shiyana/R-实验室.txt` | 212217 | 2026-12-11 00:08:10 | ad0ec8cfff371fe7 |
| `duel-lab/shiyana/duel/bout_001_20261210-180841.txt` | 1141 | 2026-12-10 18:08:41 | 6a45ff11867a3fb2 |
| `duel-lab/shiyana/duel/bout_001_20261210-190835.txt` | 1404 | 2026-12-10 19:08:35 | cce5fd157ae1ccc9 |
| `duel-lab/shiyana/duel/bout_001_20261210-194908.txt` | 1982 | 2026-12-10 19:49:08 | 1e1fc182caf5aba6 |
| `duel-lab/shiyana/duel/bout_001_20261210-204122.txt` | 1460 | 2026-12-10 20:41:22 | 4622de97555ed7ce |
| `duel-lab/shiyana/duel/bout_001_20261210-205738.txt` | 879 | 2026-12-10 20:57:38 | c0da3d3c66199c81 |
| `duel-lab/shiyana/duel/bout_001_20261210-210631.txt` | 733 | 2026-12-10 21:06:31 | 3800e0950ad88b49 |
| `duel-lab/shiyana/duel/bout_001_20261210-211716.txt` | 849 | 2026-12-10 21:17:16 | 159f83b3eb6f8ebf |
| `duel-lab/shiyana/duel/bout_001_20261210-212047.txt` | 772 | 2026-12-10 21:20:47 | c287900b202a2310 |
| `duel-lab/shiyana/duel/bout_001_20261210-212755.txt` | 1197 | 2026-12-10 21:27:55 | 89a2ad661a9a457b |
| `duel-lab/shiyana/duel/bout_001_20261210-213306.txt` | 944 | 2026-12-10 21:33:06 | e9f7cbc40ad940c3 |
| `duel-lab/shiyana/duel/bout_001_20261210-214120.txt` | 757 | 2026-12-10 21:41:20 | 68a78f283a7c3e83 |
| `duel-lab/shiyana/duel/bout_001_20261210-215402.txt` | 1173 | 2026-12-10 21:54:02 | 4de1e9fa8e13b66a |
| `duel-lab/shiyana/duel/bout_001_20261210-225922.txt` | 1068 | 2026-12-10 22:59:22 | 059298c83c352b76 |
| `duel-lab/shiyana/duel/bout_001_20261210-230410.txt` | 581 | 2026-12-10 23:04:10 | 6ae75899a31db6db |
| `duel-lab/shiyana/duel/bout_001_20261210-231026.txt` | 1194 | 2026-12-10 23:10:26 | 0e1fd2f962fd60cf |
| `duel-lab/shiyana/duel/bout_001_20261210-231617.txt` | 1179 | 2026-12-10 23:16:17 | ece3974315e5b57f |
| `duel-lab/shiyana/duel/bout_001_20261210-231715.txt` | 1347 | 2026-12-10 23:17:15 | 6e8e6319b7a747a8 |
| `duel-lab/shiyana/duel/bout_001_20261210-231937.txt` | 775 | 2026-12-10 23:19:37 | 6ac93a28f6700ca6 |
| `duel-lab/shiyana/duel/bout_001_20261210-232254.txt` | 705 | 2026-12-10 23:22:54 | 7a88247a0d8ce191 |
| `duel-lab/shiyana/duel/bout_001_20261210-232717.txt` | 819 | 2026-12-10 23:27:17 | 05f75d064b883b43 |
| `duel-lab/shiyana/duel/bout_001_20261210-235154.txt` | 1350 | 2026-12-10 23:51:54 | 157175cc3d631dd4 |
| `duel-lab/shiyana/duel/bout_001_20261211-000435.txt` | 1296 | 2026-12-11 00:04:35 | dbb7fa48a8d120ad |
| `duel-lab/shiyana/duel/bout_002_20261210-205113.txt` | 1084 | 2026-12-10 20:51:13 | 80b7ffb7258f5f17 |
| `duel-lab/shiyana/duel/bout_002_20261210-210314.txt` | 1163 | 2026-12-10 21:03:14 | 6eeff25dc449f230 |
| `duel-lab/shiyana/duel/bout_002_20261210-210831.txt` | 1043 | 2026-12-10 21:08:31 | a573c183b7a07ef7 |
| `duel-lab/shiyana/duel/bout_002_20261210-211749.txt` | 1086 | 2026-12-10 21:17:49 | 56dad52bc88f5add |
| `duel-lab/shiyana/duel/bout_002_20261210-212305.txt` | 1244 | 2026-12-10 21:23:05 | 3fd9293b5d9c46d6 |
| `duel-lab/shiyana/duel/bout_002_20261210-212828.txt` | 748 | 2026-12-10 21:28:28 | 466e913d469769b3 |
| `duel-lab/shiyana/duel/bout_002_20261210-215506.txt` | 833 | 2026-12-10 21:55:06 | efe268364d32b6c9 |
| `duel-lab/shiyana/duel/bout_002_20261210-225947.txt` | 1054 | 2026-12-10 22:59:47 | d73e1423b85b9aff |
| `duel-lab/shiyana/duel/bout_002_20261210-230539.txt` | 1050 | 2026-12-10 23:05:39 | dec3885ce69fc6fb |
| `duel-lab/shiyana/duel/bout_002_20261210-231740.txt` | 821 | 2026-12-10 23:17:40 | b88c348a52586bf1 |
| `duel-lab/shiyana/duel/bout_002_20261210-233258.txt` | 1356 | 2026-12-10 23:32:58 | 716f93a856cf054c |
| `duel-lab/shiyana/duel/bout_002_20261210-235458.txt` | 836 | 2026-12-10 23:54:58 | 0c2125cf47cfb93a |
| `duel-lab/shiyana/duel/bout_002_20261211-000509.txt` | 1004 | 2026-12-11 00:05:09 | d3a3cc94f7b4e849 |
| `duel-lab/shiyana/duel/bout_003_20261210-211933.txt` | 733 | 2026-12-10 21:19:33 | dfe6129ad48dab9f |
| `duel-lab/shiyana/duel/bout_003_20261210-212336.txt` | 879 | 2026-12-10 21:23:36 | edcce6d9e073c543 |
| `duel-lab/shiyana/duel/bout_003_20261210-230629.txt` | 732 | 2026-12-10 23:06:29 | 2b32a123464d710f |
| `duel-lab/shiyana/duel/bout_003_20261210-231805.txt` | 1262 | 2026-12-10 23:18:05 | b057cdcc2501638f |
| `duel-lab/shiyana/duel/bout_003_20261210-233324.txt` | 1324 | 2026-12-10 23:33:24 | 3fdb5ac55beefcd2 |
| `duel-lab/shiyana/duel/bout_003_20261210-235721.txt` | 839 | 2026-12-10 23:57:21 | 1b61000acf949950 |
| `duel-lab/shiyana/train/milestones.log` | 2590 | 2026-12-11 00:08:08 | 7a5ca91b64afc956 |
| `duel-lab/shiyana/train/save-snapshots/R-death1_20261210-204206_shiyana.o` | 1303 | 2026-12-10 20:42:09 | 15635b3def68d6c8 |
| `duel-lab/shiyana/train/save-snapshots/R-death2_20261210-205130_shiyana.o` | 1255 | 2026-12-10 20:51:34 | e6b2ca6b949061e3 |
| `duel-lab/shiyana/train/save-snapshots/R-death3_20261210-210358_shiyana.o` | 1323 | 2026-12-10 21:04:02 | bbf73299a60b9254 |
| `duel-lab/shiyana/train/save-snapshots/R174153_20261210-205543_shiyana.o` | 1281 | 2026-12-10 20:55:49 | 64b0e991e9a2ff44 |
| `duel-lab/shiyana/train/save-snapshots/R193502_20261210-210404_shiyana.o` | 1324 | 2026-12-10 21:04:10 | ee0cb5bac3224694 |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261210-180653_shiyana.o` | 1409 | 2026-12-10 18:06:59 | 6f83ebd220e0b377 |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261210-184104_shiyana.o` | 1432 | 2026-12-10 18:41:10 | 9123fbdea9285135 |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261210-185118_shiyana.o` | 1410 | 2026-12-10 18:51:24 | 7694b44f066622dd |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261210-191744_shiyana.o` | 1431 | 2026-12-10 19:17:50 | 410978495309d60f |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261210-212933_shiyana.o` | 1431 | 2026-12-10 21:29:39 | 3134af8872e978e4 |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261210-214225_shiyana.o` | 1432 | 2026-12-10 21:42:31 | 666674d3f5dc777e |
| `duel-lab/shiyana/train/save-snapshots/R215000_20261211-000801_shiyana.o` | 1431 | 2026-12-11 00:08:08 | c972e2df2439f50f |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-182543_shiyana.o` | 1432 | 2026-12-10 18:25:49 | bdb74cf41277567a |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-191643_shiyana.o` | 1432 | 2026-12-10 19:16:52 | a24b8d3acc9148bc |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-195804_shiyana.o` | 1432 | 2026-12-10 19:58:10 | 2a60cf46f95410ef |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-212346_shiyana.o` | 1431 | 2026-12-10 21:23:52 | bc8290e4461aa1ea |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-213316_shiyana.o` | 1408 | 2026-12-10 21:33:21 | 7760cefb10b6592e |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-214401_shiyana.o` | 1427 | 2026-12-10 21:44:07 | d6a10ee31fa4d18b |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-220315_shiyana.o` | 1410 | 2026-12-10 22:03:21 | feda537d0d1bdc43 |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-225957_shiyana.o` | 1408 | 2026-12-10 23:00:04 | fdc49ee8ea6c12f8 |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-231627_shiyana.o` | 1429 | 2026-12-10 23:16:34 | 1782fb6a17547b71 |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-232113_shiyana.o` | 1427 | 2026-12-10 23:21:19 | f02f1c70ab0fb8c9 |
| `duel-lab/shiyana/train/save-snapshots/R215001_20261210-232304_shiyana.o` | 1429 | 2026-12-10 23:23:11 | 75a3a258553b8fb1 |
| `duel-lab/shiyana/train/save-snapshots/R215002_20261210-210840_shiyana.o` | 1429 | 2026-12-10 21:08:46 | af38b3ff67c5b79b |
| `duel-lab/shiyana/train/save-snapshots/R215002_20261210-230639_shiyana.o` | 1429 | 2026-12-10 23:06:46 | 8c1b5d8154e8878d |
| `duel-lab/shiyana/train/save-snapshots/R215002_20261210-231226_shiyana.o` | 1427 | 2026-12-10 23:12:32 | f913e863033d0d58 |
| `duel-lab/shiyana/train/save-snapshots/R215002_20261211-000143_shiyana.o` | 1423 | 2026-12-11 00:01:50 | b6b6603551a83182 |
| `duel-lab/shiyana/train/save-snapshots/R215002_20261211-000518_shiyana.o` | 1431 | 2026-12-11 00:05:25 | e4e2a6e4b5de3cb7 |
| `duel-lab/shiyana/train/save-snapshots/R215003_20261210-211943_shiyana.o` | 1431 | 2026-12-10 21:19:48 | 24df1435692e6c27 |
| `duel-lab/shiyana/train/save-snapshots/R215003_20261210-231815_shiyana.o` | 1431 | 2026-12-10 23:18:22 | 8582c8351d0930dd |
| `duel-lab/shiyana/train/save-snapshots/R215003_20261210-233334_shiyana.o` | 1430 | 2026-12-10 23:33:41 | 55f6ef49da82fd57 |
| `duel-lab/shiyana/train/transcripts/R-death1_20261210-204206.txt` | 2041 | 2026-12-10 20:42:09 | f8b573d1fab74518 |
| `duel-lab/shiyana/train/transcripts/R-death2_20261210-205130.txt` | 2729 | 2026-12-10 20:51:34 | 16b66517c6979ad6 |
| `duel-lab/shiyana/train/transcripts/R-death3_20261210-210358.txt` | 2034 | 2026-12-10 21:04:02 | 19d8e13725e220db |
| `duel-lab/shiyana/train/transcripts/R174153_20261210-205543.txt` | 2752 | 2026-12-10 20:55:49 | 4a0495c43c5e2d38 |
| `duel-lab/shiyana/train/transcripts/R193502_20261210-210404.txt` | 3095 | 2026-12-10 21:04:10 | 4620aae61165688a |
| `duel-lab/shiyana/train/transcripts/R215000_20261210-180653.txt` | 3287 | 2026-12-10 18:06:59 | d2e0222f1317a684 |
| `duel-lab/shiyana/train/transcripts/R215000_20261210-184104.txt` | 3236 | 2026-12-10 18:41:10 | d8779d5bda6bdcb3 |
| `duel-lab/shiyana/train/transcripts/R215000_20261210-185118.txt` | 3227 | 2026-12-10 18:51:24 | d653e0c764055586 |
| `duel-lab/shiyana/train/transcripts/R215000_20261210-191744.txt` | 4179 | 2026-12-10 19:17:50 | b47318fc0cc184f7 |
| `duel-lab/shiyana/train/transcripts/R215000_20261210-212933.txt` | 1300 | 2026-12-10 21:29:39 | bbf94412cffd8324 |
| `duel-lab/shiyana/train/transcripts/R215000_20261210-214225.txt` | 1200 | 2026-12-10 21:42:31 | e95eaa0b29ba0c90 |
| `duel-lab/shiyana/train/transcripts/R215000_20261211-000801.txt` | 3961 | 2026-12-11 00:08:08 | 0d2da0d6f86fd036 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-182543.txt` | 3306 | 2026-12-10 18:25:49 | 5feffd36212eb9ea |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-191643.txt` | 4605 | 2026-12-10 19:16:52 | f36a0970f79e2584 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-195804.txt` | 3510 | 2026-12-10 19:58:10 | e15ae380cacd8307 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-212346.txt` | 3505 | 2026-12-10 21:23:52 | 077763703f55fccb |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-213316.txt` | 3199 | 2026-12-10 21:33:21 | 6f3c5cbf43f34a33 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-214401.txt` | 3316 | 2026-12-10 21:44:07 | 7e4968fab5276093 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-220315.txt` | 3215 | 2026-12-10 22:03:21 | 557c7a8cdda8f98c |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-225957.txt` | 3340 | 2026-12-10 23:00:04 | e8d1dc34b1382ca0 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-231627.txt` | 3381 | 2026-12-10 23:16:34 | 87fe193386efcc38 |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-232113.txt` | 3232 | 2026-12-10 23:21:19 | b88e829042ed540b |
| `duel-lab/shiyana/train/transcripts/R215001_20261210-232304.txt` | 3375 | 2026-12-10 23:23:11 | f0796bed639955a3 |
| `duel-lab/shiyana/train/transcripts/R215002_20261210-210840.txt` | 3500 | 2026-12-10 21:08:46 | f168411b033d36e6 |
| `duel-lab/shiyana/train/transcripts/R215002_20261210-230639.txt` | 3384 | 2026-12-10 23:06:46 | f70a2c184fd47a22 |
| `duel-lab/shiyana/train/transcripts/R215002_20261210-231226.txt` | 3295 | 2026-12-10 23:12:32 | b86bdabd51e9c940 |
| `duel-lab/shiyana/train/transcripts/R215002_20261211-000143.txt` | 3298 | 2026-12-11 00:01:50 | 6d81d933f0cee182 |
| `duel-lab/shiyana/train/transcripts/R215002_20261211-000518.txt` | 3353 | 2026-12-11 00:05:25 | d8aa07cfd3cc9079 |
| `duel-lab/shiyana/train/transcripts/R215003_20261210-211943.txt` | 3505 | 2026-12-10 21:19:48 | e3c8ee67280d2227 |
| `duel-lab/shiyana/train/transcripts/R215003_20261210-231815.txt` | 3380 | 2026-12-10 23:18:22 | 6236fb9f7467c5e1 |
| `duel-lab/shiyana/train/transcripts/R215003_20261210-233334.txt` | 3382 | 2026-12-10 23:33:41 | 2e9c2c458fcc3f7a |
| `duel-lab/xingchen-before-lab-20261210-1748.o` | 1453 | 2026-12-10 17:47:37 | 4651f37d3837b6f9 |
| `duel/bout_001_20261213-151850.txt` | 1512 | 2026-12-13 15:18:50 | 98a7031f84d1fe24 |
| `duel/milestones.log` | 194 | 2026-12-13 15:18:57 | 36fe41f1a4898f1e |
| `duel/save-snapshots/D-win_20261213-151850_xingchen.o` | 1455 | 2026-12-13 15:18:57 | 8580681c98e0231f |
| `duel/save-snapshots/D190770_20261213-151840_xingchen.o` | 1455 | 2026-12-13 15:18:46 | 4205c6c17eba496d |
| `duel/transcripts/D-win_20261213-151850.txt` | 3686 | 2026-12-13 15:18:57 | 3256848a681b9781 |
| `duel/transcripts/D190770_20261213-151840.txt` | 3346 | 2026-12-13 15:18:46 | a9c26263d761cc38 |
| `loop-20261221/create-20261221-033630.raw.log` | 5005 | 2026-12-21 03:36:39 | b35975a55540d6e7 |
| `loop-20261221/save-high-20261221-033910.o` | 1432 | 2026-12-21 03:39:10 | 8454430a9594aa9e |
| `loop-20261221/save-now-20261221-033640.o` | 1428 | 2026-12-21 03:36:40 | e687b6ca94a53cf8 |
| `loop-20261221/session-high-20261221-033910.raw.log` | 95763 | 2026-12-21 03:41:10 | 02bbe4c094d16da3 |
| `loop-20261221/session-now-20261221-033640.raw.log` | 68985 | 2026-12-21 03:39:09 | c72fd0fc13921c01 |
| `migration-20261205/save-before-first-linux-start/SHA256SUMS.txt` | 346 | 2026-12-05 13:54:40 | 3efc9b0e4e510c0c |
| `migration-20261205/save-before-first-linux-start/login/x/xingchen.o` | 273 | 2026-11-30 08:42:28 | 6aadb9405205798c |
| `migration-20261205/save-before-first-linux-start/login/y/yunwuxin.o` | 273 | 2026-11-28 17:00:56 | e0e8ec912f32f994 |
| `migration-20261205/save-before-first-linux-start/user/x/xingchen.o` | 1366 | 2026-11-30 08:42:28 | 99005425f8731449 |
| `migration-20261205/save-before-first-linux-start/user/y/yunwuxin.o` | 1151 | 2026-11-28 17:00:56 | c5f7d115a8e8d9df |
| `model/duel_sim.py` | 4438 | 2026-12-05 18:07:24 |  |
| `scholar/walk-20261223-121001.txt` | 26609 | 2026-12-23 12:10:01 | 9ed0eca2d7666790 |
| `scout/A-源码挖掘-加速杠杆.md` | 8564 | 2026-11-29 18:52:04 |  |
| `scout/B-实地侦察.md` | 11284 | 2026-11-29 20:02:22 |  |
| `scout/C-决斗数学重算.md` | 3719 | 2026-11-29 19:15:19 |  |
| `scout/t1_heartbeat.json` | 3602 | 2026-11-29 18:42:40 |  |
| `scout/t1_raw_chunks.log` | 5291 | 2026-11-29 18:42:40 | df7e78083b8867f4 |
| `scout/t2_kill.json` | 3700 | 2026-11-29 19:21:38 |  |
| `scout/t2_raw_chunks.log` | 17145 | 2026-11-29 19:21:38 | f845fb6652a5e0f5 |
| `scout/t2c_probe.json` | 1711 | 2026-11-29 19:24:44 |  |
| `scout/t2c_raw_chunks.log` | 4155 | 2026-11-29 19:24:44 | 2f87017746b73158 |
| `scout/t3_girl.json` | 8240 | 2026-11-29 19:34:52 |  |
| `scout/t3_raw_chunks.log` | 13554 | 2026-11-29 19:34:52 | cf4d5fc486a35542 |
| `scout/t4_boxboss.json` | 2248 | 2026-11-29 19:36:49 |  |
| `scout/t4_raw_chunks.log` | 2102 | 2026-11-29 19:36:49 | c12bd2b8c4494afa |
| `scout/t5_drug.json` | 682 | 2026-11-29 19:53:02 |  |
| `scout/t6_money.json` | 313 | 2026-11-29 19:52:25 |  |
| `scout/tq_quest.json` | 1309 | 2026-11-29 19:37:14 |  |
| `train/milestones.log` | 16021 | 2026-12-13 15:19:13 | 11c7b8ca0f1eb682 |
| `train/save-snapshots/F-force50_20261127-172328_xingchen.o` | 1099 | 2026-11-27 17:23:33 | ef4a76583b902bed |
| `train/save-snapshots/F0_20261127-124224_xingchen.o` | 933 | 2026-11-27 12:42:30 | 8afb866733f7f2b7 |
| `train/save-snapshots/F1002_20261127-153713_xingchen.o` | 1079 | 2026-11-27 15:37:19 | 46c5191a8a375856 |
| `train/save-snapshots/F1011_20261127-163653_xingchen.o` | 1087 | 2026-11-27 16:36:59 | fa484d93fb2a4e58 |
| `train/save-snapshots/F1032_20261127-182147_xingchen.o` | 1157 | 2026-11-27 18:21:53 | e570ea2caf36a3ab |
| `train/save-snapshots/F1063_20261127-185748_xingchen.o` | 1157 | 2026-11-27 18:57:54 | 8fe68d98241ac48d |
| `train/save-snapshots/F1081_20261127-190235_xingchen.o` | 1178 | 2026-11-27 19:02:41 | 19d2d8d625fd0fb6 |
| `train/save-snapshots/F1119_20261127-191536_xingchen.o` | 1179 | 2026-11-27 19:15:42 | 45e98b379feb6a56 |
| `train/save-snapshots/F1122_20261127-191744_xingchen.o` | 1179 | 2026-11-27 19:17:50 | c717d1f3c593a915 |
| `train/save-snapshots/F1124_20261127-192158_xingchen.o` | 1177 | 2026-11-27 19:22:04 | a791a64596a880be |
| `train/save-snapshots/F1124_20261128-141446_xingchen.o` | 1172 | 2026-11-28 14:14:53 | 26318860b8a2aa54 |
| `train/save-snapshots/F1124_20261128-141624_xingchen.o` | 1172 | 2026-11-28 14:16:30 | 3d636b05a470c40d |
| `train/save-snapshots/F1321_20261128-161301_xingchen.o` | 1177 | 2026-11-28 16:13:07 | 8daa88959d3726c1 |
| `train/save-snapshots/F1321_20261128-165724_xingchen.o` | 1172 | 2026-11-28 16:57:30 | 2b0be570cac6f12f |
| `train/save-snapshots/F1321_20261128-165914_xingchen.o` | 1172 | 2026-11-28 16:59:20 | 53e89961c0e6f4ce |
| `train/save-snapshots/F1321_20261128-170103_xingchen.o` | 1172 | 2026-11-28 17:01:09 | 5bac7e9f68be1861 |
| `train/save-snapshots/F1321_20261128-170132_xingchen.o` | 1172 | 2026-11-28 17:01:38 | ccd03538a30f5614 |
| `train/save-snapshots/F1321_20261128-170200_xingchen.o` | 1172 | 2026-11-28 17:02:06 | 42999d531a6fe511 |
| `train/save-snapshots/F1321_20261128-170228_xingchen.o` | 1172 | 2026-11-28 17:02:34 | c5530347bd711256 |
| `train/save-snapshots/F1321_20261128-170256_xingchen.o` | 1172 | 2026-11-28 17:03:03 | 4771598774297d24 |
| `train/save-snapshots/F1321_20261128-170325_xingchen.o` | 1172 | 2026-11-28 17:03:31 | 7ee14d26b9979fe3 |
| `train/save-snapshots/F1321_20261128-170353_xingchen.o` | 1172 | 2026-11-28 17:03:59 | 4771598774297d24 |
| `train/save-snapshots/F1420_20261128-182658_xingchen.o` | 1178 | 2026-11-28 18:27:04 | 8a8ff99554e64c1d |
| `train/save-snapshots/F1491_20261128-193544_xingchen.o` | 1157 | 2026-11-28 19:35:50 | d4f072d32c504573 |
| `train/save-snapshots/F1505_20261128-203627_xingchen.o` | 1157 | 2026-11-28 20:36:33 | 49abef49c42007ee |
| `train/save-snapshots/F1_20261127-124232_xingchen.o` | 952 | 2026-11-27 12:42:39 | 43cbbd5e1a2211db |
| `train/save-snapshots/F2239_20261129-065840_xingchen.o` | 1211 | 2026-11-29 06:58:46 | 78f6c154ba756b76 |
| `train/save-snapshots/F2478_20261129-104423_xingchen.o` | 1210 | 2026-11-29 10:44:30 | 5177b17470bbfa9b |
| `train/save-snapshots/F2610_20261129-133559_xingchen.o` | 1210 | 2026-11-29 13:36:05 | 2dd8d53b8aa74e8b |
| `train/save-snapshots/F2637_20261129-165819_xingchen.o` | 1220 | 2026-11-29 16:58:26 | 3000ed36bcc68606 |
| `train/save-snapshots/F2646_20261129-180608_xingchen.o` | 1219 | 2026-11-29 18:06:14 | 34705c3ef2c50fc5 |
| `train/save-snapshots/F2707_20261129-190512_xingchen.o` | 1218 | 2026-11-29 19:05:19 | 04c5b4755ea72055 |
| `train/save-snapshots/F2799_20261130-051146_xingchen.o` | 1274 | 2026-11-30 05:11:52 | e0662c0dcabac674 |
| `train/save-snapshots/F2831_20261129-200438_xingchen.o` | 1218 | 2026-11-29 20:04:44 | 496505efbc63c461 |
| `train/save-snapshots/F2832_20261129-202718_xingchen.o` | 1371 | 2026-11-29 20:27:24 | ebd6107de15ba70c |
| `train/save-snapshots/F2832_20261129-203119_xingchen.o` | 1371 | 2026-11-29 20:31:25 | 42b2f0a876c95850 |
| `train/save-snapshots/F2832_20261129-213313_xingchen.o` | 1373 | 2026-11-29 21:33:19 | aec8e7fa716ac9e0 |
| `train/save-snapshots/F2853_20261130-054321_xingchen.o` | 1365 | 2026-11-30 05:43:27 | 02a1dc9577cf9ece |
| `train/save-snapshots/F946_20261127-124725_xingchen.o` | 948 | 2026-11-27 12:47:33 | d59a98a5c25bb4b4 |
| `train/save-snapshots/F948_20261127-125222_xingchen.o` | 1010 | 2026-11-27 12:52:28 | 8fcf8bb9dceb5041 |
| `train/save-snapshots/F948_20261127-125825_xingchen.o` | 1031 | 2026-11-27 12:58:31 | 40ba5e523db79f1c |
| `train/save-snapshots/F951_20261127-130835_xingchen.o` | 1099 | 2026-11-27 13:08:41 | 42906fbaf134cb68 |
| `train/save-snapshots/F958_20261127-140206_xingchen.o` | 1074 | 2026-11-27 14:02:12 | cc059c76a6c63cef |
| `train/save-snapshots/F963_20261127-140924_xingchen.o` | 1074 | 2026-11-27 14:09:30 | af96da2020e2b47d |
| `train/save-snapshots/F970_20261127-141616_xingchen.o` | 1076 | 2026-11-27 14:16:22 | 92a03287c2968ac6 |
| `train/save-snapshots/F970_20261127-142059_xingchen.o` | 1075 | 2026-11-27 14:21:05 | a6817f79f8e20c01 |
| `train/save-snapshots/F972_20261127-142548_xingchen.o` | 1076 | 2026-11-27 14:25:54 | b035e93cacdde407 |
| `train/save-snapshots/F974_20261127-143323_xingchen.o` | 1076 | 2026-11-27 14:33:29 | 1cf38218d366c82b |
| `train/save-snapshots/F981_20261127-144033_xingchen.o` | 1077 | 2026-11-27 14:40:39 | b7ebdcc81e15554a |
| `train/save-snapshots/R10247_20261206-005214_xingchen.o` | 1403 | 2026-12-06 00:52:20 | 8217e14ce00a146b |
| `train/save-snapshots/R10310_20261206-010106_xingchen.o` | 1403 | 2026-12-06 01:01:12 | 2eb19e801fccf51e |
| `train/save-snapshots/R10315_20261206-010351_xingchen.o` | 1404 | 2026-12-06 01:03:57 | a66b7db8f62c7091 |
| `train/save-snapshots/R10315_20261206-010530_xingchen.o` | 1404 | 2026-12-06 01:05:36 | cb50e0c7ed7655ac |
| `train/save-snapshots/R108751_20261209-204341_xingchen.o` | 1447 | 2026-12-09 20:43:47 | f4d562465e3c1922 |
| `train/save-snapshots/R109660_20261209-212208_xingchen.o` | 1449 | 2026-12-09 21:22:14 | a96a0ec0a061d7d3 |
| `train/save-snapshots/R109681_20261209-212453_xingchen.o` | 1450 | 2026-12-09 21:24:59 | 0b9611a43af954d2 |
| `train/save-snapshots/R113417_20261210-000532_xingchen.o` | 1446 | 2026-12-10 00:05:38 | da29dd46ec6fb95d |
| `train/save-snapshots/R113525_20261210-002435_xingchen.o` | 1447 | 2026-12-10 00:24:41 | c6383569dd365b51 |
| `train/save-snapshots/R11421_20261206-033836_xingchen.o` | 1428 | 2026-12-06 03:38:42 | b521a308dbe06823 |
| `train/save-snapshots/R11425_20261206-034008_xingchen.o` | 1427 | 2026-12-06 03:40:14 | 62cd32ed322b9019 |
| `train/save-snapshots/R115977_20261210-082543_xingchen.o` | 1448 | 2026-12-10 08:25:49 | ace6c4f4c38d901f |
| `train/save-snapshots/R11622_20261206-041240_xingchen.o` | 1427 | 2026-12-06 04:12:46 | c7522c432eb1ec8c |
| `train/save-snapshots/R11622_20261206-041300_xingchen.o` | 1427 | 2026-12-06 04:13:05 | bfbc7a675a0e318d |
| `train/save-snapshots/R11622_20261206-041419_xingchen.o` | 1427 | 2026-12-06 04:14:25 | 41d043aa3814fbd5 |
| `train/save-snapshots/R11622_20261206-041508_xingchen.o` | 1425 | 2026-12-06 04:15:14 | 099c60622a1269c3 |
| `train/save-snapshots/R11622_20261206-041529_xingchen.o` | 1425 | 2026-12-06 04:15:35 | 6e82e98556a5b97b |
| `train/save-snapshots/R11622_20261206-041549_xingchen.o` | 1425 | 2026-12-06 04:15:55 | e09de57fe8aec045 |
| `train/save-snapshots/R11622_20261206-041618_xingchen.o` | 1426 | 2026-12-06 04:16:24 | aa1576ecd77ad234 |
| `train/save-snapshots/R11622_20261206-041729_xingchen.o` | 1427 | 2026-12-06 04:17:35 | c967b3ab32b7c018 |
| `train/save-snapshots/R11622_20261206-041753_xingchen.o` | 1427 | 2026-12-06 04:17:59 | 6bf6c30513baca92 |
| `train/save-snapshots/R117165_20261210-121022_xingchen.o` | 1451 | 2026-12-10 12:10:28 | 191d024d0ca251c2 |
| `train/save-snapshots/R117172_20261210-121743_xingchen.o` | 1451 | 2026-12-10 12:17:49 | 641424a150c04720 |
| `train/save-snapshots/R117202_20261210-122436_xingchen.o` | 1452 | 2026-12-10 12:24:42 | ab81ed962a814767 |
| `train/save-snapshots/R117202_20261210-122725_xingchen.o` | 1449 | 2026-12-10 12:27:31 | a24efa0193f51eae |
| `train/save-snapshots/R11791_20261206-043713_xingchen.o` | 1425 | 2026-12-06 04:37:19 | 418a8a1647f814a6 |
| `train/save-snapshots/R11794_20261206-044148_xingchen.o` | 1424 | 2026-12-06 04:41:53 | 202784d216eb678a |
| `train/save-snapshots/R118036_20261210-144448_xingchen.o` | 1453 | 2026-12-10 14:44:54 | a922f105057a4a3a |
| `train/save-snapshots/R118036_20261210-144539_xingchen.o` | 1453 | 2026-12-10 14:45:45 | 49d045c90734abc2 |
| `train/save-snapshots/R11810_20261206-044524_xingchen.o` | 1423 | 2026-12-06 04:45:30 | acc8fed7a30ca617 |
| `train/save-snapshots/R118784_20261210-163131_xingchen.o` | 1452 | 2026-12-10 16:31:37 | 18387234085581d1 |
| `train/save-snapshots/R118784_20261210-163239_xingchen.o` | 1452 | 2026-12-10 16:32:45 | 181b5e4a7c5d9db8 |
| `train/save-snapshots/R12102_20261206-052417_xingchen.o` | 1424 | 2026-12-06 05:24:23 | 7ce39b891c2283eb |
| `train/save-snapshots/R12102_20261206-053323_xingchen.o` | 1445 | 2026-12-06 05:33:29 | 30c4b33de9a60b53 |
| `train/save-snapshots/R122138_20261211-003450_xingchen.o` | 1451 | 2026-12-11 00:34:56 | 9bc80f026b7fdd1b |
| `train/save-snapshots/R125637_20261211-083518_xingchen.o` | 1453 | 2026-12-11 08:35:24 | 7ee5a5bff21fccfe |
| `train/save-snapshots/R127378_20261211-163603_xingchen.o` | 1452 | 2026-12-11 16:36:09 | 2713e20ae89b6627 |
| `train/save-snapshots/R127486_20261212-003632_xingchen.o` | 1453 | 2026-12-12 00:36:37 | ff09dfd96a35357d |
| `train/save-snapshots/R136899_20261212-083701_xingchen.o` | 1454 | 2026-12-12 08:37:07 | 3e4ad3a1c31810e7 |
| `train/save-snapshots/R14080_20261206-114107_xingchen.o` | 1439 | 2026-12-06 11:41:13 | cac4210d6b54b978 |
| `train/save-snapshots/R14080_20261206-114209_xingchen.o` | 1441 | 2026-12-06 11:42:15 | 337d4ec84c167234 |
| `train/save-snapshots/R14080_20261206-114800_xingchen.o` | 1441 | 2026-12-06 11:48:06 | 5119a45e7337485e |
| `train/save-snapshots/R14262_20261206-120149_xingchen.o` | 1444 | 2026-12-06 12:01:55 | 0f570f5466f050a7 |
| `train/save-snapshots/R14350_20261206-121405_xingchen.o` | 1445 | 2026-12-06 12:14:11 | cedcffeba02a329a |
| `train/save-snapshots/R145492_20261212-163730_xingchen.o` | 1456 | 2026-12-12 16:37:36 | 0d8a9e5ca113e1b3 |
| `train/save-snapshots/R15588_20261206-151539_xingchen.o` | 1445 | 2026-12-06 15:15:45 | ffd99c34f045edc8 |
| `train/save-snapshots/R159107_20261213-003754_xingchen.o` | 1451 | 2026-12-13 00:38:00 | 9d6352ec1dc79898 |
| `train/save-snapshots/R17329_20261206-175332_xingchen.o` | 1444 | 2026-12-06 17:53:38 | 6ebab8b57adc7033 |
| `train/save-snapshots/R17610_20261206-180634_xingchen.o` | 1445 | 2026-12-06 18:06:40 | 6028ff63fe14ecaa |
| `train/save-snapshots/R176877_20261213-083818_xingchen.o` | 1454 | 2026-12-13 08:38:24 | b4759d15f2211847 |
| `train/save-snapshots/R190772_20261213-151907_xingchen.o` | 1453 | 2026-12-13 15:19:13 | a48c1aedcb3f6a8e |
| `train/save-snapshots/R22973_20261206-220836_xingchen.o` | 1447 | 2026-12-06 22:08:42 | fd0e2ffa47d91574 |
| `train/save-snapshots/R23026_20261206-221151_xingchen.o` | 1446 | 2026-12-06 22:11:57 | f6e0626553178616 |
| `train/save-snapshots/R23688_20261206-232236_xingchen.o` | 1446 | 2026-12-06 23:22:41 | f22cdcaf869a342d |
| `train/save-snapshots/R23696_20261206-235647_xingchen.o` | 1445 | 2026-12-06 23:56:53 | 907ec73a3e014b6b |
| `train/save-snapshots/R23706_20261207-003041_xingchen.o` | 1446 | 2026-12-07 00:30:47 | e530149bf0c70697 |
| `train/save-snapshots/R24956_20261207-022049_xingchen.o` | 1447 | 2026-12-07 02:20:55 | 643b6175b65fb13c |
| `train/save-snapshots/R25087_20261207-040527_xingchen.o` | 1448 | 2026-12-07 04:05:33 | 9bfef84658736540 |
| `train/save-snapshots/R25405_20261207-045821_xingchen.o` | 1448 | 2026-12-07 04:58:27 | 3140e45dbec238cf |
| `train/save-snapshots/R25678_20261207-051026_xingchen.o` | 1447 | 2026-12-07 05:10:31 | f0b6b938bc4ed4c6 |
| `train/save-snapshots/R25679_20261207-051212_xingchen.o` | 1447 | 2026-12-07 05:12:18 | dfe1833075e3c63a |
| `train/save-snapshots/R26795_20261207-055610_xingchen.o` | 1442 | 2026-12-07 05:56:15 | d0de39f22d3a2134 |
| `train/save-snapshots/R2861_20261205-143534_xingchen.o` | 1366 | 2026-12-05 14:35:39 | 23225387047627e1 |
| `train/save-snapshots/R2861_20261205-143658_xingchen.o` | 1366 | 2026-12-05 14:37:04 | 10c28773a60ac3af |
| `train/save-snapshots/R28916_20261207-070648_xingchen.o` | 1446 | 2026-12-07 07:06:54 | 8bb9bff435cc4e1b |
| `train/save-snapshots/R28918_20261207-071139_xingchen.o` | 1445 | 2026-12-07 07:11:45 | 95576ba1dce3ed3d |
| `train/save-snapshots/R29212_20261207-073106_xingchen.o` | 1445 | 2026-12-07 07:31:12 | 6b9a08e491bf134d |
| `train/save-snapshots/R2926_20261205-144631_xingchen.o` | 1368 | 2026-12-05 14:46:37 | 9d9ca4c19148a77f |
| `train/save-snapshots/R29585_20261207-075205_xingchen.o` | 1445 | 2026-12-07 07:52:11 | 0526f0be53e23f9b |
| `train/save-snapshots/R29720_20261207-080445_xingchen.o` | 1444 | 2026-12-07 08:04:51 | b1247cb02cc75727 |
| `train/save-snapshots/R29746_20261207-081330_xingchen.o` | 1446 | 2026-12-07 08:13:36 | daf1bd471f1993d6 |
| `train/save-snapshots/R30001_20261207-083321_xingchen.o` | 1445 | 2026-12-07 08:33:27 | 7d5e95fdd81351af |
| `train/save-snapshots/R3020_20261205-150005_xingchen.o` | 1369 | 2026-12-05 15:00:11 | c7db1f3a29552613 |
| `train/save-snapshots/R30242_20261207-085203_xingchen.o` | 1444 | 2026-12-07 08:52:08 | b77ca4cc440e81b7 |
| `train/save-snapshots/R3049_20261205-150838_xingchen.o` | 1369 | 2026-12-05 15:08:43 | 98415d1f550b50d7 |
| `train/save-snapshots/R31091_20261207-094102_xingchen.o` | 1441 | 2026-12-07 09:41:08 | a2796b4ccb9cd0a5 |
| `train/save-snapshots/R3116_20261205-151919_xingchen.o` | 1372 | 2026-12-05 15:19:25 | 6d5b106e17304dd4 |
| `train/save-snapshots/R3116_20261205-152105_xingchen.o` | 1372 | 2026-12-05 15:21:11 | 55ee1929c80a73db |
| `train/save-snapshots/R3116_20261205-153849_xingchen.o` | 1372 | 2026-12-05 15:38:54 | 4cc87e5633ad5056 |
| `train/save-snapshots/R3397_20261205-162814_xingchen.o` | 1374 | 2026-12-05 16:28:20 | fc66a1b58e2280af |
| `train/save-snapshots/R3397_20261205-163041_xingchen.o` | 1374 | 2026-12-05 16:30:47 | 3a2b7eda7baf9d10 |
| `train/save-snapshots/R3525_20261205-164429_xingchen.o` | 1373 | 2026-12-05 16:44:35 | 1f332994380d8387 |
| `train/save-snapshots/R3525_20261205-164626_xingchen.o` | 1374 | 2026-12-05 16:46:32 | ef6aa0fc6db0e05c |
| `train/save-snapshots/R3589_20261205-165510_xingchen.o` | 1375 | 2026-12-05 16:55:16 | 0a4b740fbf5c33e9 |
| `train/save-snapshots/R3618_20261205-170213_xingchen.o` | 1379 | 2026-12-05 17:02:19 | 8d9e0aaf7e6945bf |
| `train/save-snapshots/R3618_20261205-170323_xingchen.o` | 1379 | 2026-12-05 17:03:29 | 2f91a4f6d98569a9 |
| `train/save-snapshots/R3688_20261205-170956_xingchen.o` | 1371 | 2026-12-05 17:10:02 | 1c056cef708927bf |
| `train/save-snapshots/R3688_20261205-171148_xingchen.o` | 1371 | 2026-12-05 17:11:54 | 8ab27e101c9284db |
| `train/save-snapshots/R3688_20261205-171306_xingchen.o` | 1371 | 2026-12-05 17:13:12 | 7507f12bc4149f21 |
| `train/save-snapshots/R3688_20261205-171415_xingchen.o` | 1371 | 2026-12-05 17:14:21 | ccf851be9cd3c9e2 |
| `train/save-snapshots/R3688_20261205-171502_xingchen.o` | 1371 | 2026-12-05 17:15:08 | c67f4e22cd912787 |
| `train/save-snapshots/R3697_20261205-171923_xingchen.o` | 1371 | 2026-12-05 17:19:29 | da06cfe39bfacf12 |
| `train/save-snapshots/R3845_20261205-173938_xingchen.o` | 1376 | 2026-12-05 17:39:44 | 1e1e55c44b2d5bb4 |
| `train/save-snapshots/R3971_20261205-175250_xingchen.o` | 1374 | 2026-12-05 17:52:56 | e9afeadf5fe714ac |
| `train/save-snapshots/R3971_20261205-175352_xingchen.o` | 1373 | 2026-12-05 17:53:57 | 9d237480aae63972 |
| `train/save-snapshots/R40247_20261207-174127_xingchen.o` | 1441 | 2026-12-07 17:41:33 | 1c6401ca7adc0e91 |
| `train/save-snapshots/R4271_20261205-182202_xingchen.o` | 1373 | 2026-12-05 18:22:08 | d2175e68788bc1ed |
| `train/save-snapshots/R4271_20261205-182534_xingchen.o` | 1374 | 2026-12-05 18:25:40 | 9b5246e3f595c7da |
| `train/save-snapshots/R43328_20261207-202828_xingchen.o` | 1445 | 2026-12-07 20:28:34 | 24893ed0966d8c18 |
| `train/save-snapshots/R43403_20261207-203724_xingchen.o` | 1446 | 2026-12-07 20:37:30 | 7823f6c045fb8efe |
| `train/save-snapshots/R43877_20261207-210336_xingchen.o` | 1445 | 2026-12-07 21:03:42 | 97dab301916a730a |
| `train/save-snapshots/R4424_20261205-184011_xingchen.o` | 1374 | 2026-12-05 18:40:16 | e8ccd5d90ab50e67 |
| `train/save-snapshots/R4510_20261205-184841_xingchen.o` | 1376 | 2026-12-05 18:48:47 | 581f70a8a5b210fe |
| `train/save-snapshots/R45733_20261207-225642_xingchen.o` | 1445 | 2026-12-07 22:56:48 | 0e753c654a14878c |
| `train/save-snapshots/R45761_20261207-230446_xingchen.o` | 1446 | 2026-12-07 23:04:52 | 050c01d5031870a1 |
| `train/save-snapshots/R4834_20261205-191803_xingchen.o` | 1398 | 2026-12-05 19:18:09 | 0df55d02a906f0e2 |
| `train/save-snapshots/R5003_20261205-192632_xingchen.o` | 1400 | 2026-12-05 19:26:38 | 05a853f90ba383c9 |
| `train/save-snapshots/R55271_20261208-070631_xingchen.o` | 1445 | 2026-12-08 07:06:37 | 46265d804183b61a |
| `train/save-snapshots/R5711_20261205-202009_xingchen.o` | 1398 | 2026-12-05 20:20:15 | c77d06c66b224883 |
| `train/save-snapshots/R66956_20261208-150656_xingchen.o` | 1446 | 2026-12-08 15:07:02 | e804e2a6e6c0a380 |
| `train/save-snapshots/R6766_20261205-211823_xingchen.o` | 1400 | 2026-12-05 21:18:29 | 31fb10bc72d14255 |
| `train/save-snapshots/R6787_20261205-212219_xingchen.o` | 1400 | 2026-12-05 21:22:25 | c56ba6f99443fe16 |
| `train/save-snapshots/R6995_20261205-213409_xingchen.o` | 1400 | 2026-12-05 21:34:15 | 75f68bb3a26ecb7f |
| `train/save-snapshots/R7256_20261205-214703_xingchen.o` | 1400 | 2026-12-05 21:47:09 | d6cd4b247645b6cc |
| `train/save-snapshots/R7283_20261205-215334_xingchen.o` | 1398 | 2026-12-05 21:53:40 | 1405e0393238a236 |
| `train/save-snapshots/R79603_20261208-230711_xingchen.o` | 1448 | 2026-12-08 23:07:17 | 9f7827de0dfe820a |
| `train/save-snapshots/R8276_20261205-224013_xingchen.o` | 1403 | 2026-12-05 22:40:19 | f00d7a0ac74b17aa |
| `train/save-snapshots/R91867_20261209-070741_xingchen.o` | 1446 | 2026-12-09 07:07:47 | e27838b17766a0a6 |
| `train/save-snapshots/R9461_20261205-231300_xingchen.o` | 1402 | 2026-12-05 23:13:06 | b24d7b15c345259b |
| `train/save-snapshots/R9470_20261205-231942_xingchen.o` | 1402 | 2026-12-05 23:19:48 | 5fa185bb8066fcf2 |
| `train/save-snapshots/R94711_20261209-094454_xingchen.o` | 1447 | 2026-12-09 09:45:00 | 0a2d38da4212778f |
| `train/save-snapshots/R95682_20261209-104023_xingchen.o` | 1445 | 2026-12-09 10:40:29 | dbb6f6fe422ecca9 |
| `train/save-snapshots/R96614_20261209-112617_xingchen.o` | 1446 | 2026-12-09 11:26:22 | 4ea30e7d74b52436 |
| `train/save-snapshots/R96704_20261209-113514_xingchen.o` | 1446 | 2026-12-09 11:35:19 | 497a02795954bfd2 |
| `train/save-snapshots/R9700_20261205-233158_xingchen.o` | 1401 | 2026-12-05 23:32:04 | 180c56933fe44e66 |
| `train/save-snapshots/R97308_20261209-120746_xingchen.o` | 1448 | 2026-12-09 12:07:52 | 7423a00c8bd7b88b |
| `train/save-snapshots/R9780_20261205-233836_xingchen.o` | 1403 | 2026-12-05 23:38:42 | f400aa0b0505aa86 |
| `train/save-snapshots/R98004_20261209-124307_xingchen.o` | 1448 | 2026-12-09 12:43:13 | c10213f54ed42001 |
| `train/save-snapshots/R9849_20261205-235212_xingchen.o` | 1401 | 2026-12-05 23:52:18 | cf61693771d6c03a |
| `train/save-snapshots/R9887_20261205-235958_xingchen.o` | 1403 | 2026-12-06 00:00:04 | f8e59899bbe38260 |
| `train/save-snapshots/R9920_20261206-000403_xingchen.o` | 1403 | 2026-12-06 00:04:09 | 148d824f71af630b |
| `train/transcripts/F-force50_20261127-172328.txt` | 2362 | 2026-11-27 17:23:33 | 5f0156ebbf9c37b5 |
| `train/transcripts/F0_20261127-124224.txt` | 2244 | 2026-11-27 12:42:30 | 6e90085bff7e5ca0 |
| `train/transcripts/F1002_20261127-153713.txt` | 2667 | 2026-11-27 15:37:19 | ee5f3f5bf5d1d0c0 |
| `train/transcripts/F1011_20261127-163653.txt` | 2764 | 2026-11-27 16:36:59 | 8354df6dddda71df |
| `train/transcripts/F1032_20261127-182147.txt` | 2949 | 2026-11-27 18:21:53 | e04727814394bfc9 |
| `train/transcripts/F1063_20261127-185748.txt` | 2840 | 2026-11-27 18:57:54 | cf68bb594ba96adf |
| `train/transcripts/F1081_20261127-190235.txt` | 2988 | 2026-11-27 19:02:41 | bce7e83fb9c314a8 |
| `train/transcripts/F1119_20261127-191536.txt` | 2966 | 2026-11-27 19:15:42 | 0fd1fd5694f18f8f |
| `train/transcripts/F1122_20261127-191744.txt` | 2966 | 2026-11-27 19:17:50 | ca2c3de288940d6c |
| `train/transcripts/F1124_20261127-192158.txt` | 2966 | 2026-11-27 19:22:04 | b3ab89accc60c720 |
| `train/transcripts/F1124_20261128-141446.txt` | 3046 | 2026-11-28 14:14:53 | cfc379dbccd3e259 |
| `train/transcripts/F1124_20261128-141624.txt` | 3010 | 2026-11-28 14:16:30 | 25f941ac037c1a49 |
| `train/transcripts/F1321_20261128-161301.txt` | 3089 | 2026-11-28 16:13:07 | 3b4f98eb4a47f696 |
| `train/transcripts/F1321_20261128-165724.txt` | 3100 | 2026-11-28 16:57:30 | 97d78e3047efc53b |
| `train/transcripts/F1321_20261128-165914.txt` | 2932 | 2026-11-28 16:59:20 | d8e3e4c98f77d287 |
| `train/transcripts/F1321_20261128-170103.txt` | 2932 | 2026-11-28 17:01:09 | 7a1e432a3bf121c5 |
| `train/transcripts/F1321_20261128-170132.txt` | 2984 | 2026-11-28 17:01:38 | 9e2c51a8a8642aa7 |
| `train/transcripts/F1321_20261128-170200.txt` | 2984 | 2026-11-28 17:02:06 | 73dd754468e9edf6 |
| `train/transcripts/F1321_20261128-170228.txt` | 2984 | 2026-11-28 17:02:34 | 85db9cd0b4eccc8c |
| `train/transcripts/F1321_20261128-170256.txt` | 2981 | 2026-11-28 17:03:03 | 59688b8492ba3913 |
| `train/transcripts/F1321_20261128-170325.txt` | 2984 | 2026-11-28 17:03:31 | e9aa936987aeb264 |
| `train/transcripts/F1321_20261128-170353.txt` | 2981 | 2026-11-28 17:03:59 | d928aaf191623e67 |
| `train/transcripts/F1420_20261128-182658.txt` | 3008 | 2026-11-28 18:27:04 | ca12180f775b7f77 |
| `train/transcripts/F1491_20261128-193544.txt` | 2986 | 2026-11-28 19:35:50 | e19194b9460d7742 |
| `train/transcripts/F1505_20261128-203627.txt` | 2992 | 2026-11-28 20:36:33 | a2c8e11edb085699 |
| `train/transcripts/F1_20261127-124232.txt` | 2291 | 2026-11-27 12:42:39 | e63163cd27241b3d |
| `train/transcripts/F2239_20261129-065840.txt` | 3109 | 2026-11-29 06:58:46 | 6ee46ccaea510682 |
| `train/transcripts/F2478_20261129-104423.txt` | 3047 | 2026-11-29 10:44:30 | 7f6b6e05abf7d77c |
| `train/transcripts/F2610_20261129-133559.txt` | 3044 | 2026-11-29 13:36:05 | 049a46066c322426 |
| `train/transcripts/F2637_20261129-165819.txt` | 3062 | 2026-11-29 16:58:26 | eeae600ffca3677b |
| `train/transcripts/F2646_20261129-180608.txt` | 3109 | 2026-11-29 18:06:14 | f7cc655e87912435 |
| `train/transcripts/F2707_20261129-190512.txt` | 3047 | 2026-11-29 19:05:19 | dd1a4757c8e1eab6 |
| `train/transcripts/F2799_20261130-051146.txt` | 3033 | 2026-11-30 05:11:52 | ef62695f5f8778c4 |
| `train/transcripts/F2831_20261129-200438.txt` | 3045 | 2026-11-29 20:04:44 | ef890744043ecc44 |
| `train/transcripts/F2832_20261129-202718.txt` | 3046 | 2026-11-29 20:27:24 | c50c41d2c1030060 |
| `train/transcripts/F2832_20261129-203119.txt` | 3049 | 2026-11-29 20:31:25 | 990fdb4f9be02b41 |
| `train/transcripts/F2832_20261129-213313.txt` | 3054 | 2026-11-29 21:33:19 | 4db95b6829df76cf |
| `train/transcripts/F2853_20261130-054321.txt` | 3027 | 2026-11-30 05:43:27 | 8ce286517e7fb115 |
| `train/transcripts/F946_20261127-124725.txt` | 2638 | 2026-11-27 12:47:33 | 0f63f0d5a99e5f9e |
| `train/transcripts/F948_20261127-125222.txt` | 2181 | 2026-11-27 12:52:28 | 2939bf6f45b6dba9 |
| `train/transcripts/F948_20261127-125825.txt` | 2230 | 2026-11-27 12:58:31 | 43b2eef7525fe210 |
| `train/transcripts/F951_20261127-130835.txt` | 2484 | 2026-11-27 13:08:41 | aab876d4c2cb4516 |
| `train/transcripts/F958_20261127-140206.txt` | 2590 | 2026-11-27 14:02:12 | a5c0d769ddcef063 |
| `train/transcripts/F963_20261127-140924.txt` | 2540 | 2026-11-27 14:09:30 | b3095f28a746210a |
| `train/transcripts/F970_20261127-141616.txt` | 2542 | 2026-11-27 14:16:22 | 16f320344c5a0f22 |
| `train/transcripts/F970_20261127-142059.txt` | 2597 | 2026-11-27 14:21:05 | 0c4c77db616e6c3d |
| `train/transcripts/F972_20261127-142548.txt` | 2545 | 2026-11-27 14:25:54 | 8c7e87d0b91519cd |
| `train/transcripts/F974_20261127-143323.txt` | 2551 | 2026-11-27 14:33:29 | b2d4d992591762af |
| `train/transcripts/F981_20261127-144033.txt` | 2554 | 2026-11-27 14:40:39 | 53f7a8b221e9183c |
| `train/transcripts/R10247_20261206-005214.txt` | 3208 | 2026-12-06 00:52:20 | ae33d15fa145bf05 |
| `train/transcripts/R10310_20261206-010106.txt` | 3227 | 2026-12-06 01:01:12 | b6f237eabeb54769 |
| `train/transcripts/R10315_20261206-010351.txt` | 3228 | 2026-12-06 01:03:57 | e9a14e03f800ac29 |
| `train/transcripts/R10315_20261206-010530.txt` | 3220 | 2026-12-06 01:05:36 | ba8f874cd58a11e2 |
| `train/transcripts/R108751_20261209-204341.txt` | 3372 | 2026-12-09 20:43:47 | 2fc51a8f6585ad07 |
| `train/transcripts/R109660_20261209-212208.txt` | 3332 | 2026-12-09 21:22:14 | 0db46b0360a4a4fa |
| `train/transcripts/R109681_20261209-212453.txt` | 3324 | 2026-12-09 21:24:59 | c4d514a097435c56 |
| `train/transcripts/R113417_20261210-000532.txt` | 3329 | 2026-12-10 00:05:38 | 42590959a77e75f4 |
| `train/transcripts/R113525_20261210-002435.txt` | 3337 | 2026-12-10 00:24:41 | 13dd57954c8112e0 |
| `train/transcripts/R11421_20261206-033836.txt` | 3245 | 2026-12-06 03:38:42 | ee62909136b3df1f |
| `train/transcripts/R11425_20261206-034008.txt` | 3249 | 2026-12-06 03:40:14 | 60d9d99c4e2776b8 |
| `train/transcripts/R115977_20261210-082543.txt` | 3265 | 2026-12-10 08:25:49 | 3f403646c367b4b4 |
| `train/transcripts/R11622_20261206-041240.txt` | 3226 | 2026-12-06 04:12:46 | 9e7cc7df7d281fdd |
| `train/transcripts/R11622_20261206-041300.txt` | 3228 | 2026-12-06 04:13:05 | 84c833b37ccf7d32 |
| `train/transcripts/R11622_20261206-041419.txt` | 3226 | 2026-12-06 04:14:25 | cc1cdcce1fbfbc83 |
| `train/transcripts/R11622_20261206-041508.txt` | 3227 | 2026-12-06 04:15:14 | fc4ccc7b4b86c7b2 |
| `train/transcripts/R11622_20261206-041529.txt` | 3209 | 2026-12-06 04:15:35 | 2e11b5b745d0a581 |
| `train/transcripts/R11622_20261206-041549.txt` | 3211 | 2026-12-06 04:15:55 | a11ef246a63eb82b |
| `train/transcripts/R11622_20261206-041618.txt` | 3217 | 2026-12-06 04:16:24 | 0acf53381cd9fbc8 |
| `train/transcripts/R11622_20261206-041729.txt` | 3218 | 2026-12-06 04:17:35 | 8f7741836373926a |
| `train/transcripts/R11622_20261206-041753.txt` | 3224 | 2026-12-06 04:17:59 | 7969bf9b7e8fef10 |
| `train/transcripts/R117165_20261210-121022.txt` | 3306 | 2026-12-10 12:10:28 | c90674a7419ec637 |
| `train/transcripts/R117172_20261210-121743.txt` | 3326 | 2026-12-10 12:17:49 | cc8f2f1b3c6d6663 |
| `train/transcripts/R117202_20261210-122436.txt` | 3330 | 2026-12-10 12:24:42 | e156584df43b8e97 |
| `train/transcripts/R117202_20261210-122725.txt` | 3323 | 2026-12-10 12:27:31 | e4abade097d851bb |
| `train/transcripts/R11791_20261206-043713.txt` | 3225 | 2026-12-06 04:37:19 | 4a4343e1abc91744 |
| `train/transcripts/R11794_20261206-044148.txt` | 3219 | 2026-12-06 04:41:53 | 0a24c9c02381d190 |
| `train/transcripts/R118036_20261210-144448.txt` | 3370 | 2026-12-10 14:44:54 | 28d0130c2114b23b |
| `train/transcripts/R118036_20261210-144539.txt` | 3367 | 2026-12-10 14:45:45 | 9daaf20f85b7d02a |
| `train/transcripts/R11810_20261206-044524.txt` | 3222 | 2026-12-06 04:45:30 | 17cce34aee1fe1a4 |
| `train/transcripts/R118784_20261210-163131.txt` | 3304 | 2026-12-10 16:31:37 | 45357dcb803cf31d |
| `train/transcripts/R118784_20261210-163239.txt` | 3322 | 2026-12-10 16:32:45 | 10311d31fbd987cd |
| `train/transcripts/R12102_20261206-052417.txt` | 3198 | 2026-12-06 05:24:23 | b3ca1642527f82b2 |
| `train/transcripts/R12102_20261206-053323.txt` | 3303 | 2026-12-06 05:33:29 | f268e36ab6bfcc48 |
| `train/transcripts/R122138_20261211-003450.txt` | 3376 | 2026-12-11 00:34:56 | a57bf3da48e38f12 |
| `train/transcripts/R125637_20261211-083518.txt` | 3329 | 2026-12-11 08:35:24 | 860dfaa829f6e099 |
| `train/transcripts/R127378_20261211-163603.txt` | 3378 | 2026-12-11 16:36:09 | b2d44e0d796ebfb8 |
| `train/transcripts/R127486_20261212-003632.txt` | 3355 | 2026-12-12 00:36:37 | 426cb76f3aec296c |
| `train/transcripts/R136899_20261212-083701.txt` | 3434 | 2026-12-12 08:37:07 | 77ff681c7a4510f2 |
| `train/transcripts/R14080_20261206-114107.txt` | 3238 | 2026-12-06 11:41:13 | 99b39b9ef56ded7a |
| `train/transcripts/R14080_20261206-114209.txt` | 3300 | 2026-12-06 11:42:15 | dee17f98a54fc0d3 |
| `train/transcripts/R14080_20261206-114800.txt` | 3303 | 2026-12-06 11:48:06 | b51c10d905cd6afe |
| `train/transcripts/R14262_20261206-120149.txt` | 3303 | 2026-12-06 12:01:55 | 3eb9e642820fb531 |
| `train/transcripts/R14350_20261206-121405.txt` | 3310 | 2026-12-06 12:14:11 | 39255518c247ccda |
| `train/transcripts/R145492_20261212-163730.txt` | 3384 | 2026-12-12 16:37:36 | 8fa8280793fea788 |
| `train/transcripts/R15588_20261206-151539.txt` | 3231 | 2026-12-06 15:15:45 | 42ca77f64934248b |
| `train/transcripts/R159107_20261213-003754.txt` | 3426 | 2026-12-13 00:38:00 | 94c05d3bdf62edf3 |
| `train/transcripts/R17329_20261206-175332.txt` | 3243 | 2026-12-06 17:53:38 | ab24ccf316ecf8ce |
| `train/transcripts/R17610_20261206-180634.txt` | 3301 | 2026-12-06 18:06:40 | eea37ddaf3598aca |
| `train/transcripts/R176877_20261213-083818.txt` | 3356 | 2026-12-13 08:38:24 | 33a3ac8a589f78e0 |
| `train/transcripts/R190772_20261213-151907.txt` | 3356 | 2026-12-13 15:19:13 | 49498f540a9eaba8 |
| `train/transcripts/R22973_20261206-220836.txt` | 3281 | 2026-12-06 22:08:42 | 423599c7569864e4 |
| `train/transcripts/R23026_20261206-221151.txt` | 3300 | 2026-12-06 22:11:57 | 5246c2c2c8b64ccf |
| `train/transcripts/R23688_20261206-232236.txt` | 3363 | 2026-12-06 23:22:41 | c3a884f9c017bd78 |
| `train/transcripts/R23696_20261206-235647.txt` | 3305 | 2026-12-06 23:56:53 | 5de42b00ab365611 |
| `train/transcripts/R23706_20261207-003041.txt` | 3288 | 2026-12-07 00:30:47 | 1af410713ff03611 |
| `train/transcripts/R24956_20261207-022049.txt` | 3363 | 2026-12-07 02:20:55 | 75a0326f4a1495ed |
| `train/transcripts/R25087_20261207-040527.txt` | 3289 | 2026-12-07 04:05:33 | 82d1cff8ae36492b |
| `train/transcripts/R25405_20261207-045821.txt` | 3294 | 2026-12-07 04:58:27 | 8775e7d19665bc6c |
| `train/transcripts/R25678_20261207-051026.txt` | 3308 | 2026-12-07 05:10:31 | b3d53047ac01c022 |
| `train/transcripts/R25679_20261207-051212.txt` | 3305 | 2026-12-07 05:12:18 | 900e6c6cc7653ad0 |
| `train/transcripts/R26795_20261207-055610.txt` | 3361 | 2026-12-07 05:56:15 | a0eb88837f5237f4 |
| `train/transcripts/R2861_20261205-143534.txt` | 3039 | 2026-12-05 14:35:39 | 3e1cbbef8da6a15c |
| `train/transcripts/R2861_20261205-143658.txt` | 3167 | 2026-12-05 14:37:04 | 0bde3558392f8820 |
| `train/transcripts/R28916_20261207-070648.txt` | 3310 | 2026-12-07 07:06:54 | 9801bbf149ec502e |
| `train/transcripts/R28918_20261207-071139.txt` | 3299 | 2026-12-07 07:11:45 | 7a811816b02b43d2 |
| `train/transcripts/R29212_20261207-073106.txt` | 3303 | 2026-12-07 07:31:12 | d75e03163aa8748e |
| `train/transcripts/R2926_20261205-144631.txt` | 3169 | 2026-12-05 14:46:37 | 89ce035fd7811deb |
| `train/transcripts/R29585_20261207-075205.txt` | 3303 | 2026-12-07 07:52:11 | 52a21891801209f6 |
| `train/transcripts/R29720_20261207-080445.txt` | 3302 | 2026-12-07 08:04:51 | 443ec546eeed87ae |
| `train/transcripts/R29746_20261207-081330.txt` | 3304 | 2026-12-07 08:13:36 | d32e3b8dfe954b6a |
| `train/transcripts/R30001_20261207-083321.txt` | 3306 | 2026-12-07 08:33:27 | 9a0bf8bf40781d80 |
| `train/transcripts/R3020_20261205-150005.txt` | 3168 | 2026-12-05 15:00:11 | 112e06c436d7e92b |
| `train/transcripts/R30242_20261207-085203.txt` | 3302 | 2026-12-07 08:52:08 | 8992c400a18982ad |
| `train/transcripts/R3049_20261205-150838.txt` | 3164 | 2026-12-05 15:08:43 | ea57d8564cb3b3ca |
| `train/transcripts/R31091_20261207-094102.txt` | 3352 | 2026-12-07 09:41:08 | 9b5de455bd272ebc |
| `train/transcripts/R3116_20261205-151919.txt` | 3178 | 2026-12-05 15:19:25 | 7ca1cde777ecdfe1 |
| `train/transcripts/R3116_20261205-152105.txt` | 3177 | 2026-12-05 15:21:11 | 44f95659c1692b28 |
| `train/transcripts/R3116_20261205-153849.txt` | 3178 | 2026-12-05 15:38:54 | 0bdf727cb6f844dc |
| `train/transcripts/R3397_20261205-162814.txt` | 3164 | 2026-12-05 16:28:20 | d7af259cef3d0b2a |
| `train/transcripts/R3397_20261205-163041.txt` | 3177 | 2026-12-05 16:30:47 | 4e61475f6c4b3edc |
| `train/transcripts/R3525_20261205-164429.txt` | 3183 | 2026-12-05 16:44:35 | ce0ac923bbe311fc |
| `train/transcripts/R3525_20261205-164626.txt` | 3180 | 2026-12-05 16:46:32 | cc3e4edb4a3ff9c7 |
| `train/transcripts/R3589_20261205-165510.txt` | 3182 | 2026-12-05 16:55:16 | 0e05558e66c28bc7 |
| `train/transcripts/R3618_20261205-170213.txt` | 3184 | 2026-12-05 17:02:19 | c2126f2b66740e4f |
| `train/transcripts/R3618_20261205-170323.txt` | 3127 | 2026-12-05 17:03:29 | 84bde175b71de726 |
| `train/transcripts/R3688_20261205-170956.txt` | 3179 | 2026-12-05 17:10:02 | 5a30e5ce4a87ff88 |
| `train/transcripts/R3688_20261205-171148.txt` | 3176 | 2026-12-05 17:11:54 | 0c3f4dfdd8dc8a56 |
| `train/transcripts/R3688_20261205-171306.txt` | 3179 | 2026-12-05 17:13:12 | b6c80efd61743d05 |
| `train/transcripts/R3688_20261205-171415.txt` | 3179 | 2026-12-05 17:14:21 | 0071af0ce009ae13 |
| `train/transcripts/R3688_20261205-171502.txt` | 3179 | 2026-12-05 17:15:08 | 41da3899455593b3 |
| `train/transcripts/R3697_20261205-171923.txt` | 3178 | 2026-12-05 17:19:29 | 4a6e218a85288d4a |
| `train/transcripts/R3845_20261205-173938.txt` | 3175 | 2026-12-05 17:39:44 | d428d55140b73a6b |
| `train/transcripts/R3971_20261205-175250.txt` | 3178 | 2026-12-05 17:52:56 | b400e622e60dbf51 |
| `train/transcripts/R3971_20261205-175352.txt` | 3174 | 2026-12-05 17:53:57 | 2e22ba4a5f8c3085 |
| `train/transcripts/R40247_20261207-174127.txt` | 3323 | 2026-12-07 17:41:33 | 1c20c63d62714228 |
| `train/transcripts/R4271_20261205-182202.txt` | 3156 | 2026-12-05 18:22:08 | 779db975adacb12b |
| `train/transcripts/R4271_20261205-182534.txt` | 3181 | 2026-12-05 18:25:40 | 786e380a6f925996 |
| `train/transcripts/R43328_20261207-202828.txt` | 3312 | 2026-12-07 20:28:34 | 1864cec90343a3c2 |
| `train/transcripts/R43403_20261207-203724.txt` | 3313 | 2026-12-07 20:37:30 | c6272091a9decef4 |
| `train/transcripts/R43877_20261207-210336.txt` | 3282 | 2026-12-07 21:03:42 | d6481c3573d963fb |
| `train/transcripts/R4424_20261205-184011.txt` | 3175 | 2026-12-05 18:40:16 | 2a69c58915a28f26 |
| `train/transcripts/R4510_20261205-184841.txt` | 3178 | 2026-12-05 18:48:47 | bcf529e9450f30dd |
| `train/transcripts/R45733_20261207-225642.txt` | 3351 | 2026-12-07 22:56:48 | 70f28a6d9db834f0 |
| `train/transcripts/R45761_20261207-230446.txt` | 3309 | 2026-12-07 23:04:52 | 7bf8430fcf2fe948 |
| `train/transcripts/R4834_20261205-191803.txt` | 3201 | 2026-12-05 19:18:09 | 88edf71359928ea1 |
| `train/transcripts/R5003_20261205-192632.txt` | 3224 | 2026-12-05 19:26:38 | 20d44dd66904dd2f |
| `train/transcripts/R55271_20261208-070631.txt` | 3290 | 2026-12-08 07:06:37 | 8e88a466f7b9b04b |
| `train/transcripts/R5711_20261205-202009.txt` | 3206 | 2026-12-05 20:20:15 | 1ed80231b6fa595c |
| `train/transcripts/R66956_20261208-150656.txt` | 3318 | 2026-12-08 15:07:02 | 4153f93afaf9120a |
| `train/transcripts/R6766_20261205-211823.txt` | 3180 | 2026-12-05 21:18:29 | 3ec59330fc2e6206 |
| `train/transcripts/R6787_20261205-212219.txt` | 3215 | 2026-12-05 21:22:25 | 41e111e3857e4890 |
| `train/transcripts/R6995_20261205-213409.txt` | 3218 | 2026-12-05 21:34:15 | 1f12c91ab7ec583a |
| `train/transcripts/R7256_20261205-214703.txt` | 3218 | 2026-12-05 21:47:09 | 9d6e1b340314eb7f |
| `train/transcripts/R7283_20261205-215334.txt` | 3208 | 2026-12-05 21:53:40 | 6659140ef810ce6d |
| `train/transcripts/R79603_20261208-230711.txt` | 3326 | 2026-12-08 23:07:17 | dc6331fa47e4ac59 |
| `train/transcripts/R8276_20261205-224013.txt` | 3205 | 2026-12-05 22:40:19 | bcea07377f8930ec |
| `train/transcripts/R91867_20261209-070741.txt` | 3275 | 2026-12-09 07:07:47 | 0dfbec4cb4e50fb8 |
| `train/transcripts/R9461_20261205-231300.txt` | 3203 | 2026-12-05 23:13:06 | 0f95683bcf23fa70 |
| `train/transcripts/R9470_20261205-231942.txt` | 3231 | 2026-12-05 23:19:48 | 063cd8fa9b2b218c |
| `train/transcripts/R94711_20261209-094454.txt` | 3333 | 2026-12-09 09:45:00 | 8e924e165240a651 |
| `train/transcripts/R95682_20261209-104023.txt` | 3310 | 2026-12-09 10:40:29 | 23f7360f77ccbbf2 |
| `train/transcripts/R96614_20261209-112617.txt` | 3291 | 2026-12-09 11:26:22 | fc814eb11bb53fb6 |
| `train/transcripts/R96704_20261209-113514.txt` | 3310 | 2026-12-09 11:35:19 | 737a92626043f19c |
| `train/transcripts/R9700_20261205-233158.txt` | 3219 | 2026-12-05 23:32:04 | b6dfd341e149365f |
| `train/transcripts/R97308_20261209-120746.txt` | 3297 | 2026-12-09 12:07:52 | 4da0cf7fedfa8394 |
| `train/transcripts/R9780_20261205-233836.txt` | 3218 | 2026-12-05 23:38:42 | 168edbbd65584022 |
| `train/transcripts/R98004_20261209-124307.txt` | 3291 | 2026-12-09 12:43:13 | 3d9769c3be1ca78b |
| `train/transcripts/R9849_20261205-235212.txt` | 3224 | 2026-12-05 23:52:18 | 9d590c0de87b12d2 |
| `train/transcripts/R9887_20261205-235958.txt` | 3224 | 2026-12-06 00:00:04 | 213518e260c54c3b |
| `train/transcripts/R9920_20261206-000403.txt` | 3226 | 2026-12-06 00:04:09 | 28c2eb1faa473294 |

## 记录文件的开头

### 00-起步.txt

> 记录 00：新角色的起步（捡钱、买水袋、取竹剑、入振远镖局、学招架、灌水）
> 记录时间（本机时钟）：2026-11-27 09:28:33
> 角色：顾星尘（xingchen），新建。以下是游戏指令和游戏的回答。

### B-修复-断线玩家无法自动退出.txt

> 记录 B：源代码修复 —— 断线玩家无法自动退出（2026-11-27 12:08）
> 用户许可（原话）：“如果判定有关键的源代码错误，比如影响功能，可以在留下记录的情况下修改。”
> 本修复只影响断线处理，对“打败於兰天武”没有任何帮助，也不改变任何战斗规则。

### B-赚钱买水袋.txt

> 记录：为买水袋，于 2026-11-27 12:28:28 用 kill 指令杀死雪亭镇的「收破烂的」（经验 10），从尸体上取钱，然后在饮风客栈买水袋和包子。
> > get coin from corpse
> 你找不到 corpse 这样东西。 >

### C-计划修正-训练经济与决斗风险.txt

> C-计划修正：训练经济与决斗风险重新核算（2026-11-27 18:00–19:00）
> 角色：顾星尘（xingchen）。本文件只记录从源码读到的事实、游戏内实测的数据和由此改定的方案；
> 没有改动任何 mudlib 代码或存档。

### D-事件-24小时属性重掷已发生.txt

> D-事件-24小时属性重掷已发生（2026-11-29 16:00）
> 一、经过
> 2026-11-29 15:56 MUD 驱动进程死亡（原因不明，与前几次机器环境问题同类）。

### D-胜利.txt

> 挑战成功：2026-12-13 15:18:57
> 第 1 场。完整游戏输出见 duel/ 目录与 R-训练阶段.txt。

### E-迁移Linux与调度器重写-20261205.txt

> E-迁移到 Linux、驱动修复、调度器重写与重新推算的决斗计划（2026-12-05）
> 角色：顾星尘（xingchen）。本文件记录 2026-12-05 这一天做的事：把包里的项目在这台 Linux 机器上跑起来，
> 读源码核对并修正此前记录里的若干结论，重写训练调度器并实测，按源码逐拍重新模拟与於兰天武的比试并

### F-封山剑派阶段.txt

> 记录 F：封山剑派阶段（打坐、学艺、陪练、刷潜能）
> 记录时间（本机时钟）：2026-11-27 12:42:09
> 角色：顾星尘。以下是游戏指令和游戏的回答（节选）。

### F-训练阶段.txt

> 记录 F：训练阶段（打坐、学艺、练剑、陪练、刷潜能）
> 记录时间（本机时钟）：2026-11-27 13:58:36
> 角色：顾星尘。以下是游戏指令和游戏的回答（节选）。

### G-正循环实测-20261221.txt

> 记录 G：气与内力的“正循环”实测（2026-12-21）
> 记录时间（本机时钟）：2026-12-21 03:36:30
> 起因：用户的问题“探索游戏内的一个可能机制：正循环。就是角色内功内力到达一定程度，气可以转化为内力，内力恢复气，一圈下来还多了点，反复就可以无限多，利用这种机制，可以瞬间学完功夫，practice技能，读完书，你看看有没有可能？”

### H-副本入花紫会-20261221.txt

> 记录 H：顾星尘的副本入花紫会（2026-12-21）
> 记录时间（本机时钟）：2026-12-21 04:05:28
> 角色：顾星尘二（id xingchener）——顾星尘的副本。顾星尘本人和它的存档没有动。

### K-副本训练阶段.txt

> 记录 K：顾星尘二（副本）的训练
> 记录时间（本机时钟）：2026-12-21 04:57:10
> 角色：顾星尘二（花紫会第五代弟子）。以下是游戏指令和游戏的回答（节选）。

### L-副本比试柳淳风.txt

> 记录 L：顾星尘二（副本）与柳淳风的比试
> 记录时间（本机时钟）：2026-12-22 04:53:18
> 角色：顾星尘二。以下是指令和游戏的回答（节选）。

### R-训练阶段.txt

> 记录 R：训练阶段（任务、比试、学艺、练剑）
> 记录时间（本机时钟）：2026-12-05 14:35:31
> 角色：顾星尘。以下是游戏指令和游戏的回答（节选）。

