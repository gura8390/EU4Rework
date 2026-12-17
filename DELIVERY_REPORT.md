# EU4 Rework 彻夜大工程总交付报告

> 工程目录：`<local-path>`  
> 目标游戏：Europa Universalis IV v1.37.5（兼容 52 汉化）  
> 交付结论：三个里程碑全部落盘；静态校验 `PASSED: 0 errors.`；专项校验 1008 项全部通过；已编译 52 汉化并部署到游戏模组目录。

## 0. 总览

| 里程碑 | 核心内容 | 关键产物 | 状态 |
|---|---|---|---|
| 1. 教廷系统重构 | on_monarch_death 结算、地缘/实力精确计分选举（零 RNG）、武力摄政决议、常驻支持度评估面板、3 年教廷金库调度与六事件/四选项 + 保底 | `eu4r_on_actions.txt`、`eu4r_papacy_effects.txt`、`eu4r_papacy_decisions.txt`、`eu4r_papacy_events.txt`、`eu4r_papacy_modifiers.txt`、`eu4r_opinion_modifiers.txt`、`eu4r_papacy_l_english.yml` | 完成 |
| 2. 奇观系统重构 | 原版 138 座奇观审计；6 座超模收敛 + 39 座弱势加强 + 3 项文化硬锁放宽；新增 28 座高历史考据奇观 + 28 个可用的复用 DDS 贴图精灵 + 56 个本地化键 | `verification/great_projects_audit.md/json`、`source/common/great_projects/01_monuments.txt`、`eu4r_new_monuments.txt`、`source/interface/eu4r_monuments.gfx`、`eu4r_monuments_l_english.yml` | 完成 |
| 3. 验证与部署 | `validate.py` 通过；`verify_eu4rework.py` 1008 项专项校验 100% 通过；`build.py --deploy` 部署到 F 盘游戏模组目录 | `verification/static-report.json`、`verification/eu4r_verification.json`、`runtime/`、`<local-path> Interactive\Europa Universalis IV\mod\EU4Rework` | 完成 |

## 1. 里程碑 1：天主教教廷系统彻底重构

### 1.1 事件与脚本架构

- **挂载钩子**：`source/common/on_actions/eu4r_on_actions.txt` 在 `on_monarch_death` 中追加 `if = { limit = { tag = PAP } country_event = { id = eu4r_papacy.1 } }`。EU4 1.36+ 的同名 on_action 会合并（本作目标为 v1.37.5），因此不会覆盖原版教宗死亡/继位逻辑。
- **技术事件**：`eu4r_papacy.1`（hidden，PAP 专属）执行 `eu4r_hold_papal_conclave_effect`：刷新各国得分 → 指定领跑者为实际教监 → 向胜出者触发 `eu4r_papacy.2`（得分明细通知）。
- **信息面板**：`eu4r_check_curia_score` 常驻决议（AI 权重 `factor = 0`）先调用 `eu4r_refresh_curia_scores_effect` 与 `eu4r_calc_papal_score`，再触发 `eu4r_papacy.10`，desc 用 `[Root.eu4r_score_*.GetValue]` 列出全部细分变量、总分、领跑者/实际教监与差距。
- **首次可用性**：若尚未有 `actual_papal_controller`（开局到首次教宗逝世前），点击“查看枢机团支持度评估”会静默把当前领跑者初始化为实际教监，使金库决议立即可用。

### 1.2 地缘与实力计分（零 RNG）

所有变量以 `eu4r_` 开头，由 `source/common/scripted_effects/eu4r_papacy_effects.txt` 中的 `eu4r_calc_papal_score` 在当前国家作用域计算：

| 序号 | 维度 | 变量 | 规则 | 满分 |
|---|---|---|---|---|
| 1 | 红衣主教基本盘 | `eu4r_score_cardinals` | `export_to_variable = { which = eu4r_score_cardinals value = trigger_value:num_of_cardinals }`，再 `multiply_variable` ×15 | 每名 +15 |
| 2 | 意大利核心地缘 | `eu4r_score_italy_cap` | `capital_scope = { region = italy_region }` → +25 | 25 |
| 3 | 意大利领土渗透 | `eu4r_score_italy_prov` | `every_owned_province` 中 `region = italy_region` 每省 +2，封顶 10 省 | 20 |
| 4 | 地缘接壤 | `eu4r_score_neighbor` | `is_neighbor_of = PAP` → +10 | 10 |
| 5 | 罗马政治控制 | `eu4r_score_subject` | `PAP = { is_subject_of = PREV }` → +80 | 80 |
| 6 | 神罗与同盟 | `eu4r_score_hre_ally` | `alliance_with = PAP` +20；`is_emperor = yes` 且 `118 = { is_part_of_hre = yes }` 再 +15 | 35 |
| 7 | 外交与虔诚 | `eu4r_score_diplo_piety` | PAP 对本国好感按 10 点阶梯折算为 `eu4r_score_opinion`（负值同比例扣分）；`trigger_value:diplomatic_reputation` ×3 记入 `eu4r_score_diplrep`；`religious_unity = 0.9` 记入 `eu4r_score_relunity` +10；三项求和 | 动态 |
| 总分 |  | `eu4r_papal_score_total` | 上述 7 项变量依次 `change_variable` 累加 | 动态 |

