# EU4 Rework：EventRework 自定义事件奖励与触发频率治理报告

> 实施日期：2026-12-17  
> 范围：`source/events/event_rework_*.txt`（38 个文件、604 个 EventRework 自定义事件）  
> 治理脚本：`tools/apply_event_rework_balance.py`（幂等）  
> 验收脚本：`tools/verify_event_rework_balance.py`  
> 审计脚本：`tools/audit_custom_event_balance.py`  
> 备份：`<本地任务临时目录>/EventRework/balance-governance-20261217/backup-events`

## 一、治理前问题

治理前审计（`verification/custom_event_balance_audit.json`）：

| 指标 | 治理前 |
|---|---:|
| EventRework 事件 | 604 |
| EventRework 选项 | 1,812 |
| 至少有一个 +稳定选项的事件 | 463 / 604 |
| 所有选项都给 +稳定的事件 | 8 |
| 正稳定选项数 | 612 |
| MTTH 事件 / triggered-only 事件 | 496 / 108 |
| 带冷却的 EventRework 事件 | 160（仅随机池） |
| 国别 MTTH 范围 | 6–132 个月（中位数 60） |
| 随机池 MTTH 范围 | 480–660 个月 |
| 正稳定选项在国别事件 / 随机池 | 361 / 251 |

原问题：合并后的 EventRework 自定义事件没有纳入阶段一事件预算治理，导致国别事件开局集中触发、随机池事件长期叠加频率偏高，且稳定度被作为通用奖励大量发放，达到 +3 上限后继续溢出。

## 二、已实施的治理规则

### 1. 触发频率治理（496 个 MTTH 事件）

- **国别 MTTH 事件（336 个）**：基础 MTTH 调整为 `max(60, round(旧值 × 2.5))` 个月。治理后范围 60–330 个月（中位数 150 个月），开局爆发被摊开。
- **随机池事件（160 个）**：基础 MTTH 调整为 `max(960, round(旧值 × 2))` 个月。治理后范围 960–1320 个月（80–110 年）；原有每事件 30 年独立冷却保留。
- **共享国家冷却**：全部 496 个 MTTH 事件新增 `er_custom_mtth_cd`（365 天）共享冷却：
  - trigger 增加：`OR = { NOT = { has_country_flag = er_custom_mtth_cd } had_country_flag = { flag = er_custom_mtth_cd days = 365 } }`；
  - immediate 增加 `clr_country_flag = er_custom_mtth_cd` 与 `set_country_flag = er_custom_mtth_cd`。
  - 效果：同一国家在任意 365 天内最多触发一次 EventRework 自定义 MTTH 随机事件，控制总事件流而不是只靠单事件 MTTH。
- **triggered-only 事件链（108 个）**：不套用随机冷却，保持原有事件链、决议或事件触发方式，避免破坏链式叙事与玩家主动触发的流程。

### 2. 稳定度奖励治理

- 保留稳定的判断标准：事件中文标题、描述或选项名称命中稳定/秩序/叛乱/民生/灾害等主题关键词（`稳定、秩序、治安、民变、叛乱、动乱、民怨、民心、安抚、赈、灾、荒、疫、饥、太平、和平、安定、团结、守法、民生、社会、起义、抗议、罢工、民情、乡民、百姓、水利、治理、饥荒、流民、匪`）。
- 对命中主题的事件：仅保留第一个含正稳定选项中的 **1 条 `add_stability = 1`**；若原值为 2 则收敛为 1；该选项增加：
  ```text
  trigger = {
      NOT = { stability = 3 }
  }
  ```
  稳定度达到 +3 时该选项不再出现，避免溢出浪费。
- 对未命中主题的事件：移除全部正稳定效果。
- 所有被移除的正稳定效果（518 条）替换为以下通用奖励之一，按事件 ID、选项序号与已有效果确定性选取，避免与选项已有奖励重复：
  - `add_prestige = 5`
  - `add_adm_power = 25`
  - `add_dip_power = 25`
  - `add_mil_power = 25`
  - `add_treasury = 25`
  - `add_manpower = 2`
  - `add_army_tradition = 2`
  - `add_navy_tradition = 2`

