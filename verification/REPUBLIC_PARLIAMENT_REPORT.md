# EU4 Rework：共和制与议会系统重构（四大支柱 + 40 事件扩充）实施与验收报告

> 工程目录：`<local-path>`  
> 目标版本：Europa Universalis IV v1.37.5 + 52 汉化单主线  
> 规格依据：`REPUBLIC_PARLIAMENT_SPEC.md`、`STYLE_GUIDE.md`、`LOCALISATION_GLOSSARY.md`  
> 报告日期：2026-12-17

---

## 一、交付概览

本轮在既有教廷、奇观、现代化改革与事件治理层基础上，完成共和制与议会系统四大支柱的全部落地：

| 支柱 | 交付内容 | 规模 |
|---|---|---|
| 支柱一：共和制选举与执政官养成 | 改写原版选举事件 700/701；新增跨党派技术官僚选项；连任减负与 4 年熟练修正；常驻内阁辅政决议；4 个共和风味事件 | 2 个主选举事件、1 决议、5 事件（`eu4r_rep.1`–`.5`）、4 个专属修正 |
| 支柱二：议会重构 | 16 项四大体系战略级法案；111 条议会贿赂定义全部保留（其中 36 条数值/代价重构）；战时特别全权决议与战后还政事件链 | 16 法案、1 决议、2 事件（`.10`/`.11`）、4 个战时/战后修正 |
| 支柱三：政府改革与专制主义破局 | 基础共和制专制惩罚 -40 → -15；中后期宪政/议会/官僚改革补强；可复现生成脚本 | 2 个政府改革文件、14 项改革补强 |
| 支柱四：无议会旧制度时代宪政压力 | 六档互斥递进的 `triggered_modifiers`；欧洲启蒙诞生即满值，非欧洲按启蒙省份发展占比 25/50/75/100% 分档；开议会或转型共和制立即解除，共和制双重豁免 | 1 个文件、6 档修正、1 个脚本效果、6 个新增本地化键（相对上一版） |
| 风味事件扩充 | 选举/竞选 15 个、议会制 15 个、共和日常治理 10 个，共 40 个 3 选项事件；每个 30 年独立冷却、80–180 字描述；稳定度奖励已按主题预算治理 | 3 个事件文件、31 个配套事件修正、1 个本地化文件 |

新增内容全部使用 `eu4r_rep_` / `eu4r_parl_` 前缀，本地化全部为新增键，不占用原版或 52 汉化已有键。

---

## 二、支柱一：共和制选举与执政官养成

### 1. 原版选举 `Elections.txt` 重构

文件：`source/events/Elections.txt`（以原版为基线，仅重建事件 `700` 与 `701` 的候选人与连任部分）。

- **基础候选人**：行政/外交/军事三类候选人由原版 `4/1/1` 提升为 **`5/2/2`**。
- **良政推举分支**：当 `republican_tradition = 80` 时，通过 `if / else` 分支将候选人提升为 **`5/3/2`**（专长 5 点，另两项分别为 3 点与 2 点），并附 `custom_tooltip = eu4r_rep_high_tradition_tt`。
- **年轻化年龄**：三类常规候选人统一 `min_age = 26`、`max_age = 36`。
- **第 4 选项跨党派技术官僚**（`eu4r_rep_technocrat_option`）：
  - 能力 **`4/4/4`**，年龄 28–34 岁；
  - 扣除 5 点共和传统；国库 ≥50 时扣除 50 金币，国库不足时仅扣传统；
  - 附 `custom_tooltip = eu4r_rep_technocrat_tt`。
- **连任减负**：4 年制连任扣除由 `-10` 收敛至 **`-7`**，附加选举成本分支由 `-15` 收敛至 **`-11`**。
- **施政熟练修正**：连任时获得 4 年（1460 天）修正 `eu4r_rep_experienced_executive`（`adm_tech_cost_modifier = -0.05`、`idea_cost = -0.05`、`advisor_cost = -0.10`）。
- **兼容性**：事件 `elections.707/711/720/721/800`（殖民地选举、荷兰执政、彩票选举等）与原版逐字节一致，特殊政体兼容逻辑保持不变。

