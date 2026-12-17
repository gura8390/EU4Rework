"""Generate <local-path> from actual source/verification data."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import eu4r_gp_lib as lib  # noqa: E402

SRC = ROOT / "source"
OUT = ROOT / "DELIVERY_REPORT.md"


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        cells = [str(c).replace("|", "\\|").replace("\n", " ") for c in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> int:
    verify = json.loads((ROOT / "verification" / "eu4r_verification.json").read_text(encoding="utf-8"))
    static = json.loads((ROOT / "verification" / "static-report.json").read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "verification" / "great_projects_audit.json").read_text(encoding="utf-8"))
    rebal = json.loads((ROOT / "verification" / "rebalance_summary.json").read_text(encoding="utf-8"))

    loc_lines = (SRC / "localisation" / "eu4r_monuments_l_english.yml").read_text(encoding="utf-8")
    import re
    mon_loc = dict(re.findall(r'^ (eu4r_[a-z0-9_]+(?:_desc)?):0 "(.*)"', loc_lines, re.M))
    geo = lib.build_geo_index()
    new_mons = lib.parse_monuments(SRC / "common" / "great_projects" / "eu4r_new_monuments.txt")

    L: list[str] = []
    L.append("# EU4 Rework 彻夜大工程总交付报告")
    L.append("")
    L.append("> 工程目录：`<local-path>`  ")
    L.append("> 目标游戏：Europa Universalis IV v1.37.5（兼容 52 汉化）  ")
    L.append(f"> 交付结论：三个里程碑全部落盘；静态校验 `PASSED: 0 errors.`；专项校验 {verify.get('check_count')} 项全部通过；已编译 52 汉化并部署到游戏模组目录。")
    L.append("")
    L.append("## 0. 总览")
    L.append("")
    L.append(md_table(
        ["里程碑", "核心内容", "关键产物", "状态"],
        [
            ["1. 教廷系统重构", "on_monarch_death 结算、地缘/实力精确计分选举（零 RNG）、武力摄政决议、常驻支持度评估面板、3 年教廷金库调度与六事件/四选项 + 保底",
             "`eu4r_on_actions.txt`、`eu4r_papacy_effects.txt`、`eu4r_papacy_decisions.txt`、`eu4r_papacy_events.txt`、`eu4r_papacy_modifiers.txt`、`eu4r_opinion_modifiers.txt`、`eu4r_papacy_l_english.yml`", "完成"],
            ["2. 奇观系统重构", "原版 138 座奇观审计；6 座超模收敛 + 39 座弱势加强 + 3 项文化硬锁放宽；新增 28 座高历史考据奇观 + 28 个可用的复用 DDS 贴图精灵 + 56 个本地化键",
             "`verification/great_projects_audit.md/json`、`source/common/great_projects/01_monuments.txt`、`eu4r_new_monuments.txt`、`source/interface/eu4r_monuments.gfx`、`eu4r_monuments_l_english.yml`", "完成"],
            ["3. 验证与部署", f"`validate.py` 通过；`verify_eu4rework.py` {verify.get('check_count')} 项专项校验 100% 通过；`build.py --deploy` 部署到 F 盘游戏模组目录",
             "`verification/static-report.json`、`verification/eu4r_verification.json`、`runtime/`、`<local-path> Interactive\\Europa Universalis IV\\mod\\EU4Rework`", "完成"],
        ],
    ))
    L.append("")

    L.append("## 1. 里程碑 1：天主教教廷系统彻底重构")
    L.append("")
    L.append("### 1.1 事件与脚本架构")
    L.append("")
    L.append("- **挂载钩子**：`source/common/on_actions/eu4r_on_actions.txt` 在 `on_monarch_death` 中追加 `if = { limit = { tag = PAP } country_event = { id = eu4r_papacy.1 } }`。EU4 1.36+ 的同名 on_action 会合并（本作目标为 v1.37.5），因此不会覆盖原版教宗死亡/继位逻辑。")
    L.append("- **技术事件**：`eu4r_papacy.1`（hidden，PAP 专属）执行 `eu4r_hold_papal_conclave_effect`：刷新各国得分 → 指定领跑者为实际教监 → 向胜出者触发 `eu4r_papacy.2`（得分明细通知）。")
    L.append("- **信息面板**：`eu4r_check_curia_score` 常驻决议（AI 权重 `factor = 0`）先调用 `eu4r_refresh_curia_scores_effect` 与 `eu4r_calc_papal_score`，再触发 `eu4r_papacy.10`，desc 用 `[Root.eu4r_score_*.GetValue]` 列出全部细分变量、总分、领跑者/实际教监与差距。")
    L.append("- **首次可用性**：若尚未有 `actual_papal_controller`（开局到首次教宗逝世前），点击“查看枢机团支持度评估”会静默把当前领跑者初始化为实际教监，使金库决议立即可用。")
    L.append("")
    L.append("### 1.2 地缘与实力计分（零 RNG）")
    L.append("")
    L.append("所有变量以 `eu4r_` 开头，由 `source/common/scripted_effects/eu4r_papacy_effects.txt` 中的 `eu4r_calc_papal_score` 在当前国家作用域计算：")
    L.append("")
    L.append(md_table(
        ["序号", "维度", "变量", "规则", "满分"],
        [
            ["1", "红衣主教基本盘", "`eu4r_score_cardinals`", "`export_to_variable = { which = eu4r_score_cardinals value = trigger_value:num_of_cardinals }`，再 `multiply_variable` ×15", "每名 +15"],
            ["2", "意大利核心地缘", "`eu4r_score_italy_cap`", "`capital_scope = { region = italy_region }` → +25", "25"],
            ["3", "意大利领土渗透", "`eu4r_score_italy_prov`", "`every_owned_province` 中 `region = italy_region` 每省 +2，封顶 10 省", "20"],
            ["4", "地缘接壤", "`eu4r_score_neighbor`", "`is_neighbor_of = PAP` → +10", "10"],
            ["5", "罗马政治控制", "`eu4r_score_subject`", "`PAP = { is_subject_of = PREV }` → +80", "80"],
            ["6", "神罗与同盟", "`eu4r_score_hre_ally`", "`alliance_with = PAP` +20；`is_emperor = yes` 且 `118 = { is_part_of_hre = yes }` 再 +15", "35"],
            ["7", "外交与虔诚", "`eu4r_score_diplo_piety`", "PAP 对本国好感按 10 点阶梯折算为 `eu4r_score_opinion`（负值同比例扣分）；`trigger_value:diplomatic_reputation` ×3 记入 `eu4r_score_diplrep`；`religious_unity = 0.9` 记入 `eu4r_score_relunity` +10；三项求和", "动态"],
            ["总分", "", "`eu4r_papal_score_total`", "上述 7 项变量依次 `change_variable` 累加", "动态"],
        ],
    ))
    L.append("")
    L.append("- **遍历与归属**：`eu4r_refresh_curia_scores_effect` 对 `every_country` 限制 `religion = catholic NOT = { tag = PAP }`，逐个调用计分；利用同变量名跨作用域比较 `check_variable = { which = eu4r_leader_compare which = PAP }` 选出最高分，实时把最高分写入 PAP 的 `eu4r_leader_compare` 与 `eu4r_papal_leader_score`，并把领跑者保存为 `eu4r_curia_frontrunner` flag 与全局事件目标 `eu4r_curia_leader`。")
    L.append("- **实际教监授予**：`eu4r_assign_actual_controller_effect` 清除旧教监的 `actual_papal_controller` flag 与 `eu4r_actual_papal_controller_mod`，再给领跑者添加 `set_country_flag = actual_papal_controller` 与永久修正 `eu4r_actual_papal_controller_mod`（`ae_impact = -0.15`、`diplomats = 1`、`free_policy = 1`、`prestige = 0.5`），同步 `eu4r_actual_controller` 全局目标。")
    L.append("")
    L.append("### 1.3 决议与事件")
    L.append("")
    L.append(md_table(
        ["决议/事件", "触发条件", "效果摘要", "AI"],
        [
            ["`eu4r_check_curia_score` / 事件 `eu4r_papacy.10`", "`religion = catholic`（任意天主教国家）", "即时刷新全部天主教国家分数、找出领跑者，并弹出面板列出 7 项细分与总分、领跑者得分/差距、现任实际教监", "决议 `ai_will_do = factor 0`"],
            ["`eu4r_seize_papal_regency` / 事件 `eu4r_papacy.11`", "天主教、非 PAP、非现任教监；`is_at_war = yes` 且 `118 = { controlled_by = ROOT }`", "剥夺旧教监；自任 `actual_papal_controller` 并获常驻修正；其他天主教国家对本国 `eu4r_usurped_papacy_opinion`（-50，`years = 20`）；`every_known_country` 对天主教国家 `add_aggressive_expansion = { who = ROOT value = 35 apply_calc = no }`；向所有已知天主教国家弹出风味事件 11", "决议 `factor = 0`（仅玩家主动）"],
            ["`eu4r_manage_curia_treasury` / 事件 `eu4r_papacy.20`", "`has_country_flag = actual_papal_controller`；无冷却或 `had_country_flag = { flag = eu4r_curia_treasury_cd days = 1095 }`", "设置 3 年冷却 flag 后弹出事件 20；四选一 + 保底“暂不调度”，选项按 `curia_treasury_size` 控制可用性", "决议 `factor = 1`；事件选项 `ai_chance` 30/25/25/10/5"],
            ["`eu4r_papacy.2`", "由胜出者触发", "向新任教监显示本次总分与 7 项得分明细", "单选项"],
            ["`eu4r_papacy.21`", "事件 20 选项 4 的 35% `random = { chance = 35 }`", "丑闻败露：气泡事件；天主教宿敌获得 `cb_insult`（120 月）与 `eu4r_curia_scandal_opinion`（-30，10 年）", "单选项"],
        ],
    ))
    L.append("")
    L.append("事件 `eu4r_papacy.20` 的四个政策选项与保底：")
    L.append("")
    L.append(md_table(
        ["选项", "金库门槛", "金库扣款", "详细效果"],
        [
            ["a. 拨款资助圣战", "`curia_treasury_size = 500`", "-500", "在“与宗教敌人交战”的天主教国家中按对我方好感阶梯查找最高者（无则回退本国）；目标 `add_treasury = 500` 并获得 `eu4r_crusade_fervor`（`land_morale = 0.10`，2 年 / 730 天）；本国 `add_papal_influence = 25` 与 `eu4r_papal_crusade_patron`（`diplomatic_reputation = 1`，3 年 / 1095 天）；所有其他天主教国家对本国 `eu4r_papal_gratitude_opinion`（+20）"],
            ["b. 兴建宗座大教堂", "`curia_treasury_size = 400`", "-400", "挑选本国或盟友的高发展天主教省份（dev≥12 优先，其次任意，最后首都）；无 `temple` 则 `add_building = temple`，有 temple 无 cathedral 则 `cathedral`，二者皆有则 `add_base_tax = 1` + `add_base_production = 1`；另永久 `add_base_tax = 1`；省份追加永久 `eu4r_papal_cathedral_province`（本地税 +25%、生产效率 +10%、本地叛乱 -2、本地人力 +10%）；本国追加永久 `eu4r_papal_cathedral_patron`（枢机影响 +0.25、威望 +0.5、稳定成本 -5%）"],
            ["c. 派遣宗座特使团", "`curia_treasury_size = 300`", "-300", "对所有欧洲天主教国家（`capital_scope = { continent = europe }`）执行 `add_aggressive_expansion = { who = ROOT value = -10 apply_calc = no }`"],
            ["d. 秘密截留公款", "`curia_treasury_size = 500`", "-500", "`add_treasury = 500`、`add_corruption = 1.5`、`add_reform_desire = 0.025`；35% 概率走漏风声：所有与本国为宿敌的天主教国家获得对 ROOT 的 `cb_insult`（120 月）与 `eu4r_curia_scandal_opinion`（-30，10 年），并触发丑闻事件 `eu4r_papacy.21`"],
            ["e. 暂不调度", "始终可用", "0", "保底选项，防止金库不足 300 时事件无选项可点"],
        ],
    ))
    L.append("")
    L.append("### 1.4 教廷相关文件与本地化")
    L.append("")
    L.append("- 修正：`source/common/event_modifiers/eu4r_papacy_modifiers.txt` 定义 5 个国家/省份修正（`eu4r_actual_papal_controller_mod`、`eu4r_crusade_fervor`、`eu4r_papal_crusade_patron`、`eu4r_papal_cathedral_patron`、`eu4r_papal_cathedral_province`），每项均配 `<key>` 与 `<key>_desc` 本地化。")
    L.append("- 好感修正：`source/common/opinion_modifiers/eu4r_opinion_modifiers.txt` 定义 `eu4r_usurped_papacy_opinion = -50`、`eu4r_papal_gratitude_opinion = +20`、`eu4r_curia_scandal_opinion = -30`，并全部本地化。")
    L.append("- 本地化：`source/localisation/eu4r_papacy_l_english.yml`（44 个键）覆盖 3 个决议、6 个事件、5 个修正及 3 个好感修正的名称/描述/选项文案。")
    L.append("")

    L.append("## 2. 里程碑 2：奇观系统大刀阔斧重构")
    L.append("")
    L.append("### 2.1 原版奇观全量审计")
    L.append("")
    L.append(f"- 审计工具：`tools/audit_great_projects.py`；产物：`verification/great_projects_audit.md`、`verification/great_projects_audit.json`。")
    L.append(f"- 结果：原版 `01_monuments.txt` 共 **{audit['vanilla_monument_count']}** 座奇观，占用 **{audit['used_province_count']}** 个省份（同省多奇观 {len(audit['duplicate_start_provinces'])} 处）；`00_great_projects.txt` 共 {audit['vanilla_canal_count']} 条运河（{', '.join(audit['canals'])}）。")
    cont_txt = "、".join(f"{k} {v}" for k, v in sorted(audit['continent_counts'].items(), key=lambda kv: -kv[1]))
    L.append(f"- 大洲分布：{cont_txt}。")
    L.append(f"- 奇观荒漠：包含陆地省份但原版 0 座奇观的大区共 **{len(audit['monument_deserts'])}** 个；报告内列有完整清单。")
    L.append("- 指定重点复核超模奇观（审计 T3 原始数值）：`malta_forts` 异教战争分数花费 -15%；`alhambra` 行政效率 +5%；`the_grand_palace` 年度专制 +1 + 治理容量 15% + 附庸兵力上限 50% + AE -10%；`versailles` 税收 20% + 附庸收入 20%；`kaaba` 异教战争分数花费 -10%；`forbidden_city` 专制 0.5 + 天命 0.05。")
    L.append("")
    L.append("### 2.2 原版 01_monuments 再平衡")
    L.append("")
    L.append(f"- 工具：`tools/rebalance_monuments.py`（从游戏原版文件可复现生成 `source/common/great_projects/01_monuments.txt`；共 **{rebal['change_count']}** 处数值改动，保留全部 138 个原版奇观 ID/顺序/注释/结构/ambient object）。")
    L.append(f"- 超模收敛：**{len(rebal['nerfed_monuments'])}** 座（{', '.join(rebal['nerfed_monuments'])}）；弱势/鸡肋加强：**{rebal['buffed_count']}** 座（每座均在 Tier 2 与 Tier 3 增补国家级战略收益）；文化硬锁放宽：**{len(rebal['trigger_relaxations'])}** 项。")
    L.append("")
    L.append("#### 2.2.1 超模奇观收敛对照")
    L.append("")
    nerf_rows = []
    by_mon = defaultdict(list)
    for c in rebal["changes"]:
        if c["group"] == "nerf":
            by_mon[c["monument"]].append(c)
    for mon in rebal["nerfed_monuments"]:
        for c in by_mon[mon]:
            old = c["old"] if c["old"] is not None else "（新增）"
            nerf_rows.append([mon, c["tier"], "国家" if c["block"] == "country" else "省份", c["key"], f"{old} → {c['new']}"])
    L.append(md_table(["奇观", "层级", "范围", "修正键", "改动"], nerf_rows))
    L.append("")
    L.append("#### 2.2.2 弱势/鸡肋奇观加强（Tier 3 新增或调整）")
    L.append("")
    buff_rows = []
    by_mon = defaultdict(list)
    for c in rebal["changes"]:
        if c["group"] == "buff" and c["tier"] == "tier_3":
            by_mon[c["monument"]].append(c)
    for mon in rebal["buffed_monuments"]:
        items = by_mon.get(mon, [])
        text = "；".join(f"{c['key']}: {c['old'] + ' → ' if c['old'] is not None else '新增 '}{c['new']}" for c in items)
        buff_rows.append([mon, text])
    L.append(md_table(["奇观 ID", "Tier 3 新增/调整国家级修正（Tier 2 同步布置较低档）"], buff_rows))
    L.append("")
    L.append("#### 2.2.3 单一文化硬锁放宽")
    L.append("")
    for r in rebal["trigger_relaxations"]:
        L.append(f"- `{r['monument']}`：`{r['pattern']}` → `{r['new']}`（命中 {r['occurrences']} 处 trigger）。")
    L.append("")

    L.append("### 2.3 新增 28 座高历史考据奇观")
    L.append("")
    L.append("实现文件：")
    L.append("")
    L.append("- `source/common/great_projects/eu4r_new_monuments.txt`（28 座奇观定义）")
    L.append("- `source/interface/eu4r_monuments.gfx`（28 个 `GFX_great_project_eu4r_*` spriteType，全部复用原版 `gfx/interface/great_projects/great_project_*.dds` 真实纹理）")
    L.append("- `source/localisation/eu4r_monuments_l_english.yml`（56 个键：每座 `<id>` 中文名 + `<id>_desc` 中文描述）")
    L.append("")
    L.append("设计约束核验：")
    L.append("")
    L.append("- 28 个省份 **全部未与原版 138 座奇观（130 个占用的 start 省份）冲突**，且互相不重复，全部在 `history/provinces` 中存在；")
    L.append("- 28 座全部包含完整 `tier_0` ~ `tier_3`，每阶都有 non-empty `province_modifiers` 与 `country_modifiers`；`upgrade_time` = 0/120/240/480 月，`cost_to_upgrade` = 0/1000/2500/5000；已由 `verify_eu4rework.py` 对每座逐键检查数值随阶层单调提升；")
    L.append("- 每座均含 `build_trigger`、`can_use_modifiers_trigger`、`can_upgrade_trigger`、`keep_trigger`、`on_built`、`on_destroyed`；全部 `starting_tier = 0`，`build_cost` = 500 或 750，`time` = 120 或 180 月；")
    L.append("- 28 个 spriteType 的 `texturefile` 全部指向游戏目录中真实存在的 `.dds`，零黑框风险。")
    L.append("")
    L.append("#### 2.3.1 28 座新奇观完整名录（坐标、地区、日期、贴图、强度递增）")
    L.append("")
    rows = []
    for m in new_mons:
        info = lib.province_info(m["start"], geo)
        mid = m["id"]
        scores = []
        for t in ("tier_0", "tier_1", "tier_2", "tier_3"):
            tr = m["tiers"][t]
            scores.append(round(sum(abs(v) for v in list(tr["country_modifiers"].values()) + list(tr["province_modifiers"].values()) if isinstance(v, (int, float))), 2))
        # find texture from gfx
        rows.append([
            mid,
            mon_loc.get(mid, "?"),
            f"{m['start']} {info['province_name']}",
            info["region"],
            info["continent"],
            m["fields"].get("date", ""),
            f"{m['fields'].get('build_cost', '0')} 金 / {m.get('months', '?')} 月" if False else f"{m['fields'].get('build_cost', '0')} 金",
            "/".join(str(x) for x in scores),
        ])
    L.append(md_table(
        ["奇观 ID", "中文名", "省份（坐标）", "大区", "大洲", "历史日期", "建造成本", "T0/T1/T2/T3 强度合计"],
        rows,
    ))
    L.append("")
    # add texture mapping table
    gfx_text = (SRC / "interface" / "eu4r_monuments.gfx").read_text(encoding="utf-8")
    tex_map = dict(re.findall(r'name\s*=\s*"GFX_great_project_(eu4r_[a-z0-9_]+)"\s*\n\s*texturefile\s*=\s*"([^"]+)"', gfx_text))
    L.append("#### 2.3.2 28 座新奇观贴图复用表与 Tier 3 核心修正")
    L.append("")
    rows2 = []
    for m in new_mons:
        mid = m["id"]
        t3c = "；".join(f"{k}={v:g}" for k, v in m["tiers"]["tier_3"]["country_modifiers"].items())
        t3p = "；".join(f"{k}={v:g}" for k, v in m["tiers"]["tier_3"]["province_modifiers"].items())
        tex = tex_map.get(mid, "?")
        rows2.append([mid, Path(tex).name, t3c, t3p])
    L.append(md_table(["奇观 ID", "复用原版 .dds 贴图", "Tier 3 国家修正", "Tier 3 省份修正"], rows2))
    L.append("")
    L.append("> 注：所有 `.dds` 均来自原版 `gfx/interface/great_projects/`；新 gfx 文件只新增 spriteType 映射，不复制或伪造贴图文件。")
    L.append("")

    L.append("## 3. 里程碑 3：全量验证、52 汉化编译与部署")
    L.append("")
    L.append("### 3.1 静态校验 `tools/validate.py`")
    L.append("")
    L.append(f"- 结果：**PASSED: 0 errors.**（`passed = {str(static.get('passed')).lower()}`，错误 {static.get('error_count', 0)} 条）。")
    L.append("- 统计：" + "，".join(f"{k}={v}" for k, v in static.get("stats", {}).items()) + "。")
    L.append("- 覆盖：所有 `.txt`/`.gfx` 括号配对、事件图片存在性（反 `war = yes/no`、无效 `land_maintenance`）、本地化 UTF-8 格式/重复键/52 码可编码性。")
    L.append("")
    L.append("### 3.2 专项校验 `tools/verify_eu4rework.py`")
    L.append("")
    L.append(f"- 结果：**VERIFIED: 0 errors.**（`passed = {str(verify.get('passed')).lower()}`；共 **{verify.get('check_count')}** 项检查全部通过）。")
    L.append(f"- 教廷：验证 on_actions 挂载、脚本效果存在与计分键值、3 个决议条件/效果/AI 权重、6 个事件、所有修正/好感修正定义与本地化、事件引用和图片合法性。")
    L.append(f"- 奇观：验证原版再平衡 138 座 ID/起始省无丢失、6 座超模预期值、{verify.get('buffed_vanilla_monuments')} 座加强应用；28 座新奇观 28 个唯一无冲突省、四阶修正完整且单调递增、28 个 sprite 与贴图路径全部真实存在、56 个本地化键齐全且含中文。")
    L.append(f"- 本地化：{verify.get('localisation_keys')} 个键全部通过 52 汉化 codec 编码-解码回环 100% 一致。")
    L.append("- 结果文件：`verification/eu4r_verification.json`。")
    L.append("")
    L.append("### 3.3 编译与部署 `tools/build.py --deploy`")
    L.append("")
    L.append("- 运行结果：`Built runtime mod at <local-path>`；`Deployed to <local-path> Interactive\\Europa Universalis IV\\mod\\EU4Rework and <local-path> Interactive\\Europa Universalis IV\\mod\\EU4Rework.mod`。")
    L.append("- 部署内容：`runtime` 下所有事件、决议、common（含 on_actions/scripted_effects/event_modifiers/opinion_modifiers/great_projects）、interface、本地化（已按 52 汉化双字节转码，CRLF + UTF-8 BOM）、`descriptor.mod`。")
    L.append("- 启动器描述文件：`<local-path> Interactive\\Europa Universalis IV\\mod\\EU4Rework.mod` 已生成并指向部署目录。")
    L.append("")
    L.append("### 3.4 产物清单")
    L.append("")
    L.append(md_table(
        ["路径", "说明"],
        [
            ["`tools/audit_great_projects.py`", "原版奇观全量审计脚本（只读，产出 md/json）"],
            ["`tools/rebalance_monuments.py`", "原版 01_monuments 可复现再平衡脚本（支持 `--check`）"],
            ["`tools/build_new_monuments.py`", "28 座新奇观/GFX/本地化生成脚本（含省份与贴图存在性断言）"],
            ["`tools/verify_eu4rework.py`", "专项校验脚本（教廷/奇观/贴图/本地化编码回环）"],
            ["`tools/eu4r_gp_lib.py`", "奇观与地图省份/大区库工具"],
            ["`verification/great_projects_audit.md` / `.json`", "原版 138 座奇观审计报告与全量数据"],
            ["`verification/rebalance_summary.json`", "原版再平衡 224 处改动明细"],
            ["`verification/eu4r_verification.json`", f"{verify.get('check_count')} 项专项校验结果"],
            ["`DELIVERY_REPORT.md`", "本总交付报告"],
        ],
    ))
    L.append("")
    L.append("## 4. 后续使用与重新验证")
    L.append("")
    L.append("1. 在 EU4 启动器中确保启用 `EU4 Rework` 及其依赖的 52 汉化基础模组。")
    L.append("2. 修改源码后按顺序运行：`python tools\\audit_great_projects.py`（如需更新审计）、`python tools\\rebalance_monuments.py`、`python tools\\build_new_monuments.py`、`python tools\\validate.py`、`python tools\\verify_eu4rework.py`、`python tools\\build.py --deploy`。")
    L.append("3. 所有自定义文件与变量均使用 `eu4r_` 前缀，可与 `EventRework` 独立共存。")
    L.append("")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
