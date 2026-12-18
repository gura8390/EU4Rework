# EU4 Rework：共和制与议会系统重构规格书（三大支柱）

> 工程目录：`<local-path>`
> 目标游戏：Europa Universalis IV **v1.37.5**（固定 52 汉化单主线，源码明文 UTF-8 简体中文，由 `tools/build.py` 自动转码）
> 命名规范：所有新增自定义文件/ID/修正/本地化统一使用 `eu4r_rep_` / `eu4r_parl_` 前缀，遵守 `STYLE_GUIDE.md` 与 `LOCALISATION_GLOSSARY.md`。

---

## 支柱一：共和制选举与执政官养成重构

### 1.1 改写原版共和制选举（`source/events/Elections.txt`）
- 以原版 `<local-path> Universalis IV\events\Elections.txt` 为基线，保留原版事件 ID、特殊政体（威尼斯、荷兰、美国、海盗、神权共和等）兼容逻辑，对核心常规共和选举事件（如 `700` 等主选举事件）进行重构：
  1. **基础候选人能力大幅抬升**：
     - 常规行政/外交/军事三类候选人基础属性从 `4/1/1`（总和 6）提升为 **`5/2/2`（总和 9）**；
     - 当 `republican_tradition = 80` 时（良政推举），候选人基础属性提升为 **`5/3/2`（总和 10）**（可用 `if / else` 清晰分支并配 `custom_tooltip` 说明）；
     - 候选人初始年龄控制在 **26–36 岁**（避免老头当选刚连任就暴毙）。
  2. **新增第 4 选项「跨党派技术官僚/全才候选人」**：
     - 代价：`add_republican_tradition = -5` 与固定金币 `-50`（或无金币时仅扣传统）；
     - 效果：选出 **`4/4/4`（总和 12）** 的均衡型执政官（28–34 岁），彻底消灭偏科残废。
  3. **连任机制减负与施政熟练**：
     - 适度缓和常规 4 年制连任的共和传统扣除（如从 `-10` 收敛至 `-7`，按原版 `scaled_republican_tradition` 或对应任期比例收敛，避免 2 届就崩传统）；
     - 连任时额外赋予 4 年期「施政熟练」国家修正（`eu4r_rep_experienced_executive`：`adm_tech_cost_modifier = -0.05`, `idea_cost = -0.05`, `advisor_cost = -0.10`）。

### 1.2 共和制专属「元老院专家委员会 / 内阁辅政」养成机制
- **常驻决议**（`source/decisions/eu4r_republic_decisions.txt`）：`eu4r_rep_cabinet_counsel`（仅 `government = republic` 可见，每届执政官限用一次，通过 `has_ruler_flag = eu4r_rep_cabinet_used` 精确限定每届一次，避免同一执政官无限刷点！）。
- **事件**（`source/events/eu4r_republic_events.txt`，`namespace = eu4r_rep`）：
  - `eu4r_rep.1`（内阁辅政与专家委员会）：花费 `-75` 金币与 `-3` 共和传统，四选一：
    - 行政专家团：`change_adm = 1` + 4 年修正 `eu4r_rep_adm_council`（`global_tax_modifier = 0.05`, `state_maintenance_modifier = -0.15`）
    - 外交商贸团：`change_dip = 1` + 4 年修正 `eu4r_rep_dip_council`（`trade_efficiency = 0.05`, `diplomatic_reputation = 1`）
    - 军务参谋团：`change_mil = 1` + 4 年修正 `eu4r_rep_mil_council`（`land_morale = 0.05`, `army_tradition = 0.5`）
    - 暂不召开（保底选项，不消耗冷却与资源）
  - 另配 4 个共和制专属风味养成/政治互动事件（`eu4r_rep.2` ~ `.5`），体现共和制内阁、市政厅、公民监督与精英晋升氛围。

---

## 支柱二：议会（Parliament）大刀阔斧重构