### 2. 元老院专家委员会 / 内阁辅政

- 常驻决议 `eu4r_rep_cabinet_counsel`（`source/decisions/eu4r_republic_decisions.txt`）：
  - `potential` 仅 `government = republic` 且未持有 `has_ruler_flag = eu4r_rep_cabinet_used` 时可见；
  - 每届执政官限用一次，通过执政官 flag 精确控制；
  - 决议本身不扣资源，费用在事件 `eu4r_rep.1` 选项结算。
- 事件 `eu4r_rep.1` 四选一：
  - 行政专家团：`change_adm = 1`，4 年 `eu4r_rep_adm_council`（税收 +5%、州维护费 -15%）；
  - 外交商贸团：`change_dip = 1`，4 年 `eu4r_rep_dip_council`（贸易效率 +5%、外交声望 +1）；
  - 军务参谋团：`change_mil = 1`，4 年 `eu4r_rep_mil_council`（陆军士气 +5%、陆军传统 +0.5）；
  - 前三项均消耗 75 金币与 3 点共和传统并设置 `set_ruler_flag = eu4r_rep_cabinet_used`；
  - 「暂不召开」不消耗资源、不设置 flag，可保留机会。
- 4 个共和风味与政治互动事件 `eu4r_rep.2`–`.5`：市政厅修缮、公民监察、行会与大学请愿、平民精英晋升；均带共和制触发、两选项取舍、`ai_chance` 与 10 年独立冷却（`eu4r_cd_rep_2`–`5`）。

---

## 三、支柱二：议会大刀阔斧重构

### 1. 16 项战略级大法案

文件：`source/common/parliament_issues/eu4r_parliament_issues.txt`。

- 每项均包含 `effect`、`modifier`、`chance`、`ai_will_do`；
- `effect` 中对 `government = republic` 自动追加 `add_republican_tradition = 4`；
- 完整中文名与说明见 `source/localisation/eu4r_republic_l_english.yml`。

| # | 关键词 | 法案 | 修正 |
|---|---|---|---|
| 1 | `eu4r_parl_standing_army` | 《国家常备军法案》 | 陆军上限 +10%、陆军维护费 -10%、最大专制主义 +15 |
| 2 | `eu4r_parl_fiscal_audit` | 《中央财政审计法案》 | 建造花费 -10%、年度腐败 -0.05、税收 +10% |
| 3 | `eu4r_parl_civil_service` | 《法治文官录用法案》 | 行政效率 +5%、顾问花费 -15%、改革进度 +15% |
| 4 | `eu4r_parl_provincial_charter` | 《行省自治协调宪章》 | 自治度 -5%、治理容量 +15%、全国不安 -1 |
| 5 | `eu4r_parl_chartered_company` | 《特许股份公司法案》 | 商人 +1、贸易效率 +15%、贸易力量 +10% |
| 6 | `eu4r_parl_national_debt` | 《国家公债与贴现法案》 | 利息 -1、通胀削减 +5%、生产效率 +10% |
| 7 | `eu4r_parl_customs_union` | 《国内关税统一法案》 | 贸易转向 +20%、商队力量 +20%、发展成本 -5% |
| 8 | `eu4r_parl_standard_currency` | 《国家造币与度量法案》 | 贸易品规模 +10%、税收 +5% |
| 9 | `eu4r_parl_maritime_mobilization` | 《海事总动员法案》 | 海军上限 +15%、重型/轻型舰战力 +10%、水兵恢复 +25% |
| 10 | `eu4r_parl_artillery_corps` | 《炮兵与工兵制式法案》 | 炮兵战力 +10%、攻城能力 +10%、火炮花费 -10% |
| 11 | `eu4r_parl_national_conscription` | 《国民兵役与后备法案》 | 人力 +15%、人力恢复 +15%、补充速度 +15% |
| 12 | `eu4r_parl_fortress_budget` | 《要塞防务预算案》 | 要塞维护费 -20%、防御 +15%、驻军 +20% |
| 13 | `eu4r_parl_public_universities` | 《公立大学与专利法案》 | 科技成本 -5%、理念成本 -5%、思潮传播 +15% |
| 14 | `eu4r_parl_civic_toleration` | 《公民宽容与宗教宪章》 | 异端容忍 +2、异教容忍 +2、全国不安 -2 |
| 15 | `eu4r_parl_free_press` | 《出版自由与报刊法案》 | 创新获得 +25%、月度辉煌 +1、威望 +0.5 |
| 16 | `eu4r_parl_civic_infrastructure` | 《市政水利与卫生法案》 | 发展成本 -10%、建造时间 -15%、繁荣增长 +25% |

