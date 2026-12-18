"""Reproducibly rebalance vanilla 01_monuments.txt for EU4Rework.

Reads the pristine game file:
  <EU4 game>/common/great_projects/01_monuments.txt
and writes the mod override:
  source/common/great_projects/01_monuments.txt

Changes are declarative (see NERFS / BUFFS / TRIGGER_RELAX), preserving the full
original file structure, comments, ordering, ambient object hooks and all 138
vanilla monuments.  A JSON summary is written to verification/rebalance_summary.json.

Usage:
  python tools/rebalance_monuments.py
  python tools/rebalance_monuments.py --check
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import eu4r_gp_lib as lib  # noqa: E402

VANILLA = lib.GAME_DIR / "common" / "great_projects" / "01_monuments.txt"
TARGET = ROOT / "source" / "common" / "great_projects" / "01_monuments.txt"
SUMMARY = ROOT / "verification" / "rebalance_summary.json"

# ---------------------------------------------------------------------------
# 超模奇观收敛（P0：任务书点名 + 明显叠加超模）
# ---------------------------------------------------------------------------
NERFS: dict[str, dict[str, dict[str, dict[str, str]]]] = {
    "malta_forts": {
        "tier_1": {
            "country": {"warscore_cost_vs_other_religion": "-0.03"},
            "province": {"local_defensiveness": "0.1", "hostile_disembark_speed": "0.25"},
        },
        "tier_2": {
            "country": {"warscore_cost_vs_other_religion": "-0.05"},
            "province": {"local_defensiveness": "0.2", "local_hostile_attrition": "0.3", "hostile_disembark_speed": "0.75"},
        },
        "tier_3": {
            "country": {"warscore_cost_vs_other_religion": "-0.075"},
            "province": {"local_defensiveness": "0.35", "local_hostile_attrition": "0.5", "hostile_disembark_speed": "1.5"},
        },
    },
    "alhambra": {
        "tier_1": {"country": {"vassal_income": "0.05", "reduced_liberty_desire": "3"}},
        "tier_2": {"country": {"vassal_income": "0.05", "reduced_liberty_desire": "3"}},
        "tier_3": {"country": {"administrative_efficiency": "0.03", "vassal_income": "0.05", "reduced_liberty_desire": "6"}},
    },
    "versailles": {
        "tier_2": {"country": {"global_tax_modifier": "0.12"}},
        "tier_3": {"country": {"global_tax_modifier": "0.15", "improve_relation_modifier": "0.1", "vassal_income": "0.1"}},
    },
    "the_grand_palace": {
        "tier_2": {"country": {"yearly_absolutism": "0.3", "governing_capacity_modifier": "0.07", "vassal_forcelimit_bonus": "0.2"}},
        "tier_3": {"country": {"yearly_absolutism": "0.5", "governing_capacity_modifier": "0.1", "vassal_forcelimit_bonus": "0.3", "ae_impact": "-0.05"}},
    },
    "kaaba": {
        "tier_2": {"country": {"warscore_cost_vs_other_religion": "-0.025"}},
        "tier_3": {"country": {"warscore_cost_vs_other_religion": "-0.05"}},
    },
    "forbidden_city": {
        "tier_1": {"country": {"yearly_absolutism": "0.1", "imperial_mandate": "0.02"}},
        "tier_2": {"country": {"yearly_absolutism": "0.15", "imperial_mandate": "0.025"}},
        "tier_3": {"country": {"yearly_absolutism": "0.25", "imperial_mandate": "0.035"}},
    },
}

# ---------------------------------------------------------------------------
# 弱势/鸡肋奇观加强（39 座：任务书要求 25+）
# 每座都在 Tier 2 / Tier 3 增补清晰的国家级或战略级收益；T3 >= T2 且不降低原有强度。
# ---------------------------------------------------------------------------
BUFFS: dict[str, dict[str, dict[str, str]]] = {
    "narikala_fortress": {
        "tier_2": {"land_morale": "0.025", "global_garrison_growth": "0.15"},
        "tier_3": {"land_morale": "0.05", "global_garrison_growth": "0.25", "garrison_size": "0.25"},
    },
    "citadel_of_aleppo": {
        "tier_2": {"garrison_size": "0.15", "hostile_attrition": "0.25"},
        "tier_3": {"garrison_size": "0.25", "hostile_attrition": "0.5", "land_morale": "0.05"},
    },
    "divrigi_hospital_mosque": {
        "tier_2": {"technology_cost": "-0.03", "global_missionary_strength": "0.01"},
        "tier_3": {"innov_gain": "0.4", "technology_cost": "-0.05", "global_missionary_strength": "0.02"},
    },
    "kremlin": {
        "tier_2": {"manpower_recovery_speed": "0.1"},
        "tier_3": {"global_regiment_cost": "-0.15", "land_morale": "0.05", "manpower_recovery_speed": "0.15"},
    },
    "grand_canal_1": {
        "tier_2": {"eunuchs_loyalty_modifier": "0.05", "trade_efficiency": "0.05"},
        "tier_3": {"eunuchs_loyalty_modifier": "0.1", "trade_efficiency": "0.1", "global_trade_power": "0.05"},
    },
    "grand_canal_2": {
        "tier_2": {"eunuchs_loyalty_modifier": "0.05", "trade_efficiency": "0.05"},
        "tier_3": {"eunuchs_loyalty_modifier": "0.1", "trade_efficiency": "0.1", "global_trade_power": "0.05"},
    },
    "grand_canal_3": {
        "tier_2": {"eunuchs_loyalty_modifier": "0.05", "trade_efficiency": "0.05"},
        "tier_3": {"eunuchs_loyalty_modifier": "0.1", "trade_efficiency": "0.1", "global_trade_power": "0.05"},
    },
    "grand_canal_4": {
        "tier_2": {"eunuchs_loyalty_modifier": "0.05", "trade_efficiency": "0.05"},
        "tier_3": {"eunuchs_loyalty_modifier": "0.1", "trade_efficiency": "0.1", "global_trade_power": "0.05"},
    },
    "amsterdam_bourse": {
        "tier_2": {"trade_efficiency": "0.05", "global_trade_power": "0.03"},
        "tier_3": {"trade_company_investment_cost": "-0.12", "trade_efficiency": "0.1", "global_trade_power": "0.05"},
    },
    "krakow_cloth_hall": {
        "tier_2": {"trade_efficiency": "0.04"},
        "tier_3": {"trade_efficiency": "0.08", "burghers_loyalty_modifier": "0.1"},
    },
    "st_basil_cathedral": {
        "tier_2": {"stability_cost_modifier": "-0.03", "prestige": "0.3"},
        "tier_3": {"stability_cost_modifier": "-0.05", "prestige": "0.5", "tolerance_heretic": "0.5"},
    },
    "shah_rukn_e_alam_tomb": {
        "tier_2": {"global_missionary_strength": "0.01", "prestige": "0.3"},
        "tier_3": {"global_missionary_strength": "0.02", "missionaries": "1", "prestige": "0.5"},
    },
    "city_of_sanaa": {
        "tier_2": {"trade_efficiency": "0.05"},
        "tier_3": {"trade_efficiency": "0.08", "global_trade_power": "0.05"},
    },
    "himeji_castle": {
        "tier_2": {"global_garrison_growth": "0.15", "land_morale": "0.025"},
        "tier_3": {"global_garrison_growth": "0.25", "land_morale": "0.05", "garrison_size": "0.2"},
    },
    "ulm_minster_great_project": {
        "tier_2": {"diplomatic_reputation": "1", "stability_cost_modifier": "-0.03"},
        "tier_3": {"free_city_imperial_authority": "0.3", "prestige": "1.5", "diplomatic_reputation": "1", "stability_cost_modifier": "-0.05"},
    },
    "ambras_castle": {
        "tier_2": {"discipline": "0.015", "land_morale": "0.025"},
        "tier_3": {"discipline": "0.025", "land_morale": "0.05", "global_regiment_cost": "-0.05"},
    },
    "sankin_kotai_palaces": {
        "tier_2": {"land_morale": "0.025", "yearly_absolutism": "0.15"},
        "tier_3": {"land_morale": "0.05", "yearly_absolutism": "0.25"},
    },
    "mausoleum_at_halicarnassus": {
        "tier_2": {"prestige_decay": "-0.005", "advisor_pool": "1"},
        "tier_3": {"monthly_splendor": "2", "prestige_decay": "-0.01", "advisor_pool": "1"},
    },
    "belem_tower": {
        "tier_2": {"naval_morale": "0.05", "trade_efficiency": "0.04"},
        "tier_3": {"naval_morale": "0.1", "trade_efficiency": "0.08"},
    },
    "holy_city_kairouan": {
        "tier_2": {"stability_cost_modifier": "-0.03", "global_missionary_strength": "0.01"},
        "tier_3": {"stability_cost_modifier": "-0.05", "global_missionary_strength": "0.02", "prestige": "0.5"},
    },
    "imam_hussein_al-abbas": {
        "tier_2": {"tolerance_own": "0.5", "prestige": "0.3"},
        "tier_3": {"global_heretic_missionary_strength": "0.05", "tolerance_own": "1", "tolerance_heretic": "0.5", "prestige": "0.5"},
    },
    "gomateshwara_statue": {
        "tier_2": {"stability_cost_modifier": "-0.03", "prestige": "0.3"},
        "tier_3": {"stability_cost_modifier": "-0.05", "prestige": "0.5", "global_unrest": "-1"},
    },
    "ellora_caves": {
        "tier_2": {"development_cost": "-0.03", "prestige": "0.3"},
        "tier_3": {"development_cost": "-0.05", "prestige": "0.5", "stability_cost_modifier": "-0.05"},
    },
    "sun_temple_konarak": {
        "tier_2": {"stability_cost_modifier": "-0.03", "prestige": "0.3"},
        "tier_3": {"stability_cost_modifier": "-0.05", "prestige": "0.5", "tolerance_own": "1"},
    },
    "swayambhunath": {
        "tier_2": {"prestige": "0.3", "stability_cost_modifier": "-0.03"},
        "tier_3": {"prestige": "0.5", "stability_cost_modifier": "-0.05", "tolerance_heretic": "1"},
    },
    "baiturrahman_grand_mosque": {
        "tier_2": {"prestige": "0.3", "stability_cost_modifier": "-0.03"},
        "tier_3": {"global_missionary_strength": "0.03", "prestige": "0.5", "stability_cost_modifier": "-0.05"},
    },
    "heddal_stave_church": {
        "tier_2": {"tolerance_own": "0.5", "prestige": "0.3"},
        "tier_3": {"tolerance_own": "1", "prestige": "0.5", "church_loyalty_modifier": "0.1"},
    },
    "mbanza_kongo": {
        "tier_2": {"global_tax_modifier": "0.03", "prestige": "0.3"},
        "tier_3": {"global_tax_modifier": "0.05", "prestige": "0.5", "development_cost": "-0.05"},
    },
    "cartagena_de_indias": {
        "tier_2": {"trade_efficiency": "0.04", "naval_morale": "0.05"},
        "tier_3": {"trade_efficiency": "0.08", "naval_morale": "0.1"},
    },
    "san_antonio_missions": {
        "tier_2": {"tolerance_own": "0.5", "prestige": "0.3"},
        "tier_3": {"tolerance_own": "1", "prestige": "0.5", "stability_cost_modifier": "-0.05"},
    },
    "white_house": {
        "tier_2": {"stability_cost_modifier": "-0.03", "diplomatic_reputation": "1"},
        "tier_3": {"stability_cost_modifier": "-0.05", "diplomatic_reputation": "1", "prestige": "0.5"},
    },
    "inukshuk": {
        "tier_2": {"development_cost": "-0.03", "prestige": "0.3"},
        "tier_3": {"development_cost": "-0.05", "prestige": "0.5", "stability_cost_modifier": "-0.05"},
    },
    "tower_of_london": {
        "tier_2": {"prestige": "0.35", "naval_morale": "0.05"},
        "tier_3": {"prestige": "0.75", "naval_morale": "0.1", "land_morale": "0.05"},
    },
    "buddha_statues": {
        "tier_2": {"tolerance_own": "0.5", "prestige": "0.3"},
        "tier_3": {"tolerance_own": "1", "prestige": "0.5", "stability_cost_modifier": "-0.05"},
    },
    "shwedagon_pagoda": {
        "tier_2": {"global_missionary_strength": "0.01", "prestige": "0.3"},
        "tier_3": {"global_missionary_strength": "0.02", "prestige": "0.5", "stability_cost_modifier": "-0.05"},
    },
    "great_mosque_djenne": {
        "tier_2": {"tolerance_own": "0.5", "prestige": "0.3"},
        "tier_3": {"tolerance_own": "1", "prestige": "0.5", "global_tax_modifier": "0.03"},
    },
    "churches_lalibela": {
        "tier_2": {"tolerance_own": "0.5", "stability_cost_modifier": "-0.03"},
        "tier_3": {"prestige": "1.5", "tolerance_own": "1", "stability_cost_modifier": "-0.05"},
    },
    "kronborg": {
        "tier_2": {"naval_morale": "0.05", "trade_efficiency": "0.03"},
        "tier_3": {"naval_morale": "0.1", "trade_efficiency": "0.05"},
    },
    "visby_city": {
        "tier_2": {"trade_efficiency": "0.04", "naval_morale": "0.05"},
        "tier_3": {"trade_efficiency": "0.08", "naval_morale": "0.05"},
    },
}
# fix accidental placeholder key in divrigi (keep real key name)
if "innov_gain" in BUFFS["divrigi_hospital_mosque"]["tier_3"]:
    BUFFS["divrigi_hospital_mosque"]["tier_3"]["innovativeness_gain"] = BUFFS["divrigi_hospital_mosque"]["tier_3"].pop("innov_gain")

# ---------------------------------------------------------------------------
# 放宽极端单一文化硬锁
# ---------------------------------------------------------------------------
TRIGGER_RELAX = [
    (
        "amsterdam_bourse",
        r"(?<!accepted_)culture\s*=\s*dutch",
        "OR = { culture = dutch culture = flemish culture = frisian culture_group = germanic }",
    ),
    (
        "golestan_palace",
        r"\bculture\s*=\s*persian\b",
        "culture_group = iranian",
    ),
    (
        "moai",
        r"\bculture\s*=\s*polynesian\b",
        "culture_group = polynesian",
    ),
]


def find_member_block(text: str, key: str) -> tuple[int, int] | None:
    """Find first direct-member `key = { ... }` inside a block; return content offsets."""
    clean_positions = []
    i = 0
    n = len(text)
    inq = False
    # scan at depth 0 of text
    depth = 0
    while i < n:
        c = text[i]
        if inq:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                inq = False
            i += 1
            continue
        if c == '"':
            inq = True
            i += 1
            continue
        if c == "#":
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if c == "{":
            depth += 1
            i += 1
            continue
        if c == "}":
            depth -= 1
            i += 1
            continue
        if depth == 0 and (text.startswith(key, i) and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "_-"))):
            j = i + len(key)
            while j < n and text[j].isspace():
                j += 1
            if j < n and text[j] == "=":
                j += 1
                while j < n and text[j].isspace():
                    j += 1
                if j < n and text[j] == "{":
                    end = lib.match_brace(text, j)
                    if end > 0:
                        return j + 1, end
            i = j
            continue
        # skip token
        if not c.isspace():
            while i < n and not text[i].isspace() and text[i] not in "{}":
                i += 1
        else:
            i += 1
    return None


def patch_modifier_block(body: str, changes: dict[str, str]) -> tuple[str, list[dict[str, Any]]]:
    lines = body.split("\n")
    report = []
    for key, value in changes.items():
        found = False
        pat = re.compile(r"^(\s*)" + re.escape(key) + r"(\s*=\s*)([^\s#]+)(\s*(?:#.*)?)$")
        for idx, line in enumerate(lines):
            m = pat.match(line)
            if m:
                old = m.group(3)
                lines[idx] = f"{m.group(1)}{key}{m.group(2)}{value}{m.group(4)}"
                report.append({"key": key, "old": old, "new": value, "action": "replace"})
                found = True
                break
        if found:
            continue
        # insert before the last non-empty line if it is '}' or end
        insert_at = len(lines)
        while insert_at > 0 and lines[insert_at - 1].strip() == "":
            insert_at -= 1
        # modifier block body passed in excludes closing brace, so append at end
        indent = "\t\t\t"
        for line in lines:
            if line.strip():
                indent = re.match(r"^\s*", line).group(0)
                break
        lines.insert(insert_at, f"{indent}{key} = {value}")
        report.append({"key": key, "old": None, "new": value, "action": "add"})
    return "\n".join(lines), report


def apply_modification(block: str, tier: str, which: str, changes: dict[str, str]) -> tuple[str, list[dict[str, Any]]]:
    tier_span = find_member_block(block, tier)
    if not tier_span:
        raise ValueError(f"tier block not found: {tier}")
    tier_body = block[tier_span[0]:tier_span[1]]
    block_key = "country_modifiers" if which == "country" else "province_modifiers"
    mod_span = find_member_block(tier_body, block_key)
    if not mod_span:
        # create block at end of tier body
        insertion = "\n\t\t" + block_key + " = {\n\t\t}\n\t"
        new_tier = tier_body.rstrip() + insertion
        base = 0
        mod_span = None
    if mod_span:
        old_mod_body = tier_body[mod_span[0]:mod_span[1]]
        new_mod_body, report = patch_modifier_block(old_mod_body, changes)
        new_tier = tier_body[:mod_span[0]] + new_mod_body + tier_body[mod_span[1]:]
    else:
        new_tier = new_tier
        # now find the just-created empty block and patch it
        ms = find_member_block(new_tier, block_key)
        old_mod_body = new_tier[ms[0]:ms[1]]
        new_mod_body, report = patch_modifier_block(old_mod_body, changes)
        new_tier = new_tier[:ms[0]] + new_mod_body + new_tier[ms[1]:]
    new_block = block[:tier_span[0]] + new_tier + block[tier_span[1]:]
    return new_block, report


def main() -> int:
    check_only = "--check" in sys.argv
    raw = lib.read_text(VANILLA)
    spans = lib.top_level_spans(raw)
    monuments = {name: (s, e) for name, s, e in spans if "tier_0" in raw[s:e]}
    if len(monuments) != 138:
        raise SystemExit(f"unexpected vanilla monument count: {len(monuments)}")

    # validate target names before any modification
    missing_targets = []
    for name in list(NERFS) + list(BUFFS) + [x[0] for x in TRIGGER_RELAX]:
        if name not in monuments:
            missing_targets.append(name)
    if missing_targets:
        raise SystemExit(f"missing monuments in vanilla file: {missing_targets}")

    # Build replacement blocks independently from raw slices
    new_blocks: dict[str, str] = {}
    change_records: list[dict[str, Any]] = []

    for name, _span in monuments.items():
        block = raw[spans[[x[0] for x in spans].index(name)][1]:spans[[x[0] for x in spans].index(name)][2]]
        new_blocks[name] = block

    # Process nerfs
    for name, tiers in NERFS.items():
        block = new_blocks[name]
        for tier, groups in tiers.items():
            for which, changes in groups.items():
                block, reps = apply_modification(block, tier, which, changes)
                for r in reps:
                    change_records.append({"monument": name, "group": "nerf", "tier": tier, "block": which, **r})
        new_blocks[name] = block

    # Process buffs
    for name, tiers in BUFFS.items():
        block = new_blocks[name]
        for tier, changes in tiers.items():
            block, reps = apply_modification(block, tier, "country", changes)
            for r in reps:
                change_records.append({"monument": name, "group": "buff", "tier": tier, "block": "country", **r})
        new_blocks[name] = block

    # Process trigger relaxations
    relax_records = []
    for name, pattern, new in TRIGGER_RELAX:
        block = new_blocks[name]
        block_new, count = re.subn(pattern, new, block)
        if count == 0:
            raise SystemExit(f"trigger pattern not found for {name}: {pattern!r}")
        new_blocks[name] = block_new
        relax_records.append({"monument": name, "pattern": pattern, "new": new, "occurrences": count})

    # Reconstruct original file with replaced block bodies
    out_parts = []
    cursor = 0
    for name, s, e in spans:
        if name not in new_blocks:
            continue
        out_parts.append(raw[cursor:s])
        out_parts.append(new_blocks[name])
        cursor = e
    out_parts.append(raw[cursor:])
    output = "".join(out_parts)

    # sanity checks
    brace_balance = output.count("{") - output.count("}")
    if brace_balance != 0:
        raise SystemExit(f"brace imbalance after patch: {brace_balance}")
    new_spans = lib.top_level_spans(output)
    new_monuments = {n for n, s, e in new_spans if "tier_0" in output[s:e]}
    if new_monuments != set(monuments):
        raise SystemExit("monument set changed after patch")
    if len(new_spans) != len(spans):
        raise SystemExit("top-level block count changed after patch")

    summary = {
        "source": "game/common/great_projects/01_monuments.txt",
        "target": "source/common/great_projects/01_monuments.txt",
        "vanilla_monuments": len(monuments),
        "nerfed_monuments": sorted(NERFS),
        "buffed_monuments": sorted(BUFFS),
        "buffed_count": len(BUFFS),
        "trigger_relaxations": relax_records,
        "change_count": len(change_records),
        "changes": change_records,
    }

    if check_only:
        if not TARGET.exists():
            print("TARGET missing")
            return 1
        same = lib.read_text(TARGET) == output
        print(f"check_only: target_matches_expected={same} changes={len(change_records)}")
        return 0 if same else 1

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(output, encoding="utf-8", newline="\n")
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET} ({len(output)} chars)")
    print(f"nerfed={len(NERFS)} buffed={len(BUFFS)} trigger_relax={len(TRIGGER_RELAX)} edits={len(change_records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
