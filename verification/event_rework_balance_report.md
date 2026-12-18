# EventRework 自定义事件奖励与频率治理报告

> 校验工具：`tools/verify_event_rework_balance.py`  
> 变更脚本：`tools/apply_event_rework_balance.py`

## 校验结果

- 结果：PASSED（errors=0）
- 事件文件：38 个；事件：604 个；选项：1812 个
- MTTH 事件：496 个；triggered-only 事件：108 个
- 共享冷却覆盖：496/496 个 MTTH 事件
- 国别 MTTH：336 个，最小 60 个月；随机池 MTTH：160 个，最小 960 个月；最大 1320 个月
- 含正稳定选项的事件：102 个（上限 120）；正稳定选项：102 个（上限 120）
- 所有选项都给正稳定的事件：0 个（应为 0）
- 正稳定选项缺少 `NOT = { stability = 3 }` 守卫：0 个；正稳定数值 >1：0 个

## 规则摘要

- 国别 MTTH 事件：基础 MTTH 上调为 `max(60, round(旧值 × 2.5))` 个月；
- 随机池事件：基础 MTTH 上调为 `max(960, round(旧值 × 2))` 个月；
- 全部 496 个 MTTH 事件共享 `er_custom_mtth_cd` 冷却（365 天，每国最多每年触发一次 EventRework 自定义随机事件）；
- 正稳定选项只保留在标题/描述涉及稳定、秩序、叛乱、民生、灾害等主题的 90 个事件中，每个事件仅保留 1 个 +1 稳定选项，并加 `NOT = { stability = 3 }` 选项 trigger；其余 530 个正稳定效果改为威望/点数/国库/人力/陆军或海军传统等奖励；
- triggered-only 事件链（108 个）不参与频率冷却改造，保持原触发链。

## 错误

- 无。
