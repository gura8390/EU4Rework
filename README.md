# EU4 Rework（欧陆风云4 大修模组）

> 目标游戏：Europa Universalis IV **v1.37.5**  
> 本地化基线：**52 汉化**（源码为可读 UTF-8 简体中文，构建时自动转换为 52 汉化双字节编码）  
> 模组显示名：`EU4 Rework`  
> 工程目录：`<仓库根目录>`  
> 仓库：<https://github.com/gura8390/EU4Rework>

EU4 Rework 是一个面向 EU4 v1.37.5 的大型综合改造模组，当前包含 **共和制与议会系统重构、教廷系统重构、奇观系统重构、国家现代化改革面板、原版事件治理层、EventRework 自定义事件内容、52 汉化本地化与自动化校验工具链**。

工程已从 `EventRework` 合并完成，原 `EventRework` 独立部署已退役归档；当前只维护 EU4 Rework 一个工程与一个模组。

---

## 一、功能总览

| 模块 | 主要内容 | 规模 |
|---|---|---|
| 教廷系统重构 | 取消随机教廷选举、地缘/实力精确计分、实际教监身份、教廷金库调度、武力摄政、信息面板 | 6 个事件、3 个决议、5 个事件修正、3 个好感修正 |
| 教廷原生界面（Harmony 扩展） | 小地图按钮条入口的「教廷与枢机团」原生面板：实际教监、领跑者、七项支持度、总分与差距、参选资格、金库档位与冷却；可刷新评估、调度金库（四项直接结算）、武力摄政（确认弹窗） | 2 个原生窗口、5 个隐藏技术事件、1 组共享脚本效果、Lua 扩展 + 974 国标签映射 |
| 奇观系统重构 | 原版 138 座奇观再平衡、新增 28 座历史考据奇观、复用原版 DDS 贴图 | 138 座原版 + 28 座新增 = 166 座奇观 |
| 国家现代化改革面板 | 5 条跨文明改革路线，每条含决议入口、两步事件链、永制/折中永久修正 | 5 决议、10 事件、15 修正 |
| 共和制与议会系统重构 | 四大支柱 + 风味扩充：选举与执政官养成、16 项战略级议会法案与去恶心化贿赂、共和制政府改革与后期专制主义破局、无议会旧制度时代宪政压力（欧洲满值 + 非欧洲启蒙占比分档 + 共和制豁免）、40 个选举/议会/共和风味事件 | 2 个主选举重构、2 决议、47 事件、39 修正、16 法案、111 条贿赂定义、2 个政府改革文件、6 档 triggered_modifiers |
| 原版事件治理层 | 收入封顶、文化/宗教门控、纯负面/低价值事件重制、极端惩罚收敛、高频事件冷却 | 覆盖 177 个原版事件文件、826 处收入封顶 |
| EventRework 合并内容 | 34 个国家的 444 个国别事件 + 4 个文化圈随机事件池 160 个事件 | 604 个自定义事件、1,698 个修正 |
| 本地化与工具链 | 52 汉化编码、事件卡规范、术语表、AI/本地化/冲突审计、一键构建部署 | 44 个本地化文件、7,122 个本地化键 |

当前工程统计：

- 事件文件：**222 个**（178 个原版覆盖文件 + 44 个自定义事件文件）
- 全部事件：**5,524 个**（自定义 667 个 + 原版覆盖重制 45 个 + 原版其他 4,812 个）
- 自定义事件选项：**1,979 个**，全部带 `ai_chance`
- 自定义事件修正：**1,757 个**（42 个修正文件）
- 自定义决议：**10 个**（教廷 3 个 + 现代化改革 5 个 + 共和制/议会 2 个）
- 议会战略级法案：**16 项**；议会贿赂定义：**111 条**
- 本地化文件：**44 个**，本地化键：**7,122 个**

---

## 二、教廷系统重构

面向所有天主教国家，核心是取消原版教廷选举中的大量随机因素，改成**可计算、可查看、可争夺的地缘与实力计分体系**。

### 1. 实际教监选举

- 教宗逝世时通过 `on_monarch_death` 触发结算事件 `eu4r_papacy.1`，自动核算所有天主教国家（不含教皇国）的得分，选出得分最高者为新的**实际教监**。
- 参选资格门槛：仅天主教国家、非教皇国可参选，且发展度必须达标——当教皇国发展度高于 200 时，参选国发展度必须严格高于教皇国；当教皇国发展度不高于 200 时，参选国发展度必须高于 200。不满足条件的小国不会进入候选与计分循环。
- 计分维度：

| 维度 | 说明 |
|---|---|
| 红衣主教基本盘 | 每拥有 1 名红衣主教 +15 分 |
| 意大利核心地缘 | 首都位于意大利地区 +25 分 |
| 意大利领土渗透 | 意大利地区每省 +2 分，最多 10 省（上限 +20 分）。仅**首都位于意大利地区之外**的国家可获此加成；首都位于意大利地区的国家（如佛罗伦萨等意大利小国）不获得该加成，**意大利（ITA）**作为例外仍可获得。 |
| 与教皇国陆地接壤 | +10 分 |
| 罗马政治控制 | 教皇国为本国附庸 +80 分 |
| 神罗与同盟 | 与教皇国结盟 +20 分；身兼神罗皇帝且罗马在神罗内再 +15 分 |
| 外交与虔诚 | 教皇国好感、外交声望、宗教统一等组成的动态得分 |

- 新的实际教监获得国家标记 `actual_papal_controller` 与永久修正 `eu4r_actual_papal_controller_mod`：侵略扩张影响 -15%、+1 外交官、+1 免费行政政策、每年威望 +0.5。
- 胜出者收到事件 `eu4r_papacy.2`，其中列出总分与 7 项细分得分。

### 2. 教廷系统决议

| 决议 | 可见对象 | 功能 |
|---|---|---|
| 查看枢机团支持度评估 | 任意天主教国家 | 立即重新核算全部天主教国家得分，刷新领跑者与实际教监，并弹出 `eu4r_papacy.10` 信息面板，列出本国 7 项得分、总分、领跑者得分与差距。该决议仅提供信息，AI 权重为 0。 |
| 武力摄政圣座 | 天主教国家（非教皇国、非现任实际教监），战争中直接占领罗马（省份 118） | 剥夺旧实际教监，自任实际教监并获得永久修正；其他天主教国家对我国 -50 好感（20 年）；所有已知天主教国家获得 35 点对我国侵略扩张；向所有已知天主教国家触发「罗马传来惊雷」事件 `eu4r_papacy.11`。 |
| 调度教廷金库 | 现任实际教监 | 每 3 年可调度一次；设置冷却并打开 `eu4r_papacy.20` 事件面板。 |