### 3. 实施结果

`tools/apply_event_rework_balance.py` 执行统计：

```text
files=38, events=604, mtth_changed=496, cooldown_events=496,
stability_kept=102, stability_replaced=518, stability_guard_added=102
```

治理前后对比：

| 指标 | 治理前 | 治理后 |
|---|---:|---:|
| 至少有一个 +稳定选项的事件 | 463 | 102 |
| 所有选项都给 +稳定的事件 | 8 | 0 |
| 正稳定选项数 | 612 | 102 |
| 带冷却的 EventRework 事件 | 160 | 496（全部 MTTH 事件） |
| 国别 MTTH 最小–最大（月） | 6–132 | 60–330 |
| 随机池 MTTH 最小–最大（月） | 480–660 | 960–1320 |
| 正稳定选项带稳定度 +3 守卫 | 0 | 102 / 102 |
| EventRework 事件数 / 选项数 | 604 / 1,812 | 604 / 1,812（不变） |

## 三、验收结果

`tools/verify_event_rework_balance.py` 专项验收通过：

- 38 个文件、604 个事件、1,812 个选项保持不变；
- 496 个 MTTH 事件全部具备共享冷却 trigger 与 immediate；
- 108 个 triggered-only 事件未被误加共享冷却；
- 国别 MTTH 最小值 60 个月，随机池 MTTH 最小值 960 个月；
- 正稳定事件 102 个、正稳定选项 102 个，均在上限 120 内；
- 所有选项都给正稳定的事件 0 个；
- 正稳定选项缺少 `NOT = { stability = 3 }` 守卫 0 个；正稳定数值 >1 的 0 个。

其他回归校验（治理后全部通过）：

```text
validate.py                  PASSED: 0 errors.
verify_eu4rework.py          VERIFIED: 0 errors. (1014 checks)
verify_vanilla_rework.py     PASSED
verify_income_cap.py         verified 826 capped blocks, 0 mismatch(es)
verify_modernization.py      PASSED
verify_republic_parliament.py PASSED (1700 checks)
lint_event_style.py          PASSED (0 errors / 0 warnings; 5524 events)
check_localisation_qa.py     PASSED (0 errors / 0 warnings; 44 files / 7122 keys)
check_ai_weights.py          PASSED (0 errors / 0 warnings; 1979 options)
verify_merged_content.py     PASSED
audit_event_pool_budget.py   report regenerated
audit_custom_event_balance.py report regenerated
build.py --deploy            built and deployed to <EU4 用户目录>/mod/EU4Rework
```

相关报告：

- `verification/event_rework_balance_report.md` / `.json`
- `verification/custom_event_balance_audit.md` / `.json`
- `verification/EVENT_FREQUENCY_ANALYSIS.md`（治理前原因分析）

## 四、范围说明与后续

- 本次仅治理 EventRework 的 604 个自定义事件（`event_rework_*.txt`）；
- 未改动原版覆盖事件层的奖励结构（45 个重制事件中仍有 25 个带 +1 稳定选项）与 `eu4r_*` 原生内容（教廷、现代化、共和/议会）；后续审计修复了原版重制层 46 处冷却触发器语义反转，见 `REPUBLIC_PARLIAMENT_CODE_AUDIT.md`；
- 并行加入的共和/议会 40 个风味事件与 `eu4r_rep.2`–`.5` 不在本次 EventRework 范围内；后续已按同一稳定度预算规则完成治理（正稳定事件由 38 降至 11），见 `REPUBLIC_PARLIAMENT_CODE_AUDIT.md`；
- 备份事件文件位于 `<本地任务临时目录>/EventRework/balance-governance-20261217/backup-events`，可随时对照或回滚。