### 2.1 法案全面升格 + 新增 16 项战略级大法案
- 新建 `source/common/parliament_issues/eu4r_parliament_issues.txt`（并在必要时通过覆写/调整原版 `00_parliament_issues.txt` 淘汰或升级最蚊子腿的旧法案，确保不与原版冲突），新增 **16 项四大体系战略级大法案**（每项均有清晰 `effect`、`modifier`、`chance`、`ai_will_do`、完整简体中文名与说明）：
  - **宪政与集权（4 项）**：
    1. 《国家常备军法案》（`eu4r_parl_standing_army`）：`land_forcelimit_modifier = 0.10`, `land_maintenance_modifier = -0.10`, `max_absolutism = 15`（为共和制提供合法的专制上限补强！）
    2. 《中央财政审计法案》（`eu4r_parl_fiscal_audit`）：`build_cost = -0.10`, `yearly_corruption = -0.05`, `global_tax_modifier = 0.10`
    3. 《法治文官录用法案》（`eu4r_parl_civil_service`）：`administrative_efficiency = 0.05`, `advisor_cost = -0.15`, `reform_progress_growth = 0.15`
    4. 《行省自治协调宪章》（`eu4r_parl_provincial_charter`）：`global_autonomy = -0.05`, `governing_capacity_modifier = 0.15`, `global_unrest = -1`
  - **商业与金融（4 项）**：
    5. 《特许股份公司法案》（`eu4r_parl_chartered_company`）：`merchants = 1`, `trade_efficiency = 0.15`, `global_trade_power = 0.10`
    6. 《国家公债与贴现法案》（`eu4r_parl_national_debt`）：`interest = -1`, `inflation_reduction = 0.05`, `production_efficiency = 0.10`
    7. 《国内关税统一法案》（`eu4r_parl_customs_union`）：`trade_steering = 0.20`, `caravan_power = 0.20`, `development_cost = -0.05`
    8. 《皇家/国家造币与度量法案》（`eu4r_parl_standard_currency`）：`global_trade_goods_size_modifier = 0.10`, `global_tax_modifier = 0.05`
  - **军事与海权（4 项）**：
    9. 《海事总动员法案》（`eu4r_parl_maritime_mobilization`）：`naval_forcelimit_modifier = 0.15`, `heavy_ship_power = 0.10`, `light_ship_power = 0.10`, `sailors_recovery_speed = 0.25`
    10. 《炮兵与工兵制式法案》（`eu4r_parl_artillery_corps`）：`artillery_power = 0.10`, `siege_ability = 0.10`, `artillery_cost = -0.10`
    11. 《国民兵役与后备法案》（`eu4r_parl_national_conscription`）：`global_manpower_modifier = 0.15`, `manpower_recovery_speed = 0.15`, `reinforce_speed = 0.15`
    12. 《要塞防务预算案》（`eu4r_parl_fortress_budget`）：`fort_maintenance_modifier = -0.20`, `defensiveness = 0.15`, `garrison_size = 0.20`
  - **学术与民权（4 项）**：
    13. 《公立大学与专利法案》（`eu4r_parl_public_universities`）：`technology_cost = -0.05`, `idea_cost = -0.05`, `global_institution_spread = 0.15`
    14. 《公民宽容与宗教宪章》（`eu4r_parl_civic_toleration`）：`tolerance_heretic = 2`, `tolerance_heathen = 2`, `global_unrest = -2`
    15. 《出版自由与报刊法案》（`eu4r_parl_free_press`）：`innovativeness_gain = 0.25`, `monthly_splendor = 1`, `prestige = 0.5`
    16. 《市政水利与卫生法案》（`eu4r_parl_civic_infrastructure`）：`development_cost = -0.10`, `build_time = -0.15`, `global_prosperity_growth = 0.25`
- **议会联动共和传统**：上述 16 项法案在 `effect = { ... }` 中，当 `government = republic` 时，通过法案自动额外奖励 `add_republican_tradition = 4`（使议会成为维持高共和传统的核心引擎！）。

### 2.2 议会贿赂彻底去恶心化（`source/common/parliament_bribes/00_parliament_bribes.txt`）
- 复制原版 `00_parliament_bribes.txt` 并重构：
  1. 将原版所有使用无上限 `add_years_of_income` 的贿赂项改为**阶梯封顶或合理固定金额**（彻底杜绝后期买一个议员花几千金币）；
  2. 温和收敛扣海量威望、扣 1 稳定、扣 2 腐败等极端恶心贿赂项，改为合理轻量代价（如 -5 威望、-10 点数、+0.25 腐败、或给该省微调地方自治/特权）；
  3. 保留完整原版合法语法与 `chance` 权重，让后期大国多席位游说顺畅爽快。