### 3. 教廷金库调度事件 `eu4r_papacy.20`

| 选项 | 成本 | 效果摘要 |
|---|---|---|
| 拨款资助圣战 | 500 教廷金库 | 向正在与非基督教徒交战、对我方好感最高的天主教国家拨款 500 金币，并赋予 2 年「圣战热忱」（陆军士气 +10%）；我国获得 25 教廷影响与 3 年「圣战赞助人」；所有其他天主教国家对我国好感 +20。 |
| 兴建宗座大教堂 | 400 教廷金库 | 在我国/盟友的高发展天主教省份中择一：优先建寺庙，其次建大教堂，若二者皆有则增加基础税收与生产；该省获得永久「宗座大教堂」省级修正，我国获得永久「宗座大教堂赞助人」修正。 |
| 派遣宗座特使团 | 300 教廷金库 | 对所有欧洲天主教国家降低 10 点对我国侵略扩张。 |
| 秘密截留公款 | 500 教廷金库 | 将 500 金币转入国库，增加 1.5 腐败与 0.025 改革愿望；35% 概率走漏风声，使天主教宿敌获得侮辱宣战理由（120 个月）与 -30 好感（10 年），并触发丑闻事件 `eu4r_papacy.21`。 |
| 暂不调度 | 0 | 保底选项，防止金库不足时事件无选项可点。 |

相关事件与修正：

- 事件：`eu4r_papacy.1/2/10/11/20/21`
- 修正：`eu4r_actual_papal_controller_mod`、`eu4r_crusade_fervor`、`eu4r_papal_crusade_patron`、`eu4r_papal_cathedral_patron`、`eu4r_papal_cathedral_province`
- 好感修正：`eu4r_usurped_papacy_opinion`、`eu4r_papal_gratitude_opinion`、`eu4r_curia_scandal_opinion`

所有隐藏效果、目标选择与随机后果都通过 `custom_tooltip` 明确说明；决议与事件选项提示经过清理，只显示简洁说明，不再展开内部脚本与“触发事件”行。

### 4. 教廷原生界面（Harmony 扩展，可选）

本模组自带 Harmony 扩展 `eu4-harmony/`（扩展 id `eu4r-curia-ui`，API 0.3）。安装 Harmony 1.4.0 并启用本模组后，小地图右侧按钮条会出现「教廷与枢机团」入口（金色圆框十字图标）：

![教廷与枢机团面板](docs/images/curia-ui-panel.png)

- 主面板「教廷与枢机团」：现任实际教监、当前领跑者（含得分）、本国支持度总分与领跑者差距、参选资格、七项得分明细、教廷金库档位（达到 500 / 400–499 / 300–399 / 不足 300）、三年调度冷却状态；底部三个按钮：
  - **刷新评估**：触发隐藏事件 `eu4r_papacy.90`，重新核算全部天主教国家得分并刷新实际教监；
  - **调度教廷金库**：打开金库调度面板（截图见 `docs/images/curia-ui-treasury.png`）；
  - **武力摄政圣座**：条件满足时可点，先弹出原生确认弹窗，确认后才执行原决议 `eu4r_seize_papal_regency`。
- 金库调度面板：四项调度（资助圣战 500 / 兴建宗座大教堂 400 / 派遣宗座特使团 300 / 秘密截留公款 500）按金库档位启用或禁用，悬停提示写明效果或禁用原因；点击「执行」后经隐藏事件 `eu4r_papacy.30`–`33` 与 `eu4r_papacy.20` 共用同一组脚本效果（`eu4r_curia_*_effect`）立即结算，进入三年冷却并返回主面板显示结果。
- 数据来源：面板只读取本模组自己的变量与标记，不读取任意内存；为了在 Lua 中快速取得实际教监与领跑者的国标签，`eu4r_papacy.90` 调用生成的 `eu4r_ui_identify_curia_holders_effect` 把两个标记映射为数字 id，Lua 通过 `eu4-harmony/lua/tags.lua` 还原（`tools/gen_curia_ui_ids.py` 生成，当前覆盖原版 974 个标签）。
- 异步刷新：Harmony 的事件效果在触发后的一两帧才落到游戏状态，面板通过 `eu4r_ui_refresh_serial` 串行号轮询，确认刷新生效后再读取并重绘；刷新/金库动作期间按钮暂不响应，完成后自动恢复。
- 同步修复了两处原有教廷脚本缺陷：
  - 实际教监初始化原先依赖 `any_country = { has_country_flag = ... }` 判断，实测在 1.37.5 中会误判为「没有教监」并清掉标记却不重新任命；现改用全局标记 `eu4r_has_actual_controller` 与 `every_country` 循环，刷新时能正确初始化/保持实际教监。
  - 事件 `eu4r_papacy.10` 原先用 `set_variable = { which = ... which = PAP }` 复制 `PAP` 的变量（标签作用域在该变量效果中无效），导致领跑者得分显示为 0；现改由领跑者本国保存一份 `eu4r_papal_leader_score`，事件 `.10` 通过 `PREV` 复制。
- 未安装 Harmony 时：`eu4-harmony/` 目录不会被读取，新增的隐藏事件不会被触发，决议与事件路径完全照旧，不影响原有玩法。安装 Harmony 后如出现异常，可在游戏内 **Harmony 设置 → 高级** 或日志目录查看 `extension-eu4r-curia-ui` 的日志。
- 开发者校验（在 `<仓库根目录>` 下）：

```powershell
cd source
eu4-harmony check
eu4-harmony test
cd ..
python tools\verify_eu4rework.py
```


---

## 三、奇观系统重构

### 1. 原版 138 座奇观再平衡

以游戏原版 `01_monuments.txt` 为基线审计 138 座原版奇观，保留了全部原版奇观 ID、顺序、结构、注释与 ambient object，共实施 **224 处数值改动**：

- **6 座超模奇观收敛**：阿尔罕布拉宫、紫禁城、天房、马耳他要塞、大宫廷、凡尔赛宫；
- **39 座弱势/鸡肋奇观加强**：在 Tier 2 与 Tier 3 增补国家级战略收益；
- **3 项文化硬锁放宽**：允许更合理的使用范围。

### 2. 新增 28 座历史考据奇观

