# EU4 Rework 彻夜大工程总任务书（v0.1.0）

> 工程目录：`<local-path>`
> 目标游戏：Europa Universalis IV v1.37.5（兼容 52 汉化，源码 `source/localisation/*_l_english.yml` 写明文 UTF-8 简体中文，由 `tools/build.py` 自动转码为 52 汉化双字节编码）
> 兼容要求：本模组与 `EventRework` 独立共存（本模组自定义文件统一使用 `eu4r_` 前缀，避免命名冲突）。

---

## 里程碑 1：天主教教廷系统彻底重构（取消 RNG，地缘与实力选举 + 教廷金库调度）

### 1.1 地缘与实力选举（彻底取消 RNG）
- **触发时机**：通过 `source/common/on_actions/eu4r_on_actions.txt` 挂载 `on_monarch_death`（仅当 `tag = PAP` 时触发结算事件 `eu4r_papacy.1`）。
- **精确计分脚本**：在 `source/common/scripted_effects/eu4r_papacy_effects.txt` 中实现 `eu4r_calc_papal_score`，为每个天主教独立/非教皇国国家计算各项细分变量与总分变量 `eu4r_papal_score_total`：
  1. **红衣主教基本盘**：每拥有 1 名红衣主教 `+15` 分（通过 `export_to_variable = { which = eu4r_score_cardinals value = trigger_value:num_of_cardinals }` 后 `multiply_variable = { which = eu4r_score_cardinals value = 15 }`）。
  2. **意大利核心地缘**：`capital_scope = { region = italy_region }` `+25` 分（变量 `eu4r_score_italy_cap`）。
  3. **意大利领土渗透**：`italy_region` 内每拥有 1 个省份 `+2` 分，上限 10 省（最高 `+20` 分，变量 `eu4r_score_italy_prov`）。
  4. **地缘接壤**：与 `PAP` 陆地接壤（`is_neighbor_of = PAP`）`+10` 分（变量 `eu4r_score_neighbor`）。
  5. **罗马政治控制**：`PAP = { is_subject_of = ROOT }`（附庸/卫戍国）`+80` 分（变量 `eu4r_score_subject`）。
  6. **神罗与同盟**：与 `PAP` 同盟（`alliance_with = PAP`）`+20` 分；身为神罗皇帝且罗马（118）在神罗内（`is_emperor = yes` 且 `118 = { is_part_of_hre = yes }`）`+15` 分（变量 `eu4r_score_hre_ally`）。
  7. **外交与虔诚**（变量 `eu4r_score_diplo_piety`）：
     - `PAP` 对本国好感度每 10 点加 1 分（负值扣分，基于 `export_to_variable` 读取 `opinion` 除以 10 取整或用精确阶梯）；
     - 外交声望 × 3（`export_to_variable = { value = modifier:diplomatic_reputation }` × 3）；
     - 宗教统一 ≥ 90%（`religious_unity = 0.9`）`+10` 分。
- **结算归属**：
  - 遍历所有 `religion = catholic` 且 `NOT = { tag = PAP }` 国家，找出 `eu4r_papal_score_total` 最高者，清除旧教监的 `country_flag = actual_papal_controller` 与修正 `eu4r_actual_papal_controller_mod`，授予新胜出者 `set_country_flag = actual_papal_controller` 与常驻修正 `eu4r_actual_papal_controller_mod`（如 `ae_impact = -0.15`, `diplomats = 1`, `free_policy = 1`, `prestige = 0.5`），并向胜出者弹出通知事件（含得分明细）。
  - 同步在 `PAP` 上保存当前领跑者分数变量（方便透明面板读取）。

### 1.2 特殊破局手段：武力摄政（决议 `eu4r_seize_papal_regency`）
- **条件**：任何天主教国家（非 `PAP`、非当前 `actual_papal_controller`），在战争中直接占领罗马城（`118 = { controlled_by = ROOT }`）。
- **效果**：立即剥夺原教监并授予本国 `actual_papal_controller` 及修正；所有其他天主教国家对本国增加 `-50` 好感修正（`eu4r_usurped_papacy_opinion`，持续 20 年）以及大幅 AE（通过 `every_known_country` 对天主教国家 `add_aggressive_expansion = { who = ROOT value = 35 apply_calc = no }`）；弹出全欧震动风味事件。

