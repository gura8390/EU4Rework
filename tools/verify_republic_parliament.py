"""Acceptance checks for the Republic & Parliament rework (three pillars).

Verifies:
  * Elections.txt: base 5/2/2, 80-tradition 5/3/2, 4th 4/4/4 technocrat
    choice, ages 26-36 / 28-34, softened re-election cost (-7) and the
    4-year experienced-executive modifier; special vanilla elections kept
    byte-identical;
  * cabinet decision, 4-year council modifiers, 4 flavour/political events;
  * 16 strategic parliament issues with exact modifiers and +4 republican
    tradition in effect; unique IDs and complete Chinese localisation;
  * de-toxified consolidated parliament bribes (no add_years_of_income,
    no stability hits, capped prestige/corruption/etc.) with all vanilla IDs;
  * wartime-powers decision/event and post-war three-way event chain;
  * reproducible republic government reform output: base -40 -> -15, no
    reform below -15, Tier 6-10 constitutional efficiency boosts, balanced
    braces and preserved top-level reform sets;
  * 52-Chinese codec round-trip on every source localisation value.

Run: python tools/verify_republic_parliament.py
Writes verification/republic_parliament_report.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from eu4_paths import eu4_game_dir

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"
GAME = eu4_game_dir()
sys.path.insert(0, str(TOOLS))
from localisation_codec import decode as loc_decode, encode as loc_encode  # noqa: E402

LOC_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
errors: list[str] = []
checks: list[dict] = []


def read(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def check(cond: bool, name: str, detail: str = "") -> None:
    checks.append({"check": name, "ok": bool(cond), "detail": detail})
    if not cond:
        errors.append(f"{name}: {detail}" if detail else name)


def brace_balanced(text: str) -> bool:
    depth = 0
    in_quotes = False
    for line in text.splitlines():
        for ch in line:
            if ch == '"':
                in_quotes = not in_quotes
            elif not in_quotes:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth < 0:
                        return False
    return depth == 0 and not in_quotes


def find_event_block(text: str, ev_id: str) -> str:
    lines = text.split("\n")
    id_idx = None
    for i, line in enumerate(lines):
        if re.match(rf"^\s*id\s*=\s*{re.escape(ev_id)}\s*$", line):
            id_idx = i
            break
    if id_idx is None:
        return ""
    start = id_idx
    while start > 0 and "country_event" not in lines[start]:
        start -= 1
    depth = 0
    for j in range(start, len(lines)):
        depth += lines[j].count("{") - lines[j].count("}")
        if depth == 0:
            return "\n".join(lines[start:j + 1])
    return ""


def block_options(block: str) -> list[str]:
    lines = block.split("\n")
    out = []
    depth = 0
    starts = []
    for i, line in enumerate(lines):
        if depth == 1 and re.match(r"^\toption\s*=\s*\{", line):
            starts.append(i)
        depth += line.count("{") - line.count("}")
    for s in starts:
        depth = 0
        for j in range(s, len(lines)):
            depth += lines[j].count("{") - lines[j].count("}")
            if depth == 0:
                out.append("\n".join(lines[s:j + 1]))
                break
    return out


def block_name(opt: str) -> str:
    m = re.search(r'^\t\tname\s*=\s*"?([A-Za-z0-9_.\-]+)"?', opt, re.M)
    return m.group(1) if m else ""


def top_block_lines(text: str, name: str) -> str:
    m = re.search(rf"(?m)^[ \t]*{re.escape(name)}\s*=\s*\{{", text)
    if not m:
        return ""
    depth = 0
    for i in range(m.end() - 1, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[m.start():i + 1]
    return ""


def parse_issue_blocks(text: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", text):
        name = m.group(1)
        depth = 0
        for i in range(m.end() - 1, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    out[name] = text[m.start():i + 1]
                    break
    return out


def parse_simple_modifier_values(block: str) -> dict[str, float | str]:
    m = re.search(r"(?ms)^\tmodifier\s*=\s*\{(.*?)^\t\}", block)
    values: dict[str, float | str] = {}
    if not m:
        return values
    for line in m.group(1).splitlines():
        km = re.match(r"^\s*([a-z_][a-z0-9_]*)\s*=\s*([A-Za-z0-9_\-\.]+)\s*$", line)
        if km:
            raw = km.group(2)
            try:
                values[km.group(1)] = float(raw)
            except ValueError:
                values[km.group(1)] = raw
    return values


def main() -> int:
    # ------------------------------------------------------------------
    # Localisation load + codec round-trip
    # ------------------------------------------------------------------
    loc: dict[str, str] = {}
    loc_file: dict[str, str] = {}
    loc_roundtrip_errors = []
    for yml in sorted((SRC / "localisation").glob("*.yml")):
        text = yml.read_text(encoding="utf-8-sig")
        for idx, raw in enumerate(text.splitlines(), 1):
            m = LOC_RE.match(raw)
            if not m:
                continue
            key, _ver, val = m.groups()
            if key in loc:
                errors.append(f"duplicate localisation key {key} in {yml.name}")
            loc[key] = val
            loc_file[key] = yml.name
            try:
                if loc_decode(loc_encode(val)) != val:
                    loc_roundtrip_errors.append(f"{yml.name}:{idx}:{key}")
            except Exception as exc:  # noqa: BLE001
                loc_roundtrip_errors.append(f"{yml.name}:{idx}:{key}:{exc}")
    check(not loc_roundtrip_errors, "loc_52_codec_roundtrip_all", "; ".join(loc_roundtrip_errors[:10]))
    check(all(loc_decode(loc_encode(v)) == v for v in loc.values()), "loc_52_codec_roundtrip_values", "")

    new_loc = SRC / "localisation" / "eu4r_republic_l_english.yml"
    check(new_loc.exists(), "republic_loc_file_exists", str(new_loc))
    new_loc_keys = []
    if new_loc.exists():
        for raw in new_loc.read_text(encoding="utf-8-sig").splitlines():
            m = LOC_RE.match(raw)
            if m:
                new_loc_keys.append(m.group(1))
    check(len(new_loc_keys) >= 70, "republic_loc_key_count", f"keys={len(new_loc_keys)}")
    check(all(k in loc for k in new_loc_keys), "republic_loc_keys_parsed", "")

    game_pics: set[str] = set()
    if (GAME / "interface").is_dir():
        for gfx in (GAME / "interface").glob("*.gfx"):
            game_pics.update(re.findall(r'\bname\s*=\s*"([^"]+)"', read(gfx)))

    # ------------------------------------------------------------------
    # 1. Elections.txt
    # ------------------------------------------------------------------
    elections_path = SRC / "events" / "Elections.txt"
    check(elections_path.exists(), "elections_file_exists", "")
    elec = read(elections_path) if elections_path.exists() else ""
    vanilla_elec = read(GAME / "events" / "Elections.txt")
    check(brace_balanced(elec), "elections_braces_balanced", "")
    for token in ("id = 700", "id = 701", "id = elections.707", "id = elections.711",
                  "id = elections.720", "id = elections.721", "id = elections.800"):
        check(token in elec, "elections_preserves:" + token, "")
    # special elections byte-identical to vanilla
    for special in ("elections.707", "elections.711", "elections.720", "elections.721", "elections.800"):
        vb = find_event_block(vanilla_elec, special)
        sb = find_event_block(elec, special)
        check(bool(vb) and vb == sb, "special_election_preserved:" + special, "")
    ev700 = find_event_block(elec, "700")
    ev701 = find_event_block(elec, "701")
    check(bool(ev700) and bool(ev701), "main_elections_present", "")
    for label, block in (("700", ev700), ("701", ev701)):
        opts = block_options(block)
        names = [block_name(o) for o in opts]
        check("eu4r_rep_technocrat_option" in names, f"elections_{label}_technocrat_option", str(names))
        tech = next((o for o in opts if block_name(o) == "eu4r_rep_technocrat_option"), "")
        check(all(t in tech for t in ("adm = 4", "dip = 4", "mil = 4", "min_age = 28", "max_age = 34")),
              f"elections_{label}_technocrat_444_age_28_34", "")
        check("add_republican_tradition = -5" in tech, f"elections_{label}_technocrat_tradition_cost", "")
        check("add_treasury = -50" in tech and "treasury = 50" in tech, f"elections_{label}_technocrat_gold_cost", "")
        check("custom_tooltip = eu4r_rep_technocrat_tt" in tech, f"elections_{label}_technocrat_tooltip", "")
        # candidate options must carry 80-tradition branch, ages and both 5/2/2 & 5/3/2 stats
        for oname in ("EVTOPTB700", "EVTOPTC700", "EVTOPTD700"):
            opt = next((o for o in opts if block_name(o) == oname), "")
            check("republican_tradition = 80" in opt, f"elections_{label}_{oname}_80_tradition_branch", "")
            check("min_age = 26" in opt and "max_age = 36" in opt, f"elections_{label}_{oname}_age_26_36", "")
            check("custom_tooltip = eu4r_rep_high_tradition_tt" in opt,
                  f"elections_{label}_{oname}_high_tradition_tooltip", "")
            check("ai_chance" in opt, f"elections_{label}_{oname}_ai_chance", "")
        check(block.count("adm = 5") >= 4 and block.count("dip = 5") >= 2 and block.count("mil = 5") >= 2,
              f"elections_{label}_base_5_stats_present", "")
        check("adm = 3" in block and "dip = 3" in block, f"elections_{label}_elite_532_present", "")
        check("adm = 2" in block and "dip = 2" in block and "mil = 2" in block,
              f"elections_{label}_secondary_2_present", "")
    # define_ruler stat tuples for base and elite
    for label, block in (("700", ev700), ("701", ev701)):
        tuples = []
        for m in re.finditer(r"define_ruler\s*=\s*\{(.*?)\}", block, re.S):
            b = m.group(1)
            vals = {}
            for k in ("adm", "dip", "mil"):
                km = re.search(rf"^\s*{k}\s*=\s*(\d+)", b, re.M)
                if km:
                    vals[k] = int(km.group(1))
            if len(vals) == 3:
                tuples.append((vals["adm"], vals["dip"], vals["mil"]))
        for tup in ((5, 2, 2), (2, 5, 2), (2, 2, 5), (5, 3, 2), (3, 5, 2), (3, 2, 5), (4, 4, 4)):
            check(tup in tuples, f"elections_{label}_stat_tuple_{tup[0]}{tup[1]}{tup[2]}", str(tuples[:12]))
    opt_a = next((o for o in block_options(ev700) if block_name(o) == "EVTOPTA700"), "")
    check("add_scaled_republican_tradition = -7" in opt_a, "reelection_tradition_cost_-7", "")
    check("add_scaled_republican_tradition = -10" not in elec, "reelection_old_-10_removed", "")
    check("add_scaled_republican_tradition = -11" in opt_a, "reelection_increased_cost_-11", "")
    check("name = eu4r_rep_experienced_executive" in opt_a and "duration = 1460" in opt_a,
          "reelection_experienced_modifier_4y", "")
    for key in ("eu4r_rep_technocrat_option", "eu4r_rep_technocrat_tt", "eu4r_rep_high_tradition_tt"):
        check(key in loc, "elections_loc:" + key, "")

    # ------------------------------------------------------------------
    # 2. Cabinet decision + modifiers + events
    # ------------------------------------------------------------------
    dec_path = SRC / "decisions" / "eu4r_republic_decisions.txt"
    check(dec_path.exists(), "republic_decision_file_exists", "")
    dec_text = read(dec_path) if dec_path.exists() else ""
    check(brace_balanced(dec_text), "republic_decisions_braces_balanced", "")
    cabinet = top_block_lines(dec_text, "eu4r_rep_cabinet_counsel")
    wartime_dec = top_block_lines(dec_text, "eu4r_rep_wartime_powers")
    for name, block in (("cabinet", cabinet), ("wartime", wartime_dec)):
        check(bool(block), f"decision_present:{name}", "")
        check("custom_tooltip =" in block and "hidden_effect" in block, f"decision_tooltip_hygiene:{name}", "")
        check("ai_will_do" in block, f"decision_ai_will_do:{name}", "")
    for token in ("government = republic", "has_ruler_flag = eu4r_rep_cabinet_used",
                  "custom_tooltip = eu4r_rep_cabinet_counsel_tt", "id = eu4r_rep.1"):
        check(token in cabinet, "cabinet_decision_contains:" + token, "")
    for token in ("government = republic", "has_parliament = yes", "is_at_war = yes",
                  "flag = eu4r_rep_wartime_cd", "days = 3650",
                  "NOT = { has_country_flag = eu4r_rep_wartime_cd }",
                  "had_country_flag = { flag = eu4r_rep_wartime_cd days = 3650 }",
                  "clr_country_flag = eu4r_rep_wartime_cd",
                  "set_country_flag = eu4r_rep_wartime_cd",
                  "custom_tooltip = eu4r_rep_wartime_powers_tt", "id = eu4r_rep.10"):
        check(token in wartime_dec, "wartime_decision_contains:" + token, "")
    for did in ("eu4r_rep_cabinet_counsel", "eu4r_rep_wartime_powers"):
        for suffix in ("_title", "_desc", "_tt"):
            check(did + suffix in loc, "decision_loc:" + did + suffix, "")

    mod_path = SRC / "common" / "event_modifiers" / "eu4r_republic_modifiers.txt"
    check(mod_path.exists(), "republic_modifier_file_exists", "")
    mod_text = read(mod_path) if mod_path.exists() else ""
    check(brace_balanced(mod_text), "republic_modifiers_braces_balanced", "")
    expected_mods = {
        "eu4r_rep_experienced_executive": {
            "adm_tech_cost_modifier": -0.05, "idea_cost": -0.05, "advisor_cost": -0.10,
        },
        "eu4r_rep_adm_council": {"global_tax_modifier": 0.05, "state_maintenance_modifier": -0.15},
        "eu4r_rep_dip_council": {"trade_efficiency": 0.05, "diplomatic_reputation": 1},
        "eu4r_rep_mil_council": {"land_morale": 0.05, "army_tradition": 0.5},
        "eu4r_rep_wartime_mandate": {
            "discipline": 0.05, "war_taxes_cost_modifier": -0.50, "manpower_recovery_speed": 0.15,
        },
        "eu4r_rep_constitutional_exemplar": {
            "reform_progress_growth": 0.15, "diplomatic_reputation": 1, "global_unrest": -1,
        },
        "eu4r_rep_strong_executive": {
            "max_absolutism": 20, "discipline": 0.025, "core_creation": -0.05,
        },
        "eu4r_rep_defense_committee": {
            "land_maintenance_modifier": -0.05, "mil_tech_cost_modifier": -0.05,
        },
    }
    for mname, values in expected_mods.items():
        block = top_block_lines(mod_text, mname)
        check(bool(block), "modifier_defined:" + mname, "")
        for k, v in values.items():
            km = re.search(rf"(?m)^\s*{re.escape(k)}\s*=\s*(-?[0-9.]+)", block)
            ok = km is not None and abs(float(km.group(1)) - v) < 1e-9
            check(ok, f"modifier_value:{mname}:{k}", f"expected={v}")
        check(mname in loc and (mname + "_desc") in loc, "modifier_loc:" + mname, "")

    ev_path = SRC / "events" / "eu4r_republic_events.txt"
    check(ev_path.exists(), "republic_event_file_exists", "")
    ev_text = read(ev_path) if ev_path.exists() else ""
    check(brace_balanced(ev_text), "republic_events_braces_balanced", "")
    check(re.search(r"(?m)^namespace\s*=\s*eu4r_rep\s*$", ev_text) is not None, "republic_event_namespace", "")
    event_ids = ["eu4r_rep.1", "eu4r_rep.2", "eu4r_rep.3", "eu4r_rep.4", "eu4r_rep.5",
                 "eu4r_rep.10", "eu4r_rep.11"]
    blocks = {eid: find_event_block(ev_text, eid) for eid in event_ids}
    for eid, block in blocks.items():
        check(bool(block), "republic_event_present:" + eid, "")
        if not block:
            continue
        for field in ("title", "desc"):
            fm = re.search(rf"(?m)^\s*{field}\s*=\s*([A-Za-z0-9_.\-]+)", block)
            check(fm is not None and fm.group(1) in loc, f"event_loc:{eid}:{field}", "")
        pm = re.search(r'(?m)^\s*picture\s*=\s*"?([A-Za-z0-9_]+)"?', block)
        check(pm is not None and (not game_pics or pm.group(1) in game_pics), f"event_picture:{eid}", "")
        opts = block_options(block)
        check(len(opts) >= 2, f"event_min_options:{eid}", f"options={len(opts)}")
        for o in opts:
            nm = block_name(o)
            check(bool(nm) and nm in loc, f"event_option_loc:{eid}:{nm}", "")
            check(re.search(r"(?m)^\t\tai_chance\s*=\s*\{", o) is not None, f"event_option_ai:{eid}:{nm}", "")
            check(not re.search(r"ai_chance\s*=\s*\{\s*factor\s*=\s*0\s*\}", o), f"event_option_dead:{eid}:{nm}", "")

    ev1_opts = block_options(blocks["eu4r_rep.1"])
    check(len(ev1_opts) == 4, "event1_four_options", f"options={len(ev1_opts)}")
    for focus, mod_name in (("adm", "eu4r_rep_adm_council"), ("dip", "eu4r_rep_dip_council"),
                            ("mil", "eu4r_rep_mil_council")):
        opt = next((o for o in ev1_opts if f"change_{focus} = 1" in o), "")
        check(bool(opt), f"event1_{focus}_option", "")
        for token in ("add_treasury = -75", "add_republican_tradition = -3",
                      f"name = {mod_name}", "duration = 1460",
                      "set_ruler_flag = eu4r_rep_cabinet_used"):
            check(token in opt, f"event1_{focus}_contains:{token}", "")
    decline = next((o for o in ev1_opts if "eu4r_rep.1.d" in o), "")
    check("add_treasury" not in decline and "add_republican_tradition" not in decline
          and "set_ruler_flag" not in decline, "event1_decline_free", "")
    check("eu4r_rep_cabinet_decline_tt" in loc, "event1_decline_tooltip_loc", "")

    for num in (2, 3, 4, 5):
        block = blocks[f"eu4r_rep.{num}"]
        check("government = republic" in block, f"flavour_{num}_republic_gate", "")
        check("mean_time_to_happen" in block, f"flavour_{num}_mtth", "")
        cd_flag = f"eu4r_cd_rep_{num}"
        check(f"NOT = {{ has_country_flag = {cd_flag} }}" in block,
              f"flavour_{num}_cooldown_not_has_flag", "")
        check(f"had_country_flag = {{ flag = {cd_flag} days = 3650 }}" in block,
              f"flavour_{num}_cooldown_elapsed", "")
        rep_pos_stability = 0
        for o in block_options(block):
            check(f"clr_country_flag = {cd_flag}" in o and f"set_country_flag = {cd_flag}" in o,
                  f"flavour_{num}_cooldown_set", "")
            if re.search(r"add_stability\s*=\s*[1-9]", o):
                rep_pos_stability += 1
                check("NOT = { stability = 3 }" in o,
                      f"flavour_{num}_stability_guard", "")
        check(rep_pos_stability <= 1, f"flavour_{num}_stability_budget", f"positive_options={rep_pos_stability}")
        if num == 3:
            check("add_corruption = -0.5" in block, "flavour_3_anti_corruption", "")

    ev10 = blocks["eu4r_rep.10"]
    for token in ("add_republican_tradition = -5", "add_manpower = 2", "add_mil_power = 50",
                  "name = eu4r_rep_wartime_mandate", "duration = 1095",
                  "set_country_flag = eu4r_rep_has_wartime_powers"):
        check(token in ev10, "event10_contains:" + token, "")
    ev11 = blocks["eu4r_rep.11"]
    for token in ("government = republic", "has_country_flag = eu4r_rep_has_wartime_powers", "is_at_war = no",
                  "mean_time_to_happen", "add_stability_or_adm_power = yes",
                  "add_republican_tradition = 10", "add_republican_tradition = -12",
                  "add_republican_tradition = 2",
                  "name = eu4r_rep_constitutional_exemplar",
                  "name = eu4r_rep_strong_executive",
                  "name = eu4r_rep_defense_committee",
                  "duration = 3650"):
        check(token in ev11, "event11_contains:" + token, "")
    ev11_opts = block_options(ev11)
    check(len(ev11_opts) == 3, "event11_three_options", f"options={len(ev11_opts)}")
    check(all("clr_country_flag = eu4r_rep_has_wartime_powers" in o for o in ev11_opts),
          "event11_clears_flag_in_all_options", "")

    # ------------------------------------------------------------------
    # 3. Parliament issues
    # ------------------------------------------------------------------
    issues_path = SRC / "common" / "parliament_issues" / "eu4r_parliament_issues.txt"
    check(issues_path.exists(), "parliament_issues_file_exists", "")
    issue_text = read(issues_path) if issues_path.exists() else ""
    check(brace_balanced(issue_text), "parliament_issues_braces_balanced", "")
    expected_issues = {
        "eu4r_parl_standing_army": {
            "land_forcelimit_modifier": 0.10, "land_maintenance_modifier": -0.10, "max_absolutism": 15,
        },
        "eu4r_parl_fiscal_audit": {
            "build_cost": -0.10, "yearly_corruption": -0.05, "global_tax_modifier": 0.10,
        },
        "eu4r_parl_civil_service": {
            "administrative_efficiency": 0.05, "advisor_cost": -0.15, "reform_progress_growth": 0.15,
        },
        "eu4r_parl_provincial_charter": {
            "global_autonomy": -0.05, "governing_capacity_modifier": 0.15, "global_unrest": -1,
        },
        "eu4r_parl_chartered_company": {
            "merchants": 1, "trade_efficiency": 0.15, "global_trade_power": 0.10,
        },
        "eu4r_parl_national_debt": {
            "interest": -1, "inflation_reduction": 0.05, "production_efficiency": 0.10,
        },
        "eu4r_parl_customs_union": {
            "trade_steering": 0.20, "caravan_power": 0.20, "development_cost": -0.05,
        },
        "eu4r_parl_standard_currency": {
            "global_trade_goods_size_modifier": 0.10, "global_tax_modifier": 0.05,
        },
        "eu4r_parl_maritime_mobilization": {
            "naval_forcelimit_modifier": 0.15, "heavy_ship_power": 0.10,
            "light_ship_power": 0.10, "sailors_recovery_speed": 0.25,
        },
        "eu4r_parl_artillery_corps": {
            "artillery_power": 0.10, "siege_ability": 0.10, "artillery_cost": -0.10,
        },
        "eu4r_parl_national_conscription": {
            "global_manpower_modifier": 0.15, "manpower_recovery_speed": 0.15, "reinforce_speed": 0.15,
        },
        "eu4r_parl_fortress_budget": {
            "fort_maintenance_modifier": -0.20, "defensiveness": 0.15, "garrison_size": 0.20,
        },
        "eu4r_parl_public_universities": {
            "technology_cost": -0.05, "idea_cost": -0.05, "global_institution_spread": 0.15,
        },
        "eu4r_parl_civic_toleration": {
            "tolerance_heretic": 2, "tolerance_heathen": 2, "global_unrest": -2,
        },
        "eu4r_parl_free_press": {
            "innovativeness_gain": 0.25, "monthly_splendor": 1, "prestige": 0.5,
        },
        "eu4r_parl_civic_infrastructure": {
            "development_cost": -0.10, "build_time": -0.15, "global_prosperity_growth": 0.25,
        },
    }
    issue_blocks = parse_issue_blocks(issue_text)
    check(len(issue_blocks) == 16, "parliament_issue_count_16", f"found={len(issue_blocks)}")
    check(set(issue_blocks) == set(expected_issues), "parliament_issue_ids_match",
          f"extra={sorted(set(issue_blocks)-set(expected_issues))} missing={sorted(set(expected_issues)-set(issue_blocks))}")
    vanilla_issue_ids: set[str] = set()
    vdir = GAME / "common" / "parliament_issues"
    if vdir.is_dir():
        for vf in vdir.glob("*.txt"):
            vanilla_issue_ids |= set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", read(vf)))
    check(not (set(expected_issues) & vanilla_issue_ids), "parliament_issue_no_vanilla_collision", "")
    for iid, expected in expected_issues.items():
        block = issue_blocks.get(iid, "")
        check(bool(block), "issue_present:" + iid, "")
        if not block:
            continue
        check("effect" in block and "modifier" in block and "chance" in block and "ai_will_do" in block,
              "issue_sections:" + iid, "")
        check(re.search(r"government\s*=\s*republic", block) is not None
              and re.search(r"add_republican_tradition\s*=\s*4", block) is not None,
              "issue_republic_tradition_4:" + iid, "")
        mods = parse_simple_modifier_values(block)
        for k, v in expected.items():
            check(k in mods and abs(float(mods[k]) - v) < 1e-9,
                  f"issue_modifier:{iid}:{k}", f"expected={v} got={mods.get(k)}")
        check(iid in loc and (iid + "_desc") in loc, "issue_loc:" + iid, "")
        if iid in loc and (iid + "_desc") in loc:
            check(bool(re.search(r"[\u4e00-\u9fff]", loc[iid])), "issue_loc_cn:" + iid, "")
            check(bool(re.search(r"[\u4e00-\u9fff]", loc[iid + "_desc"])), "issue_desc_cn:" + iid, "")

    # ------------------------------------------------------------------
    # 4. Parliament bribes
    # ------------------------------------------------------------------
    bribe_path = SRC / "common" / "parliament_bribes" / "00_parliament_bribes.txt"
    check(bribe_path.exists(), "parliament_bribes_file_exists", "")
    bribe_text = read(bribe_path) if bribe_path.exists() else ""
    check(brace_balanced(bribe_text), "parliament_bribes_braces_balanced", "")
    check("add_years_of_income" not in bribe_text, "bribes_no_unbounded_income", "")
    check("add_stability" not in bribe_text, "bribes_no_stability_hits", "")
    # all vanilla bribe ids preserved
    vanilla_bribe_ids: set[str] = set()
    vbdir = GAME / "common" / "parliament_bribes"
    vanilla_bribe_files = sorted(vbdir.glob("*.txt")) if vbdir.is_dir() else []
    for vf in vanilla_bribe_files:
        vanilla_bribe_ids |= set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", read(vf)))
    current_bribe_ids = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", bribe_text))
    check(current_bribe_ids == vanilla_bribe_ids, "bribes_preserve_all_vanilla_ids",
          f"missing={sorted(vanilla_bribe_ids-current_bribe_ids)} extra={sorted(current_bribe_ids-vanilla_bribe_ids)}")
    # stiffness caps
    caps = {
        "add_prestige": 5, "add_corruption": 0.25, "add_inflation": 0.25,
        "add_war_exhaustion": 0.5, "add_army_tradition": 5, "add_navy_tradition": 5,
        "add_republican_tradition": 5, "add_legitimacy": 5, "add_devotion": 5,
        "add_horde_unity": 5, "add_meritocracy": 5, "add_imperial_influence": 4,
        "add_mandate": 4, "add_mercantilism": 2, "change_government_reform_progress": 10,
        "add_local_autonomy": 8, "add_next_institution_embracement": 2,
        "adm_power_cost": 20, "dip_power_cost": 20, "mil_power_cost": 20,
    }
    cap_errors = []
    for key, cap in caps.items():
        for m in re.finditer(rf"\b{re.escape(key)}\s*=\s*(-?[0-9]+(?:\.[0-9]+)?)", bribe_text):
            if abs(float(m.group(1))) > cap + 1e-9:
                cap_errors.append(f"{key}={m.group(1)}")
    check(not cap_errors, "bribes_extreme_values_capped", "; ".join(sorted(set(cap_errors))[:10]))
    check("add_treasury" in bribe_text, "bribes_use_fixed_treasury_cost", "")
    # override stubs present for every vanilla bribe filename
    missing_stubs = [vf.name for vf in vanilla_bribe_files
                     if not (SRC / "common" / "parliament_bribes" / vf.name).exists()]
    check(not missing_stubs, "bribes_vanilla_stubs_present", str(missing_stubs))

    # ------------------------------------------------------------------
    # 5. Government reforms
    # ------------------------------------------------------------------
    rep_reform_path = SRC / "common" / "government_reforms" / "02_government_reforms_republics.txt"
    common_reform_path = SRC / "common" / "government_reforms" / "06_government_reforms_common.txt"
    check(rep_reform_path.exists(), "republic_reform_file_exists", "")
    check(common_reform_path.exists(), "common_reform_file_exists", "")
    rep_reform = read(rep_reform_path) if rep_reform_path.exists() else ""
    common_reform = read(common_reform_path) if common_reform_path.exists() else ""
    check(brace_balanced(rep_reform), "republic_reforms_braces_balanced", "")
    check(brace_balanced(common_reform), "common_reforms_braces_balanced", "")
    # top-level reform names preserved
    vanilla_rep = read(GAME / "common" / "government_reforms" / "02_government_reforms_republics.txt")
    vanilla_common = read(GAME / "common" / "government_reforms" / "06_government_reforms_common.txt")
    vrep_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", vanilla_rep))
    srep_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", rep_reform))
    check(vrep_names == srep_names, "republic_reforms_preserve_top_blocks",
          f"missing={sorted(vrep_names-srep_names)} extra={sorted(srep_names-vrep_names)}")
    vcommon_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", vanilla_common))
    scommon_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", common_reform))
    check(vcommon_names == scommon_names, "common_reforms_preserve_top_blocks",
          f"missing={sorted(vcommon_names-scommon_names)} extra={sorted(scommon_names-vcommon_names)}")
    base = top_block_lines(rep_reform, "republic_mechanic")
    check(re.search(r"(?m)^\s*max_absolutism\s*=\s*-15\s*$", base) is not None,
          "base_republic_max_absolutism_-15", "")
    check("max_absolutism = -40" not in rep_reform, "republic_reforms_no_-40", "")
    neg_vals = [float(x) for x in re.findall(r"(?m)^\s*max_absolutism\s*=\s*(-?[0-9.]+)", rep_reform)]
    check(bool(neg_vals) and min(neg_vals) >= -15, "republic_reforms_no_worse_than_-15", f"min={min(neg_vals) if neg_vals else None}")
    for reform, needed in {
        "administrative_divisions_reform": ["administrative_efficiency = 0.05", "governing_capacity_modifier = 0.10", "development_cost = -0.05"],
        "provincial_governments_reform": ["governing_capacity_modifier = 0.10", "development_cost = -0.05"],
        "union_of_states_reform": ["advisor_cost = -0.10"],
        "cultural_administration_reform": ["governing_capacity_modifier = 0.10"],
        "presidential_reform": ["administrative_efficiency = 0.05", "advisor_cost = -0.10"],
        "estate_council_reform": ["administrative_efficiency = 0.05", "advisor_cost = -0.10"],
        "attorney_general_reform": ["administrative_efficiency = 0.05", "advisor_cost = -0.10"],
        "legislative_assembly_reform": ["administrative_efficiency = 0.05", "governing_capacity_modifier = 0.10"],
        "national_constituent_reform": ["administrative_efficiency = 0.05", "governing_capacity_modifier = 0.10"],
        "two_chamber_reform": ["administrative_efficiency = 0.05", "governing_capacity_modifier = 0.10"],
        "broaden_executive_powers_reform": ["administrative_efficiency = 0.05"],
        "reinforce_republican_values_reform": ["administrative_efficiency = 0.05", "advisor_cost = -0.10"],
        "federal_senate_reform": ["administrative_efficiency = 0.05", "governing_capacity_modifier = 0.10"],
    }.items():
        block = top_block_lines(rep_reform, reform)
        for token in needed:
            check(token in block, f"reform_boost:{reform}:{token}", "")
    parl_reform = top_block_lines(common_reform, "parliamentary_reform")
    for token in ("administrative_efficiency = 0.05", "governing_capacity_modifier = 0.10", "advisor_cost = -0.10"):
        check(token in parl_reform, "parliamentary_reform_boost:" + token, "")
    check(re.search(r"(?m)^\s*max_absolutism\s*=\s*25\s*$",
                    top_block_lines(rep_reform, "strengthen_executive_powers_reform")) is not None,
          "strengthen_executive_powers_+25", "")
    check(re.search(r"(?m)^\s*max_absolutism\s*=\s*-5\s*$",
                    top_block_lines(rep_reform, "frequent_elections_reform")) is not None,
          "frequent_elections_softened_-5", "")
    check(re.search(r"(?m)^\s*max_absolutism\s*=\s*10\s*$",
                    top_block_lines(rep_reform, "consolidation_of_power_reform")) is not None,
          "consolidation_of_power_+10", "")
    script_path = TOOLS / "apply_republic_parliament_rework.py"
    check(script_path.exists(), "reproducible_script_exists", "")
    if script_path.exists():
        try:
            compile(script_path.read_text(encoding="utf-8"), str(script_path), "exec")
            check(True, "reproducible_script_compiles", "")
        except SyntaxError as exc:
            check(False, "reproducible_script_compiles", str(exc))

    # ------------------------------------------------------------------
    # 6. Pillar 4: no-parliament old-regime constitutional pressure
    # ------------------------------------------------------------------
    pressure_path = SRC / "common" / "triggered_modifiers" / "eu4r_parliament_pressure.txt"
    check(pressure_path.exists(), "parliament_pressure_file_exists", "")
    pressure_text = read(pressure_path) if pressure_path.exists() else ""
    check(brace_balanced(pressure_text), "parliament_pressure_braces_balanced", "")
    pressure_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", pressure_text))
    expected_pressure = {
        "eu4r_no_parl_reformation": {
            "effects": {"reform_progress_growth": -0.05, "global_institution_spread": -0.05},
            "trigger_tokens": [
                "has_parliament = no", "NOT = { government = republic }",
                "current_age = age_of_reformation",
                "NOT = { is_institution_enabled = enlightenment }",
            ],
        },
        "eu4r_no_parl_absolutism": {
            "effects": {
                "global_unrest": 1.5, "stability_cost_modifier": 0.20,
                "technology_cost": 0.05, "global_institution_spread": -0.15,
                "yearly_corruption": 0.05,
            },
            "trigger_tokens": [
                "has_parliament = no", "NOT = { government = republic }",
                "current_age = age_of_absolutism",
                "NOT = { is_institution_enabled = enlightenment }",
                "NOT = { capital_scope = { continent = europe } }",
                "is_institution_enabled = enlightenment",
                "NOT = { has_institution = enlightenment }",
                "NOT = { any_owned_province = { enlightenment = 100 } }",
            ],
        },
        "eu4r_no_parl_enlightenment_25": {
            "effects": {
                "global_unrest": 0.75, "stability_cost_modifier": 0.09,
                "technology_cost": 0.03, "idea_cost": 0.025,
                "global_institution_spread": -0.06, "yearly_corruption": 0.025,
                "all_estate_loyalty_equilibrium": -0.0125,
            },
            "trigger_tokens": [
                "has_parliament = no", "NOT = { government = republic }",
                "is_institution_enabled = enlightenment",
                "NOT = { capital_scope = { continent = europe } }",
                "NOT = { has_institution = enlightenment }",
                "any_owned_province = { enlightenment = 100 }",
            ],
        },
        "eu4r_no_parl_enlightenment_50": {
            "effects": {
                "global_unrest": 1.5, "stability_cost_modifier": 0.175,
                "technology_cost": 0.06, "idea_cost": 0.05,
                "global_institution_spread": -0.125, "yearly_corruption": 0.05,
                "all_estate_loyalty_equilibrium": -0.025,
            },
            "trigger_tokens": [
                "has_parliament = no", "NOT = { government = republic }",
                "is_institution_enabled = enlightenment",
                "NOT = { capital_scope = { continent = europe } }",
                "NOT = { has_institution = enlightenment }",
                "any_owned_province = { enlightenment = 100 }",
            ],
        },
        "eu4r_no_parl_enlightenment_75": {
            "effects": {
                "global_unrest": 2.25, "stability_cost_modifier": 0.26,
                "technology_cost": 0.09, "idea_cost": 0.075,
                "global_institution_spread": -0.19, "yearly_corruption": 0.075,
                "all_estate_loyalty_equilibrium": -0.0375,
            },
            "trigger_tokens": [
                "has_parliament = no", "NOT = { government = republic }",
                "is_institution_enabled = enlightenment",
                "NOT = { capital_scope = { continent = europe } }",
                "NOT = { has_institution = enlightenment }",
                "any_owned_province = { enlightenment = 100 }",
            ],
        },
        "eu4r_no_parl_enlightenment_full": {
            "effects": {
                "global_unrest": 3.0, "stability_cost_modifier": 0.35,
                "technology_cost": 0.12, "idea_cost": 0.10,
                "global_institution_spread": -0.25, "yearly_corruption": 0.10,
                "all_estate_loyalty_equilibrium": -0.05,
            },
            "trigger_tokens": [
                "has_parliament = no", "NOT = { government = republic }",
                "is_institution_enabled = enlightenment",
                "capital_scope = { continent = europe }",
                "has_institution = enlightenment",
            ],
        },
    }
    check(pressure_names == set(expected_pressure), "parliament_pressure_six_tiers",
          f"found={sorted(pressure_names)}")
    trigger_texts: dict[str, str] = {}
    for pid, spec in expected_pressure.items():
        block = top_block_lines(pressure_text, pid)
        check(bool(block), "pressure_tier_present:" + pid, "")
        if not block:
            continue
        potential = re.search(r"(?ms)^\tpotential\s*=\s*\{(.*?)^\t\}", block)
        trigger = re.search(r"(?ms)^\ttrigger\s*=\s*\{(.*?)^\t\}", block)
        pot_text = potential.group(1) if potential else ""
        trig_text = trigger.group(1) if trigger else ""
        trigger_texts[pid] = re.sub(r"\s+", " ", trig_text)
        for token in ("is_primitive = no", "NOT = { government = tribal }",
                      "NOT = { government = native }", "NOT = { government = republic }"):
            check(token in pot_text, f"pressure_potential:{pid}:{token}", "")
        check("NOT = { government = republic }" in trig_text,
              f"pressure_republic_exempt_trigger:{pid}", "")
        for token in spec["trigger_tokens"]:
            check(token in trig_text, f"pressure_trigger:{pid}:{token}", "")
        for key, value in spec["effects"].items():
            km = re.search(rf"(?m)^\s*{re.escape(key)}\s*=\s*(-?[0-9.]+)\s*$", block)
            ok = km is not None and abs(float(km.group(1)) - value) < 1e-9
            check(ok, f"pressure_effect:{pid}:{key}", f"expected={value} got={km.group(1) if km else None}")
        check(pid in loc and ("desc_" + pid) in loc, "pressure_loc:" + pid, "")

    reform = trigger_texts.get("eu4r_no_parl_reformation", "")
    absol = trigger_texts.get("eu4r_no_parl_absolutism", "")
    t25 = trigger_texts.get("eu4r_no_parl_enlightenment_25", "")
    t50 = trigger_texts.get("eu4r_no_parl_enlightenment_50", "")
    t75 = trigger_texts.get("eu4r_no_parl_enlightenment_75", "")
    tfull = trigger_texts.get("eu4r_no_parl_enlightenment_full", "")
    # age tiers exclude global enlightenment; the four modern tiers require it
    check("NOT = { is_institution_enabled = enlightenment }" in reform
          and "NOT = { is_institution_enabled = enlightenment }" in absol
          and all("is_institution_enabled = enlightenment" in t for t in (t25, t50, t75, tfull)),
          "pressure_tiers_global_enlightenment_exclusive", "")
    # Europe enters full immediately; scaled tiers are non-European and lock to their ratio band
    check("capital_scope = { continent = europe }" in tfull
          and all("NOT = { capital_scope = { continent = europe } }" in t for t in (t25, t50, t75)),
          "pressure_europe_full_non_europe_scaled", "")
    check("check_variable = { which = eu4r_enlightenment_dev_ratio value = 0.25 }" in t50
          and "NOT = { check_variable = { which = eu4r_enlightenment_dev_ratio value = 0.25 } }" in t25,
          "pressure_ratio_25_band", "")
    check("check_variable = { which = eu4r_enlightenment_dev_ratio value = 0.50 }" in t75
          and "NOT = { check_variable = { which = eu4r_enlightenment_dev_ratio value = 0.50 } }" in t50,
          "pressure_ratio_50_band", "")
    check("check_variable = { which = eu4r_enlightenment_dev_ratio value = 0.75 }" in tfull
          and "NOT = { check_variable = { which = eu4r_enlightenment_dev_ratio value = 0.75 } }" in t75,
          "pressure_ratio_75_band", "")
    check("has_institution = enlightenment" in tfull, "pressure_acceptance_full", "")
    # absolutism continuity for non-Europe after global enlightenment but before local arrival
    check("NOT = { any_owned_province = { enlightenment = 100 } }" in absol
          and "NOT = { has_institution = enlightenment }" in absol
          and "is_institution_enabled = enlightenment" in absol,
          "pressure_non_europe_pre_arrival_absolutism", "")
    check("age_of_reformation" in reform and "age_of_absolutism" in absol,
          "pressure_age_tiers_progressive", "")
    for pid, cn_name in (
        ("eu4r_no_parl_reformation", "旧制初显僵化"),
        ("eu4r_no_parl_absolutism", "专制体制僵化"),
        ("eu4r_no_parl_enlightenment_25", "旧制启蒙初现"),
        ("eu4r_no_parl_enlightenment_50", "旧制启蒙渐深"),
        ("eu4r_no_parl_enlightenment_75", "旧制启蒙逼近"),
        ("eu4r_no_parl_enlightenment_full", "旧制度宪政危机"),
    ):
        check(loc.get(pid) == cn_name, "pressure_loc_name:" + pid, f"got={loc.get(pid)!r}")
        dval = loc.get("desc_" + pid, "")
        check(bool(re.search(r"[\u4e00-\u9fff]", dval)), "pressure_loc_desc_cn:" + pid, "")
        check("共和制" in dval and "议会" in dval, "pressure_loc_desc_exempt_hint:" + pid, "")

    # scripted effect + yearly pulse hook
    effect_path = SRC / "common" / "scripted_effects" / "eu4r_parliament_effects.txt"
    check(effect_path.exists(), "parliament_effect_file_exists", "")
    effect_text = read(effect_path) if effect_path.exists() else ""
    check(brace_balanced(effect_text), "parliament_effect_braces_balanced", "")
    calc = top_block_lines(effect_text, "eu4r_calc_enlightenment_dev_ratio")
    check(bool(calc), "enlightenment_ratio_effect_defined", "")
    for token in ("eu4r_enlightenment_dev_ratio", "every_owned_province", "enlightenment = 100",
                  "export_to_variable", "value = development", "who = ROOT",
                  "eu4r_enlightenment_dev",
                  "change_variable", "total_development", "divide_variable",
                  "has_institution = enlightenment", "NOT = { capital_scope = { continent = europe } }",
                  "has_parliament = no", "NOT = { government = republic }"):
        check(token in calc, "enlightenment_ratio_effect_token:" + token, "")
    on_text = read(SRC / "common" / "on_actions" / "eu4r_on_actions.txt")
    check(re.search(r"on_yearly_pulse\s*=\s*\{[^}]*eu4r_calc_enlightenment_dev_ratio\s*=\s*yes", on_text, re.S) is not None,
          "enlightenment_ratio_yearly_pulse_hook", "")

    # ------------------------------------------------------------------
    # 6b. Flavor expansion: 15 election + 15 parliament + 10 republic events
    # ------------------------------------------------------------------
    flavor_specs = [
        ("eu4r_election_flavor.txt", "eu4r_elec", 15, "government = republic", "eu4r_cd_elec"),
        ("eu4r_parliament_flavor.txt", "eu4r_parl_ev", 15, "has_parliament = yes", "eu4r_cd_parl"),
        ("eu4r_republic_flavor.txt", "eu4r_rep_ev", 10, "government = republic", "eu4r_cd_rep_ev"),
    ]
    flavor_event_total = 0
    flavor_positive_stability_events = 0
    flavor_positive_stability_options = 0
    cooldown_flags: list[str] = []
    used_flavor_mods: set[str] = set()
    for fname, ns, count, gate, cd_prefix in flavor_specs:
        path = SRC / "events" / fname
        check(path.exists(), "flavor_event_file_exists:" + fname, "")
        text = read(path) if path.exists() else ""
        check(brace_balanced(text), "flavor_event_braces_balanced:" + fname, "")
        check(re.search(rf"(?m)^namespace\s*=\s*{ns}\s*$", text) is not None,
              "flavor_namespace:" + ns, "")
        check("add_years_of_income" not in text, "flavor_no_unbounded_income:" + fname, "")
        found_ids = []
        for n in range(1, count + 1):
            ev_id = f"{ns}.{n}"
            found_ids.append(ev_id)
            block = find_event_block(text, ev_id)
            check(bool(block), "flavor_event_present:" + ev_id, "")
            if not block:
                continue
            flavor_event_total += 1
            cd_flag = f"{cd_prefix}_{n}"
            cooldown_flags.append(cd_flag)
            tm = re.search(rf"(?m)^\s*title\s*=\s*([A-Za-z0-9_.\-]+)", block)
            dm = re.search(rf"(?m)^\s*desc\s*=\s*([A-Za-z0-9_.\-]+)", block)
            check(tm is not None and tm.group(1) in loc, "flavor_title_loc:" + ev_id, "")
            check(dm is not None and dm.group(1) in loc, "flavor_desc_loc:" + ev_id, "")
            if tm and tm.group(1) in loc:
                tval = loc[tm.group(1)]
                check(len(re.findall(r"[\u4e00-\u9fff]", tval)) <= 24, "flavor_title_len:" + ev_id, "")
            if dm and dm.group(1) in loc:
                dval = loc[dm.group(1)]
                dlen = len(re.findall(r"[\u4e00-\u9fff]", dval))
                check(80 <= dlen <= 180, "flavor_desc_len_80_180:" + ev_id, f"len={dlen}")
            pm = re.search(r'(?m)^\s*picture\s*=\s*"?([A-Za-z0-9_]+)"?', block)
            check(pm is not None and (not game_pics or pm.group(1) in game_pics),
                  "flavor_picture:" + ev_id, "")
            check(gate in block, "flavor_gate:" + ev_id, "")
            check(f"NOT = {{ has_country_flag = {cd_flag} }}" in block,
                  "flavor_cooldown_not_has_flag:" + ev_id, "")
            check(f"had_country_flag = {{ flag = {cd_flag} days = 10950 }}" in block,
                  "flavor_cooldown_elapsed:" + ev_id, "")
            check("immediate = {" in block and f"clr_country_flag = {cd_flag}" in block
                  and f"set_country_flag = {cd_flag}" in block,
                  "flavor_cooldown_immediate:" + ev_id, "")
            check("mean_time_to_happen" in block, "flavor_mtth:" + ev_id, "")
            opts = block_options(block)
            check(len(opts) == 3, "flavor_three_options:" + ev_id, f"options={len(opts)}")
            event_pos_stability = 0
            for opt in opts:
                nm = block_name(opt)
                check(bool(nm) and nm in loc, "flavor_option_loc:" + ev_id + ":" + nm, "")
                if nm in loc:
                    check(len(re.findall(r"[\u4e00-\u9fff]", loc[nm])) <= 32,
                          "flavor_option_len:" + ev_id + ":" + nm, "")
                check(re.search(r"(?m)^\t\tai_chance\s*=\s*\{", opt) is not None,
                      "flavor_option_ai:" + ev_id + ":" + nm, "")
                check(not re.search(r"ai_chance\s*=\s*\{\s*factor\s*=\s*0\s*\}", opt),
                      "flavor_option_not_dead:" + ev_id + ":" + nm, "")
                check(f"set_country_flag = {cd_flag}" not in opt,
                      "flavor_cooldown_set_not_in_option:" + ev_id, "")
                if re.search(r"add_stability\s*=\s*[1-9]", opt):
                    event_pos_stability += 1
                    flavor_positive_stability_options += 1
                    check("NOT = { stability = 3 }" in opt,
                          "flavor_stability_guard:" + ev_id, "")
                    check(re.search(r"add_stability\s*=\s*[2-9]", opt) is None,
                          "flavor_stability_value_gt_1:" + ev_id, "")
                for m in re.finditer(r"name\s*=\s*(eu4r_ev_[A-Za-z0-9_]+)", opt):
                    used_flavor_mods.add(m.group(1))
            if event_pos_stability:
                flavor_positive_stability_events += 1
            check(event_pos_stability < len(opts), "flavor_not_all_options_positive_stability:" + ev_id, "")
        extra_ids = set(re.findall(rf"(?m)^\s*id\s*=\s*({re.escape(ns)}\.\d+)\s*$", text)) - set(found_ids)
        check(not extra_ids, "flavor_no_extra_event_ids:" + ns, str(sorted(extra_ids)))
    check(flavor_event_total == 40, "flavor_total_40_events", f"found={flavor_event_total}")
    check(flavor_positive_stability_events <= 12,
          "flavor_positive_stability_event_budget", f"events={flavor_positive_stability_events}")
    check(flavor_positive_stability_options <= 12,
          "flavor_positive_stability_option_budget", f"options={flavor_positive_stability_options}")
    check(len(set(cooldown_flags)) == 40, "flavor_cooldown_flags_unique", "")

    flavor_mod_path = SRC / "common" / "event_modifiers" / "eu4r_parliament_flavor_modifiers.txt"
    check(flavor_mod_path.exists(), "flavor_modifier_file_exists", "")
    flavor_mod_text = read(flavor_mod_path) if flavor_mod_path.exists() else ""
    check(brace_balanced(flavor_mod_text), "flavor_modifiers_braces_balanced", "")
    flavor_mod_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", flavor_mod_text))
    check(len(flavor_mod_names) == 31, "flavor_modifier_count_31", f"found={len(flavor_mod_names)}")
    check(flavor_mod_names == used_flavor_mods, "flavor_modifiers_all_referenced",
          f"unused={sorted(flavor_mod_names-used_flavor_mods)} undefined={sorted(used_flavor_mods-flavor_mod_names)}")
    for mname in sorted(flavor_mod_names):
        check(mname in loc and (mname + "_desc") in loc, "flavor_modifier_loc:" + mname, "")
    check("add_years_of_income" not in flavor_mod_text, "flavor_modifiers_no_income", "")

    # ------------------------------------------------------------------
    # 7. Summary
    # ------------------------------------------------------------------
    passed = not errors
    report = {
        "passed": passed,
        "error_count": len(errors),
        "check_count": len(checks),
        "failed_checks": [c["check"] for c in checks if not c["ok"]],
        "errors": errors,
        "summary": {
            "elections_events": ["700", "701"],
            "republic_events": event_ids,
            "republic_modifiers": len(expected_mods),
            "parliament_issues": len(issue_blocks),
            "bribe_entries": len(current_bribe_ids),
            "reforms_boosted": len({
                "administrative_divisions_reform", "provincial_governments_reform",
                "union_of_states_reform", "cultural_administration_reform",
                "presidential_reform", "estate_council_reform", "attorney_general_reform",
                "legislative_assembly_reform", "national_constituent_reform", "two_chamber_reform",
                "broaden_executive_powers_reform", "reinforce_republican_values_reform",
                "federal_senate_reform", "parliamentary_reform",
            }),
            "triggered_modifiers": len(pressure_names),
            "flavor_events": flavor_event_total,
            "flavor_modifiers": len(flavor_mod_names),
            "new_loc_keys": len(new_loc_keys),
        },
    }
    out = ROOT / "verification" / "republic_parliament_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== Republic & Parliament verification ===")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"checks={len(checks)} errors={len(errors)}")
    if errors:
        for e in errors[:80]:
            print("  -", e)
        return 1
    print("\nPASSED: all Republic & Parliament acceptance checks satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
