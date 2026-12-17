# EU4 Rework：阶段一与阶段四实施中文汇总报告

> 生成时间：2026-12-17  
> 工程目录：`<local-path>`  
> 模组名称：`EU4 Rework`  
> 目标版本：Europa Universalis IV v1.37.5（固定 `52 汉化` 单主线，不额外维护英文/无汉化变体）  
> 部署目录：`<local-path> Interactive\Europa Universalis IV\mod\EU4Rework` 及 `EU4Rework.mod`

> 合并说明（2026-12-17 后续更新）：本报告记录阶段一/阶段四实施时的工程状态；随后 EventRework 的 38 个自定义事件内容已并入本工程，合并后共 217 个事件文件、42 个本地化文件、5,470 个事件。最新合并后统计与冲突核验见 `verification/EVENT_REWORK_MERGE_REPORT.md`。

## 0. 结论总览

阶段一“通用池体验治理”与阶段四“界面、本地化与 AI 体验现代化”已在 EU4 Rework 工程内落地并通过全量校验与部署。

| 阶段 | 交付 | 结果 |
|---|---|---|
| 阶段一 | 通用事件池治理层完整进入 EU4 Rework：177 个原版覆盖文件、826 处收入封顶、19 个文化门控、45 个纯负面/低价值重制、10 个极端惩罚收敛、Top 30 + 第二批 16 个冷却 | 静态校验 0 错误，封顶 826/0 mismatch，池预算报告已生成 |
| 阶段一 | 事件池预算与批次治理：1,225 个周期候选全量统计；已治理 46 个，剩余 1,179 个明确分批计划 | `verification/event_pool_budget.md/.json` |
| 阶段四 | 事件卡规范与 Lint：`STYLE_GUIDE.md` + `lint_event_style.py`，16 个自定义事件与 45 个重制事件全通过 | 0 错误 / 0 警告 |
| 阶段四 | Tooltip 与非直观效果透明化：教廷金库 3 个隐藏效果选项补 `custom_tooltip`；现代化决议全部带总览 tooltip | 3/3 tooltip 校验通过 |
| 阶段四 | 本地化 QA 与 52 汉化键占用监控 | 4 个本地化文件、338 键、0 碰撞、0 错误 |
| 阶段四 | 国家现代化改革面板：5 决议 + 10 事件两步链 + 15 个修正 | 全部校验通过 |
| 阶段四 | AI 权重审计：自定义 30/30、重制 90/90 选项带 `ai_chance`；决议 8/8 有 `ai_will_do` | 硬检查 0 错误，遗留存量已登记 |

最终关键校验输出：

```text
validate.py             PASSED: 0 errors.
verify_eu4rework.py     VERIFIED: 0 errors.  (1008 checks)
verify_vanilla_rework.py PASSED: all vanilla rework acceptance checks satisfied.
verify_income_cap.py    verified 826 capped blocks, 0 mismatch(es)
lint_event_style.py     PASSED: event style lint passed. (errors=0 warnings=0)
check_localisation_qa.py PASSED: localisation QA checks passed. (errors=0 warnings=0)
check_ai_weights.py     PASSED: AI weight audit passed. (errors=0 warnings=0)
verify_modernization.py PASSED: all stage 1 + stage 4 acceptance checks satisfied.
build.py --deploy       Built and deployed to <local-path>
```

## 1. 阶段一：通用池体验治理

### 1.1 通用事件池治理层落地

将 EventRework 已验证的原版通用事件治理层完整移植进 EU4 Rework，并在此基础上扩展：

- 177 个原版事件覆盖文件进入 `source/events/`；有效 `add_years_of_income` **826 处 100% 四档封顶**，`verify_income_cap.py` 输出 `826 blocks, 0 mismatch`。
- 19 个文化/宗教门控事件（7 个先前 + 12 个本轮）：
  - 欧洲/基督教触发门控覆盖 GreatMen.4022、PersonalityEvents.39/.15、Innovativeness.2、RandomEvents.5052/5097/718、estate_nobles.8、church_estate_events.7/10、burghers_estate_events.9、Dynastic.9451；
  - 10 个理念组事件（贵族 103/104/106/107/112、宗教 402/405/412、人文 1900/1910）保留全文明触发，改写为跨文化中性中文。
