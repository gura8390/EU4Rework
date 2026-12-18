# EU4 Rework：共和制与议会重构代码质量审计

> 审计日期：2026-12-17  
> 审计对象：并行加入的共和/议会模块（`Elections.txt`、`eu4r_republic_*`、议会法案/贿赂、政府改革、支柱四压力系统及配套工具）  
> 审计方式：源码对照、原版 diff、触发器语义核验、工具代码审查、独立校验脚本、全量回归  
> 结论：**主体设计与实现完成度高，但发现一处影响全局事件频率的 P1 冷却语义反转缺陷；已修复并补充校验。**

## 一、审计结论摘要

| 严重度 | 发现 | 状态 |
|---|---|---|
| P1 | 共和/议会新内容的 45 处冷却触发器语义反转（40 风味 + 4 事件 + 1 决议），导致冷却期内反而可重复触发、冷却期满后永久失效 | **已修复** |
| P1 | 同一反转写法存在于既有原版重制层的 46 处 `_cd` 冷却触发器（7 个文件） | **已修复** |
| P1 | 风味事件生成器输出反转写法，且验收脚本只检查 flag/days 存在、不检查语义 | **已修复** |
| P2 | 40 个风味事件 + `eu4r_rep.2`–`.5` 中 38 个事件带 +稳定选项（共 41 个 +稳定选项），仍有稳定度奖励过载风险 | **已治理** |
| P3 | `eu4r_rep.11` 触发条件未限定共和制；决议 tooltip 对“点击后进入事件再选择”的描述不够精确 | **已修复** |
| P3 | 原报告部分数字/表述不准确（如贿赂重构数量、检查数、冷却设置位置） | 已更正报告 |
| P3 | 贿赂合并采用 27 个空同名覆盖文件 + 新 `00_parliament_bribes.txt`，功能正确但维护与兼容成本偏高 | 已记录 |

总体评价：模块的**结构与规格覆盖是完整的**（选举重构、16 法案、111 贿赂保留、政府改革、六档压力、40 风味事件、本地化、工具链均落地），并且 `verify_republic_parliament.py` 的 1,860 项断言、原版 diff 与独立审计总体通过。真正影响玩法的问题集中在**冷却语义**，而不是架构或数值规模。

## 二、P1：冷却触发器语义反转

### 2.1 EU4 语义

`had_country_flag = { flag = X days = N }` 的含义是“flag X 最后一次被设置距今至少 N 天”。正确的冷却触发器应为：

```text
OR = {
    NOT = { has_country_flag = X }
    had_country_flag = { flag = X days = N }
}
```

即“没有设置该 flag，或 flag 已设置满 N 天”才允许触发。

原实现使用：

```text
NOT = { had_country_flag = { flag = X days = N } }
```

其实际语义是“flag 从未设置，或设置距今不足 N 天”，效果完全反转：

- flag 设置后的 N 天内：冷却条件仍为真，事件/决议可反复触发；
- N 天之后：条件变为假，事件/决议永久不再触发；
- 决议/事件原本声明的“每 10 年一次 / 每 30 年一次”实际上变成了“前 N 天可刷，之后永久关闭”。

### 2.2 受影响范围（修复前）

共和/议会新内容 45 处：

- 40 个风味事件：`eu4r_election_flavor.txt` 15 处、`eu4r_parliament_flavor.txt` 15 处、`eu4r_republic_flavor.txt` 10 处（冷却 10950 天）；
- `eu4r_republic_events.txt` 中 `eu4r_rep.2`–`.5` 共 4 处（冷却 3650 天）；
- `eu4r_republic_decisions.txt` 中 `eu4r_rep_wartime_powers` 决议 1 处（冷却 3650 天）。

同源既有问题 46 处（7 个文件）：

- `CorruptionEvents.txt` 15 处；
- `FlavorGBR.txt` 9 处；
- `estate_led_regencies.txt` 7 处；
- `ChineseFactions.txt` 6 处；
- `PersianInfluence.txt` 5 处；
- `EstatePrivilegesAndAgendasEvents.txt` 2 处；
- `flavorDAN.txt` 2 处。

### 2.3 修复方式

- 新增 `tools/fix_cooldown_semantics.py`：
  - 只处理 flag 名包含 `_cd` 的冷却 flag，不触碰原版语义性的 `NOT = { had_country_flag = ... }`（如 `bandit_leader_returns`、`the_myth_lives_on` 等）；
  - 将反转的 `NOT = { had_country_flag = ... }` 改为正确的 `OR = { NOT = { has_country_flag = ... } had_country_flag = { ... } }`；
  - 在每个目标 `set_country_flag = X` 前插入 `clr_country_flag = X`，保证每次触发都从当前时间重新计时；
  - 幂等，可重复运行。