新增奇观全部使用 `eu4r_` 前缀，拥有完整的 T0–T3 分层修正、建造成本、升级时间、触发条件与 52 汉化名称/描述。每座奇观的 `start` 省份均已核对：原版无奇观冲突、省份存在；贴图全部复用游戏原版真实存在的 `gfx/interface/great_projects/great_project_*.dds`，并由 `source/interface/eu4r_monuments.gfx` 注册。

新增的 28 座奇观：

- **波兰-立陶宛与东欧**：华沙皇家城堡、格涅兹诺大教堂、格但斯克起重机商港、维尔纽斯主教座堂与大学、利沃夫老城与亚美尼亚主教座堂
- **北欧**：乌普萨拉大教堂、尼达洛斯主教座堂、卡尔马城堡、图尔库城堡
- **中欧**：布尔诺施皮尔贝格城堡、纽伦堡帝国城堡、吕贝克霍尔斯坦门、波宗索尼圣马丁加冕大教堂
- **中亚与丝路**：布哈拉卡扬宣礼塔与清真寺、赫拉特星期五清真寺、梅尔夫古商队驿站、阿斯特拉罕伏尔加商港
- **非洲**：索法拉商港、伊费圣城与奥杜杜瓦神庙、加奥阿斯基亚陵、蒙巴萨耶稣堡
- **东亚与东南亚**：升龙文庙国子监、素可泰大佛寺、水原华城、泉州清净寺与刺桐港
- **美洲**：库斯科太阳神殿与萨克塞瓦曼、乔卢拉大金字塔、哈瓦那莫罗要塞

---

## 四、国家现代化改革面板

由于 EU4 原生界面不支持任意新增独立面板，本模组采用“**常驻决议入口 + 两步事件链 + 永久修正**”的方案，为任意国家提供跨文明的现代化改革路线。所有决议从 **1450 年**起可用，每个国家每条路线只能完成一次；AI 权重为 20，AI 国家也会按优先级推进改革。

### 1. 五条改革路线

| 决议 | 成本 | 立即收益 | 2 年“推行中”修正 | 事件链 |
|---|---|---|---|---|
| 清丈田亩·均平赋役 | -50 行政点、-50 金币 | — | 全国税收 +3%、全国不安 +1 | `eu4r_modernization.1` → `.6` |
| 兴办官学·译介实学 | -50 行政点、-50 金币 | — | 科技成本 -3%、理念成本 -2% | `.2` → `.7` |
| 整顿币制·设立官钱局 | -75 金币 | 通胀 -1 | 贸易效率 +3%、稳定度成本 -2% | `.3` → `.8` |
| 设立军工局·统一制式 | -50 军事点、-50 金币 | — | 纪律 +1%、陆军士气 +2% | `.4` → `.9` |
| 整饬吏治·考成问责 | -50 行政点 | 腐败 -0.25 | 每年腐败 -0.03 | `.5` → `.10` |

### 2. 事件链与最终修正

每条改革路线包含两步事件：

1. **启动抉择事件**（`.1`–`.5`）：玩家在“雷厉风行/激进推进”与“先行试点/循序渐进”之间选择。激进路径通常立即付出稳定度或行政点，并在 545 天后进入结算；渐进路径在 730 天后进入结算。
2. **成效结算事件**（`.6`–`.10`）：玩家在两种长期制度之间抉择：
   - **著为永制（legacy）**：获得较强的永久国家修正，但激进路径会追加稳定度惩罚，渐进路径追加少量腐败代价；
   - **稍作妥协（compromise）**：获得温和的永久修正，并立即 +1 稳定度。

15 个修正中的主要效果：

| 改革 | 永制修正 | 折中修正 |
|---|---|---|
| 清丈田亩 | 全国税收 +8%、生产效率 +4%、稳定度成本 -5%、全国不安 -1 | 全国税收 +3%、生产效率 +2% |
| 官学译馆 | 科技成本 -5%、理念成本 -5%、每年威望 +0.5 | 科技成本 -2.5%、每年威望 +0.25 |
| 官铸一统 | 贸易效率 +5%、全国税收 +3%、稳定度成本 -3% | 贸易效率 +2%、生产效率 +2% |
| 军工局 | 纪律 +2.5%、陆军士气 +5%、炮兵战斗力 +5% | 纪律 +1%、陆军士气 +2.5%、步兵战斗力 +3% |
| 考成问责 | 每年腐败 -0.05、全国不安 -1、行政效率 +2%、稳定度成本 -5% | 每年腐败 -0.02、全国不安 -0.5 |

决议与事件选项的 tooltip 均经过清理：决议只显示简洁的总览说明，启动/结算事件只显示实际成本与结果，内部标记和“触发事件”行全部隐藏在 `hidden_effect` 中。

---

## 五、共和制与议会系统重构（四大支柱）

### 1. 支柱一：共和制选举与执政官养成

- 以原版 `Elections.txt` 为基线改写常规共和选举事件 `700`、`701`，保留全部事件 ID、特殊政体（威尼斯、荷兰、美国、海盗、神权共和、革命共和等）分支与 `elections.707/711/720/721/800` 原样内容。
- 三类常规候选人基础能力由 `4/1/1` 提升为 **`5/2/2`**；`republican_tradition = 80` 时进入良政推举分支，提升为 **`5/3/2`**（专长 5 点、另两项 3 点与 2 点）；候选人初始年龄统一为 **26–36 岁**。
- 新增第 4 选项 `eu4r_rep_technocrat_option`「跨党派技术官僚」：**`4/4/4`**、28–34 岁；消耗 5 点共和传统，并在国库 ≥50 时额外支付 50 金币（国库不足则只扣传统）。
- 4 年制连任传统扣除由 `-10` 收敛为 **`-7`**（附加选举成本分支由 `-15` 收敛为 **`-11`**）；连任时获得 4 年修正 `eu4r_rep_experienced_executive`（行政科技成本 -5%、理念成本 -5%、顾问花费 -10%）。
- 常驻决议 `eu4r_rep_cabinet_counsel`「召开元老院专家委员会」：仅共和制可见，以 `has_ruler_flag = eu4r_rep_cabinet_used` 精确限定每届执政官只能使用一次；事件 `eu4r_rep.1` 提供行政/外交/军事专家团三个定向选项，各消耗 75 金币与 3 点共和传统，使对应执政官能力 +1 并获得 4 年修正（`eu4r_rep_adm_council` / `eu4r_rep_dip_council` / `eu4r_rep_mil_council`）；「暂不召开」不扣资源、不标记已使用。
- 新增 4 个共和制专属风味与政治互动事件 `eu4r_rep.2`–`.5`（市政厅修缮、公民监察、行会与大学请愿、平民精英晋升），均为两选项取舍，带共和制触发与 10 年冷却。