### 1.3 信息透明化：常驻决议“查看枢机团支持度评估”（`eu4r_check_curia_score`）
- **条件**：任意天主教国家（AI 权重 `factor = 0`，避免 AI 刷决议）。
- **效果**：即时刷新本国及全球领跑者分数，弹出信息事件 `eu4r_papacy.10`，在 `desc` 中用 EU4 变量插值（`[Root.eu4r_score_cardinals.GetValue]` 等）清晰列出：
  - 本国各项细分得分（红衣主教、意大利首都、意大利省份、陆地接壤、罗马政治控制、神罗与同盟、外交与虔诚）与总分；
  - 当前领跑者 / 现任实际教监的得分与差距提示。

### 1.4 实际教监专属：每 3 年“调度教廷金库”决议（`eu4r_manage_curia_treasury`）
- **条件**：`has_country_flag = actual_papal_controller`，且无 3 年冷却（`NOT = { has_country_flag = eu4r_curia_treasury_cd }` 或 `had_country_flag = { flag = eu4r_curia_treasury_cd days = 1095 }`）。
- **效果**：弹出事件 `eu4r_papacy.20`，使用 EU4 1.30+ 原生 `curia_treasury_size` 与 `add_curia_treasury` 指令，四选一（不满足金库余额的选项通过 `highlight` 或 `trigger` 控制，并提供“暂不调度”保底选项防止卡死）：
  1. **拨款资助圣战**（需 `curia_treasury_size = 500`，执行 `add_curia_treasury = -500`）：找出正在与非基督教徒交战、好感最高的天主教国家（无合适目标时回退至本国或最亲密盟友），给予 `add_treasury = 500` 与 2 年陆军士气修正（`land_morale = 0.10`, `duration = 730`）；本国获得 `add_papal_influence = 25`、3 年 `+1` 外交声望修正，且所有天主教国家对本国好感 `+20`。
  2. **兴建宗座大教堂**（需 `curia_treasury_size = 400`，执行 `add_curia_treasury = -400`）：挑选本国或盟友高发展度天主教省份，免费建造 `temple`（若已有则升级为 `cathedral`，若已有则补 `+1` 基础税 + `+1` 基础生产），永久 `+1` 基础税收，并附加永久省级修正提升红衣主教权重/本地税收。
  3. **派遣宗座特使团**（需 `curia_treasury_size = 300`，执行 `add_curia_treasury = -300`）：对所有欧洲天主教国家执行 `add_aggressive_expansion = { who = ROOT value = -10 apply_calc = no }`。
  4. **秘密截留公款**（需 `curia_treasury_size = 500`，执行 `add_curia_treasury = -500`）：本国 `add_treasury = 500`、`add_corruption = 1.5`、`add_reform_desire = 0.025`；`random = { chance = 35 ... }` 走漏风声，使所有天主教宿敌获得对本国的外交侮辱 CB（`cb_insult`）与 `-30` 好感修正并弹出丑闻事件。

---

## 里程碑 2：奇观系统（Great Projects）大刀阔斧重构

### 2.1 全量审计原版奇观（先审计再改）
- 编写 `tools/audit_great_projects.py`，解析 `<local-path> Universalis IV\common\great_projects\*.txt`，输出全量统计到 `verification/great_projects_audit.md`（按大洲/大区统计数量、识别 T0 超模奇观、识别 T3 鸡肋弱奇观、标出“奇观荒漠”地区）。

### 2.2 原版奇观全面再平衡（`source/common/great_projects/01_monuments.txt`）
- 复制原版 `01_monuments.txt` 到 `source/common/great_projects/01_monuments.txt`，通过可复现脚本 `tools/rebalance_monuments.py` 实施精准再平衡（保留完整原版结构与图片，严禁破坏任何语法）：
  1. **削弱极端超模 T0 怪物**：如马耳他要塞（`malta_forts` 对异教战争分数花费降幅收敛至合理区间）、阿尔罕布拉宫（`alhambra` 行政效率从 5% 适度回调或提高门槛/微调）、以及个别数值严重超标的叠加奇观，保持强力特色但不毁坏中后期平衡。
  2. **全面加强鸡肋/弱势奇观**：对原版升级到 Tier 3 仍然只有蚊子腿（如仅 +0.25 威望或无用本地修正）的 25+ 座冷门奇观，赋予清晰有价值的国家级或战略级 Tier 2 / Tier 3 加成。
  3. **放宽极端硬锁**：对部分不合理的单一文化硬锁改为允许**已接受文化**或合理文化组使用，提升玩法自由度。