### 2. 议会贿赂去恶心化

文件：`source/common/parliament_bribes/00_parliament_bribes.txt`（由原版 27 个文件合并重构，111 个定义全部保留）。

- 所有 `add_years_of_income` 替换为固定国库金额，彻底消除后期按收入无上限膨胀：
  - 单席位贿赂：`-5` / `-10` / `-15` / `-25` / `-30` / `-40` 金币档；
  - 多席位（`national_*`）贿赂：`-30` / `-60` / `-100` / `-160` / `-240` 金币档。
- 稳定度惩罚全部移除，改为轻量威望代价（`-5` / `-3` / `-2`）。
- 极端数值统一封顶：威望 ≤5、腐败 ≤0.25、通胀 ≤0.25、战争疲劳 ≤0.5、陆军/海军传统 ≤5、共和传统 ≤5、正统性/虔诚/部落统一/精英度 ≤5、帝国权威 ≤4、天命 ≤4、重商主义 ≤2、改革进度 ≤10、地方自治 ≤8、行政/外交/军事点数代价 ≤20。
- 原版 `chance` 权重、语法结构与所有原版 ID 均保留；为 27 个原版文件名提供空的同名覆盖文件，确保游戏只加载合并后的重构版本。

### 3. 战时特别全权与战后还政

- 决议 `eu4r_rep_wartime_powers`：
  - 条件：`government = republic`、`has_parliament = yes`、`is_at_war = yes`、未持有战时全权 flag、未处于 `eu4r_rep_wartime_cd` 的 10 年（3650 天）冷却；
  - 效果：触发 `eu4r_rep.10` 并设置冷却 flag。
- 事件 `eu4r_rep.10`：
  - 授予全权（-5 共和传统、+2 千人力、+50 军事点、3 年 `eu4r_rep_wartime_mandate` 修正、设置 `eu4r_rep_has_wartime_powers`）；
  - 拒绝授予（无成本）。
- 事件 `eu4r_rep.11`：
  - 触发：持有 `eu4r_rep_has_wartime_powers` 且 `is_at_war = no`，约 2 个月内触发；
  - A 恪守宪章：+10 共和传统、`add_stability_or_adm_power = yes`、10 年 `eu4r_rep_constitutional_exemplar`；
  - B 保留紧急权：-12 共和传统、10 年 `eu4r_rep_strong_executive`；
  - C 常设国防委员会：+2 共和传统、10 年 `eu4r_rep_defense_committee`；
  - 三个选项均清除 `eu4r_rep_has_wartime_powers`。

---

## 四、支柱三：共和制政府改革与后期专制主义破局

- 可复现脚本：`tools/apply_republic_parliament_rework.py`
  - 输入原版 `02_government_reforms_republics.txt` 与 `06_government_reforms_common.txt`；
  - 输出 `source/common/government_reforms/02_government_reforms_republics.txt` 与同目录 `06_government_reforms_common.txt`；
  - 所有顶层改革块名称集合与原版完全一致，未改动任何触发条件、潜力条件、图标、AI 权重与政府机制结构。