### 2. 支柱二：议会大刀阔斧重构

- 新建 `source/common/parliament_issues/eu4r_parliament_issues.txt`，新增 **16 项四大体系战略级大法案**；每项均含 `effect`、`modifier`、`chance`、`ai_will_do` 与完整中文名/说明，共和制通过时在 `effect` 中自动额外奖励 **+4 共和传统**。

| 体系 | 法案 | 核心修正 |
|---|---|---|
| 宪政与集权 | 国家常备军 / 中央财政审计 / 法治文官录用 / 行省自治协调宪章 | 陆军上限 +10%、最大专制主义 +15；建造花费 -10%、年度腐败 -0.05、税收 +10%；行政效率 +5%、顾问花费 -15%、改革进度 +15%；自治度 -5%、治理容量 +15%、不安 -1 |
| 商业与金融 | 特许股份公司 / 国家公债与贴现 / 国内关税统一 / 国家造币与度量 | 商人 +1、贸易效率 +15%、贸易力量 +10%；利息 -1、通胀削减 +5%、生产效率 +10%；贸易转向 +20%、商队力量 +20%、发展成本 -5%；贸易品规模 +10%、税收 +5% |
| 军事与海权 | 海事总动员 / 炮兵与工兵制式 / 国民兵役与后备 / 要塞防务预算 | 海军上限 +15%、重型/轻型舰战力 +10%、水兵恢复 +25%；炮兵战力 +10%、攻城能力 +10%、火炮花费 -10%；人力 +15%、人力恢复 +15%、补充速度 +15%；要塞维护 -20%、防御 +15%、驻军 +20% |
| 学术与民权 | 公立大学与专利 / 公民宽容与宗教宪章 / 出版自由与报刊 / 市政水利与卫生 | 科技成本 -5%、理念成本 -5%、思潮传播 +15%；异端/异教容忍 +2、不安 -2；创新获得 +25%、月度辉煌 +1、威望 +0.5；发展成本 -10%、建造时间 -15%、繁荣增长 +25% |

- 议会贿赂全面去恶心化：将原版 27 个贿赂文件合并重构为 `source/common/parliament_bribes/00_parliament_bribes.txt`（111 个定义，全部原版 ID 保留），并为每个原版文件名提供空的同名覆盖文件，确保只加载重构后的定义。
  - 所有 `add_years_of_income` 无上限贿赂改为固定国库金额（单席位 -5 至 -40 金币，多席位 -30 至 -240 金币的阶梯封顶）；
  - 稳定度惩罚改为轻量威望代价；威望、腐败、通胀、陆军/海军传统、共和传统、正统性、帝国权威、改革进度、地方自治等极端数值统一套用上限（例如威望 ≤5、腐败/通胀 ≤0.25、共和传统 ≤5、地方自治 ≤8）；
  - 保留原版全部 `chance` 权重与合法语法。
- 战时特别全权：决议 `eu4r_rep_wartime_powers` 仅共和制、设有议会且处于战争时可用，10 年冷却；触发 `eu4r_rep.10` 后可选择授予全权（-5 共和传统、+2 千人力、+50 军事点、3 年 `eu4r_rep_wartime_mandate` 修正，并设置 `eu4r_rep_has_wartime_powers` 标记）或拒绝。
- 战后还政事件链 `eu4r_rep.11`：战争结束且持有战时全权标记后约 2 个月内触发，提供三条路线：
  - 恪守宪章按期还政：+10 共和传统、`add_stability_or_adm_power = yes`、10 年 `eu4r_rep_constitutional_exemplar`；
  - 以国防为名保留紧急权：-12 共和传统、10 年 `eu4r_rep_strong_executive`（最大专制主义 +20、纪律 +2.5%、核心化 -5%）；
  - 设立常设国防委员会：+2 共和传统、10 年 `eu4r_rep_defense_committee`。

### 3. 支柱三：共和制政府改革与后期专制主义破局

- 通过可复现脚本 `tools/apply_republic_parliament_rework.py` 从原版 `02_government_reforms_republics.txt` 生成 `source/common/government_reforms/02_government_reforms_republics.txt`，并同步生成仅修改 `parliamentary_reform` 的 `06_government_reforms_common.txt`；所有顶层改革块、触发条件、潜力条件、图标与 AI 权重均保留。
- 基础共和制 `republic_mechanic` 的 `max_absolutism = -40` 死穴收敛为 **`-15`**；`frequent_elections_reform` 传统惩罚由 `-10` 收敛为 `-5`，`estate_council_reform` 由 `-25` 收敛为 `-10`，`consolidate_power_into_different_candidates_reform` 由 `-20` 收敛为 `-10`；全文件不再有低于 `-15` 的共和改革专制上限惩罚。
- 中后期宪政/议会/官僚改革补强现代行政效率与治理容量，共 14 项改革获得增补：`parliamentary_reform`、`administrative_divisions_reform`、`provincial_governments_reform`、`union_of_states_reform`、`cultural_administration_reform`、`presidential_reform`、`estate_council_reform`、`attorney_general_reform`、`legislative_assembly_reform`、`national_constituent_reform`、`two_chamber_reform`、`broaden_executive_powers_reform`、`reinforce_republican_values_reform`、`federal_senate_reform`，增补项包括 `administrative_efficiency = 0.05`、`governing_capacity_modifier = 0.10`、`advisor_cost = -0.10`、`development_cost = -0.05`。
- 原版 1.37.5 不存在名为 `separation_of_power_reform` 的改革定义；其分权宪政职能由 `two_chamber_reform`、`legislative_assembly_reform`、`national_constituent_reform`、`federal_senate_reform` 等实际存在的改革承接并在本轮补强。

### 4. 支柱四：无议会旧制度的时代宪政压力（共和制天然豁免）