### 2.3 战时特别全权法案决议与战后还政事件链
- **决议**（`eu4r_rep_wartime_powers`）：仅 `government = republic` 且 `has_parliament = yes` 且 `is_at_war = yes` 时可用（10 年冷却）：
  - 立即触发 `eu4r_rep.10`（战时特别全权法案）：花费 `-5` 共和传统，立刻获得 `+2` 千人力（或按规模补人力）、`+50` 军事点与 3 年修正 `eu4r_rep_wartime_mandate`（`discipline = 0.05`, `war_taxes_cost_modifier = -0.50`, `manpower_recovery_speed = 0.15`），并设置标记 `eu4r_rep_has_wartime_powers`。
- **战后还政事件链**（`eu4r_rep.11`）：战争结束后（`is_at_war = no` 且持有 `eu4r_rep_has_wartime_powers`），在数月内触发：
  - 选项 A「恪守宪章，按期还政议会」：`add_republican_tradition = 10`、`add_stability_or_adm_power = yes`、获得 10 年「宪政典范」修正（`eu4r_rep_constitutional_exemplar`：`reform_progress_growth = 0.15`, `diplomatic_reputation = 1`, `global_unrest = -1`）；
  - 选项 B「以国防为名，保留常设紧急权」：`add_republican_tradition = -12`、获得 10 年「强权执政」修正（`eu4r_rep_strong_executive`：`max_absolutism = 20`, `discipline = 0.025`, `core_creation = -0.05`）；
  - 选项 C「与议会折中，设立常设国防委员会」：`add_republican_tradition = 2`、获得 10 年「常设国防会」修正（`eu4r_rep_defense_committee`：`land_maintenance_modifier = -0.05`, `mil_tech_cost_modifier = -0.05`）。

---

## 支柱三：共和制政府改革与后期专制主义破局

- 以原版 `<local-path> Universalis IV\common\government_reforms\02_government_reforms_republics.txt` 为基线复制到 `source/common/government_reforms/02_government_reforms_republics.txt`（通过可复现脚本修改，绝不破坏原版任何改革结构与触发条件）：
  1. **收敛共和制基础专制主义死穴**：将基础共和制改革（`republic_mechanic` / 常规共和基座中 `-40` 的 `max_absolutism` 惩罚）统一收敛为 **`-15`**（同时检查 `strengthen_executive_powers_reform`、`political_dynasties_reform`、`frequent_elections_reform` 等中后期改革，确保共和制通过正常点改革 + 议会法案可以顺畅达到 90–100 专制主义！）；
  2. **强化中后期「宪政效率」替代路线**：在 Tier 6–10 的关键宪政/议会/官僚改革中（如 `parliamentary_reform`、`administrative_divisions_reform`、`separation_of_power_reform` 等）增补真正的现代宪政竞争力（如 `administrative_efficiency = 0.05`、`governing_capacity_modifier = 0.10`、`advisor_cost = -0.10`、`development_cost = -0.05` 等），让共和制在专制主义与大革命时代真正具备与君主制分庭抗礼的统治效率！

---

## 验收与交付硬性要求

1. **新增专项校验脚本** `tools/verify_republic_parliament.py`，校验：
   - 选举事件改写完整性（基础 5/2/2、80 传统 5/3/2、第 4 选项 4/4/4、年龄范围、连任减负与熟练修正）；
   - 16 项新议会法案全部可解析、共和通过回传统、无重复 ID、本地化齐全；
   - 议会贿赂文件无未封顶 `add_years_of_income`、括号平衡；
   - 共和制政府改革文件括号平衡、`-40` 死穴已收敛；
   - 决议、事件、修正、Tooltip 与 52 汉化编码回环 100% 一致。
2. **全量回归全部现有 9 套校验脚本**（`validate.py`、`verify_merged_content.py`、`verify_eu4rework.py`、`verify_vanilla_rework.py`、`verify_income_cap.py`、`verify_modernization.py`、`lint_event_style.py`、`check_localisation_qa.py`、`check_ai_weights.py`）全部 **0 错误 / 0 警告**；
3. 运行 `python tools/build.py --deploy` 编译 52 汉化并部署至 `<local-path> Interactive\Europa Universalis IV\mod\EU4Rework`；
4. 更新 `README.md` 并输出中文实施汇总报告 `verification/REPUBLIC_PARLIAMENT_REPORT.md`。
