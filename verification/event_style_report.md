# EU4 Rework：阶段四事件卡视觉规范与 AI/选项 Lint 报告

> 生成工具：`tools/lint_event_style.py`  
> 硬性规则详见项目根目录 `STYLE_GUIDE.md`。

## 1. 统计

| 指标 | 数值 |
|---|---:|
| 扫描事件数 | 5524 |
| `eu4r_*` 自定义事件 | 667 |
| 通用池重制事件（`er_rw_*`） | 45 |
| 原版其他事件 | 4812 |
| 检查选项数 | 2069 |
| 带 `ai_chance` 选项数 | 2069 |

## 2. 校验结果

- 硬错误：**0**
- 警告：0

### 2.1 硬错误明细

- 无。所有 `eu4r_*` 事件标题/描述/选项本地化、图标、`ai_chance` 齐全；所有 `er_rw_*` 重制事件均为双选项且带 AI 权重。

### 2.2 警告明细（抽样前 60 条）

- 无。

## 3. 单选项自定义事件说明

以下自定义事件为通知/结算/技术事件，按规范允许单选项：

- `eu4r_papacy_events.txt:eu4r_papacy.1`
- `eu4r_papacy_events.txt:eu4r_papacy.2`
- `eu4r_papacy_events.txt:eu4r_papacy.10`
- `eu4r_papacy_events.txt:eu4r_papacy.11`
- `eu4r_papacy_events.txt:eu4r_papacy.21`