- 专制主义死穴收敛：
  - `republic_mechanic`：`max_absolutism = -40` → **`-15`**；
  - `frequent_elections_reform`：`-10` → **`-5`**；
  - `estate_council_reform`：`-25` → **`-10`**；
  - `consolidate_power_into_different_candidates_reform`：`-20` → **`-10`**；
  - 全文件最低 `max_absolutism` 为 `-15`，不再存在 `-40` 死穴或低于 `-15` 的共和上限惩罚。
- 中后期宪政/议会/官僚改革补强（共 14 项）：
  - `parliamentary_reform`：行政效率 +5%、治理容量 +10%、顾问花费 -10%；
  - `administrative_divisions_reform`：行政效率 +5%、治理容量 +10%、发展成本 -5%；
  - `provincial_governments_reform`：治理容量 +10%、发展成本 -5%；
  - `union_of_states_reform`：顾问花费 -10%；
  - `cultural_administration_reform`：治理容量 +10%；
  - `presidential_reform`、`estate_council_reform`、`attorney_general_reform`：行政效率 +5%、顾问花费 -10%；
  - `legislative_assembly_reform`、`national_constituent_reform`、`two_chamber_reform`、`federal_senate_reform`：行政效率 +5%、治理容量 +10%；
  - `broaden_executive_powers_reform`：行政效率 +5%；
  - `reinforce_republican_values_reform`：行政效率 +5%、顾问花费 -10%。
- 说明：原版 1.37.5 中不存在名为 `separation_of_power_reform` 的改革定义，其分权宪政职能由实际存在的两院制、立法议会、国民制宪议会、联邦参议院等改革承接并已在本轮补强。

---

## 五、支柱四：无议会旧制度的时代宪政压力（共和制天然豁免）

文件：`source/common/triggered_modifiers/eu4r_parliament_pressure.txt`。

- 采用 EU4 原生 `triggered_modifiers` 实现，开议会（`has_parliament = yes`）或转型共和制（`government = republic`）后瞬间自动解除，右侧国家修正面板透明可见。
- 通用 `potential`：`is_primitive = no`、`NOT = { government = tribal }`、`NOT = { government = native }`、`NOT = { government = republic }`。共和制属市民/代议体制，天然豁免专制旧制惩罚；主要针对死守旧式专制、天朝与神权且不开议会的国家。
- 地理大发现时代（1444–1530）不匹配任何档位，无任何惩罚。
- 启蒙运动旧制度宪政危机按地域与发展占比分档：
  - 欧洲国家（`capital_scope = { continent = europe }`）：只要世界诞生启蒙运动（`is_institution_enabled = enlightenment`）且未开议会、非共和，立即承受 100% 满值惩罚；
  - 非欧洲国家：启蒙运动诞生后若本土尚无启蒙省份且未接纳启蒙，不触发启蒙危机，继续由 `eu4r_no_parl_absolutism` 正常承压；一旦本土出现启蒙省份，由 `on_yearly_pulse` 调用脚本效果 `eu4r_calc_enlightenment_dev_ratio` 每年计算 `eu4r_enlightenment_dev_ratio = 本国 enlightenment = 100 省份 development 总和 ÷ 全国 total_development`，按比例进入 25%/50%/75%/100% 互斥档位；已接纳启蒙（`has_institution = enlightenment`）直接进入满值档。
- 六档互斥递进：