- 45 个通用池纯负面/低价值事件全部重制为双选项取舍（40 个上一轮 + 本轮 5 个低价值微数值事件：`RandomEvents.727`、`RandomEvents.6420`、`ideagroups.709/.807/.909`）。原 40 个事件全部保留二选一与 45/55 或 50/50 的 AI 权重；5 个微数值事件由单选项变为带代价的抉择。
- 10 个极端惩罚事件收敛并保留 `# ER tame` 幂等标记（稳定、腐败、合法性、威望、行政点、通胀等全部落在 1.37 尺度内）。
- 历史灾害、内战、宗教战争、大明灾害等叙事保护事件未作内容改造，只保留收入封顶这一全局安全措施。

### 1.2 第二批高频冷却（Top 30 之外）

在 Top 30（`er_cd_*`，30 个事件）之外，新增第二批 16 个剩余高频通用事件，使用独立 `eu4r_cd_<id>` 冷却 flag：

| 文件 | 事件 | 期望频率（次/世纪） | 冷却 |
|---|---|---:|---:|
| `CorruptionEvents.txt` | corruption_event.2/.3/.4/.5/.6/.7/.8/.9/.10（9 个） | 2.5 | 3650 天（10 年） |
| `estate_led_regencies.txt` | estate_regency_events.2/.3/.4/.5/.6/.7/.9（7 个） | 1.25 | 1825 天（5 年） |

实现机制：事件顶层 `trigger` 加入 `NOT = { had_country_flag = { flag = eu4r_cd_<id> days = N } }`，每个 `option` 末尾 `set_country_flag = eu4r_cd_<id>`。校验结果 16/16 通过。

### 1.3 事件池预算报告与后续批次

`tools/audit_event_pool_budget.py` 基于 `verification/vanilla_full_audit.json` 生成 `verification/event_pool_budget.md/.json`：

| 指标 | 数值 |
|---|---:|
| 周期 `random_events` 候选总数 | 1,225 |
| 周期 `events` 直发候选 | 2 |
| 通用/随机/理念/阶层/海陆军池候选（generic pool） | 737 |
| 已治理候选（Top 30 + 第二批 16，去重） | 46 |
| 尚未处理候选 | 1,179 |
| 其中通用池未处理 | 713（已无 ≥ 1.0 次/世纪的剩余通用候选） |
| 已治理候选期望频率理论上限合计 | 170.8 次/世纪 |
| 未处理候选期望频率理论上限合计 | 331.71 次/世纪 |

剩余池分布与后续批次建议（`event_pool_budget.md` 第 4–5 节）：

- 第三批：`SubjectInteractionEvents` 等约 0.56 次/世纪的中频事件，按条约互动状态补 5 年冷却；
- 第四批：`ideagroups` / `RandomEvents` 中 0.25–0.5 次/世纪区间，按“理念组开启后一次性/十年冷却”处理；
- 低频尾部（< 0.25 次/世纪）保留原版 MTTH 节奏，仅对纯通知、零效果事件做人工合并评估。

### 1.4 低价值 MTTH / 微数值处理

- 5 个通用池单选项微数值事件已重制为二选一：
  - `RandomEvents.727`（战争厌战事件）：厚恤将士（-25 金币、厌战 -2） vs 宣讲战功（+5 威望、厌战 -1）；
  - `RandomEvents.6420`（葡萄酒歉收）：改良酿酒（-25 金币、+10 威望） vs 改征粮食（-5 威望、+25 行政点）；
  - `ideagroups.709`（进攻理念阅兵）：凯旋阅兵（-25 金币、+10 威望） vs 犒赏三军（-25 金币、+5 陆军传统）；
  - `ideagroups.807`（防御理念守城）：守城大典（-25 金币、+10 威望） vs 修葺要塞（-25 金币、+1 稳定）；
  - `ideagroups.909`（贸易理念商栈）：官营专卖（-25 金币、重商主义 +2） vs 招商让利（重商主义 +1、+25 外交点）。
