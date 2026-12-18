# EU4 Rework：阶段四 AI 权重审计报告

> 生成工具：`tools/check_ai_weights.py`  
> 范围：全部 `source/events/*.txt` 与 `source/decisions/*.txt`。

## 1. 总览

| 指标 | 数值 |
|---|---:|
| 扫描事件总数 | 5524 |
| `eu4r_*` 自定义事件 | 667 |
| `er_rw_*` 通用池重制事件 | 45 |
| 原版其他覆盖事件 | 4812 |
| 检查选项总数 | 10918 |
| 自定义事件选项 / 带 `ai_chance` | 1979 / 1979 |
| 重制事件选项 / 带 `ai_chance` | 90 / 90 |
| 原版覆盖多选项事件缺 `ai_chance`（遗留存量） | 1627 |
| 原版覆盖裸 `factor = 0` 选项（遗留存量） | 466 |
| 检查决议数 | 10 |

## 2. 硬性检查结果

- 硬错误：**0**
- 警告：0

- 无。所有 `eu4r_*` 自定义事件与 `er_rw_*` 重制事件的每个选项均有 `ai_chance`；无负权重；无“全部选项裸 `factor = 0`”的死事件；所有自定义决议均有 `ai_will_do`。

## 3. 已处理与遗留说明

### 3.1 本轮已确保

- 所有 `eu4r_*` 自定义事件（教廷 6 个 + 现代化改革 10 个）的全部选项都有显式 `ai_chance`。
- 所有 `er_rw_*` 重制的 45 个通用池事件全部为双选项，选项权重明确（多数 45/55 或 50/50，教廷金库 5 选项 30/25/25/10/5）。
- 所有 `eu4r_*` 决议都配置 `ai_will_do`；`eu4r_check_curia_score` 与 `eu4r_seize_papal_regency` 为有意的玩家专用/信息面板决议，权重为 0 并列入白名单。
- 现代化改革面板 5 个决议 `ai_will_do` 均为 factor 20，允许 AI 国家也推进改革。

### 3.2 遗留存量（明确不在本轮批量覆写）

- 原版覆盖文件中仍有 **1627** 个多选项事件至少有一个选项缺少 `ai_chance`，以及 **466** 个裸 `factor = 0` 选项。
- 处理策略：保持原版 AI 默认权重（缺省等价于 1），优先通过内容重制与冷却治理减少无效事件；仅在后续专项批次对高频池事件逐批补权重，避免一次性改写数千选项导致 AI 行为不可控。
- 本报告保留前 25 个遗留缺权重样例与裸零权重样例，供后续批次建立精确清单。

### 3.3 遗留缺 `ai_chance` 多选项事件样例（前 25）

- `Anglican_events.txt:anglican_events.2`
- `Anglican_events.txt:anglican_events.3`
- `Anglican_events.txt:anglican_events.4`
- `Anglican_events.txt:anglican_events.5`
- `Anglican_events.txt:anglican_events.7`
- `Anglican_events.txt:anglican_events.8`
- `Anglican_events.txt:anglican_events.9`
- `Anglican_events.txt:anglican_events.10`
- `Anglican_events.txt:anglican_events.11`
- `Anglican_events.txt:anglican_events.12`
- `Anglican_events.txt:anglican_events.13`
- `Anglican_events.txt:anglican_events.15`
- `AoWEvents.txt:aow_events.1`
- `AoWEvents.txt:aow_events.12`
- `AoWEvents.txt:aow_events.15`
- `AoWEvents.txt:aow_events.16`
- `AoWEvents.txt:aow_events.17`
- `AoWEvents.txt:aow_events.18`
- `AoWEvents.txt:aow_events.19`
- `AoWEvents.txt:aow_events.20`
- `AoWEvents.txt:aow_events.22`
- `AoWEvents.txt:aow_events.23`
- `AoWEvents.txt:aow_events.25`
- `AoWEvents.txt:aow_events.28`
- `AoWEvents.txt:aow_events.29`

### 3.4 遗留裸 `factor = 0` 选项样例（前 25）

- `Anglican_events.txt:anglican_events.14 option #2`
- `Buddhism.txt:buddhism_events.19 option #3`
- `Buddhism.txt:buddhism_events.31 option #2`
- `Buddhism.txt:buddhism_events.33 option #2`
- `CentralAfrican.txt:central_african.14 option #2`
- `ColonialNation.txt:colonial_nation.75 option #2`
- `ColonialNation.txt:colonial_nation.76 option #2`
- `ColonialNation.txt:colonial_nation.77 option #2`
- `ColonialNation.txt:colonial_nation.184 option #1`
- `ConsortEvents.txt:consort_events.202 option #5`
- `disaster_CivilWar.txt:civil_war.5 option #2`
- `disaster_CivilWar.txt:civil_war.10 option #2`
- `disaster_ming_crisis.txt:ming_crisis.4 option #2`
- `disaster_ming_crisis.txt:ming_crisis.5 option #2`
- `disaster_ming_crisis.txt:ming_crisis.5 option #3`
- `disaster_ming_crisis.txt:ming_crisis.5 option #4`
- `disaster_ming_crisis.txt:ming_crisis.6 option #2`
- `disaster_ming_crisis.txt:ming_crisis.10 option #2`
- `disaster_ming_crisis.txt:ming_crisis.11 option #2`
- `disaster_ottoman_power_struggle.txt:eyalet_rebellion_events.7 option #2`
- `disaster_ottoman_power_struggle.txt:eyalet_rebellion_events.7 option #3`
- `disaster_ottoman_power_struggle.txt:eyalet_rebellion_events.9 option #2`
- `disaster_ottoman_power_struggle.txt:eyalet_rebellion_events.9 option #3`
- `disaster_ottoman_power_struggle.txt:eyalet_rebellion_events.11 option #2`
- `disaster_ottoman_power_struggle.txt:eyalet_rebellion_events.11 option #3`

### 3.5 极端权重样例（factor > 1000）

- `Anglican_events.txt:anglican_events.14 factor=10000`

## 4. 决议 AI 权重明细

- 玩家专用/信息面板白名单（factor = 0）：eu4r_check_curia_score, eu4r_seize_papal_regency
- 未列入白名单的零权重决议：无