- **遍历与归属**：`eu4r_refresh_curia_scores_effect` 对 `every_country` 限制 `religion = catholic NOT = { tag = PAP }`，逐个调用计分；利用同变量名跨作用域比较 `check_variable = { which = eu4r_leader_compare which = PAP }` 选出最高分，实时把最高分写入 PAP 的 `eu4r_leader_compare` 与 `eu4r_papal_leader_score`，并把领跑者保存为 `eu4r_curia_frontrunner` flag 与全局事件目标 `eu4r_curia_leader`。
- **实际教监授予**：`eu4r_assign_actual_controller_effect` 清除旧教监的 `actual_papal_controller` flag 与 `eu4r_actual_papal_controller_mod`，再给领跑者添加 `set_country_flag = actual_papal_controller` 与永久修正 `eu4r_actual_papal_controller_mod`（`ae_impact = -0.15`、`diplomats = 1`、`free_policy = 1`、`prestige = 0.5`），同步 `eu4r_actual_controller` 全局目标。

### 1.3 决议与事件

| 决议/事件 | 触发条件 | 效果摘要 | AI |
|---|---|---|---|
| `eu4r_check_curia_score` / 事件 `eu4r_papacy.10` | `religion = catholic`（任意天主教国家） | 即时刷新全部天主教国家分数、找出领跑者，并弹出面板列出 7 项细分与总分、领跑者得分/差距、现任实际教监 | 决议 `ai_will_do = factor 0` |
| `eu4r_seize_papal_regency` / 事件 `eu4r_papacy.11` | 天主教、非 PAP、非现任教监；`is_at_war = yes` 且 `118 = { controlled_by = ROOT }` | 剥夺旧教监；自任 `actual_papal_controller` 并获常驻修正；其他天主教国家对本国 `eu4r_usurped_papacy_opinion`（-50，`years = 20`）；`every_known_country` 对天主教国家 `add_aggressive_expansion = { who = ROOT value = 35 apply_calc = no }`；向所有已知天主教国家弹出风味事件 11 | 决议 `factor = 0`（仅玩家主动） |
| `eu4r_manage_curia_treasury` / 事件 `eu4r_papacy.20` | `has_country_flag = actual_papal_controller`；无冷却或 `had_country_flag = { flag = eu4r_curia_treasury_cd days = 1095 }` | 设置 3 年冷却 flag 后弹出事件 20；四选一 + 保底“暂不调度”，选项按 `curia_treasury_size` 控制可用性 | 决议 `factor = 1`；事件选项 `ai_chance` 30/25/25/10/5 |
| `eu4r_papacy.2` | 由胜出者触发 | 向新任教监显示本次总分与 7 项得分明细 | 单选项 |
| `eu4r_papacy.21` | 事件 20 选项 4 的 35% `random = { chance = 35 }` | 丑闻败露：气泡事件；天主教宿敌获得 `cb_insult`（120 月）与 `eu4r_curia_scandal_opinion`（-30，10 年） | 单选项 |

事件 `eu4r_papacy.20` 的四个政策选项与保底：

| 选项 | 金库门槛 | 金库扣款 | 详细效果 |
|---|---|---|---|
| a. 拨款资助圣战 | `curia_treasury_size = 500` | -500 | 在“与宗教敌人交战”的天主教国家中按对我方好感阶梯查找最高者（无则回退本国）；目标 `add_treasury = 500` 并获得 `eu4r_crusade_fervor`（`land_morale = 0.10`，2 年 / 730 天）；本国 `add_papal_influence = 25` 与 `eu4r_papal_crusade_patron`（`diplomatic_reputation = 1`，3 年 / 1095 天）；所有其他天主教国家对本国 `eu4r_papal_gratitude_opinion`（+20） |
| b. 兴建宗座大教堂 | `curia_treasury_size = 400` | -400 | 挑选本国或盟友的高发展天主教省份（dev≥12 优先，其次任意，最后首都）；无 `temple` 则 `add_building = temple`，有 temple 无 cathedral 则 `cathedral`，二者皆有则 `add_base_tax = 1` + `add_base_production = 1`；另永久 `add_base_tax = 1`；省份追加永久 `eu4r_papal_cathedral_province`（本地税 +25%、生产效率 +10%、本地叛乱 -2、本地人力 +10%）；本国追加永久 `eu4r_papal_cathedral_patron`（枢机影响 +0.25、威望 +0.5、稳定成本 -5%） |
| c. 派遣宗座特使团 | `curia_treasury_size = 300` | -300 | 对所有欧洲天主教国家（`capital_scope = { continent = europe }`）执行 `add_aggressive_expansion = { who = ROOT value = -10 apply_calc = no }` |
| d. 秘密截留公款 | `curia_treasury_size = 500` | -500 | `add_treasury = 500`、`add_corruption = 1.5`、`add_reform_desire = 0.025`；35% 概率走漏风声：所有与本国为宿敌的天主教国家获得对 ROOT 的 `cb_insult`（120 月）与 `eu4r_curia_scandal_opinion`（-30，10 年），并触发丑闻事件 `eu4r_papacy.21` |
| e. 暂不调度 | 始终可用 | 0 | 保底选项，防止金库不足 300 时事件无选项可点 |