| 档位 | 修正键 / 中文名 | 触发条件 | 效果 |
|---|---|---|---|
| 1 | `eu4r_no_parl_reformation`「旧制初显僵化」 | `has_parliament = no`、非共和、`current_age = age_of_reformation`、`NOT = { is_institution_enabled = enlightenment }` | `reform_progress_growth = -0.05`、`global_institution_spread = -0.05` |
| 2 | `eu4r_no_parl_absolutism`「专制体制僵化」 | `current_age = age_of_absolutism` 且启蒙未诞生；或非欧洲、启蒙已诞生但本土既无启蒙省份也未接纳启蒙 | `global_unrest = 1.5`、`stability_cost_modifier = 0.20`、`technology_cost = 0.05`、`global_institution_spread = -0.15`、`yearly_corruption = 0.05` |
| 3 | `eu4r_no_parl_enlightenment_25`「旧制启蒙初现」 | 非欧洲、启蒙已诞生、未接纳、有启蒙省份且占比 `< 0.25` | 不安 +0.75、稳定成本 +9%、科技成本 +3%、理念成本 +2.5%、思潮传播 -6%、年腐败 +0.025、阶层忠诚 -1.25% |
| 4 | `eu4r_no_parl_enlightenment_50`「旧制启蒙渐深」 | 非欧洲、占比 `[0.25, 0.50)`、未接纳 | 不安 +1.5、稳定成本 +17.5%、科技成本 +6%、理念成本 +5%、思潮传播 -12.5%、年腐败 +0.05、阶层忠诚 -2.5% |
| 5 | `eu4r_no_parl_enlightenment_75`「旧制启蒙逼近」 | 非欧洲、占比 `[0.50, 0.75)`、未接纳 | 不安 +2.25、稳定成本 +26%、科技成本 +9%、理念成本 +7.5%、思潮传播 -19%、年腐败 +0.075、阶层忠诚 -3.75% |
| 6 | `eu4r_no_parl_enlightenment_full`「旧制度宪政危机」 | 欧洲且启蒙已诞生；或已接纳启蒙；或非欧洲占比 `>= 0.75` | 不安 +3、稳定成本 +35%、科技成本 +12%、理念成本 +10%、思潮传播 -25%、年腐败 +0.10、阶层忠诚 -5% |

- 六档的 `trigger` 均显式包含 `NOT = { government = republic }`，与通用 `potential` 形成双重共和制豁免；前两档在启蒙未诞生时生效，后四档在启蒙诞生后按地域与占比互斥衔接，非欧洲未传入启蒙期间由第二档填补，无空档、无重叠。
- 脚本效果文件：`source/common/scripted_effects/eu4r_parliament_effects.txt`；钩子：`source/common/on_actions/eu4r_on_actions.txt` 的 `on_yearly_pulse`。
- 本地化：`source/localisation/eu4r_republic_l_english.yml` 现含 6 个名称键与 6 个 `desc_` 说明键；每个说明均明确“开设议会或转型共和制即可解除此修正”。

---

## 六、风味事件扩充（40 个事件 + 31 个修正）

由 `tools/gen_republic_parliament_flavor.py` 生成，全部满足：每事件 3 选项 + `ai_chance`、30 年独立冷却（flag 冷却 10950 天，触发器中以 `OR = { NOT = { has_country_flag = X } had_country_flag = { flag = X days = 10950 } }` 检查，并在 `immediate` 中清除后重设）、真实原版 `*_eventPicture`、80–180 字中文描述、不使用无封顶 `add_years_of_income`。

| 事件池 | 文件 / 命名空间 | 数量 | 触发门槛 | 冷却前缀 |
|---|---|---:|---|---|
| 选举与竞选 | `source/events/eu4r_election_flavor.txt` / `eu4r_elec` | 15 | `government = republic` | `eu4r_cd_elec_N` |
| 议会制专属 | `source/events/eu4r_parliament_flavor.txt` / `eu4r_parl_ev` | 15 | `has_parliament = yes` | `eu4r_cd_parl_N` |
| 共和日常治理 | `source/events/eu4r_republic_flavor.txt` / `eu4r_rep_ev` | 10 | `government = republic` | `eu4r_cd_rep_ev_N` |