- `Reforms.1`（财政改革：降通胀 / 保威望）与 `ideagroups.508`（间谍理念发现良吏：任选行政/外交/军事点）原本已有可博弈选择，保持不动。

## 2. 阶段四：界面、本地化与 AI 体验现代化

### 2.1 事件卡规范与 Linter

新增 `STYLE_GUIDE.md`，并新增 `tools/lint_event_style.py`，检查范围覆盖全部 4,866 个事件（含 177 个原版覆盖文件）：

| 指标 | 数值 |
|---|---:|
| 扫描事件数 | 4,866 |
| `eu4r_*` 自定义事件 | 16（教廷 6 + 现代化 10） |
| `er_rw_*` 重制事件 | 45 |
| 原版其他事件 | 4,805 |
| 检查选项数 / 带 `ai_chance` | 120 / 120 |
| 硬错误 / 警告 | 0 / 0 |

硬规则：`eu4r_*` 事件标题、描述、选项本地化键必须存在，图标必须是游戏真实存在的 `*_eventPicture`，每个选项必须有 `ai_chance`；`er_rw_*` 重制事件必须恰好 2 个选项并带 `ai_chance`；禁止全部选项裸 `factor = 0` 的死事件。规范同时定义标题 ≤ 24 字、描述 30–600 字、选项 ≤ 32 字、隐藏/通知事件例外等软规则。

### 2.2 非直观效果 Tooltip 透明化

- 教廷事件 `eu4r_papacy.20` 的 3 个含隐藏效果选项新增 `custom_tooltip`：
  - `eu4r_papacy.20.a.tooltip`：说明向目标天主教交战国拨款 500 金币、赋予 2 年圣战热忱、我国获得 25 教廷影响与 3 年赞助人修正、所有其他天主教国家 +20 好感；
  - `eu4r_papacy.20.b.tooltip`：说明省份选择与寺庙/大教堂/基础税收的优先顺序、永久省级修正与赞助人修正；
  - `eu4r_papacy.20.d.tooltip`：说明 500 金币入库、+1.5 腐败与 +0.025 改革愿望，以及 35% 走漏风声的宿敌 CB/好感后果。
- 现代化改革 5 个决议均通过 `custom_tooltip = eu4r_md_*_tt` 明确列出资源成本、2 年“推行中”修正、随后进入两步事件链；事件选项全部采用标准可见效果，无隐藏效果。

### 2.3 通知/弹窗体验治理

- 高频脉冲池 Top 30 + 第二批 16 个事件加独立冷却，显著压低连续刷屏上限；
- 5 个低价值微数值单选项事件升级为双选项，消除“点一下领蚊子腿”的无意义弹窗；
- 现代化改革的 5 个决议均在点击后立即弹出抉择事件，事件链后续结算按固定天数（545/730 天）准时到达，关键选择始终处于玩家当前操作视线；
- 原有 `eu4r_papacy` 隐藏事件 `.1` 仅作结算、不占玩家弹窗；信息面板通过决议主动触发（`eu4r_check_curia_score` / `eu4r_manage_curia_treasury`），避免被动通知骚扰。

### 2.4 本地化 QA 与 52 汉化键占用监控

新增 `tools/check_localisation_qa.py`，生成 `verification/localisation_qa_report.md/.json`：

| 指标 | 数值 |
|---|---:|
| 源码本地化文件数 | 4 |
| 源码本地化键总数 | 338 |
| 新增键（原版与 52 汉化均未占用） | 307 |
| 覆盖原版英文键（全部在白名单内） | 31 |
| 白名单键数（`eu4r_vanilla_loc_fix_l_english.yml`） | 150 |
| 原版英文本地化键总数（扫描基线） | 136,579 |
| 扫描到的 52 汉化补充包键数（workshop 目录） | 17,758 |
| 意外键碰撞 | 0 |
| 引用但缺失的键 | 0 |
| 硬错误 / 警告 | 0 / 0 |