### 1.4 教廷相关文件与本地化

- 修正：`source/common/event_modifiers/eu4r_papacy_modifiers.txt` 定义 5 个国家/省份修正（`eu4r_actual_papal_controller_mod`、`eu4r_crusade_fervor`、`eu4r_papal_crusade_patron`、`eu4r_papal_cathedral_patron`、`eu4r_papal_cathedral_province`），每项均配 `<key>` 与 `<key>_desc` 本地化。
- 好感修正：`source/common/opinion_modifiers/eu4r_opinion_modifiers.txt` 定义 `eu4r_usurped_papacy_opinion = -50`、`eu4r_papal_gratitude_opinion = +20`、`eu4r_curia_scandal_opinion = -30`，并全部本地化。
- 本地化：`source/localisation/eu4r_papacy_l_english.yml`（44 个键）覆盖 3 个决议、6 个事件、5 个修正及 3 个好感修正的名称/描述/选项文案。

## 2. 里程碑 2：奇观系统大刀阔斧重构

### 2.1 原版奇观全量审计

- 审计工具：`tools/audit_great_projects.py`；产物：`verification/great_projects_audit.md`、`verification/great_projects_audit.json`。
- 结果：原版 `01_monuments.txt` 共 **138** 座奇观，占用 **130** 个省份（同省多奇观 8 处）；`00_great_projects.txt` 共 3 条运河（kiel_canal, suez_canal, panama_canal）。
- 大洲分布：asia 57、europe 48、africa 12、north_america 11、south_america 7、oceania 2、island_check_provinces 1。
- 奇观荒漠：包含陆地省份但原版 0 座奇观的大区共 **12** 个；报告内列有完整清单。
- 指定重点复核超模奇观（审计 T3 原始数值）：`malta_forts` 异教战争分数花费 -15%；`alhambra` 行政效率 +5%；`the_grand_palace` 年度专制 +1 + 治理容量 15% + 附庸兵力上限 50% + AE -10%；`versailles` 税收 20% + 附庸收入 20%；`kaaba` 异教战争分数花费 -10%；`forbidden_city` 专制 0.5 + 天命 0.05。

### 2.2 原版 01_monuments 再平衡

- 工具：`tools/rebalance_monuments.py`（从游戏原版文件可复现生成 `source/common/great_projects/01_monuments.txt`；共 **224** 处数值改动，保留全部 138 个原版奇观 ID/顺序/注释/结构/ambient object）。
- 超模收敛：**6** 座（alhambra, forbidden_city, kaaba, malta_forts, the_grand_palace, versailles）；弱势/鸡肋加强：**39** 座（每座均在 Tier 2 与 Tier 3 增补国家级战略收益）；文化硬锁放宽：**3** 项。

#### 2.2.1 超模奇观收敛对照

| 奇观 | 层级 | 范围 | 修正键 | 改动 |
|---|---|---|---|---|
| alhambra | tier_1 | 国家 | vassal_income | 0.1 → 0.05 |
| alhambra | tier_1 | 国家 | reduced_liberty_desire | 5 → 3 |
| alhambra | tier_2 | 国家 | vassal_income | 0.1 → 0.05 |
| alhambra | tier_2 | 国家 | reduced_liberty_desire | 5 → 3 |
| alhambra | tier_3 | 国家 | administrative_efficiency | 0.05 → 0.03 |
| alhambra | tier_3 | 国家 | vassal_income | 0.1 → 0.05 |
| alhambra | tier_3 | 国家 | reduced_liberty_desire | 10 → 6 |
| forbidden_city | tier_1 | 国家 | yearly_absolutism | 0.25 → 0.1 |
| forbidden_city | tier_1 | 国家 | imperial_mandate | 0.03 → 0.02 |
| forbidden_city | tier_2 | 国家 | yearly_absolutism | 0.5 → 0.15 |
| forbidden_city | tier_2 | 国家 | imperial_mandate | 0.03 → 0.025 |
| forbidden_city | tier_3 | 国家 | yearly_absolutism | 0.5 → 0.25 |
| forbidden_city | tier_3 | 国家 | imperial_mandate | 0.05 → 0.035 |
| kaaba | tier_2 | 国家 | warscore_cost_vs_other_religion | -0.05 → -0.025 |
| kaaba | tier_3 | 国家 | warscore_cost_vs_other_religion | -0.1 → -0.05 |
| malta_forts | tier_1 | 国家 | warscore_cost_vs_other_religion | -0.05 → -0.03 |
| malta_forts | tier_1 | 省份 | local_defensiveness | 0.15 → 0.1 |
| malta_forts | tier_1 | 省份 | hostile_disembark_speed | 0.5 → 0.25 |
| malta_forts | tier_2 | 国家 | warscore_cost_vs_other_religion | -0.1 → -0.05 |
| malta_forts | tier_2 | 省份 | local_defensiveness | 0.25 → 0.2 |
| malta_forts | tier_2 | 省份 | local_hostile_attrition | 0.5 → 0.3 |
| malta_forts | tier_2 | 省份 | hostile_disembark_speed | 1 → 0.75 |
| malta_forts | tier_3 | 国家 | warscore_cost_vs_other_religion | -0.15 → -0.075 |
| malta_forts | tier_3 | 省份 | local_defensiveness | 0.5 → 0.35 |
| malta_forts | tier_3 | 省份 | local_hostile_attrition | 1 → 0.5 |
| malta_forts | tier_3 | 省份 | hostile_disembark_speed | 2 → 1.5 |
| the_grand_palace | tier_2 | 国家 | yearly_absolutism | 0.5 → 0.3 |
| the_grand_palace | tier_2 | 国家 | governing_capacity_modifier | 0.1 → 0.07 |
| the_grand_palace | tier_2 | 国家 | vassal_forcelimit_bonus | 0.30 → 0.2 |
| the_grand_palace | tier_3 | 国家 | yearly_absolutism | 1 → 0.5 |
| the_grand_palace | tier_3 | 国家 | governing_capacity_modifier | 0.15 → 0.1 |
| the_grand_palace | tier_3 | 国家 | vassal_forcelimit_bonus | 0.5 → 0.3 |
| the_grand_palace | tier_3 | 国家 | ae_impact | -0.1 → -0.05 |
| versailles | tier_2 | 国家 | global_tax_modifier | 0.15 → 0.12 |
| versailles | tier_3 | 国家 | global_tax_modifier | 0.2 → 0.15 |
| versailles | tier_3 | 国家 | improve_relation_modifier | 0.15 → 0.1 |
| versailles | tier_3 | 国家 | vassal_income | 0.2 → 0.1 |