- 选题覆盖竞选贿选、政见辩论、选区重划、将领参选、献金、选民资格、计票、任期、街头演说、卸任礼遇、联合推举、外邦干预、战时延选、施政纲领质询、地方抵制投票；议会预算质询、拉布、请愿、弹劾、听证、公报、军费审计、两院僵局、万民请愿、言论豁免、商业游说、议长裁决、抗税抗议、兴学、休会越权；自由市宪章、民兵检阅、纪念碑、元老致仕、公债、自由港、讽刺版画、陪审团、财产公开、海外代表权。
- 配套修正：`source/common/event_modifiers/eu4r_parliament_flavor_modifiers.txt`，共 31 个 `eu4r_ev_*` 事件修正；本地化文件：`source/localisation/eu4r_republic_flavor_l_english.yml`（200 个事件键 + 62 个修正键 = 262 键）。
- 新事件采用 MTTH（600 个月）逐国检查 + 30 年 flag 冷却，不加入原版 `on_action` 随机事件池。

---

## 七、新增与修改文件清单

| 路径 | 类型 | 内容 |
|---|---|---|
| `source/events/Elections.txt` | 原版覆盖 | 事件 700/701 候选人、年龄、技术官僚选项、连任修正 |
| `source/events/eu4r_republic_events.txt` | 新增 | `eu4r_rep.1`–`.5`、`.10`、`.11` 共 7 个事件 |
| `source/decisions/eu4r_republic_decisions.txt` | 新增 | 内阁辅政决议、战时特别全权决议 |
| `source/common/event_modifiers/eu4r_republic_modifiers.txt` | 新增 | 8 个专属事件修正 |
| `source/common/parliament_issues/eu4r_parliament_issues.txt` | 新增 | 16 项战略级大法案 |
| `source/common/parliament_bribes/00_parliament_bribes.txt` | 新增 | 111 条贿赂定义全部保留，其中 36 条数值/代价重构 |
| `source/common/parliament_bribes/*.txt`（27 个） | 新增 | 原版同名空覆盖文件 |
| `source/common/government_reforms/02_government_reforms_republics.txt` | 新增 | 原版 02 共和改革的脚本化修改版 |
| `source/common/government_reforms/06_government_reforms_common.txt` | 新增 | 仅修改 `parliamentary_reform` 的原版 06 文件 |
| `source/common/triggered_modifiers/eu4r_parliament_pressure.txt` | 新增 | 支柱四：6 档无议会旧制度时代宪政压力修正（欧洲满值 + 非欧洲占比分档） |
| `source/common/scripted_effects/eu4r_parliament_effects.txt` | 新增 | 非欧洲启蒙省份发展度占比年度计算脚本效果 |
| `source/common/on_actions/eu4r_on_actions.txt` | 修改 | 增加 `on_yearly_pulse` 调用启蒙占比计算 |
| `source/events/eu4r_election_flavor.txt` | 新增 | 15 个选举/竞选风味事件 |
| `source/events/eu4r_parliament_flavor.txt` | 新增 | 15 个议会制风味事件 |
| `source/events/eu4r_republic_flavor.txt` | 新增 | 10 个共和日常治理风味事件 |
| `source/common/event_modifiers/eu4r_parliament_flavor_modifiers.txt` | 新增 | 31 个风味事件配套修正 |
| `source/localisation/eu4r_republic_l_english.yml` | 新增/修改 | 101 个本地化键（决议、事件、修正、法案、六档时代压力） |
| `source/localisation/eu4r_republic_flavor_l_english.yml` | 新增 | 262 个本地化键（40 事件 + 31 修正） |
| `tools/apply_republic_parliament_rework.py` | 新增 | 支柱一/二原版派生文件的可复现生成脚本 |
| `tools/gen_republic_parliament_flavor.py` | 新增 | 生成 40 风味事件、31 修正与对应本地化 |
| `tools/verify_republic_parliament.py` | 新增 | 四大支柱 + 40 事件专项验收脚本（1,860 项检查） |
| `README.md` | 修改 | 新增第五章四大支柱说明、统计与工具链、入口与报告索引 |
| `verification/REPUBLIC_PARLIAMENT_REPORT.md` | 新增 | 本报告 |