- 修复结果：共修复 **91 处反转触发器**——40 个风味事件由生成器改为正确 OR 触发器与 `immediate` 清除/重设；其余 51 处（4 个 `eu4r_rep.2`–`.5` 事件、1 个 `eu4r_rep_wartime_powers` 决议、46 处既有原版重制层冷却）由 `fix_cooldown_semantics.py` 改写，并补上 87 处 clear-before-set。
- 新增 `tools/verify_cooldown_semantics.py`：扫描全部事件/决议，检查：
  - 所有 `*_cd*` flag 不得再出现反转写法；
  - 必须存在 `NOT = { has_country_flag = X }` 与 `had_country_flag = { flag = X days = N }` 组合；
  - 每个 `set_country_flag = X` 前必须有 `clr_country_flag = X`；
  - 当前结果：**225 个文件、253 个冷却 flag、0 处反转、0 错误，PASSED**。

### 2.4 根因与防回归

- `tools/gen_republic_parliament_flavor.py` 原来直接生成反转写法；已改为正确 OR 触发器，并在 `immediate` 中清除/重设冷却 flag，选项内不再重复设置。
- `tools/verify_republic_parliament.py` 原检查只断言 `flag`/`days` 文本存在，未验证 OR 语义；已升级为同时检查 `NOT = { has_country_flag = ... }`、`had_country_flag = { ... days = ... }` 与 `immediate` 清除/重设，检查数由 1,700 增至 1,792，并在稳定度治理后达到 **1,860**。
- 原有 `tools/apply_cooldowns.py` 与 `tools/apply_cooldowns_batch2.py` 同样会生成反转写法；已改为正确 OR 触发器 + clear/set。
- `tools/verify_vanilla_rework.py` 与 `tools/verify_modernization.py` 的冷却检查已同步改为 OR 语义，避免旧校验继续放行反转写法。

## 三、P2：风味事件的稳定度奖励过载（已治理）

治理前以下新内容未经过类似 EventRework 的奖励预算治理：

- `eu4r_election_flavor.txt`：15 事件，13 个事件有 +稳定选项（13 个选项）；
- `eu4r_parliament_flavor.txt`：15 事件，12 个事件有 +稳定选项（14 个选项）；
- `eu4r_republic_flavor.txt`：10 事件，10 个事件有 +稳定选项（11 个选项）；
- `eu4r_republic_events.txt` 的 `eu4r_rep.2/.3/.5`：3 个事件有 +稳定选项（3 个选项）。

合计治理前 **38 个事件、41 个选项**给正稳定。

已按 EventRework 的同一规则治理：

- 仅保留标题、描述或选项名称命中稳定/秩序/叛乱/民生/灾害等主题关键词的事件；
- 每个事件最多保留 1 个 `add_stability = 1` 选项，并加 `trigger = { NOT = { stability = 3 } }`；
- 其余正稳定效果替换为威望 +5、行政/外交/军事点 +25、国库 +25、人力 +2、陆军/海军传统 +2 等通用奖励，按事件 ID/选项序号确定性选取，避免与选项已有奖励重复。

治理后：40 个风味事件中仅 **10 个事件 / 10 个选项**保留稳定度（选举 4、议会 3、共和 3）；`eu4r_rep.2` 保留 1 个 +1 稳定选项，`eu4r_rep.3/.5` 的稳定度已替换。`eu4r_*` 原生内容的正稳定事件由 43 降至 16，全部自定义事件由 506 降至 118，所有选项都给正稳定的事件保持 0。

实现位置：

- `tools/gen_republic_parliament_flavor.py`：在生成 40 个风味事件时执行稳定度治理；
- `tools/apply_republic_event_balance.py`：治理 `eu4r_rep.2`–`.5`；
- `tools/verify_republic_parliament.py`：新增稳定度预算与 `stability = 3` 守卫断言；
- `tools/audit_custom_event_balance.py`：重新生成审计报告。

## 四、其他质量观察

### 4.1 通过项

