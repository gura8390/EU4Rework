# EU4 Rework：EventRework 合并与冲突核验报告

> 生成时间：2026-12-17  
> 合并目标工程：`<仓库根目录>`（模组名 `EU4 Rework`）  
> 合并来源工程：`<EventRework 归档目录>`（保留为备份，不再作为独立模组维护）  
> 目标版本：Europa Universalis IV v1.37.5（固定 `52 汉化` 单主线）

## 1. 合并结论

EventRework 的自定义事件内容已完整并入 EU4 Rework，原版覆盖层不重复复制（EU4 Rework 已持有更完整的 177 文件治理层），所有全局 ID / 命名空间 / 本地化键 / 修正名 / 事件引用冲突检查均为 0。

| 合并项 | 来源 | 处理结果 |
|---|---|---|
| 自定义事件文件 | `EventRework/source/events/event_rework_*.txt`（38 个，604 事件） | 已复制到 `EU4Rework/source/events/` |
| 自定义事件修正 | `EventRework/source/common/event_modifiers/event_rework_*.txt`（38 个，1698 个修正） | 已复制到 `EU4Rework/source/common/event_modifiers/` |
| 自定义本地化 | `EventRework/source/localisation/event_rework_*_l_english.yml`（38 个） | 已复制到 `EU4Rework/source/localisation/` |
| 原版事件覆盖文件 | EventRework 的 177 个原版覆盖文件 | **未重复复制**；EU4 Rework 已持有含 826 处封顶、19 个门控、45 个重制、Top 30 + 16 个冷却的更完整版本 |
| 原版缺失键本地化 | `event_rework_vanilla_loc_fix_l_english.yml`（140 键） | **未重复复制**；EU4 Rework 已有超集 `eu4r_vanilla_loc_fix_l_english.yml`（150 键，含额外 5 个微数值事件选项） |
| 旧模组部署 | `<EU4 用户目录>/mod/EventRework` 与 `EventRework.mod` | 已从游戏 `mod` 目录移出并归档到 `<本地任务临时目录>/EventRework/retired-deployment-20261217\`，避免同一批原版覆盖文件被两个模组同时加载 |

## 2. 合并后工程规模

| 指标 | 数值 |
|---|---:|
| `source/events` 事件文件总数 | 217（177 个原版覆盖 + 40 个自定义文件） |
| 自定义事件文件 | 40（`eu4r_*` 2 个 + `event_rework_*` 38 个） |
| 自定义事件数 | 620（`eu4r_*` 16 + `event_rework_*` 604） |
| 全部事件数（含原版覆盖文件内事件） | 5,470 |
| 自定义事件选项数 | 1,842（全部带 `ai_chance`） |
| 原版覆盖重制事件（`er_rw_*`） | 45（双选项，全部带 `ai_chance`） |
| 源码自定义修正定义数 | 1,718（EventRework 1,698 + EU4Rework `eu4r_md_*` / `eu4r_papacy` 20） |
| 源码自定义修正文件数 | 40（`event_rework_*_modifiers.txt` 38 + `eu4r_*` 2） |
| 源码自定义决议数 | 8（教廷 3 + 现代化改革 5） |
| 源码本地化文件数 | 42 |
| 源码本地化键总数 | 6,754 |

## 3. 冲突核验（`tools/verify_merged_content.py`）

| 检查项 | 结果 |
|---|---|
| 全部顶层事件 ID 全局唯一（含 177 个原版覆盖文件 + 40 个自定义文件） | **0 重复** |
| 自定义事件文件 namespace 声明与事件 ID 前缀一致 | 通过 |
| 自定义事件标题/描述/选项/`custom_tooltip` 本地化键存在 | 0 缺失 |
| 自定义事件图片均为游戏真实 `*_eventPicture` | 0 无效 |
| 自定义 modifier 定义唯一（跨文件无重复） | **0 重复** |
| 自定义 modifier 与原版 modifier 撞名 | **0 撞名** |
| 自定义 modifier 本地化键存在（`eu4r_*` 同时校验 `_desc`） | 0 缺失 |
| `er_` / `eu4r_` 前缀 modifier 引用可解析 | 0 未解析 |
| 决议 ID 唯一且 `_title`/`_desc` 本地化存在 | 通过（8 个决议） |
| 自定义前缀事件引用可解析到源事件；原版引用可解析到源/游戏事件 | 0 未解析 |
| 源码本地化重复键 | **0 重复** |

合并后本地化 QA（`tools/check_localisation_qa.py`）：

- 42 个本地化文件、6,754 个键；其中 6,723 个为新增键，31 个白名单覆盖原版键；意外键碰撞 **0**；缺失引用键 **0**；52 汉化键占用监测 0 冲突；错误 0、警告 0。

合并后事件风格/AI 审计：

- `tools/lint_event_style.py`：扫描 5,470 个事件（自定义 620、重制 45、原版 4,805），检查 1,932 个选项，1,932 个带 `ai_chance`；硬错误 0、警告 0。
- `tools/check_ai_weights.py`：扫描 10,747 个选项；自定义 1,842/1,842 带 `ai_chance`，重制 90/90 带 `ai_chance`，8 个自定义决议均具备 `ai_will_do`；硬错误 0、警告 0。原版覆盖遗留存量（1,625 个多选项缺权重事件、463 个裸 `factor = 0` 选项）继续登记在报告中，不做一次性批量覆写。

## 4. 最终校验与部署

| 命令 | 结果 |
|---|---|
| `python tools/validate.py` | `PASSED: 0 errors.`（264 个 `.txt`、217 个事件文件、2 个决议文件、2 个奇观文件、40 个修正文件、6,754 个本地化键） |
| `python tools/verify_eu4rework.py` | `VERIFIED: 0 errors.`（1,008 项检查） |
| `python tools/verify_vanilla_rework.py` | `PASSED`（封顶 826、门控 19/19、重制 45/45、严苛收敛 10/10、Top 30 冷却 30/30、缺失键 29/29） |
| `python tools/verify_income_cap.py` | `verified 826 capped blocks, 0 mismatch(es)` |
| `python tools/verify_modernization.py` | `PASSED`（第二批冷却 16/16、现代化决议 5/5、事件 10/10、修正 15/15、tooltip 3/3、报告 3/3） |
| `python tools/lint_event_style.py` | `PASSED`（0 错误 / 0 警告） |
| `python tools/check_localisation_qa.py` | `PASSED`（0 错误 / 0 警告） |
| `python tools/check_ai_weights.py` | `PASSED`（0 错误 / 0 警告） |
| `python tools/verify_merged_content.py` | `PASSED: merged content conflict checks passed.` |
| `python tools/build.py --deploy` | 已构建并部署至 `<EU4 用户目录>/mod/EU4Rework` 及 `EU4Rework.mod` |

部署核对：

- 部署目录 `events`：217 个事件文件（177 个原版覆盖 + 40 个自定义文件）；
- `localisation`：42 个本地化文件；
- `decisions`：2 个决议文件；
- `common/event_modifiers`：40 个修正文件；
- 本地化值行经 52 汉化双字节编码编译，运行时值行残留原始 CJK 为 0（`check_localisation_qa.py` 复检通过）；
- 旧 `EventRework` 部署与启动文件已从游戏 `mod` 目录移出归档，当前游戏 `mod` 目录中只保留合并后的 `EU4Rework` 模组及其 `EU4Rework.mod`，不存在两个模组同时加载同一批原版事件文件的冲突。

## 5. 维护说明

- 今后只维护 `<仓库根目录>`；`<EventRework 归档目录>` 仅作为历史备份保留，其原版覆盖层与 `eu4r_vanilla_loc_fix_l_english.yml` 已由 EU4 Rework 的超集替代，无需再单独构建或维护。
- 合并后新增校验工具 `tools/verify_merged_content.py` 已纳入 `STYLE_GUIDE.md` 的提交前检查清单。
- 当前交付状态：**尚欠实测环节，但工程完成**——尚未在 EU4 客户端内实际开局运行验证。