---

## 八、验收结果

### 1. 专项校验

```text
python tools/verify_republic_parliament.py
checks=1860 errors=0
PASSED: all Republic & Parliament acceptance checks satisfied.
```

覆盖内容：选举基础 5/2/2、80 传统 5/3/2、第 4 选项 4/4/4、26–36/28–34 年龄、连任 -7 与熟练修正、特殊选举逐字节保持、内阁与战时决议、7 事件与 8 修正、16 法案数值与共和回传统、111 条贿赂无 `add_years_of_income` 且极端值封顶、政府改革无 `-40` 且不低于 `-15`、14 项改革补强、支柱四六档潜在/触发/数值/互斥/本地化与共和制豁免双重断言、欧洲满值与非欧洲比例区间、脚本效果与 yearly pulse 钩子、40 个风味事件的 3 选项/AI 权重/30 年冷却/80–180 字描述/图片/本地化、31 个配套修正全量引用、52 汉化编码回环 100%。

### 2. 全量回归（9 套既有脚本 + 新增 1 套）

| 脚本 | 结果 | 关键指标 |
|---|---|---|
| `tools/validate.py` | **0 errors** | 305 个 txt；222 个事件文件；3 个决议文件；42 个修正文件；7,122 个本地化键 |
| `tools/verify_merged_content.py` | **0 errors** | 667 个自定义事件；1,979 个自定义选项；1,757 个自定义修正；10 个决议；44 个本地化文件 |
| `tools/verify_eu4rework.py` | **0 errors** | 1,008 项检查通过；本地化全量编码回环通过 |
| `tools/verify_vanilla_rework.py` | **0 errors** | 收入封顶 826；门控 19/19；纯负面重制 45/45；极端收敛 10/10；Top30 冷却 30/30；缺失键 29/29 |
| `tools/verify_income_cap.py` | **0 errors / 0 mismatches** | 826 个封顶块 |
| `tools/verify_modernization.py` | **0 errors** | 第二批冷却 16/16；决议 5/5；事件 10/10；修正 15/15；决策 tooltip 10/10；教廷 tooltip 4/4；阶段四报告 3/3 |
| `tools/lint_event_style.py` | **0 errors / 0 warnings** | 扫描 5,524 个事件；2,069 个选项全部带 `ai_chance` |
| `tools/check_localisation_qa.py` | **0 errors / 0 warnings** | 44 个本地化文件；7,122 键；7,091 新键；31 白名单覆盖；0 意外碰撞；运行时无原始 CJK 残留 |
| `tools/check_ai_weights.py` | **0 errors / 0 warnings** | 自定义选项 1,979/1,979 带 `ai_chance`；所有自定义决议有 `ai_will_do` |
| `tools/verify_republic_parliament.py` | **0 errors** | 1,860 项检查全部通过 |

### 3. 构建与部署

```text
python tools/build.py --deploy
Built runtime mod at <local-path>
Deployed to <local-path> Interactive\Europa Universalis IV\mod\EU4Rework and
<local-path> Interactive\Europa Universalis IV\mod\EU4Rework.mod
```

部署后复核：上述新增文件均存在于游戏模组目录；`check_localisation_qa.py` 对构建产物复查为 **0 errors / 0 warnings**，52 汉化编码值行无原始 CJK 残留。

---

## 九、工程状态

- 四大支柱、40 个风味事件、31 个配套修正、可复现生成脚本、专项验收脚本、README 与报告均已落地；
- 全部 10 套校验脚本 0 错误 / 0 警告；
- 52 汉化构建与游戏模组目录部署完成；
- 本轮未启动游戏执行实机试玩，游戏内 UI 展示与平衡体感需进入游戏确认。