- **Elections.txt**：仅事件 700/701 被改写；`elections.707/711/720/721/800` 与原版逐字节一致；新增技术官僚选项、5/2/2 与 5/3/2 候选、年龄、连任 -7/-11、4 年熟练修正均与规格一致。
- **议会法案**：16 项全部可解析、无原版 ID 冲突、本地化齐全、共和制 +4 传统逻辑存在。
- **议会贿赂**：111 个原版 ID 全部保留；`add_years_of_income` 0 处；极端数值封顶；27 个原版同名文件均有覆盖 stub；无 ID 丢失。
- **政府改革**：`02_government_reforms_republics.txt` 与 `06_government_reforms_common.txt` 仅包含预期的 18 处改动；`max_absolutism` 最低 -15；14 项改革补强与报告一致；其余结构/触发器/图标/AI 与原版一致。
- **支柱四**：六档 triggered modifiers 的 potential/trigger 互斥关系正确；欧洲满值、非欧洲按启蒙发展度占比分档、共和制/议会/原始/部落/土著豁免均与描述一致；`on_yearly_pulse` 与变量效果挂钩正确；本地化键与 `desc_` 约定正确。
- **修正与本地化**：新增修正键均能在原版 common 中找到合法用法；本地化文件 44 个 / 7,122 键；新增内容无键冲突。
- **全量回归**：validate、verify_eu4rework、verify_vanilla_rework、verify_income_cap、verify_modernization、verify_republic_parliament、verify_event_rework_balance、verify_cooldown_semantics、lint_event_style、check_localisation_qa、check_ai_weights、verify_merged_content 全部通过；`build.py --deploy` 成功。

### 4.2 P3 级观察（前两项已修复）

1. `eu4r_rep.11`（战后还政）已增加 `government = republic` 触发门槛；战争期间政体改变时不再误触发。
2. `eu4r_rep_wartime_powers_tt` 已改为“打开事件；批准则花费……；也可拒绝授予”，并澄清 `eu4r_rep_technocrat_tt` 的“固定扣 5 点共和传统、国库不少于 50 再扣 50 金币”。
3. 报告/规格文档已更正：贿赂“111 条去恶心化”改为“111 条全部保留，其中 36 条数值/代价重构”；检查数 1,699 → 1,792 → **1,860**；风味事件冷却说明改为 OR 触发器 + `immediate` 清除/重设。`verification/republic_parliament_report.json` 的 `new_loc_keys=101` 仅统计 `eu4r_republic_l_english.yml`，未含风味本地化 262 键，属统计口径问题。
4. 议会贿赂采用“合并 00 文件 + 27 个空同名覆盖文件”的方案；当前功能正确，但对其他模组兼容性和后续维护不如逐文件覆盖直观。
5. 相关工具已统一通过 `tools/eu4_paths.py` 自动探测 Steam 游戏目录与 EU4 用户目录；如自动探测失败，可设置 `EU4_GAME_DIR`、`EU4_USER_DIR`、`EU4_MOD_DIR` 等环境变量覆盖，无需修改源码。

## 五、修复后校验结果

```text
validate.py                     PASSED: 0 errors.
verify_eu4rework.py             VERIFIED: 0 errors. (1014 checks)
verify_vanilla_rework.py        PASSED (Top30 cooldown 30/30)
verify_income_cap.py            verified 826 capped blocks, 0 mismatch(es)
verify_modernization.py         PASSED
verify_republic_parliament.py   PASSED (1860 checks)
verify_event_rework_balance.py  PASSED
verify_cooldown_semantics.py    PASSED (225 files, 253 cooldown flags, 0 inverted)
lint_event_style.py             PASSED (0 errors / 0 warnings)
check_localisation_qa.py        PASSED (0 errors / 0 warnings; 44 files / 7122 keys)
check_ai_weights.py             PASSED (0 errors / 0 warnings)
verify_merged_content.py        PASSED
build.py --deploy               built and deployed to <EU4 用户目录>/mod/EU4Rework
```

相关文件：

- `tools/fix_cooldown_semantics.py`
- `tools/verify_cooldown_semantics.py`
- `tools/apply_republic_event_balance.py`
- `verification/cooldown_semantics_report.md` / `.json`
- `tools/gen_republic_parliament_flavor.py`
- `tools/verify_republic_parliament.py`
- `verification/REPUBLIC_PARLIAMENT_REPORT.md`

## 六、后续事项

本次审计提出的两项后续（风味事件稳定度奖励治理、`eu4r_rep.11` 政体门槛与 tooltip 修正）均已实施；仅保留第 4.2 节中关于贿赂覆盖方案、路径硬编码等非阻塞的维护性观察。