检查内容：格式与重复键、`eu4r_*` 事件/决议/修正引用键完整性、`er_rw_*` 重制选项键完整性、`[...]`/`$...$` 变量成对、值内未转义双引号、空值、选项长度、中文间 ASCII 标点、运行时编译后值行是否残留原始 CJK（0 残留）、术语表 `LOCALISATION_GLOSSARY.md` 存在性与核心译名一致性（无缺失核心术语、无“教庭/教皇厅/宗座教堂”等非统一写法）。覆盖原版/52 汉化的键全部集中在白名单文件 `eu4r_vanilla_loc_fix_l_english.yml`，其他新增内容只用新键。

### 2.5 国家现代化改革面板（决议 + 事件链 + 修正）

按照 EU4 引擎能力上限，采用“常驻决议面板 + 两步事件链 + 永久修正”实现跨文明通用的国家现代化改革入口：

**文件：**
- `source/decisions/eu4r_modernization_decisions.txt`（5 个决议）
- `source/events/eu4r_modernization_events.txt`（10 个事件，`eu4r_modernization.1`–`.10`）
- `source/common/event_modifiers/eu4r_modernization_modifiers.txt`（15 个修正）
- `source/localisation/eu4r_modernization_l_english.yml`（85 个本地化键）

**5 个改革主题：**

| 决议 | 成本 | 立即收益 | 2 年推行中修正 | 事件链 |
|---|---|---|---|---|
| `eu4r_md_census` 清丈田亩·均平赋役 | -50 行政点、-50 金币 | — | 税收 +3%、全国不安 +1 | 事件 1 → 6 |
| `eu4r_md_academy` 兴办官学·译介实学 | -50 行政点、-50 金币 | — | 科技成本 -3%、理念成本 -2% | 事件 2 → 7 |
| `eu4r_md_currency` 整顿币制·设立官钱局 | -75 金币 | 通胀 -1 | 贸易效率 +3%、稳定成本 -2% | 事件 3 → 8 |
| `eu4r_md_arsenal` 设立军工局·统一制式 | -50 军事点、-50 金币 | — | 纪律 +1%、陆军士气 +2% | 事件 4 → 9 |
| `eu4r_md_admin` 整饬吏治·考成问责 | -50 行政点 | 腐败 -0.25 | 每年腐败 -0.03 | 事件 5 → 10 |

**事件链结构：**
- 决议点击 → 立即弹出启动事件（例如事件 `eu4r_modernization.1` 清丈田亩的阻力）→ 选择激进/渐进路径 → 545 或 730 天后结算事件（`6`–`10`）→ 在“著为永制（legacy 永久修正，激进路径追加稳定/腐败代价）”与“稍作妥协（compromise 永久修正 +1 稳定）”之间抉择。
- 每个决议的 `potential` 带 `is_year = 1450` 与 `NOT done / NOT active` flag 门槛，执行后不可重复刷取；结算事件清除 active/路径 flag 并置 done flag；全部永久修正均带本地化名称与说明。
- `ai_will_do = factor 20`：玩家可主动使用，AI 国家也会按优先级推进改革；`custom_tooltip` 在决议面板直接说明成本与事件链。

### 2.6 AI 权重审计

新增 `tools/check_ai_weights.py`，生成 `verification/ai_weight_audit.md/.json`：

| 指标 | 数值 |
|---|---:|
| 扫描事件总数 | 4,866 |
| 检查选项总数 | 8,935 |
| `eu4r_*` 自定义事件选项 / 带 `ai_chance` | 30 / 30 |
| `er_rw_*` 重制事件选项 / 带 `ai_chance` | 90 / 90 |
| 原版覆盖多选项事件缺 `ai_chance`（遗留存量） | 1,625 |
| 原版覆盖裸 `factor = 0` 选项（遗留存量） | 463 |
| 检查决议数 / 缺 `ai_will_do` | 8 / 0 |
| 玩家专用决议权重 0 白名单 | `eu4r_check_curia_score`、`eu4r_seize_papal_regency` |
| 硬错误 / 警告 | 0 / 0 |