#### 2.2.2 弱势/鸡肋奇观加强（Tier 3 新增或调整）

| 奇观 ID | Tier 3 新增/调整国家级修正（Tier 2 同步布置较低档） |
|---|---|
| ambras_castle | discipline: 新增 0.025；land_morale: 新增 0.05；global_regiment_cost: 新增 -0.05 |
| amsterdam_bourse | trade_company_investment_cost: -0.1 → -0.12；trade_efficiency: 新增 0.1；global_trade_power: 新增 0.05 |
| baiturrahman_grand_mosque | global_missionary_strength: 0.02 → 0.03；prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05 |
| belem_tower | naval_morale: 新增 0.1；trade_efficiency: 新增 0.08 |
| buddha_statues | tolerance_own: 新增 1；prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05 |
| cartagena_de_indias | trade_efficiency: 新增 0.08；naval_morale: 新增 0.1 |
| churches_lalibela | prestige: 1 → 1.5；tolerance_own: 新增 1；stability_cost_modifier: 新增 -0.05 |
| citadel_of_aleppo | garrison_size: 新增 0.25；hostile_attrition: 新增 0.5；land_morale: 新增 0.05 |
| city_of_sanaa | trade_efficiency: 新增 0.08；global_trade_power: 新增 0.05 |
| divrigi_hospital_mosque | technology_cost: 新增 -0.05；global_missionary_strength: 新增 0.02；innovativeness_gain: 0.33 → 0.4 |
| ellora_caves | development_cost: 新增 -0.05；prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05 |
| gomateshwara_statue | stability_cost_modifier: 新增 -0.05；prestige: 新增 0.5；global_unrest: 新增 -1 |
| grand_canal_1 | eunuchs_loyalty_modifier: 0.05 → 0.1；trade_efficiency: 新增 0.1；global_trade_power: 新增 0.05 |
| grand_canal_2 | eunuchs_loyalty_modifier: 0.05 → 0.1；trade_efficiency: 新增 0.1；global_trade_power: 新增 0.05 |
| grand_canal_3 | eunuchs_loyalty_modifier: 0.05 → 0.1；trade_efficiency: 新增 0.1；global_trade_power: 新增 0.05 |
| grand_canal_4 | eunuchs_loyalty_modifier: 0.05 → 0.1；trade_efficiency: 新增 0.1；global_trade_power: 新增 0.05 |
| great_mosque_djenne | tolerance_own: 新增 1；prestige: 新增 0.5；global_tax_modifier: 新增 0.03 |
| heddal_stave_church | tolerance_own: 新增 1；prestige: 新增 0.5；church_loyalty_modifier: 新增 0.1 |
| himeji_castle | global_garrison_growth: 新增 0.25；land_morale: 新增 0.05；garrison_size: 新增 0.2 |
| holy_city_kairouan | stability_cost_modifier: 新增 -0.05；global_missionary_strength: 新增 0.02；prestige: 新增 0.5 |
| imam_hussein_al-abbas | global_heretic_missionary_strength: 0.03 → 0.05；tolerance_own: 新增 1；tolerance_heretic: 新增 0.5；prestige: 新增 0.5 |
| inukshuk | development_cost: 新增 -0.05；prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05 |
| krakow_cloth_hall | trade_efficiency: 新增 0.08；burghers_loyalty_modifier: 新增 0.1 |
| kremlin | global_regiment_cost: -0.1 → -0.15；land_morale: 新增 0.05；manpower_recovery_speed: 新增 0.15 |
| kronborg | naval_morale: 新增 0.1；trade_efficiency: 新增 0.05 |
| mausoleum_at_halicarnassus | monthly_splendor: 1.5 → 2；prestige_decay: 新增 -0.01；advisor_pool: 新增 1 |
| mbanza_kongo | global_tax_modifier: 新增 0.05；prestige: 新增 0.5；development_cost: 新增 -0.05 |
| narikala_fortress | land_morale: 新增 0.05；global_garrison_growth: 新增 0.25；garrison_size: 新增 0.25 |
| san_antonio_missions | tolerance_own: 新增 1；prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05 |
| sankin_kotai_palaces | land_morale: 新增 0.05；yearly_absolutism: 新增 0.25 |
| shah_rukn_e_alam_tomb | global_missionary_strength: 新增 0.02；missionaries: 新增 1；prestige: 新增 0.5 |
| shwedagon_pagoda | global_missionary_strength: 新增 0.02；prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05 |
| st_basil_cathedral | stability_cost_modifier: 新增 -0.05；prestige: 新增 0.5；tolerance_heretic: 新增 0.5 |
| sun_temple_konarak | stability_cost_modifier: 新增 -0.05；prestige: 新增 0.5；tolerance_own: 新增 1 |
| swayambhunath | prestige: 新增 0.5；stability_cost_modifier: 新增 -0.05；tolerance_heretic: 新增 1 |
| tower_of_london | prestige: 0.5 → 0.75；naval_morale: 新增 0.1；land_morale: 新增 0.05 |
| ulm_minster_great_project | free_city_imperial_authority: 0.2 → 0.3；prestige: 1 → 1.5；diplomatic_reputation: 新增 1；stability_cost_modifier: 新增 -0.05 |
| visby_city | trade_efficiency: 新增 0.08；naval_morale: 新增 0.05 |
| white_house | stability_cost_modifier: 新增 -0.05；diplomatic_reputation: 新增 1；prestige: 新增 0.5 |