- 新建/升级 `source/common/triggered_modifiers/eu4r_parliament_pressure.txt`，以 EU4 原生 `triggered_modifiers` 实现六档互斥递进修正；右侧面板透明可见，开启议会（`has_parliament = yes`）或转型共和制（`government = republic`）后立即解除。
- 通用 `potential`：`is_primitive = no`、`NOT = { government = tribal }`、`NOT = { government = native }`、`NOT = { government = republic }`；共和制属于市民/代议体制，天然豁免专制旧制惩罚。
- 地理大发现时代（1444–1530）不匹配任何档位，无任何惩罚。
- 启蒙运动旧制度宪政危机按地域与发展占比分档：
  - **欧洲国家**（`capital_scope = { continent = europe }`）：全世界诞生启蒙运动（`is_institution_enabled = enlightenment`）且未开议会、非共和，立即承受 100% 满值惩罚；
  - **非欧洲国家**：启蒙运动诞生后若本土尚无启蒙省份且未接纳启蒙，则继续由 `eu4r_no_parl_absolutism` 承压；一旦本土出现启蒙省份，由 `on_yearly_pulse` 调用脚本效果 `eu4r_calc_enlightenment_dev_ratio` 每年计算 `eu4r_enlightenment_dev_ratio = 本国 enlightenment = 100 省份发展度总和 / 全国 total_development`，按比例进入 25%/50%/75%/100% 互斥档位；已接纳启蒙（`has_institution = enlightenment`）直接进入满值档。
- 六档递进：

| 档位 | 修正键 | 触发条件 | 效果 |
|---|---|---|---|
| 1 | `eu4r_no_parl_reformation`「旧制初显僵化」 | 未开议会、非共和、宗教改革时代、启蒙运动尚未传入 | 改革推进 -5%、思潮传播 -5% |
| 2 | `eu4r_no_parl_absolutism`「专制体制僵化」 | 未开议会、非共和、专制主义时代、启蒙运动尚未传入 | 全国不安 +1.5、稳定度成本 +20%、科技成本 +5%、思潮传播 -15%、每年腐败 +0.05 |
| 3 | `eu4r_no_parl_enlightenment_25`「旧制启蒙初现」 | 非欧洲、未开议会、非共和、启蒙已诞生、未接纳、有启蒙省份且占比 <25% | 全国不安 +0.75、稳定度成本 +9%、科技成本 +3%、理念成本 +2.5%、思潮传播 -6%、每年腐败 +0.025、阶层忠诚均衡值 -1.25% |
| 4 | `eu4r_no_parl_enlightenment_50`「旧制启蒙渐深」 | 非欧洲、占比 25%–50%、未接纳 | 全国不安 +1.5、稳定度成本 +17.5%、科技成本 +6%、理念成本 +5%、思潮传播 -12.5%、每年腐败 +0.05、阶层忠诚均衡值 -2.5% |
| 5 | `eu4r_no_parl_enlightenment_75`「旧制启蒙逼近」 | 非欧洲、占比 50%–75%、未接纳 | 全国不安 +2.25、稳定度成本 +26%、科技成本 +9%、理念成本 +7.5%、思潮传播 -19%、每年腐败 +0.075、阶层忠诚均衡值 -3.75% |
| 6 | `eu4r_no_parl_enlightenment_full`「旧制度宪政危机」 | 欧洲且启蒙已诞生，或已接纳启蒙，或非欧洲占比 ≥75% | 全国不安 +3、稳定度成本 +35%、科技成本 +12%、理念成本 +10%、思潮传播 -25%、每年腐败 +0.10、阶层忠诚均衡值 -5% |

- 新增脚本效果文件 `source/common/scripted_effects/eu4r_parliament_effects.txt`，在 `source/common/on_actions/eu4r_on_actions.txt` 的 `on_yearly_pulse` 中每年触发；专项校验对 potential、六档 triggers、比例区间与互斥衔接、脚本效果、共和制豁免双重断言逐项核验。

### 5. 风味事件与配套修正扩充（40 个事件 + 31 个修正）

由 `tools/gen_republic_parliament_flavor.py` 生成，全部为 3 选项 + `ai_chance`、30 年独立冷却（10950 天）、真实原版事件图片、80–180 字中文描述，且不使用 `add_years_of_income`。

| 事件池 | 文件 / 命名空间 | 数量 | 触发门槛 | 题材 |
|---|---|---:|---|---|
| 选举与竞选 | `source/events/eu4r_election_flavor.txt` / `eu4r_elec` | 15 | `government = republic` | 贿选丑闻、报刊政见辩论、选区重划、军功将领参选、商帮献金、选民资格、计票舞弊、任期限制、街头演说、卸任礼遇、联合推举、外邦干预、战时延选、施政纲领质询、地方抵制投票 |
| 议会制专属 | `source/events/eu4r_parliament_flavor.txt` / `eu4r_parl_ev` | 15 | `has_parliament = yes` | 年度预算质询、拉布阻挠、选区请愿、弹劾大臣、贸易听证、辩论公报、战时军费审计、两院僵局、万民请愿、言论豁免、商业游说、议长裁决、抗税抗议、议会兴学、休会期越权 |
| 共和日常治理 | `source/events/eu4r_republic_flavor.txt` / `eu4r_rep_ev` | 10 | `government = republic` | 自由市宪章、民兵检阅、公共纪念碑、元老致仕、公债承销、自由港争议、讽刺版画、陪审判例、财产公开、海外领地代表权 |

- 配套修正：`source/common/event_modifiers/eu4r_parliament_flavor_modifiers.txt`，共 31 个 `eu4r_ev_*` 修正，均有完整简体中文名称与说明。
- 本地化：`source/localisation/eu4r_republic_flavor_l_english.yml`，覆盖 40 事件标题/描述/选项与 31 修正名称/说明。
- 稳定度奖励治理：40 个风味事件中仅 10 个主题相关事件保留 1 个 `+1` 稳定选项并加 `NOT = { stability = 3 }` 守卫，其余正稳定效果替换为威望/点数/国库/人力/传统等通用奖励；`eu4r_rep.2`–`.5` 同样处理（仅 `eu4r_rep.2` 保留稳定选项）。

---

## 六、原版事件治理层

本模组覆盖了 177 个原版事件文件，统一执行以下治理规则：

### 1. 收入效果全量封顶

- 全游戏 **826 处**有效 `add_years_of_income` 全部改成 `# ER income cap` 四档月收入上限阶梯结构：
  - `|X| ≤ 0.15`：月收入上限 80，按年收入 960 换算固定国库变化；
  - `|X| ≤ 0.35`：上限 100，按 1200 换算；
  - `|X| ≤ 0.75`：上限 120，按 1440 换算；
  - `|X| > 0.75`：上限 150，按 1800 换算。