已修复/确认的范围：全部自定义事件与重制事件每个选项都有显式 `ai_chance`；无负权重；无“全部选项裸 factor=0”的死事件；所有 8 个自定义决议都有 `ai_will_do`；没有任何未列入白名单的零权重决议。原版覆盖文件里 1,625 个缺权重多选项事件作为遗留存量登记，不一次性批量覆写，后续按高频池逐批补权重。

## 3. 工程文件与关系说明

- 本轮新增/扩展的工具（均在 `<local-path>`）：
  - `apply_negative_rework.py`（扩展至 45 个重制事件）
  - `apply_cooldowns_batch2.py`（第二批 16 个冷却）
  - `audit_event_pool_budget.py`（池预算报告）
  - `lint_event_style.py`（事件卡规范 Lint）
  - `check_localisation_qa.py`（本地化 QA / 52 汉化键占用）
  - `check_ai_weights.py`（AI 权重审计）
  - `verify_modernization.py`（阶段一/四专项验收）
  - 既有工具导入：`copy_vanilla_events.py`、`apply_income_cap.py`、`verify_income_cap.py`、`apply_culture_filters.py`、`apply_cooldowns.py`、`verify_vanilla_rework.py`。
- 新增文档：`STYLE_GUIDE.md`、`LOCALISATION_GLOSSARY.md`、`verification/STAGE1_STAGE4_SUMMARY.md`。
- 新增机器可读报告：`verification/event_pool_budget.json`、`event_style_report.json`、`localisation_qa_report.json`、`ai_weight_audit.json`、`localisation_qa_report.md`、`ai_weight_audit.md`、`event_style_report.md`、`event_pool_budget.md`。
- 与 EventRework 的关系：本工程现在已包含 177 个原版事件覆盖文件（含收入封顶、文化门控、重制、冷却等完整治理层），与独立工程 `<local-path>` 的原版覆盖层存在同名文件；若同时启用两个模组，请只启用其中一个，或以 EU4 Rework 为主模组。EU4 Rework 自身新增内容仍全部使用 `eu4r_` 前缀，不影响与其它 `eu4r_` 系列模块的合并。
- 之前把 EventRework 工程目录短暂改名为 `EU4ReworkEvents` 的操作已完整回滚；`<local-path>` 的 `descriptor.mod` 与 `tools/build.py` 已恢复原名 `EventRework` / `EventRework` 部署目标，未留下改名残留。

## 4. 最终构建与部署核对

- `python tools/validate.py`：`PASSED: 0 errors.`
  - 188 个 `.txt`、1 个 `.gfx`、179 个事件文件、2 个决议文件、2 个奇观文件、2 个修正文件、338 个本地化键、0 错误。
- `python tools/verify_eu4rework.py`：`VERIFIED: 0 errors.`（1,008 项检查）
- `python tools/verify_vanilla_rework.py`：
  - 收入封顶 826 块；门控 19/19；理念组中性 10/10；纯负面/微数值重制 45/45；严苛收敛 10/10；Top 30 冷却 30/30；缺失键 29/29。
- `python tools/verify_income_cap.py`：`verified 826 capped blocks, 0 mismatch(es)`
- `python tools/lint_event_style.py`：`PASSED`（0 错误 0 警告）
- `python tools/check_localisation_qa.py`：`PASSED`（0 错误 0 警告）
- `python tools/check_ai_weights.py`：`PASSED`（0 错误 0 警告）
- `python tools/verify_modernization.py`：`PASSED`（批次 16/16、决议 5/5、事件 10/10、修正 15/15、tooltip 3/3、报告 3/3）
- `python tools/build.py --deploy`：已构建并部署至 `<local-path> Interactive\Europa Universalis IV\mod\EU4Rework` 及 `EU4Rework.mod`；部署后 179 个事件文件、4 个本地化文件、2 个决议文件；本地化值行已转为 52 汉化双字节编码（值行原始 CJK 残留 0）。

## 5. 交付状态

代码、静态校验、阶段一/阶段四专项验收、本地化 52 汉化编码构建与 EU4 模组目录部署均已闭环；**尚欠实测环节，但工程完成**——尚未在 EU4 客户端内实际开局运行验证。
