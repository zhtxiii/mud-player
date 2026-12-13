# 东方故事Ⅱ（ES2 mudlib）：不作弊打败於兰天武的全过程

一个只发普通游戏指令的 telnet 机器人，带着角色**顾星尘**在《东方故事Ⅱ》里从零练了 **16 天 5 小时 51 分**
（2026-11-27 09:28 建号 → 2026-12-13 15:18:50），不改存档、不动源码，在水烟阁正厅的**第一场比试**里打败了
传功使「大天邪」**於兰天武**。打赢时经验 190,772，封山剑法 123，全程死亡 0 次。

这个仓库是整件事的全貌：游戏、机器人、每一份证据，以及一份 35 页的报告。

**报告：[`report-20261213/顾星尘攻略全记录-20261213.pdf`](report-20261213/顾星尘攻略全记录-20261213.pdf)**
——任务、探索、打法的形成、困难与意外、反思、十三张游戏截图、模型能力的说明。

## 目录

| 路径 | 是什么 |
| --- | --- |
| `MUD-ES2/` | 游戏：FluffOS 驱动的配置、ES2 mudlib（1,816 个 LPC 文件）、网页客户端。是 [zhtxiii/MUD-ES2](https://github.com/zhtxiii/MUD-ES2) 在提交 `9271cfd` 的全部 2,769 个文件，也就是训练期间服务器实际运行的那一份（仓库里的 `fluffos_src` 只是另一个仓库的子模块引用，不在其中）；游戏的提交历史在那个仓库里 |
| `bot/` | 机器人：调度器 `tx_run.py`、比武代码 `tx_duel.py`、补丁与演练 `tools/`、每个补丁之前的备份 `backups/` |
| `bot/logs/` | 运行记录：每一班会话的原始日志（逐字节，含颜色码）、`long.out`、逐项活动 `run_events.log`、比武实验室六个替身角色的记录 |
| `evidence/` | 证据：从 `INDEX.md` 进；`於兰天武/E-迁移Linux与调度器重写-20261205.txt` 是 12-05 起的工作日志（写报告时 3,126 行，更正都在原地用【】标出）；`duel/` 是打赢那一场的逐字记录与存档副本 |
| `report-20261213/` | 报告的 PDF、生成它的脚本、十三张截图及其来源清单 |
| `run/` | 启动与停止脚本、systemd 用户单元 |
| `README-迁移说明.md` | 12-05 迁移到 Linux 的详细说明（环境、调度器、问题清单） |

## 怎么读

1. 先看报告（35 页）。每一句话都能在 `evidence/` 和 `bot/logs/` 里找到出处，报告附录 B 列了入口。
2. 原始会话日志在仓库里是 xz 压缩的（485 个文件，压前 464 MB）。要看时还原，解开后与当时写下的逐字节相同：

   ```bash
   bash bot/tools/unpack_logs.sh
   python3 -X utf8 bot/tools/rawview.py bot/logs/xingchen/session-20261213-083830.raw.log show 296595 296623   # 打赢的那一场
   ```

3. 游戏的规则是从源码里读出来的，`evidence/於兰天武/` 下的各份记录都写着文件、函数、行号。

## 怎么跑

- **游戏服务器**：`run/start-mud.sh`（监听 127.0.0.1:4000）。驱动和 ICU 数据不在仓库里：把 FluffOS `2026.1101`
  的 linux-static 版和 ICU 73.2 的 `icudt73l.dat` 放到 `_downloads/fluffos-2026.1101/` 下，位置见脚本开头。
  systemd 用户单元在 `run/systemd-user/`。
- **机器人**：密码不随仓库发布。复制 `bot/secrets.example.json` 为 `bot/secrets.json` 并填上密码；Bark 推送的
  设备密钥放在 `bot/tools/bark.key`（或环境变量 `BARK_KEY`）。之后 `python3 -X utf8 bot/tx_run.py [分钟]`。
- **重新生成报告**：`~/.venvs/zcode-pdf/bin/python -X utf8 -W ignore report-20261213/build/build_report.py`
  （需要 ReportLab、pypdf、PyMuPDF、fontTools 和系统里的 Noto Sans CJK；字体由 `bot/tools/cjk_ttf.py` 现转）。
  报告脚本里的项目根目录是写死的本机路径（`report_lib.py` 的 `ROOT`），换机器要改。

## 这份公开副本和原始目录的差别

只做了四件事，原始文件一个都没有改：

1. 去掉密钥：Bark 设备密钥、两个游戏账号的密码、比武实验室替身的密码、建号时填的电子邮箱，以及证据里两份登录存档副本的密码哈希。代码改为从未发布的
   `bot/secrets.json`、`bot/tools/bark.key` 读取；文档里换成占位符。生成这份副本的脚本是 `bot/tools/publish_export.py`，
   它最后会整棵树再查一遍，确认一个密钥都不剩。
2. 不带 `_downloads/`（1.2 GB 的第三方下载）和报告的中间产物（转换出来的字体、页图、试排文件）。
3. 原始会话日志逐个 xz 压缩。
4. `MUD-ES2/` 取的是已推送的那一版（`9271cfd`），运行期日志 `mudlib/log/` 与存档 `mudlib/data/` 不在其中。

## 谁做的

练功的规则、机器人和这份报告由智能体 ZCode 完成；2026-12-05 16:48 之后的记录写明所用模型是 GLM-5.4，
更早的记录（11-25 到 11-30）没有写明。几处拿不准算不算作弊的地方由仓库主人裁定，原话收在报告第一章。