#### 2.2.3 单一文化硬锁放宽

- `amsterdam_bourse`：`(?<!accepted_)culture\s*=\s*dutch` → `OR = { culture = dutch culture = flemish culture = frisian culture_group = germanic }`（命中 3 处 trigger）。
- `golestan_palace`：`\bculture\s*=\s*persian\b` → `culture_group = iranian`（命中 2 处 trigger）。
- `moai`：`\bculture\s*=\s*polynesian\b` → `culture_group = polynesian`（命中 3 处 trigger）。

### 2.3 新增 28 座高历史考据奇观

实现文件：

- `source/common/great_projects/eu4r_new_monuments.txt`（28 座奇观定义）
- `source/interface/eu4r_monuments.gfx`（28 个 `GFX_great_project_eu4r_*` spriteType，全部复用原版 `gfx/interface/great_projects/great_project_*.dds` 真实纹理）
- `source/localisation/eu4r_monuments_l_english.yml`（56 个键：每座 `<id>` 中文名 + `<id>_desc` 中文描述）

设计约束核验：

- 28 个省份 **全部未与原版 138 座奇观（130 个占用的 start 省份）冲突**，且互相不重复，全部在 `history/provinces` 中存在；
- 28 座全部包含完整 `tier_0` ~ `tier_3`，每阶都有 non-empty `province_modifiers` 与 `country_modifiers`；`upgrade_time` = 0/120/240/480 月，`cost_to_upgrade` = 0/1000/2500/5000；已由 `verify_eu4rework.py` 对每座逐键检查数值随阶层单调提升；
- 每座均含 `build_trigger`、`can_use_modifiers_trigger`、`can_upgrade_trigger`、`keep_trigger`、`on_built`、`on_destroyed`；全部 `starting_tier = 0`，`build_cost` = 500 或 750，`time` = 120 或 180 月；
- 28 个 spriteType 的 `texturefile` 全部指向游戏目录中真实存在的 `.dds`，零黑框风险。

#### 2.3.1 28 座新奇观完整名录（坐标、地区、日期、贴图、强度递增）