### 2.3 填补世界奇观荒漠：新增 **28 座**高历史考据新奇观（`source/common/great_projects/eu4r_new_monuments.txt`）
- **重要防黑框规范**：每座新奇观必须配齐 `source/interface/eu4r_monuments.gfx`，且 `texturefile` **全部复用原版已真实存在的 `gfx/interface/great_projects/great_project_*.dds` 纹理文件**（通过脚本核实每个 `.dds` 文件在游戏目录真实存在！严禁引用不存在的贴图导致游戏内黑框或闪退！）。
- **防省份冲突规范**：每座新奇观的 `start = <省份ID>` 必须先核实**原版 `01_monuments.txt` 未在该省份放置奇观**，且省份 ID 经游戏目录 `history/provinces` 核实真实存在！
- **重点填补荒漠区域（共 28 座）**：
  - **波兰-立陶宛与东欧（5 座）**：瓦维尔皇家城堡（克拉科夫 262）、维利奇卡盐矿（或另选无冲突波兰省）、格但斯克起重机商港（43）、特拉凯水堡（维尔纽斯/特拉凯 272）、基辅佩乔尔斯克修道院（280）
  - **北欧斯堪的纳维亚（4 座）**：克隆堡/埃尔西诺城堡（12）、乌普萨拉大教堂（1）、阿克斯胡斯要塞（奥斯陆）、维斯比环城城墙（哥特兰 25）
  - **德意志中部与中欧（4 座）**：查理大桥与布拉格高堡（如 266 无冲突否则选库特纳霍拉/布尔诺）、纽伦堡帝国城堡（67）、吕贝克霍尔斯坦门（45）、布达科尔文图书馆（153）
  - **中亚与草原丝路（4 座）**：乌鲁伯格天文台（撒马尔罕 454，若已有雷吉斯坦则选布哈拉/赫拉特）、赫拉特星期五清真寺（446）、梅尔夫古商队驿站、阿斯特拉罕伏尔加商港（464）
  - **撒哈拉以南非洲（4 座）**：大津巴布韦石城、贝宁青铜王城、廷巴克图桑科雷大学（若已有则选杰内大清真寺）、基尔瓦苏丹石宫
  - **东南亚内陆与东亚补充（4 座）**：升龙文庙国子监（大越 613）、素可泰大佛寺（601）、汉城景福宫（朝鲜 735，若已有则选水原华城/庆州佛国寺）、泉州清净寺与刺桐港（或景德镇御窑厂 683）
  - **美洲补充（3 座）**：卡霍基亚土丘遗址、波托西银山矿城（若已有则选利马总督宫/库斯科圣多明各）、哈瓦那莫罗要塞
- 所有 28 座新奇观必须拥有完整的 T0/T1/T2/T3 分层数值、`can_use_modifiers_trigger`、合理建造成本，以及完整 52 汉化简体中文名称与描述（`source/localisation/eu4r_monuments_l_english.yml`）。

---

## 里程碑 3：全量静态校验、编译 52 汉化、部署与彻夜交付报告

1. 运行 `python <local-path>` 确保输出 **`PASSED: 0 errors.`**；
2. 编写并运行专项校验脚本 `tools/verify_eu4rework.py`，核验：
   - 教廷系统全部 scripted_effects / decisions / events / modifiers / localisation 键值 100% 闭合无缺失；
   - 全部 28 座新奇观省份无重复冲突、`.dds` 贴图路径 100% 存在于原版游戏目录、T1–T3 数值递增合理；
   - 原版奇观再平衡文件括号平衡、无丢失原版奇观条目；
   - 全部本地化经 52 汉化编码回环 100% 一致。
3. 运行 `python <local-path> --deploy` 编译并部署至 `<local-path> Interactive\Europa Universalis IV\mod\EU4Rework`；
4. 生成详尽的中文总交付报告 `<local-path>`（含教廷系统机制说明、原版奇观再平衡对照表、28 座新奇观完整名录与坐标/数值一览）。