- 实际国会收入低于对应上限时仍保留原版按年收入计算的效果，高于上限时改为固定等效金额，避免高收入国家被无上限放大。
- `tools/verify_income_cap.py` 回环比校验：**826 blocks, 0 mismatch**。

### 2. 文化/宗教错位修复

- 19 个带有明显西欧/基督教专属语境的原版事件增加了 `capital_scope = { continent = europe }` 或 `religion_group = christian` 触发门控（例如伟人事件、性格事件、农民骚乱、贵族/教会/市民阶层事件、创新度事件等）。
- 10 个理念组事件（贵族理念 103/104/106/107/112、宗教理念 402/405/412、人文理念 1900/1910）**不加欧洲锁**，保留所有文明可触发，将其原文的西欧/基督教措辞改写为跨文化中性中文。

### 3. 纯负面/低价值事件重制与极端惩罚收敛

- **45 个**通用池事件由“单选项纯惩罚”或“多选项全负面/微数值”重制为双选项取舍（原 40 个 + 5 个低价值微数值事件），新选项全部带 AI 权重与中文说明。
- **10 个**极端惩罚事件收敛数值：例如稳定 -4 → -2、腐败 +10 → +2.5、行政点 -150 → -75、威望 -30 → -15 等。
- 历史灾害、内战、宗教战争、大明灾害等叙事事件不按普通随机池重制，仅保留收入封顶这一全局安全措施。

### 4. 高频事件冷却与事件池预算

- 审计报告第 4.2 节 Top 30 高频事件全部加入独立冷却 flag（`er_cd_<事件ID>`，5–10 年）。
- 第二批剩余高频通用事件 **16 个**加入冷却（`eu4r_cd_<事件ID>`）：
  - `CorruptionEvents` 9 个事件：10 年冷却；
  - `estate_led_regencies` 7 个事件：5 年冷却。
- 事件池预算报告：1,225 个周期 `random_events` 候选中，通用池 737 个；已治理 46 个，剩余 1,179 个（其中剩余通用池 713 个），并给出后续分批治理建议。
- 详细报告：`verification/event_pool_budget.md`、`verification/event_pool_budget.json`。

### 5. 原版本地化修补

- 修复 10 个原版事件的缺失标题/描述键与 9 个缺失选项键，共 29 个缺失键；
- 上述内容集中在白名单文件 `source/localisation/eu4r_vanilla_loc_fix_l_english.yml`，共 150 个键。

---

## 七、EventRework 合并内容

从原 EventRework 工程并入的全部自定义内容：

### 1. 34 个国家的国别事件

- 共 444 个国别事件：
  - **6 个核心大国各 18 个事件**：大明（MNG）、法兰西（FRA）、英格兰（ENG）、奥地利（HAB）、奥斯曼（TUR）、莫斯科/俄罗斯（MOS）；
  - **其余 28 个国家/地区文件各 12 个事件**：波兰、立陶宛、波西米亚、勃兰登堡/普鲁士、匈牙利、威尼斯、卡斯蒂利亚/西班牙、葡萄牙、阿拉贡、瑞典/斯堪的纳维亚、丹麦/斯堪的纳维亚、马穆鲁克/埃及、帖木儿/莫卧儿、德里/印度斯坦、日本/足利、朝鲜、勃艮第/洛塔林吉亚、荷兰、拜占庭/罗马、教皇国、那不勒斯、佛罗伦萨/托斯卡纳、波斯、埃塞俄比亚、毗奢耶那伽罗、大越、建州/满洲/大清、阿育陀耶/暹罗。
- 每个国家文件均包含多组带事件链、历史语境与取舍选项的事件，覆盖 1444–1821 多个时代。

### 2. 四个文化圈随机事件池

- 共 160 个随机事件，每个事件池 40 个：
  - `event_rework_rand_east_asia.txt`：东亚/中华文化圈；
  - `event_rework_rand_europe.txt`：欧洲文化圈；
  - `event_rework_rand_islamic.txt`：伊斯兰/近东商路文化圈；
  - `event_rework_rand_global.txt`：全球普适。
- 每个随机事件均采用 **30 年独立冷却**（`er_*_cd` flag，10950 天），严格按文化圈隔离，数值为固定或封顶数值，不使用无上限收入效果。

### 3. 自定义修正与本地化

- 38 个自定义事件修正文件，共 **1,698 个** `er_*` 修正；
- 38 个自定义本地化文件，随合并全部纳入本工程；与 EU4 Rework 自有内容之间的事件 ID、命名空间、修正名、本地化键和事件引用冲突均为 **0**。

### 4. 自定义事件奖励与频率治理（2026-12-17）

- **频率**：496 个 MTTH 事件全部加入共享冷却 `er_custom_mtth_cd`（365 天，每国最多每年触发一次 EventRework 自定义随机事件）；国别事件 MTTH 上调为 `max(60, round(旧值 × 2.5))` 个月，随机池 MTTH 上调为 `max(960, round(旧值 × 2))` 个月；108 个 triggered-only 事件链事件保持原触发方式。
- **奖励**：正稳定选项由 612 个降至 102 个，含正稳定选项的事件由 463 个降至 102 个，所有选项都给正稳定的事件由 8 个降至 0 个；518 个正稳定效果改为威望、行政/外交/军事点、国库、人力、陆军/海军传统等奖励；保留的 102 个事件仅各保留 1 个 +1 稳定选项，并加 `NOT = { stability = 3 }` 的选项 trigger，稳定度 +3 时不再出现该选项。
- **工具与报告**：`tools/apply_event_rework_balance.py`（幂等治理脚本）、`tools/verify_event_rework_balance.py`（专项验收）、`tools/audit_custom_event_balance.py`（奖励/频率审计）；报告见 `verification/event_rework_balance_report.md` 与 `verification/custom_event_balance_audit.md`。

---

## 八、本地化、规范与工具链

### 1. 本地化与 52 汉化

- 源码采用可读 UTF-8 简体中文，`source/localisation/*_l_english.yml` 首行 `l_english:`；
- 构建时由 `tools/build.py` 将所有本地化值转换为 52 汉化双字节编码（UTF-8-SIG + EU4dll 转义），运行时值行不残留原始 CJK 字符；
- 当前 44 个本地化文件、7,122 个键：7,091 个新键，31 个白名单覆盖原版键，意外键碰撞 0；
- 术语统一表见 `LOCALISATION_GLOSSARY.md`，覆盖教廷系统、现代化改革与通用池治理解释。

### 2. 事件卡与内容规范

`STYLE_GUIDE.md` 规定：