| 奇观 ID | 中文名 | 省份（坐标） | 大区 | 大洲 | 历史日期 | 建造成本 | T0/T1/T2/T3 强度合计 |
|---|---|---|---|---|---|---|---|
| eu4r_warsaw_royal_castle | 华沙皇家城堡 | 257 Warszawa | poland_region | europe | 1596.01.01 | 500 金 | 0.21/0.39/0.6/0.97 |
| eu4r_gniezno_cathedral | 格涅兹诺大教堂 | 4526 Gniezno | poland_region | europe | 1340.01.01 | 500 金 | 0.72/1.16/1.62/2.42 |
| eu4r_danzig_crane_port | 格但斯克起重机商港 | 43 Danzig | baltic_region | europe | 1444.01.01 | 500 金 | 5.15/10.28/15.43/25.6 |
| eu4r_vilnius_cathedral_university | 维尔纽斯主教座堂与大学 | 272 Lithuania | baltic_region | europe | 1387.01.01 | 500 金 | 0.68/1.1/1.53/2.38 |
| eu4r_lviv_old_town | 利沃夫老城与亚美尼亚主教座堂 | 2961 Lwow | poland_region | europe | 1356.01.01 | 500 金 | 1.72/2.17/3.63/4.35 |
| eu4r_uppsala_cathedral | 乌普萨拉大教堂 | 1 Uppland | scandinavia_region | europe | 1435.01.01 | 500 金 | 0.72/1.16/1.62/2.42 |
| eu4r_nidaros_cathedral | 尼达洛斯主教座堂 | 20 Trondelag | scandinavia_region | europe | 1300.01.01 | 500 金 | 0.72/1.16/1.62/2.41 |
| eu4r_kalmar_castle | 卡尔马城堡 | 3 Kalmar | scandinavia_region | europe | 1397.01.01 | 500 金 | 0.34/0.61/0.9/1.39 |
| eu4r_turku_castle | 图尔库城堡 | 28 Nyland | scandinavia_region | europe | 1280.01.01 | 500 金 | 0.2/0.36/0.54/0.77 |
| eu4r_brno_spilberk | 布尔诺施皮尔贝格城堡 | 265 Brno | north_german_region | europe | 1270.01.01 | 500 金 | 1.18/1.35/1.53/2.87 |
| eu4r_nuremberg_castle | 纽伦堡帝国城堡 | 67 Nurnberg | south_german_region | europe | 1050.01.01 | 500 金 | 0.27/0.51/0.77/1.19 |
| eu4r_lubeck_holstentor | 吕贝克霍尔斯坦门 | 45 Lubeck | north_german_region | europe | 1464.01.01 | 500 金 | 5.15/10.26/15.4/25.55 |
| eu4r_pozsony_st_martin | 波宗索尼圣马丁加冕大教堂 | 1772 Pozsony | carpathia_region | europe | 1452.01.01 | 500 金 | 0.7/1.13/1.58/2.37 |
| eu4r_bukhara_kalan | 布哈拉卡扬宣礼塔与清真寺 | 442 Bukhara | central_asia_region | asia | 1127.01.01 | 500 金 | 5.67/11.08/16.5/22.28 |
| eu4r_herat_friday_mosque | 赫拉特星期五清真寺 | 446 Herat | khorasan_region | asia | 1200.01.01 | 500 金 | 0.67/1.08/1.5/2.32 |
| eu4r_merv_caravanserai | 梅尔夫古商队驿站 | 445 Merv | khorasan_region | asia | 1200.01.01 | 500 金 | 5.15/10.26/15.4/25.53 |
| eu4r_astrakhan_volga_port | 阿斯特拉罕伏尔加商港 | 464 Astrakhan | crimea_region | europe | 1450.01.01 | 500 金 | 5.2/10.34/15.52/25.68 |
| eu4r_sofala_port | 索法拉商港 | 1186 Sofala | south_africa_region | africa | 1300.01.01 | 500 金 | 5.15/10.26/15.4/25.53 |
| eu4r_ife_sacred_city | 伊费圣城与奥杜杜瓦神庙 | 1146 Ife | niger_region | africa | 1100.01.01 | 500 金 | 0.72/1.17/1.63/2.43 |
| eu4r_gao_askia_tomb | 加奥阿斯基亚陵 | 1133 Gao | sahel_region | africa | 1495.01.01 | 500 金 | 0.67/1.08/1.49/2.3 |
| eu4r_mombasa_jesus_fort | 蒙巴萨耶稣堡 | 1202 Mombasa | east_africa_region | africa | 1593.01.01 | 500 金 | 0.29/0.54/0.82/1.29 |
| eu4r_hanoi_temple_literature | 升龙文庙国子监 | 613 Dong Kinh | indo_china_region | asia | 1070.01.01 | 500 金 | 0.21/0.39/0.6/0.96 |
| eu4r_sukhothai_wat | 素可泰大佛寺 | 601 Sukhothai | indo_china_region | asia | 1292.01.01 | 500 金 | 0.72/1.16/1.62/2.42 |
| eu4r_suwon_hwaseong | 水原华城 | 4230 Suwon | korea_region | asia | 1796.01.01 | 750 金 | 0.25/0.48/0.73/1.19 |
| eu4r_quanzhou_qingjing_mosque | 泉州清净寺与刺桐港 | 1829 Quanzhou | south_china_region | asia | 1009.01.01 | 750 金 | 5.65/11.01/16.4/27.05 |
| eu4r_cuzco_coricancha | 库斯科太阳神殿与萨克塞瓦曼 | 808 Cuzco | peru_region | south_america | 1438.01.01 | 750 金 | 0.79/1.56/2.35/3.34 |
| eu4r_cholula_great_pyramid | 乔卢拉大金字塔 | 2644 Cholula | mexico_region | north_america | 900.01.01 | 500 金 | 1.7/2.13/3.57/4.35 |
| eu4r_havana_morro | 哈瓦那莫罗要塞 | 484 Havana | carribeans_region | north_america | 1589.01.01 | 750 金 | 0.29/0.54/0.82/1.29 |

#### 2.3.2 28 座新奇观贴图复用表与 Tier 3 核心修正

