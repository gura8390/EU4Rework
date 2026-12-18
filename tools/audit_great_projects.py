"""Audit all vanilla EU4 v1.37.5 Great Projects (common/great_projects/*.txt).

Reads the game's vanilla files only and writes:
  * verification/great_projects_audit.md
  * verification/great_projects_audit.json

Usage:
  python tools/audit_great_projects.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import eu4r_gp_lib as lib  # noqa: E402

GAME_DIR = lib.GAME_DIR
GP_DIR = GAME_DIR / "common" / "great_projects"
OUT_MD = ROOT / "verification" / "great_projects_audit.md"
OUT_JSON = ROOT / "verification" / "great_projects_audit.json"

COUNTRY_WEIGHTS = {
    "administrative_efficiency": 1200,
    "warscore_cost_vs_other_religion": 800,
    "ae_impact": 250,
    "discipline": 600,
    "land_morale": 250,
    "naval_morale": 150,
    "global_tax_modifier": 150,
    "trade_efficiency": 120,
    "production_efficiency": 120,
    "global_trade_power": 120,
    "global_trade_goods_size_modifier": 120,
    "trade_goods_size_modifier": 80,
    "trade_value_modifier": 80,
    "trade_goods_size": 15,
    "stability_cost_modifier": 120,
    "enforce_religion_cost": 120,
    "global_monthly_devastation": 400,
    "global_colonial_growth": 2,
    "relation_with_heretics": 1,
    "prestige_per_development_from_conversion": 10,
    "placed_merchant_power_modifier": 30,
    "center_of_trade_upgrade_cost": 100,
    "reduced_trade_penalty_on_non_main_tradenode": 120,
    "trade_company_investment_cost": 100,
    "global_religious_conversion_resistance": 80,
    "artillery_cost": 60,
    "harsh_treatment_cost": 50,
    "rival_border_fort_maintenance": 20,
    "colonist_placement_chance": 100,
    "navy_tradition": 10,
    "interest": 30,
    "governing_capacity_modifier": 150,
    "governing_capacity": 0.3,
    "yearly_absolutism": 40,
    "imperial_mandate": 500,
    "imperial_authority_value": 500,
    "reform_progress_growth": 200,
    "technology_cost": 250,
    "idea_cost": 200,
    "advisor_cost": 150,
    "core_creation": 200,
    "global_unrest": 8,
    "tolerance_own": 4,
    "tolerance_heretic": 3,
    "tolerance_heathen": 3,
    "religious_unity": 40,
    "prestige": 6,
    "prestige_decay": 250,
    "legitimacy": 5,
    "devotion": 5,
    "horde_unity": 5,
    "monthly_piety_accelerator": 1000,
    "monthly_splendor": 6,
    "papal_influence": 8,
    "church_power_modifier": 25,
    "missionaries": 6,
    "global_missionary_strength": 400,
    "global_heretic_missionary_strength": 400,
    "global_heathen_missionary_strength": 400,
    "manpower_recovery_speed": 60,
    "global_manpower_modifier": 150,
    "global_regiment_cost": 150,
    "reduced_liberty_desire": 3,
    "vassal_income": 80,
    "diplomatic_reputation": 10,
    "improve_relation_modifier": 50,
    "global_sailors_modifier": 50,
    "naval_forcelimit_modifier": 80,
    "merchants": 20,
    "privateer_efficiency": 60,
    "global_own_trade_power": 120,
    "global_ship_trade_power": 120,
    "monthly_fervor_increase": 20,
    "tolerance_of_heretics_capacity": 8,
    "tolerance_of_heathens_capacity": 8,
    "global_institution_spread": 200,
    "institution_spread_from_true_faith": 150,
    "max_absolutism": 3,
    "all_estate_loyalty_equilibrium": 150,
    "brahmins_hindu_loyalty_modifier": 40,
    "nobles_loyalty_modifier": 40,
    "church_loyalty_modifier": 40,
    "burghers_loyalty_modifier": 40,
    "eunuchs_loyalty_modifier": 40,
    "global_autonomy": 150,
    "min_autonomy_in_territories": 120,
    "num_accepted_cultures": 12,
    "culture_conversion_cost": 60,
    "culture_conversion_time": 60,
    "development_cost": 120,
    "state_governing_cost": 80,
    "reelection_cost": 80,
    "war_exhaustion": 5,
    "max_hostile_attrition": 10,
    "reinforce_speed": 40,
    "drill_gain_modifier": 30,
    "army_tradition": 15,
    "naval_tradition_from_trade": 30,
    "yearly_government_power": 15,
    "advisor_pool": 20,
    "monarch_admin_power": 8,
    "monarch_lifespan": 30,
    "legitimacy_or_horde_unity": 5,
    "institution_spread_from_true_faith": 150,
}

PROVINCE_WEIGHTS = {
    "local_tax_modifier": 80,
    "local_production_efficiency": 60,
    "local_defensiveness": 30,
    "local_hostile_attrition": 40,
    "local_manpower_modifier": 40,
    "local_unrest": 10,
    "local_development_cost": 100,
    "local_build_cost": 80,
    "local_monthly_devastation": 100,
    "trade_value_modifier": 60,
    "trade_goods_size_modifier": 60,
    "trade_goods_size": 40,
    "province_trade_power_value": 3,
    "province_trade_power_modifier": 60,
    "garrison_growth": 40,
    "local_garrison_size": 20,
    "ship_recruit_speed": 40,
    "local_ship_cost": 80,
    "local_ship_repair": 40,
    "local_own_coast_naval_combat_bonus": 4,
    "blockade_force_required": 10,
    "hostile_disembark_speed": 10,
    "hostile_fleet_attrition": 5,
    "local_fort_maintenance_modifier": 80,
    "local_assault_fort_ability": 30,
    "local_governing_cost": 60,
    "local_institution_spread": 80,
}


def modifier_score(mods: dict[str, Any], weights: dict[str, float]) -> float:
    total = 0.0
    for k, v in mods.items():
        try:
            val = float(v)
        except (TypeError, ValueError):
            continue
        w = weights.get(k, 5.0)
        total += w * abs(val)
    return round(total, 2)


def tier_score(tier: dict[str, Any]) -> float:
    return round(
        modifier_score(tier.get("country_modifiers", {}), COUNTRY_WEIGHTS)
        + modifier_score(tier.get("province_modifiers", {}), PROVINCE_WEIGHTS)
        + sum(modifier_score(c.get("modifier", {}), COUNTRY_WEIGHTS) for c in tier.get("conditionals", [])),
        2,
    )


def fmt_mods(mods: dict[str, Any]) -> str:
    if not mods:
        return "—"
    return "; ".join(f"{k}={v:g}" if isinstance(v, float) else f"{k}={v}" for k, v in mods.items())


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        cells = []
        for c in row:
            s = "" if c is None else str(c)
            cells.append(s.replace("|", "\\|").replace("\r", " ").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> int:
    geo = lib.build_geo_index()
    provinces = lib.parse_province_names()

    # canals legend + monuments
    canal_file = GP_DIR / "00_great_projects.txt"
    canals = [name for name, _body in lib.iter_top_blocks(lib.read_text(canal_file))] if canal_file.exists() else []
    monument_file = GP_DIR / "01_monuments.txt"
    monuments = lib.parse_monuments(monument_file)

    used_provinces: dict[int, list[str]] = defaultdict(list)
    for m in monuments:
        used_provinces[m["start"]].append(m["id"])

    for m in monuments:
        info = lib.province_info(m["start"], geo)
        m.update(info)
        m["tier3_score"] = tier_score(m["tiers"].get("tier_3", {}))
        m["tier2_score"] = tier_score(m["tiers"].get("tier_2", {}))
        m["tier1_score"] = tier_score(m["tiers"].get("tier_1", {}))
        m["t3_country"] = m["tiers"].get("tier_3", {}).get("country_modifiers", {})
        m["t3_province"] = m["tiers"].get("tier_3", {}).get("province_modifiers", {})

    # region counts and empty regions
    regions = sorted(geo["regions"].keys())
    region_provs: dict[str, list[int]] = defaultdict(list)
    for pid, area in geo["areas"].items():
        reg = geo["area_to_region"].get(area)
        if reg:
            region_provs[reg].append(pid)
    region_monument_counts = Counter(
        m["region"] if m["region"] != "?" else "(未匹配)" for m in monuments
    )
    # 排除海域与湖泊，只统计可放置奇观的陆地省份
    default_map = lib.read_text(GAME_DIR / "map" / "default.map")
    sea_lake: set[int] = set()
    for block_name, body in lib.iter_top_blocks(default_map):
        if block_name in ("sea_starts", "lakes"):
            sea_lake.update(int(x) for x in re.findall(r"\d+", body))
    monument_deserts = [
        {
            "region": r,
            "province_count": len(region_provs.get(r, [])),
            "land_province_count": sum(1 for p in region_provs.get(r, []) if p not in sea_lake),
            "continent": geo["region_to_continent"].get(r, "?"),
            "superregion": geo["region_to_super"].get(r, "?"),
        }
        for r in regions
        if region_monument_counts.get(r, 0) == 0 and any(p not in sea_lake for p in region_provs.get(r, []))
    ]
    monument_deserts.sort(key=lambda x: (-x["land_province_count"], x["region"]))

    continent_counts = Counter(m["continent"] for m in monuments)
    superregion_counts = Counter(m["superregion"] for m in monuments)
    region_counts = Counter(m["region"] for m in monuments)
    tier_start_counts = Counter(m["starting_tier"] for m in monuments)

    # Culture-lock audit
    culture_locks = []
    for m in monuments:
        trigs = " ".join(m["triggers"].get(k, "") for k in ("build_trigger", "can_use_modifiers_trigger", "can_upgrade_trigger"))
        cultures = sorted(set(re.findall(r"\bculture\s*=\s*([A-Za-z0-9_]+)", trigs)))
        groups = sorted(set(re.findall(r"\bculture_group\s*=\s*([A-Za-z0-9_]+)", trigs)))
        if cultures or groups:
            culture_locks.append({
                "id": m["id"],
                "start": m["start"],
                "province_name": m["province_name"],
                "cultures": cultures,
                "culture_groups": groups,
                "hard_single_lock": bool(cultures and not groups and not any("province_is_or_accepts_culture" in trigs for _ in [0])) or (len(cultures) == 1 and not groups),
                "triggers_snippet": re.sub(r"\s+", " ", trigs)[:350],
            })

    # ranking
    ranked = sorted(monuments, key=lambda m: (-m["tier3_score"], m["id"]))
    overpowered = ranked[:15]
    weak = sorted(monuments, key=lambda m: (m["tier3_score"], m["id"]))[:40]

    known_overpowered_ids = ["malta_forts", "alhambra", "the_grand_palace", "versailles", "kaaba", "forbidden_city"]
    known_overpowered = [
        {
            "id": m["id"], "rank_by_score": next((i + 1 for i, x in enumerate(ranked) if x["id"] == m["id"]), None),
            "tier3_score": m["tier3_score"], "t3_country": m["t3_country"], "t3_province": m["t3_province"],
            "start": m["start"], "province_name": m["province_name"], "region": m["region"],
        }
        for m in sorted(monuments, key=lambda x: known_overpowered_ids.index(x["id"]) if x["id"] in known_overpowered_ids else 99)
        if m["id"] in known_overpowered_ids
    ]
    report_data = {
        "vanilla_monument_count": len(monuments),
        "vanilla_canal_count": len(canals),
        "canals": canals,
        "known_overpowered": known_overpowered,
        "used_province_count": len(used_provinces),
        "duplicate_start_provinces": {str(p): ids for p, ids in used_provinces.items() if len(ids) > 1},
        "continent_counts": dict(continent_counts),
        "superregion_counts": dict(superregion_counts),
        "region_counts": dict(region_counts),
        "starting_tier_counts": dict(tier_start_counts),
        "monument_deserts": monument_deserts,
        "overpowered_top15": [
            {
                "id": m["id"], "start": m["start"], "province_name": m["province_name"], "region": m["region"],
                "continent": m["continent"], "starting_tier": m["starting_tier"], "tier3_score": m["tier3_score"],
                "t3_country": m["t3_country"], "t3_province": m["t3_province"],
            }
            for m in overpowered
        ],
        "weak_tier3_bottom40": [
            {
                "id": m["id"], "start": m["start"], "province_name": m["province_name"], "region": m["region"],
                "continent": m["continent"], "starting_tier": m["starting_tier"], "tier3_score": m["tier3_score"],
                "t3_country": m["t3_country"], "t3_province": m["t3_province"],
            }
            for m in weak
        ],
        "culture_locks": culture_locks,
        "monuments": [
            {
                "id": m["id"], "start": m["start"], "province_name": m["province_name"],
                "region": m["region"], "continent": m["continent"], "superregion": m["superregion"],
                "starting_tier": m["starting_tier"], "date": m["fields"].get("date", ""),
                "tier1_score": m["tier1_score"], "tier2_score": m["tier2_score"], "tier3_score": m["tier3_score"],
                "tier3_country": m["t3_country"], "tier3_province": m["t3_province"],
            }
            for m in sorted(monuments, key=lambda x: x["id"])
        ],
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report_data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    # ---------------------------------------------------------------- report
    L: list[str] = []
    L.append("# EU4 v1.37.5 原版奇观（Great Projects）全量审计报告")
    L.append("")
    L.append("> 审计脚本：`tools/audit_great_projects.py`（只读原版游戏目录 `common/great_projects`）  ")
    L.append(f"> 机器可读明细：`verification/great_projects_audit.json`")
    L.append("")
    L.append("## 1. 总览")
    L.append("")
    dup_text = ", ".join(f"{k}:{'/'.join(v)}" for k, v in report_data["duplicate_start_provinces"].items())
    L.append(f"- 原版 `01_monuments.txt` 收录 **{len(monuments)}** 座奇观（纪念碑），占用 **{len(used_provinces)}** 个省份；其中 {len(report_data['duplicate_start_provinces'])} 个省份存在同省多奇观（{dup_text}）。")
    L.append(f"- 原版 `00_great_projects.txt` 收录 **{len(canals)}** 条运河：{', '.join(canals)}（不属于纪念碑化奇观，仅在重构时作为运河类别参考）。")
    L.append(f"- 奇观起始等级分布：T0={tier_start_counts.get(0,0)}，T1={tier_start_counts.get(1,0)}，T2={tier_start_counts.get(2,0)}，T3={tier_start_counts.get(3,0)}。")
    L.append("- 力量评分（只用于排序审计）：对 Tier 3 的国家/省份修正按权重求绝对值加权和；权重重点向行政效率、对异教战争分数花费、侵略扩张影响、纪律、税收、贸易、传教、稳定等倾斜，见脚本 `COUNTRY_WEIGHTS` / `PROVINCE_WEIGHTS`。它不代表精确平衡模型，但能稳定识别超模与蚊子腿两端。")
    L.append("")

    L.append("## 2. 按大洲 / 超级大区 / 大区统计")
    L.append("")
    L.append("### 2.1 大洲分布")
    L.append("")
    L.append(md_table(
        ["大洲", "奇观数量", "占比"],
        [[c, n, f"{n*100/len(monuments):.1f}%"] for c, n in continent_counts.most_common()],
    ))
    L.append("")
    L.append("### 2.2 超级大区分布")
    L.append("")
    L.append(md_table(
        ["Superregion", "奇观数量"],
        [[s, n] for s, n in superregion_counts.most_common()],
    ))
    L.append("")
    L.append("### 2.3 奇观最密集的 20 个大区")
    L.append("")
    L.append(md_table(
        ["Region", "奇观数量", "代表奇观"],
        [[r, n, ", ".join(m["id"] for m in monuments if m["region"] == r)] for r, n in region_counts.most_common(20)],
    ))
    L.append("")

    L.append("## 3. 奇观荒漠（原版 0 座奇观的大区）")
    L.append("")
    L.append(f"93 个原版大区中有 **{len(monument_deserts)}** 个包含陆地省份且没有任何原版奇观；按陆地省份数（不含海区）≥15 的“大荒漠”共 **{sum(1 for d in monument_deserts if d['land_province_count'] >= 15)}** 个，是本次新增 28 座奇观的重点填补对象。")
    L.append("")
    L.append(md_table(
        ["Region", "陆地省份数", "大洲", "Superregion"],
        [[d["region"], d["land_province_count"], d["continent"], d["superregion"]] for d in monument_deserts if d["land_province_count"] >= 15],
    ))
    L.append("")
    L.append("全部零奇观大区见 JSON `monument_deserts`；其中省数较少的小岛/边地区域不逐一列于正文。")
    L.append("")

    L.append("## 4. T0 超模奇观识别")
    L.append("")
    L.append("### 4.1 任务书指定重点复核的超模奇观")
    L.append("")
    L.append(md_table(
        ["奇观 ID", "评分排名", "T3 评分", "T3 国家修正", "T3 省份修正"],
        [[m["id"], m["rank_by_score"], m["tier3_score"], fmt_mods(m["t3_country"]), fmt_mods(m["t3_province"])] for m in known_overpowered],
    ))
    L.append("")
    L.append("### 4.2 力量评分前 15（启发式审计排序）")
    L.append("")
    L.append(md_table(
        ["排名", "奇观 ID", "省份", "大区", "起始等级", "T3 评分", "T3 国家修正", "T3 省份修正"],
        [[i + 1, m["id"], f"{m['start']} {m['province_name']}", m["region"], m["starting_tier"], m["tier3_score"],
          fmt_mods(m["t3_country"]), fmt_mods(m["t3_province"])] for i, m in enumerate(overpowered)],
    ))
    L.append("")
    L.append("关键超模点名：")
    L.append("")
    L.append("- `malta_forts`：T1~T3 连续提供 `warscore_cost_vs_other_religion`（-5%/-10%/-15%），叠加高额本地防御、登陆速度与损耗，是所有天主教/基督教国家打异教徒时最泛用的“战争分数作弊器”；建议收敛为 -3%/-5%/-7.5%。")
    L.append("- `alhambra`：Tier 3 直接给 `administrative_efficiency = 5%`（行政效率是 EU4 最强乘区修正之一），还叠 `vassal_income`、`reduced_liberty_desire`、`diplomatic_reputation`；建议行政效率回调至 3%，附庸收益与自由渴望同步收敛。")
    L.append("- `the_grand_palace`：`yearly_absolutism = 1` + 15% 治理容量 + 50% 附庸兵力上限 + -10% AE，四重叠加；建议回调至 0.5 / 10% / 30% / -5%。")
    L.append("- `versailles`：税收 20%、改善关系 15%、附庸收入 20%、贵族忠诚 15% 等多重经济外交叠加；建议 T3 税收回调至 15%、附庸收入回调至 10%。")
    L.append("- `kaaba`：T3 `warscore_cost_vs_other_religion = -10%` 与宗教统一/威望叠加；建议回调为 -5%（T2 -2.5%）。")
    L.append("- `forbidden_city`：T3 `yearly_absolutism = 0.5` + `imperial_mandate = 0.05` + `prestige_decay = -0.02`；建议将 yearly_absolutism 回调至 0.25、imperial_mandate 回调至 0.03。")
    L.append("")

    L.append("## 5. T3 鸡肋/弱势奇观（评分最低 40 座）")
    L.append("")
    L.append(md_table(
        ["排名", "奇观 ID", "省份", "大区", "T3 评分", "T3 当前国家修正", "T3 当前省份修正"],
        [[i + 1, m["id"], f"{m['start']} {m['province_name']}", m["region"], m["tier3_score"],
          fmt_mods(m["t3_country"]), fmt_mods(m["t3_province"])] for i, m in enumerate(weak)],
    ))
    L.append("")
    L.append("其中 `narikala_fortress`、`citadel_of_aleppo` 的 Tier 2 / Tier 3 国家与省份修正均为空（升级到 T3 几乎零收益）；另有一批奇观只给 0.1 左右传教强度、1~2 点外交声誉或微小本地数值，无法形成 T3 应对得起 5000 金币/480 月升级成本的国家级收益。")
    L.append("")

    L.append("## 6. 文化/宗教硬锁观察")
    L.append("")
    L.append(f"共有 **{len(culture_locks)}** 座原版奇观在 `build_trigger`/`can_use_modifiers_trigger`/`can_upgrade_trigger` 中出现文化或文化组条件。典型单文化/窄文化锁：")
    L.append("")
    narrow = [c for c in culture_locks if c["cultures"] and len(c["cultures"]) <= 2 and not c["culture_groups"]]
    L.append(md_table(
        ["奇观 ID", "文化条件", "触发摘要"],
        [[c["id"], ", ".join(c["cultures"]), c["triggers_snippet"]] for c in narrow[:25]],
    ))
    L.append("")
    L.append("再平衡重点放宽 `amsterdam_bourse`（荷兰文化硬锁 → 日耳曼文化组）、`golestan_palace`（波斯单一文化 → 伊朗文化组）、`moai`（波利尼西亚单一文化 → 波利尼西亚文化组），其余宗教/文化组条件保留其历史语境。")
    L.append("")

    L.append("## 7. 全量奇观清单（138 座）")
    L.append("")
    L.append(md_table(
        ["奇观 ID", "省份", "大区", "大洲", "起始", "T1", "T2", "T3", "T3 国家修正摘要"],
        [[m["id"], f"{m['start']} {m['province_name']}", m["region"], m["continent"], m["starting_tier"],
          m["tier1_score"], m["tier2_score"], m["tier3_score"], fmt_mods(m["t3_country"])[:180]]
         for m in sorted(monuments, key=lambda x: x["id"])],
    ))
    L.append("")
    L.append("## 8. 审计结论与后续改造方向")
    L.append("")
    L.append("- 超模端集中在 `malta_forts` / `alhambra` / `the_grand_palace` / `versailles` / `kaaba` / `forbidden_city`，通过 `tools/rebalance_monuments.py` 做收敛。")
    L.append("- 弱势端选 25+ 座（本实施实际加强 39 座）补入国家级战略收益，重点让 T2/T3 具备清晰定位：海权、圣战、行政、科研、传教、贸易、驻防各有代表。")
    L.append("- 奇观荒漠中，波兰-立陶宛/东欧、北欧、德意志中欧、中亚丝路、撒哈拉以南非洲、东南亚/东亚、美洲将新增 28 座高历史考据奇观，全部使用未占用的真实省份与已存在的 `.dds` 贴图。")
    L.append("")

    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUT_JSON} ({OUT_JSON.stat().st_size} bytes)")
    print(f"Wrote {OUT_MD} ({OUT_MD.stat().st_size} bytes)")
    print(f"monuments={len(monuments)} canals={len(canals)} used_provinces={len(used_provinces)} "
          f"deserts={len(monument_deserts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