- 事件标题 ≤ 24 汉字、描述 30–600 字、选项 ≤ 32 字（新内容）；
- 每个事件显式指定游戏真实存在的 `*_eventPicture`；
- 每个选项都必须有 `ai_chance`；禁止全部选项裸 `factor = 0` 的死事件；
- 通用池事件不得出现单选项纯惩罚；历史灾害等叙事保护事件需提供预警或恢复路径；
- 非直观的隐藏效果、随机结果、脚本效果与复杂决议效果必须用 `custom_tooltip` 说明；
- 决议内部脚本、标记与事件触发统一隐藏在 `hidden_effect` 中，只展示简洁 tooltip。

### 3. 主要校验与构建工具

| 工具 | 作用 |
|---|---|
| `tools/validate.py` | 基础静态校验：括号、本地化格式与重复键、游戏图片存在性、危险脚本写法等 |
| `tools/verify_eu4rework.py` | 教廷/奇观/本地化专项校验（1,014 项检查） |
| `tools/verify_income_cap.py` | 826 处收入封顶块结构与数值回环核验 |
| `tools/verify_vanilla_rework.py` | 原版通用池治理层验收：封顶、门控、重制、冷却、缺失键 |
| `tools/verify_modernization.py` | 阶段一/四验收：第二批冷却、现代化决议/事件/修正、tooltip 卫生、报告通过性 |
| `tools/verify_merged_content.py` | 合并后全局冲突核验：事件 ID、namespace、修正、引用、决议、本地化 |
| `tools/lint_event_style.py` | 事件卡规范与 AI/选项 Lint |
| `tools/check_localisation_qa.py` | 本地化 QA、52 汉化键占用监控、术语表检查、运行时编码残留检查 |
| `tools/check_ai_weights.py` | AI 权重审计：缺失 `ai_chance`、负权重、裸零权重、决议 `ai_will_do` |
| `tools/verify_republic_parliament.py` | 共和制与议会四大支柱 + 40 风味事件专项校验（1,860 项检查：选举、法案、贿赂、改革、六档时代压力、启蒙占比、风味事件、冷却语义、稳定度预算、编码回环） |
| `tools/apply_event_rework_balance.py` | EventRework 604 个自定义事件的频率与稳定度奖励治理脚本（幂等） |
| `tools/verify_event_rework_balance.py` | EventRework 自定义事件奖励/频率治理专项验收 |
| `tools/audit_custom_event_balance.py` | 自定义事件频率与稳定度奖励审计（生成 JSON/Markdown 报告） |
| `tools/fix_cooldown_semantics.py` | 修复 `had_country_flag` 冷却语义反转（仅处理 `*_cd*` 冷却 flag，幂等） |
| `tools/verify_cooldown_semantics.py` | 全局冷却触发器语义审计：禁止反转写法、要求 OR 触发器与 clear-before-set |
| `tools/apply_republic_event_balance.py` | 治理 `eu4r_rep.2`–`.5` 的稳定度奖励（保留主题事件 + 守卫，其余替换为通用奖励） |
| `tools/apply_republic_parliament_rework.py` | 从原版可复现生成选举、议会贿赂与共和制政府改革文件 |
| `tools/gen_republic_parliament_flavor.py` | 生成 40 个选举/议会/共和风味事件、31 个修正与对应本地化 |
| `tools/audit_event_pool_budget.py` | 生成事件池期望频率与分批治理报告 |
| `tools/build.py --deploy` | 编译 52 汉化本地化并部署至游戏模组目录 |

### 4. 一键校验与构建

> 工具通过 `tools/eu4_paths.py` 自动探测 Steam 游戏目录与系统“文档”下的 EU4 用户目录，不包含本机磁盘路径；可用环境变量 `EU4_GAME_DIR`、`EU4_USER_DIR`、`EU4_MOD_DIR`、`EU4_WORKSHOP_DIR`、`EU4_LOC_52_DIRS` 覆盖自动探测结果。

```powershell
cd <仓库根目录>
python tools\validate.py
python tools\verify_eu4rework.py
python tools\verify_vanilla_rework.py
python tools\verify_income_cap.py
python tools\verify_modernization.py
python tools\verify_republic_parliament.py
python tools\verify_event_rework_balance.py
python tools\verify_cooldown_semantics.py
python tools\lint_event_style.py
python tools\check_localisation_qa.py
python tools\check_ai_weights.py
python tools\verify_merged_content.py
python tools\audit_event_pool_budget.py
python tools\build.py --deploy
```

当前基线校验结果：

```text
validate.py               PASSED: 0 errors.
verify_eu4rework.py       VERIFIED: 0 errors. (1014 checks)
verify_vanilla_rework.py  PASSED（封顶 826、门控 19/19、重制 45/45、冷却 Top30 30/30、缺失键 29/29）
verify_income_cap.py      verified 826 capped blocks, 0 mismatch(es)
verify_modernization.py   PASSED（第二批 16/16、决议 5/5、事件 10/10、修正 15/15、决策 tooltip 10/10、教廷 tooltip 4/4）
verify_republic_parliament.py PASSED（1,860 项检查，0 errors；选举 700/701、16 法案、7 事件、8 修正、贿赂 111 定义、14 项政府改革补强、6 档 triggered_modifiers、40 风味事件、31 修正）
verify_event_rework_balance.py PASSED（604 事件 / 1,812 选项；496 MTTH 事件共享冷却；正稳定事件 102 / 选项 102；全选项正稳定 0；稳定度守卫错误 0）
verify_cooldown_semantics.py PASSED（225 个文件、253 个冷却 flag、0 处反转、0 错误）
lint_event_style.py       PASSED（0 errors / 0 warnings；扫描 5,524 个事件）
check_localisation_qa.py  PASSED（0 errors / 0 warnings；44 文件 / 7,122 键）
check_ai_weights.py       PASSED（0 errors / 0 warnings；1,979/1,979 自定义选项带 ai_chance）
verify_merged_content.py  PASSED: merged content conflict checks passed.
build.py --deploy         已部署至 <EU4 用户目录>/mod/EU4Rework
```

---

## 九、游戏内入口与使用提示

