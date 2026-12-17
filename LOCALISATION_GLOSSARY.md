# EU4 Rework 本地化术语表（52 汉化基线）

> 与 `STYLE_GUIDE.md`、`verification/localisation_qa_report.md` 配套使用。
> 源码统一使用简体中文可读 UTF-8，构建时由 `tools/build.py` 转换为 52 汉化双字节编码。

## 1. 教廷系统核心术语

| 概念 | 统一译名 | 说明 |
|---|---|---|
| Curia Controller（实际教监） | 实际教监 | 不写“实际教宗”；“教宗”仅指在位罗马主教这一身份 |
| College of Cardinals / Curia support | 枢机团支持度 | 评估面板统一称“枢机团支持度评估” |
| Curia Treasury | 教廷金库 | 调度动作统一称“调度教廷金库” |
| Papal Influence | 教廷影响 | 不写“教皇影响” |
| Crusade Fervor | 圣战热忱 | 2 年临时修正 |
| Papal Crusade Patron | 圣战赞助人 | 3 年临时修正 |
| Papal Cathedral Patron | 宗座大教堂赞助人 | 永久修正 |
| Papal Cathedral (province) | 宗座大教堂 | 省份永久修正 |
| Usurped Papacy opinion | 武力篡夺圣座 | 好感修正 |
| Curia Scandal | 金库丑闻 | 好感修正 |
| Conclave | 秘密会议 | “枢机团秘密会议” |
| Legatus Natus / Primas Germaniae 等原版头衔 | 保留原版既定中文译名 | 不另造新名 |

## 2. 现代化改革面板术语

| 概念 | 统一译名 | 对应键前缀 |
|---|---|---|
| Modernization Reform Panel | 国家现代化改革面板 | `eu4r_md_` |
| Land survey / equalized levies | 清丈田亩·均平赋役 | `eu4r_md_census_*` |
| Official schools / practical learning translation | 兴办官学·译介实学 | `eu4r_md_academy_*` |
| Currency reform / official mint | 整顿币制·设立官钱局 | `eu4r_md_currency_*` |
| Arsenal bureau / standard pattern | 设立军工局·统一制式 | `eu4r_md_arsenal_*` |
| Performance review / accountability | 整饬吏治·考成问责 | `eu4r_md_admin_*` |
| Interim modifier | 推行中 | `*_interim` |
| Permanent legacy modifier | 永制 | `*_legacy` |
| Compromise modifier | 折中 | `*_compromise` |

## 3. 通用池治理术语

| 概念 | 统一译名/写法 |
|---|---|
| Income cap block | `# ER income cap`（保留脚本注释标记） |
| Top 30 cooldown flag | `er_cd_<事件ID>` |
| Batch-2 cooldown flag | `eu4r_cd_<事件ID>` |
| Reworked option key | `er_rw_<事件ID>_a` / `er_rw_<事件ID>_b` |
| Culture/religion gate | `capital_scope = { continent = europe }` / `religion_group = christian` |
| Reworked/fixed keys | `eu4r_rw_`、`eu4r_cd_`、`eu4r_md_` 等 `eu4r_` 前缀 |

## 4. 排版与标点约定

- 中文正文使用全角标点：`，。；：！？`、中文引号 `「」` 或 `“”`；中文之间不得混用 ASCII 的 `, ; :`。
- 人名、机构、头衔与历史专名保留通行中文译名；原版既定译名优先沿用 52 汉化。
- 数值与单位之间保留一个空格：`+1.5 腐败`、`2.5%` 等按可读性统一处理；百分比与加号使用半角。
- 动态变量 `[Root...]`、`$VAR$`、`§Y...§!` 必须成对出现，变量内部不改写。
- 不写“教庭”“教皇厅”“宗座教堂”等非统一异体写法；新增术语必须先登记本表。