| 奇观 ID | 复用原版 .dds 贴图 | Tier 3 国家修正 | Tier 3 省份修正 |
|---|---|---|---|
| eu4r_warsaw_royal_castle | great_project_royal_palace_caserta.dds | stability_cost_modifier=-0.07；governing_capacity_modifier=0.08；advisor_cost=-0.07；prestige=0.5 | local_tax_modifier=0.25 |
| eu4r_gniezno_cathedral | great_project_cologne_cathedral.dds | stability_cost_modifier=-0.07；church_loyalty_modifier=0.15；prestige=0.5；tolerance_own=1.5 | local_tax_modifier=0.2 |
| eu4r_danzig_crane_port | great_project_belem_tower.dds | trade_efficiency=0.12；global_trade_power=0.08；global_sailors_modifier=0.2 | province_trade_power_value=25；trade_value_modifier=0.2 |
| eu4r_vilnius_cathedral_university | great_project_StBasil_cathedral.dds | advisor_cost=-0.08；technology_cost=-0.05；tolerance_own=1.5；prestige=0.5 | local_tax_modifier=0.25 |
| eu4r_lviv_old_town | great_project_prague.dds | trade_efficiency=0.1；tolerance_heretic=1.5；improve_relation_modifier=0.15；prestige=0.4 | local_tax_modifier=0.2；local_unrest=-2 |
| eu4r_uppsala_cathedral | great_project_cologne_cathedral.dds | tolerance_own=1.5；church_loyalty_modifier=0.15；prestige=0.5；stability_cost_modifier=-0.07 | local_tax_modifier=0.2 |
| eu4r_nidaros_cathedral | great_project_heddal_stave_church.dds | religious_unity=0.15；tolerance_heretic=1.5；prestige=0.5；stability_cost_modifier=-0.06 | local_tax_modifier=0.2 |
| eu4r_kalmar_castle | great_project_kronborg.dds | land_morale=0.07；army_tradition=0.45；naval_morale=0.07 | local_defensiveness=0.5；local_garrison_size=0.3 |
| eu4r_turku_castle | great_project_bran_castle.dds | naval_morale=0.1；naval_forcelimit_modifier=0.15；trade_efficiency=0.07 | local_defensiveness=0.45 |
| eu4r_brno_spilberk | great_project_Edinburgh.dds | garrison_size=0.25；land_morale=0.07；stability_cost_modifier=-0.05 | local_defensiveness=0.5；local_unrest=-2 |
| eu4r_nuremberg_castle | great_project_malbork_castle.dds | prestige=0.5；land_morale=0.07；advisor_cost=-0.07；improve_relation_modifier=0.1 | local_defensiveness=0.45 |
| eu4r_lubeck_holstentor | great_project_brandenburg_gate.dds | trade_efficiency=0.12；global_trade_power=0.08；global_sailors_modifier=0.15 | province_trade_power_value=25；trade_value_modifier=0.2 |
| eu4r_pozsony_st_martin | great_project_notre_dame.dds | prestige=0.5；stability_cost_modifier=-0.07；tolerance_own=1.5；improve_relation_modifier=0.1 | local_tax_modifier=0.2 |
| eu4r_bukhara_kalan | great_project_registan_square.dds | monthly_piety_accelerator=0.003；tolerance_own=1.5；trade_efficiency=0.08；prestige=0.5 | local_tax_modifier=0.2；province_trade_power_value=20 |
| eu4r_herat_friday_mosque | great_project_baiturrahman_grand_mosque.dds | monthly_piety_accelerator=0.003；tolerance_heretic=1.5；prestige=0.5；stability_cost_modifier=-0.07 | local_tax_modifier=0.25 |
| eu4r_merv_caravanserai | great_project_ait_benhaddou.dds | trade_efficiency=0.11；caravan_power=0.15；global_trade_power=0.07 | province_trade_power_value=25；trade_value_modifier=0.2 |
| eu4r_astrakhan_volga_port | great_project_city_of_sarai.dds | trade_efficiency=0.11；global_trade_power=0.07；caravan_power=0.15；global_sailors_modifier=0.15 | province_trade_power_value=25；trade_value_modifier=0.2 |
| eu4r_sofala_port | great_project_kilwa_city.dds | trade_efficiency=0.11；global_trade_power=0.07；trade_steering=0.15 | province_trade_power_value=25；trade_value_modifier=0.2 |
| eu4r_ife_sacred_city | great_project_walls_benin2.dds | prestige=0.5；tolerance_own=1.5；religious_unity=0.15；culture_conversion_cost=-0.08 | local_tax_modifier=0.2 |
| eu4r_gao_askia_tomb | great_project_great_mosque_djenne.dds | monthly_piety_accelerator=0.003；tolerance_own=1.5；global_tax_modifier=0.05；prestige=0.5 | local_tax_modifier=0.25 |
| eu4r_mombasa_jesus_fort | great_project_malta_forts.dds | naval_morale=0.07；naval_forcelimit_modifier=0.15；trade_efficiency=0.07 | local_defensiveness=0.5；local_hostile_attrition=0.5 |
| eu4r_hanoi_temple_literature | great_project_temple_of_confucius.dds | technology_cost=-0.07；advisor_cost=-0.07；stability_cost_modifier=-0.07；prestige=0.5 | local_tax_modifier=0.25 |
| eu4r_sukhothai_wat | great_project_bagan_temples.dds | tolerance_own=1.5；religious_unity=0.15；prestige=0.5；stability_cost_modifier=-0.07 | local_tax_modifier=0.2 |
| eu4r_suwon_hwaseong | great_project_himeji_castle.dds | garrison_size=0.25；land_morale=0.07；stability_cost_modifier=-0.05；governing_capacity_modifier=0.07 | local_defensiveness=0.5；local_tax_modifier=0.25 |
| eu4r_quanzhou_qingjing_mosque | great_project_porcelain_tower_nanjing.dds | trade_efficiency=0.12；global_trade_power=0.08；tolerance_heretic=1.5；global_sailors_modifier=0.15 | province_trade_power_value=25；trade_value_modifier=0.2 |
| eu4r_cuzco_coricancha | great_project_machu_picchu.dds | prestige=0.5；stability_cost_modifier=-0.07；legitimacy=2；development_cost=-0.07 | local_tax_modifier=0.25；local_defensiveness=0.45 |
| eu4r_cholula_great_pyramid | great_project_chichen_itza.dds | monthly_piety_accelerator=0.003；tolerance_own=1.5；prestige=0.5；religious_unity=0.15 | local_tax_modifier=0.2；local_unrest=-2 |
| eu4r_havana_morro | great_project_fuerte_del_morro.dds | naval_morale=0.07；naval_forcelimit_modifier=0.15；trade_efficiency=0.07 | local_defensiveness=0.5；local_hostile_attrition=0.5 |