- **共和制与议会系统**：
  - 常规共和制选举会看到三类提升后的候选人与第 4 个「延请跨党派技术官僚」选项；
  - 共和制决议面板常驻「召开元老院专家委员会」，每届执政官限用一次；
  - 共和制且设有议会时，战争期间可见「提请战时特别全权法案」，战后约数月触发三路线还政事件；
  - 议会法案池新增 16 项战略级大法案，共和制通过时自动 +4 共和传统。
  - 未设议会的旧式君主制/天朝/神权国家会随时代依次承受六档宪政压力；欧洲在启蒙诞生后立即满值，非欧洲按启蒙省份发展占比分档；开议会或转型共和制立即解除。
  - 共和制国家会自动进入选举/竞选与日常治理风味事件池；设有议会的国家（含君主立宪）会进入议会风味事件池。
- **教廷系统**：
  - 天主教国家可在决议面板看到「查看枢机团支持度评估」；
  - 天主教国家在战争中占领罗马后可看到「武力摄政圣座」；
  - 当前实际教监可见「调度教廷金库」，点击后打开 5 选项额度调度事件；
  - 教宗逝世时自动触发实际教监重选。
- **现代化改革面板**：
  - 1450 年后所有国家均可在决议面板看到 5 个现代化改革决议；
  - 点击即启动改革并弹出第一步抉择事件，约 1.5–2 年后触发结算事件；
  - 结算时在永制与折中两种长期修正间选择。
- **奇观系统**：
  - 166 座奇观（138 座原版再平衡 + 28 座新增）按各自建造成本与 T0–T3 升级规则在地图上生效；
  - 新增奇观可与原版奇观并存，省份无冲突。
- **原版事件**：
  - 原版事件在触发时自动应用收入封顶、文化门控、重制选项、冷却与本地化修补；
  - 历史灾害/内战/宗教战争等事件保持原版主体设计。

---

## 十、已知边界与后续事项

- **本地化基线固定**：当前仅维护 EU4 v1.37.5 + 52 汉化主线，不额外维护英文或无汉化变体；游戏需启用 52 汉化（`Chinese Language Mod for 1.37` 及其补充包）。
- **原版存量内容**：
  - 原版覆盖文件中仍有 1,627 个多选项事件至少一个选项缺失 `ai_chance`、466 个裸 `factor = 0` 选项，已登记在 `verification/ai_weight_audit.md`，未一次性批量改写；
  - 原版无配图事件、部分微数值事件、非通用池事件等沿用原版内容，不在当前阶段强制覆写。
- **历史灾害**：保留原版主体设计，不纳入普通随机池的纯负面重制规则。
- **后续批次**：事件池第三批（`SubjectInteractionEvents` 等中频事件）与第四批（0.25–0.5 次/世纪理念/随机事件）已列入 `verification/event_pool_budget.md` 的计划。
- **实机状态**：静态校验、收入封顶回环、事件卡/AI/本地化 QA、合并冲突核验、52 汉化编码构建与部署均已通过；游戏内运行效果由本地实测确认。

---

## 十一、工程结构与报告索引

```text
<仓库根目录>
├─ source/
│  ├─ events/                 # 原版覆盖事件 + eu4r_* + event_rework_*
│  ├─ decisions/              # 教廷决议、现代化改革决议、共和制/议会决议
│  ├─ common/event_modifiers/ # eu4r_* + event_rework_* 修正
│  ├─ common/great_projects/  # 原版 138 座奇观再平衡 + 28 座新增奇观
│  ├─ common/parliament_issues/ # 16 项共和/议会战略级大法案
│  ├─ common/parliament_bribes/ # 合并重构的议会贿赂与同名空覆盖
│  ├─ common/government_reforms/ # 共和制政府改革与宪政效率补强
│  ├─ common/triggered_modifiers/ # 无议会旧制度六档时代宪政压力（共和制豁免）
│  ├─ common/scripted_effects/ # 非欧洲启蒙发展度占比年度计算
│  ├─ common/scripted_effects/ # 教廷计分脚本
│  ├─ common/on_actions/      # 教宗逝世钩子
│  ├─ common/opinion_modifiers/
│  ├─ interface/              # 新增奇观贴图精灵注册
│  ├─ localisation/           # 44 个本地化文件
│  └─ descriptor.mod
├─ tools/                     # 构建、校验、审计、生成脚本（Python）
├─ verification/              # 静态校验、审计、合并与阶段报告
├─ STYLE_GUIDE.md             # 事件卡与内容规范
├─ LOCALISATION_GLOSSARY.md   # 本地化术语表
├─ DELIVERY_REPORT.md         # 教廷/奇观/验证初版交付报告
├─ OVERNIGHT_MASTER_SPEC.md   # 教廷/奇观大工程任务书
└─ verification/
   ├─ EVENT_REWORK_MERGE_REPORT.md   # EventRework 合并与冲突核验报告
   ├─ STAGE1_STAGE4_SUMMARY.md       # 阶段一/四实施报告
   ├─ event_pool_budget.md/.json     # 事件池预算与分批治理
   ├─ event_style_report.md/.json    # 事件卡规范 Lint 报告
   ├─ localisation_qa_report.md/.json # 本地化 QA 与 52 汉化键报告
   ├─ ai_weight_audit.md/.json       # AI 权重审计报告
   ├─ merge_conflict_report.md/.json # 合并冲突核验报告
   ├─ great_projects_audit.md/.json  # 原版奇观审计与再平衡报告
└─ REPUBLIC_PARLIAMENT_REPORT.md  # 共和制与议会四大支柱实施与验收报告
```

详细报告：

- [EventRework 合并与冲突核验](verification/EVENT_REWORK_MERGE_REPORT.md)
- [阶段一与阶段四实施总结](verification/STAGE1_STAGE4_SUMMARY.md)
- [事件池预算与冷却治理](verification/event_pool_budget.md)
- [事件卡规范 Lint](verification/event_style_report.md)
- [本地化 QA 与 52 汉化键占用](verification/localisation_qa_report.md)
- [AI 权重审计](verification/ai_weight_audit.md)
- [合并冲突核验](verification/merge_conflict_report.md)
- [原版奇观审计](verification/great_projects_audit.md)
- [共和制与议会四大支柱实施与验收报告](verification/REPUBLIC_PARLIAMENT_REPORT.md)
- [EventRework 自定义事件奖励与频率治理报告](verification/EVENT_REWORK_BALANCE_GOVERNANCE.md)
- [EventRework 事件奖励与频率审计](verification/custom_event_balance_audit.md)
- [共和制与议会重构代码质量审计](verification/REPUBLIC_PARLIAMENT_CODE_AUDIT.md)
- [冷却触发器语义审计](verification/cooldown_semantics_report.md)

---

## 许可

本项目采用 [MIT License](LICENSE) 开源。
