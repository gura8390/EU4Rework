# EU4 Rework 事件卡与内容规范（阶段四）

> 适用目录：`source/events/`、`source/decisions/`、`source/common/event_modifiers/`、`source/localisation/`
> 校验工具：`tools/lint_event_style.py`、`tools/check_localisation_qa.py`、`tools/verify_vanilla_rework.py`

## 1. 事件卡视觉规范

| 项目 | 规范 |
|---|---|
| 标题 | 使用 `title = <loc key>`；中文标题控制在 24 个汉字以内，直述事件核心冲突或转折。 |
| 描述 | 使用 `desc = <loc key>`；中文 30–600 字，给出背景、利害关系与悬念，不直接泄露最优选项。 |
| 选项文案 | 每项使用 `name = <loc key>`；中文 32 字以内，以动词开头或明确表达立场，玩家不看效果也能理解方向。 |
| 插图 | 仅使用游戏 `interface/*.gfx` 中真实存在的 `*_eventPicture`；新增事件必须显式指定 `picture`，禁止编造图片名。 |
| 隐藏/技术事件 | 仅用于调度、结算、通知的技术事件允许 `hidden = yes` 与单选项；其他事件原则上 2 个以上有意义选项。 |
| 选项格式 | 每个 `option` 必须带 `ai_chance = { factor = ... }`；多选项事件不得全部是裸 `factor = 0`。 |

## 2. 选项与数值规范

1. **有取舍**：通用池事件不得出现单选项纯惩罚；每个选项至少包含“成本 + 收益”或“明确代价换长期收益”。历史灾害/内战/宗教战争等叙事保护事件可按剧情保留重罚，但应提供预警、阶段事件或恢复路径。
2. **数值尺度**：稳定度损失一般不超过 -1/-2；单次腐败增加不超过 1（特殊叙事事件除外）；威望/合法性/点数惩罚优先使用 -10/-25/-50 档，避免随手 -100；所有 `add_years_of_income` 必须走四档封顶框架。
3. **冷却**：高频脉冲/随机事件使用独立 flag 冷却（`er_cd_<id>` 或 `eu4r_cd_<id>`），常规 5–10 年。冷却触发器必须写成 `OR = { NOT = { has_country_flag = X } had_country_flag = { flag = X days = N } }`，不得使用 `NOT = { had_country_flag = ... }`（该写法会让事件在冷却期内可反复触发、冷却期满后永久失效）；每次设置冷却 flag 前先 `clr_country_flag = X` 再 `set_country_flag = X`。
4. **AI 权重**：每个选项都要有 `ai_chance`；按设计意图写 30/50/50、45/55 等可解释比例，避免大量默认 1 权重和所有选项同值。
5. **触发条件**：文化/宗教/区域错位事件要么正确门控，要么改为跨文化中性文本；新增事件挂到脉冲池前先登记到池预算。
6. **自定义事件频率预算**：EventRework 自定义 MTTH 事件须共用 `er_custom_mtth_cd`（365 天）国家冷却，限制每国每年最多触发一次 EventRework 随机事件；国别 MTTH 下限 60 个月，随机池 MTTH 下限 960 个月；triggered-only 事件链不套用随机冷却。
7. **稳定度奖励预算**：稳定度不得作为通用奖励；只有标题/描述涉及稳定、秩序、叛乱、民生、灾害等主题的事件可保留 +1 稳定选项，且每个事件最多保留 1 个，并加 `trigger = { NOT = { stability = 3 } }`；其余正稳定效果改为威望、君主点数、国库、人力、陆军/海军传统等奖励，禁止出现所有选项都给稳定度的事件。

## 3. 本地化规范

- 源码 `source/localisation/*_l_english.yml` 保持可读 UTF-8，首行 `l_english:`，每行 ` key:0 "中文"`。
- 不要把中文引号写成英文双引号；中文标点使用全角，中文之间不要混用 ASCII 的 `, ; :`。
- 新增内容只使用新键，前缀 `eu4r_`；需要覆盖原版/52 汉化键时，统一登记在 `eu4r_vanilla_loc_fix_l_english.yml`（白名单）并由 `tools/check_localisation_qa.py` 监控。
- 动态变量成对出现：`[...]`、`$...$`、`§...§`；构建后运行时值行不得残留原始 CJK 字节。
- 非直观的隐藏效果、随机结果、脚本化效果必须用 `custom_tooltip = <key>` 明确说明；`decisions` 的复杂效果使用 `custom_tooltip` 概述成本、修正与事件链。

## 4. 事件链与面板规范

- 国家现代化改革采用“决议入口 + 两步事件链 + 永制/折中修正”模式：决议展示成本与总览 tooltip，事件一选择推进方式，事件二结算并在永久修正间取舍。
- 每个改革决议的潜在条件中必须有完成/进行中 flag 门槛，避免重复刷取；事件结算必须清除进行中 flag 并置完成 flag。
- 国家改革面板的入口统一使用 `eu4r_md_` 前缀，修正统一放在 `source/common/event_modifiers/eu4r_modernization_modifiers.txt`，本地化放在 `eu4r_modernization_l_english.yml`。

## 5. 通知与刷屏治理

- 高频 `on_action` 池事件只对审计清单内的 Top 事件加冷却，不一次性重写全部周期池候选。
- 低价值微数值事件优先升级为带取舍的双选项；纯通知事件若无可玩内容，优先合并/隐藏，而不是继续堆文本。
- 新增脉冲池事件必须先在 `verification/event_pool_budget.md` 登记其池、权重与期望触发频率。
- EventRework 自定义事件的频率/稳定度奖励治理由 `tools/apply_event_rework_balance.py` 与 `tools/verify_event_rework_balance.py` 维护；修改后必须重跑 `tools/audit_custom_event_balance.py` 并更新报告。

## 6. 提交前检查清单

```powershell
python tools/validate.py
python tools/verify_eu4rework.py
python tools/verify_vanilla_rework.py
python tools/verify_event_rework_balance.py
python tools/verify_cooldown_semantics.py
python tools/lint_event_style.py
python tools/check_localisation_qa.py
python tools/audit_event_pool_budget.py
python tools/audit_custom_event_balance.py
python tools/check_ai_weights.py
python tools/verify_merged_content.py
python tools/build.py --deploy
```

任何硬错误必须先归零再构建部署。