> 注：所有 `.dds` 均来自原版 `gfx/interface/great_projects/`；新 gfx 文件只新增 spriteType 映射，不复制或伪造贴图文件。

## 3. 里程碑 3：全量验证、52 汉化编译与部署

### 3.1 静态校验 `tools/validate.py`

- 结果：**PASSED: 0 errors.**（`passed = true`，错误 0 条）。
- 统计：txt_files=8，gfx_files=1，event_files=1，decision_files=1，great_project_files=2，modifier_files=1，localisation_keys=100。
- 覆盖：所有 `.txt`/`.gfx` 括号配对、事件图片存在性（反 `war = yes/no`、无效 `land_maintenance`）、本地化 UTF-8 格式/重复键/52 码可编码性。

### 3.2 专项校验 `tools/verify_eu4rework.py`

- 结果：**VERIFIED: 0 errors.**（`passed = true`；共 **1008** 项检查全部通过）。
- 教廷：验证 on_actions 挂载、脚本效果存在与计分键值、3 个决议条件/效果/AI 权重、6 个事件、所有修正/好感修正定义与本地化、事件引用和图片合法性。
- 奇观：验证原版再平衡 138 座 ID/起始省无丢失、6 座超模预期值、39 座加强应用；28 座新奇观 28 个唯一无冲突省、四阶修正完整且单调递增、28 个 sprite 与贴图路径全部真实存在、56 个本地化键齐全且含中文。
- 本地化：100 个键全部通过 52 汉化 codec 编码-解码回环 100% 一致。
- 结果文件：`verification/eu4r_verification.json`。

### 3.3 编译与部署 `tools/build.py --deploy`

- 运行结果：`Built runtime mod at <local-path>`；`Deployed to <local-path> Interactive\Europa Universalis IV\mod\EU4Rework and <local-path> Interactive\Europa Universalis IV\mod\EU4Rework.mod`。
- 部署内容：`runtime` 下所有事件、决议、common（含 on_actions/scripted_effects/event_modifiers/opinion_modifiers/great_projects）、interface、本地化（已按 52 汉化双字节转码，CRLF + UTF-8 BOM）、`descriptor.mod`。
- 启动器描述文件：`<local-path> Interactive\Europa Universalis IV\mod\EU4Rework.mod` 已生成并指向部署目录。

### 3.4 产物清单

| 路径 | 说明 |
|---|---|
| `tools/audit_great_projects.py` | 原版奇观全量审计脚本（只读，产出 md/json） |
| `tools/rebalance_monuments.py` | 原版 01_monuments 可复现再平衡脚本（支持 `--check`） |
| `tools/build_new_monuments.py` | 28 座新奇观/GFX/本地化生成脚本（含省份与贴图存在性断言） |
| `tools/verify_eu4rework.py` | 专项校验脚本（教廷/奇观/贴图/本地化编码回环） |
| `tools/eu4r_gp_lib.py` | 奇观与地图省份/大区库工具 |
| `verification/great_projects_audit.md` / `.json` | 原版 138 座奇观审计报告与全量数据 |
| `verification/rebalance_summary.json` | 原版再平衡 224 处改动明细 |
| `verification/eu4r_verification.json` | 1008 项专项校验结果 |
| `DELIVERY_REPORT.md` | 本总交付报告 |

## 4. 后续使用与重新验证

1. 在 EU4 启动器中确保启用 `EU4 Rework` 及其依赖的 52 汉化基础模组。
2. 修改源码后按顺序运行：`python tools\audit_great_projects.py`（如需更新审计）、`python tools\rebalance_monuments.py`、`python tools\build_new_monuments.py`、`python tools\validate.py`、`python tools\verify_eu4rework.py`、`python tools\build.py --deploy`。
3. 所有自定义文件与变量均使用 `eu4r_` 前缀，可与 `EventRework` 独立共存。

