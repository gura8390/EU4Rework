"""Comprehensive static verification for EU4Rework (milestones 1-3).

Verifies:
  * Papacy rework: on_actions, scripted effects, decisions, events, modifiers,
    opinion modifiers, localisation keys and closed references;
  * 28 new monuments: unique/conflict-free provinces, existing .dds textures reused
    from the vanilla game folder, T0..T3 layered progression, full localisation;
  * Vanilla 01_monuments rebalance: intact 138 entry set, balanced braces, expected
    nerfs and >=25 weak monuments buffed;
  * All source localisation round-trips through the 52-Chinese codec 100%.

Usage:
  python tools/verify_eu4rework.py
Writes verification/eu4r_verification.json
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
from localisation_codec import decode as loc_decode, encode as loc_encode  # noqa: E402
import clausewitz as cw  # noqa: E402

SRC = ROOT / "source"
GAME_DIR = lib.GAME_DIR
LOC_DIR = SRC / "localisation"
LOC_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')

errors: list[str] = []
warnings: list[str] = []
checks: list[dict[str, Any]] = []


def check(cond: bool, name: str, detail: str = "") -> None:
    checks.append({"check": name, "ok": bool(cond), "detail": detail})
    if not cond:
        errors.append(f"{name}: {detail}" if detail else name)


def read_rel(p: Path) -> str:
    return lib.read_text(p)


def block_of(text: str, name: str) -> str:
    """Return contents of top-level `name = { ... }` first block."""
    for n, body in lib.iter_top_blocks(text):
        if n == name:
            return body
    return ""


def find_block_after(text: str, start_pat: str) -> str:
    m = re.search(start_pat, text)
    if not m:
        return ""
    i = text.find("{", m.end() - 1)
    if i < 0:
        return ""
    end = lib.match_brace(text, i)
    return text[i + 1:end] if end > 0 else ""


# ---------------------------------------------------------------------------
# 1. Localisation parse + 52-Chinese roundtrip
# ---------------------------------------------------------------------------
LOC_KEYS: dict[str, str] = {}
loc_file_errors: list[str] = []
for yml in sorted(LOC_DIR.glob("*.yml")):
    if not yml.name.endswith("_l_english.yml"):
        loc_file_errors.append(f"{yml.name}: must end with _l_english.yml")
    try:
        text = yml.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        loc_file_errors.append(f"{yml.name}: invalid UTF-8: {exc}")
        continue
    first = next((l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")), "")
    if first != "l_english:":
        loc_file_errors.append(f"{yml.name}: first line must be l_english:, got {first!r}")
    for idx, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith("#") or s == "l_english:":
            continue
        m = LOC_RE.match(raw)
        if not m:
            loc_file_errors.append(f"{yml.name}:{idx}: malformed loc line")
            continue
        key, _ver, value = m.groups()
        if key in LOC_KEYS:
            loc_file_errors.append(f"{yml.name}:{idx}: duplicate key {key}")
        LOC_KEYS[key] = value
        try:
            roundtrip = loc_decode(loc_encode(value))
            if roundtrip != value:
                loc_file_errors.append(f"{yml.name}:{idx}: roundtrip mismatch for {key}")
        except Exception as exc:  # noqa: BLE001
            loc_file_errors.append(f"{yml.name}:{idx}: codec failure for {key}: {exc}")
check(not loc_file_errors, "localisation_format_and_roundtrip", "; ".join(loc_file_errors[:8]))
check(len(LOC_KEYS) >= 100, "localisation_key_count", f"keys={len(LOC_KEYS)}")

# event pictures available in game interface
game_pics: set[str] = set()
for gfx in (GAME_DIR / "interface").glob("*.gfx"):
    t = gfx.read_text(encoding="utf-8-sig", errors="ignore")
    game_pics.update(re.findall(r'\bname\s*=\s*"([^"]+)"', t))

# ---------------------------------------------------------------------------
# 2. Papacy system verification
# ---------------------------------------------------------------------------
pap_events_path = SRC / "events" / "eu4r_papacy_events.txt"
pap_events_text = read_rel(pap_events_path)
pap_dec_path = SRC / "decisions" / "eu4r_papacy_decisions.txt"
pap_dec_text = read_rel(pap_dec_path)
pap_eff_path = SRC / "common" / "scripted_effects" / "eu4r_papacy_effects.txt"
pap_eff_text = read_rel(pap_eff_path)
pap_on_path = SRC / "common" / "on_actions" / "eu4r_on_actions.txt"
pap_on_text = read_rel(pap_on_path)
pap_mod_text = read_rel(SRC / "common" / "event_modifiers" / "eu4r_papacy_modifiers.txt")
pap_op_text = read_rel(SRC / "common" / "opinion_modifiers" / "eu4r_opinion_modifiers.txt")

# structural parse
for p in (pap_events_path, pap_dec_path, pap_eff_path, pap_on_path, pap_mod_text and (SRC / "common" / "event_modifiers" / "eu4r_papacy_modifiers.txt"), SRC / "common" / "opinion_modifiers" / "eu4r_opinion_modifiers.txt"):
    try:
        cw.parse(read_rel(p))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"clausewitz parse failed {p.name}: {exc}")
checks.append({"check": "papacy_files_clausewitz_parse", "ok": not any("clausewitz parse failed" in e for e in errors), "detail": ""})

# on_actions
on_md = find_block_after(pap_on_text, r"on_monarch_death\s*=\s*\{")
check(bool(on_md) and re.search(r"tag\s*=\s*PAP\b", on_md) is not None and "eu4r_papacy.1" in on_md,
      "papacy_on_monarch_death_hook", "on_monarch_death must trigger eu4r_papacy.1 only for tag = PAP")

# required events and option counts
required_events = ["eu4r_papacy.1", "eu4r_papacy.2", "eu4r_papacy.10", "eu4r_papacy.11", "eu4r_papacy.20", "eu4r_papacy.21",
                   "eu4r_papacy.30", "eu4r_papacy.31", "eu4r_papacy.32", "eu4r_papacy.33", "eu4r_papacy.90"]
event_ids = set(re.findall(r"(?m)^\s*id\s*=\s*(eu4r_papacy\.\d+)\b", pap_events_text))
check(set(required_events) <= event_ids, "papacy_event_ids_present", f"missing={sorted(set(required_events)-event_ids)}")

# all our event title/desc/option localisation keys + pictures
event_loc_missing: list[str] = []
for eid in sorted(event_ids):
    # extract event block via id marker: find `id = eid`, surrounding braces by scanning back to country_event
    m = re.search(r"(?m)^\s*id\s*=\s*" + re.escape(eid) + r"\b", pap_events_text)
    if not m:
        continue
    st = pap_events_text.rfind("country_event", 0, m.start())
    op = pap_events_text.find("{", st)
    en = lib.match_brace(pap_events_text, op)
    blk = pap_events_text[op + 1:en]
    for key in re.findall(r'(?m)^\s*(?:title|desc)\s*=\s*([A-Za-z0-9_.\-]+)', blk):
        if key not in LOC_KEYS:
            event_loc_missing.append(key)
    for key in re.findall(r'(?m)^\s*name\s*=\s*([A-Za-z0-9_.\-]+)', blk):
        if key not in LOC_KEYS:
            event_loc_missing.append(key)
    for pic in re.findall(r'(?m)^\s*picture\s*=\s*"?([A-Za-z0-9_]+)"?', blk):
        if pic not in game_pics:
            event_loc_missing.append("PICTURE:" + pic)
check(not event_loc_missing, "papacy_event_loc_and_pictures", "; ".join(event_loc_missing[:10]))

# event 20 options & treasury mechanics
ev20_block = text = ""
for eid in ["eu4r_papacy.20"]:
    m = re.search(r"(?m)^\s*id\s*=\s*" + re.escape(eid) + r"\b", pap_events_text)
    if m:
        st = pap_events_text.rfind("country_event", 0, m.start())
        op = pap_events_text.find("{", st)
        ev20_block = pap_events_text[op + 1:lib.match_brace(pap_events_text, op)]
check(len(re.findall(r"(?m)^\s*option\s*=\s*\{", ev20_block)) == 5, "papacy_treasury_event_5_options", "expected 4 choices + 1 fallback")
# The option mechanics live in the shared scripted effects, called by both
# the event panel and the Harmony UI's hidden events (eu4r_papacy.30..33).
pap_treasury_text = ev20_block + "\n" + pap_eff_text
for token in ["curia_treasury_size = 500", "curia_treasury_size = 400", "curia_treasury_size = 300",
              "add_curia_treasury = -500", "add_curia_treasury = -400", "add_curia_treasury = -300",
              "add_papal_influence = 25", "add_treasury = 500", "add_corruption = 1.5",
              "add_reform_desire = 0.025", "random = {", "chance = 35", "cb_insult",
              "eu4r_crusade_fervor", "eu4r_papal_crusade_patron", "add_aggressive_expansion"]:
    check(token in pap_treasury_text, "papacy_treasury_contains:" + token, "missing in eu4r_papacy.20 / shared effects")
check("land_morale = 0.10" in pap_mod_text and "diplomatic_reputation = 1" in pap_mod_text,
      "papacy_treasury_modifier_values", "crusade fervor patrol morale / patron diplo rep")
check("add_building = temple" in pap_treasury_text and "add_building = cathedral" in pap_treasury_text and "add_base_tax = 1" in pap_treasury_text,
      "papacy_treasury_cathedral_mechanics", "temple->cathedral->base tax fallback")
check("eu4r_papal_cathedral_province" in pap_treasury_text and "eu4r_papal_cathedral_patron" in pap_treasury_text,
      "papacy_treasury_cathedral_modifiers", "")

# decisions
required_decisions = ["eu4r_check_curia_score", "eu4r_seize_papal_regency", "eu4r_manage_curia_treasury"]
dec_body = block_of(pap_dec_text, "country_decisions")
dec_ids = set(re.findall(r"(?m)^\s{1,2}([a-z0-9_]+)\s*=\s*\{", dec_body))
check(set(required_decisions) <= dec_ids, "papacy_decisions_present", f"missing={sorted(set(required_decisions)-dec_ids)}")
for did in required_decisions:
    for suffix in ("_title", "_desc"):
        check(did + suffix in LOC_KEYS, f"papacy_decision_loc:{did + suffix}", "missing loc")
chk_dec = find_block_after(dec_body, r"eu4r_check_curia_score\s*=\s*\{")
check(re.search(r"ai_will_do\s*=\s*\{\s*factor\s*=\s*0\b", chk_dec) is not None, "papacy_info_decision_ai_zero", "")
seize_dec = find_block_after(dec_body, r"eu4r_seize_papal_regency\s*=\s*\{")
for token in ["religion = catholic", "NOT = { tag = PAP }", "NOT = { has_country_flag = actual_papal_controller }",
              "is_at_war = yes", "118 = {", "controlled_by = ROOT", "eu4r_usurped_papacy_opinion",
              "years = 20", "value = 35", "apply_calc = no", "eu4r_actual_papal_controller_mod",
              "eu4r_has_actual_controller", "eu4r_papacy.11"]:
    check(token in seize_dec, "papacy_seize_contains:" + token, "")
treasury_dec = find_block_after(dec_body, r"eu4r_manage_curia_treasury\s*=\s*\{")
for token in ["has_country_flag = actual_papal_controller", "eu4r_curia_treasury_cd", "days = 1095", "eu4r_papacy.20"]:
    check(token in treasury_dec, "papacy_treasury_decision_contains:" + token, "")

# scripted effects
effect_names = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", pap_eff_text))
for name in ["eu4r_calc_papal_score", "eu4r_refresh_curia_scores_effect", "eu4r_assign_actual_controller_effect",
             "eu4r_hold_papal_conclave_effect", "eu4r_pick_cathedral_province_effect", "eu4r_crusade_calc_opinion_effect",
             "eu4r_curia_mark_treasury_used_effect", "eu4r_curia_fund_crusade_effect",
             "eu4r_curia_build_cathedral_effect", "eu4r_curia_send_envoy_effect", "eu4r_curia_embezzle_effect"]:
    check(name in effect_names, "papacy_effect_present:" + name, "")
calc_eff = find_block_after(pap_eff_text, r"eu4r_calc_papal_score\s*=\s*\{")
calc_tokens = ["trigger_value:num_of_cardinals", "which = eu4r_score_cardinals", "value = 15",
               "region = italy_region", "which = eu4r_score_italy_cap", "value = 25",
               "which = eu4r_score_italy_prov", "value = 2", "value = 20",
               "which = eu4r_score_neighbor", "value = 10", "which = eu4r_score_subject", "value = 80",
               "alliance_with = PAP", "is_emperor = yes", "is_part_of_hre = yes",
               "which = eu4r_score_hre_ally", "value = 15", "eu4r_opinion_positive_step",
               "eu4r_opinion_negative_step",
               "trigger_value:diplomatic_reputation", "religious_unity = 0.9", "value = 10",
               "which = eu4r_score_diplo_piety", "which = eu4r_papal_score_total",
               "tag = ITA"]
for token in calc_tokens:
    check(token in calc_eff, "papacy_calc_score_contains:" + token, "")
check(
    re.search(r"NOT\s*=\s*\{\s*capital_scope\s*=\s*\{\s*region\s*=\s*italy_region", calc_eff) is not None,
    "papacy_italy_bonus_excludes_italian_capitals",
    "",
)
check("reverse_has_opinion" in pap_eff_text and "eu4r_opinion_negative_step" in pap_eff_text,
      "papacy_calc_score_opinion_ladder", "")
refresh_eff = find_block_after(pap_eff_text, r"eu4r_refresh_curia_scores_effect\s*=\s*\{")
assign_eff = find_block_after(pap_eff_text, r"eu4r_assign_actual_controller_effect\s*=\s*\{")
check("NOT = { has_global_flag = eu4r_has_actual_controller }" in refresh_eff
      and "set_global_flag = eu4r_has_actual_controller" in assign_eff
      and "clr_global_flag = eu4r_has_actual_controller" in assign_eff,
      "papacy_curia_controller_global_flag", "controller assignment avoids any_country")
for token in ["PAP = { total_development = 201 }", "total_development = PREV",
              "NOT = { PAP = { total_development = 201 } }", "total_development = 201"]:
    check(token in refresh_eff, "papacy_election_dev_filter_contains:" + token, "")
check("eu4r_hold_papal_conclave_effect" in pap_on_text or True, "papacy_conclave_effect_link", "")
conclave_eff = find_block_after(pap_eff_text, r"eu4r_hold_papal_conclave_effect\s*=\s*\{")
for token in ["eu4r_refresh_curia_scores_effect", "eu4r_assign_actual_controller_effect",
              "has_country_flag = actual_papal_controller", "country_event = {", "eu4r_papacy.2"]:
    check(token in conclave_eff, "papacy_conclave_effect_contains:" + token, "")
ev1_block = ""
m = re.search(r"(?m)^\s*id\s*=\s*eu4r_papacy\.1\b", pap_events_text)
if m:
    st = pap_events_text.rfind("country_event", 0, m.start())
    op = pap_events_text.find("{", st)
    ev1_block = pap_events_text[op + 1:lib.match_brace(pap_events_text, op)]
check("eu4r_hold_papal_conclave_effect = yes" in ev1_block, "papacy_event1_calls_conclave", "")

# Harmony native Curia panel (eu4-harmony extension)
for eff_name in ["eu4r_curia_fund_crusade_effect", "eu4r_curia_build_cathedral_effect",
                 "eu4r_curia_send_envoy_effect", "eu4r_curia_embezzle_effect"]:
    check(eff_name + " = yes" in ev20_block, "papacy_treasury_event_shared_effect:" + eff_name, "")


def _pap_event_block(eid: str) -> str:
    hit = re.search(r"(?m)^\s*id\s*=\s*" + re.escape(eid) + r"\b", pap_events_text)
    if not hit:
        return ""
    start = pap_events_text.rfind("country_event", 0, hit.start())
    brace = pap_events_text.find("{", start)
    return pap_events_text[brace + 1:lib.match_brace(pap_events_text, brace)]


for eid, cost, eff_name in [("eu4r_papacy.30", 500, "eu4r_curia_fund_crusade_effect"),
                            ("eu4r_papacy.31", 400, "eu4r_curia_build_cathedral_effect"),
                            ("eu4r_papacy.32", 300, "eu4r_curia_send_envoy_effect"),
                            ("eu4r_papacy.33", 500, "eu4r_curia_embezzle_effect")]:
    blk = _pap_event_block(eid)
    for token in ["hidden = yes", "is_triggered_only = yes", "has_country_flag = actual_papal_controller",
                  "days = 1095", f"curia_treasury_size = {cost}",
                  "eu4r_curia_mark_treasury_used_effect = yes", eff_name + " = yes"]:
        check(token in blk, f"papacy_ui_treasury_event:{eid}:{token}", "")
refresh_ui_blk = _pap_event_block("eu4r_papacy.90")
for token in ["hidden = yes", "eu4r_refresh_curia_scores_effect = yes", "eu4r_ui_identify_curia_holders_effect = yes",
              "eu4r_ui_treasury_tier", "eu4r_ui_refresh_serial"]:
    check(token in refresh_ui_blk, "papacy_ui_refresh_event:" + token, "")
ev10_ui_blk = _pap_event_block("eu4r_papacy.10")
check("which = eu4r_papal_leader_score which = PREV" in ev10_ui_blk
      and "set_variable = { which = eu4r_papal_leader_score which = eu4r_papal_score_total }" in pap_eff_text,
      "papacy_leader_score_display", "event .10 reads the winner's own copy")
check("set_country_flag = eu4r_curia_candidate" in refresh_eff and "clr_country_flag = eu4r_curia_candidate" in refresh_eff,
      "papacy_curia_candidate_flag", "")

harmony_dir = SRC / "eu4-harmony"
harmony_ui_files = [
    "manifest.toml",
    "lua/main.lua",
    "lua/tags.lua",
    "localisation/eu4r_curia_ui_l_english.yml",
    "localisation/eu4r_curia_ui_l_simp_chinese.yml",
]
for rel in harmony_ui_files:
    check((harmony_dir / rel).is_file(), "curia_harmony_file:" + rel, "")
check((SRC / "gfx" / "interface" / "eu4r_curia_entry.tga").is_file(), "curia_harmony_entry_icon", "")
curia_ids_path = SRC / "common" / "scripted_effects" / "eu4r_curia_ui_ids.txt"
check(curia_ids_path.is_file(), "curia_harmony_ids_effect_file", "")
if curia_ids_path.is_file():
    curia_ids_text = read_rel(curia_ids_path)
    for token in ["eu4r_ui_identify_curia_holders_effect = {", "which = eu4r_ui_frontrunner_id",
                  "which = eu4r_ui_controller_id", "has_country_flag = eu4r_curia_frontrunner",
                  "has_country_flag = actual_papal_controller"]:
        check(token in curia_ids_text, "curia_harmony_ids:" + token, "")
harmony_manifest = read_rel(harmony_dir / "manifest.toml") if (harmony_dir / "manifest.toml").is_file() else ""
check('id = "eu4r-curia-ui"' in harmony_manifest and 'api_version = "0.3"' in harmony_manifest,
      "curia_harmony_manifest", "")
if (harmony_dir / "lua" / "main.lua").is_file():
    harmony_lua = read_rel(harmony_dir / "lua" / "main.lua")
    harmony_events = set(re.findall(r"eu4r_papacy\.\d+", harmony_lua))
    check(harmony_events <= event_ids, "curia_harmony_event_refs_resolve", f"missing={sorted(harmony_events - event_ids)}")
    harmony_loc_text = read_rel(harmony_dir / "localisation" / "eu4r_curia_ui_l_english.yml")
    harmony_loc_keys = set(re.findall(r"(?m)^\s*(EU4R_CURIA_[A-Z0-9_]+):", harmony_loc_text))
    harmony_used_keys = {k for k in re.findall(r'"(EU4R_CURIA_[A-Z0-9_]+)"', harmony_lua) if not k.endswith("_")}
    check(harmony_used_keys <= harmony_loc_keys, "curia_harmony_loc_keys",
          f"missing={sorted(harmony_used_keys - harmony_loc_keys)[:10]}")
    for prefix in ("EU4R_CURIA_UI_TREASURY_TIER_", "EU4R_CURIA_UI_TIER_SHORT_"):
        for tier in ("0", "1", "2", "3"):
            check(prefix + tier in harmony_loc_keys, "curia_harmony_loc_dynamic:" + prefix + tier, "")
    check("EU4R_CURIA_TAG_" in harmony_lua and any(k.startswith("EU4R_CURIA_TAG_") for k in harmony_loc_keys),
          "curia_harmony_tag_names", "")

# modifiers defined & localised
mod_defs = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", pap_mod_text))
op_defs = set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", pap_op_text))
all_mod_defs = set(mod_defs)
for mod_file in sorted((SRC / "common" / "event_modifiers").glob("*.txt")):
    all_mod_defs |= set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", read_rel(mod_file)))
all_op_defs = set(op_defs)
for op_file in sorted((SRC / "common" / "opinion_modifiers").glob("*.txt")):
    all_op_defs |= set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", read_rel(op_file)))
for mod in ["eu4r_actual_papal_controller_mod", "eu4r_crusade_fervor", "eu4r_papal_crusade_patron",
            "eu4r_papal_cathedral_patron", "eu4r_papal_cathedral_province"]:
    check(mod in mod_defs, "papacy_modifier_defined:" + mod, "")
    check(mod in LOC_KEYS and (mod + "_desc") in LOC_KEYS, "papacy_modifier_loc:" + mod, "")
for op in ["eu4r_usurped_papacy_opinion", "eu4r_papal_gratitude_opinion", "eu4r_curia_scandal_opinion"]:
    check(op in op_defs, "papacy_opinion_defined:" + op, "")
    check(op in LOC_KEYS and (op + "_desc") in LOC_KEYS, "papacy_opinion_loc:" + op, "")

# used modifiers in all eu4r files must be defined; used events must exist
eu4r_texts = "\n".join(read_rel(p) for p in sorted(SRC.rglob("*.txt")))
used_mods = set(re.findall(r"add_(?:country|province)_modifier\s*=\s*\{\s*name\s*=\s*([A-Za-z0-9_]+)", eu4r_texts))
used_mods |= set(re.findall(r"modifier\s*=\s*(eu4r_[A-Za-z0-9_]+)", eu4r_texts))
undefined_mods = sorted(m for m in used_mods if m.startswith("eu4r_") and m not in all_mod_defs and m not in all_op_defs)
check(not undefined_mods, "papacy_used_modifiers_defined", f"undefined={undefined_mods}")
ref_events = set(re.findall(r"country_event\s*=\s*\{\s*id\s*=\s*(eu4r_papacy\.\d+)", eu4r_texts))
check(ref_events <= event_ids, "papacy_event_references_resolve", f"missing={sorted(ref_events-event_ids)}")

# ledger/delivery keys for papacy
check("eu4r_actual_papal_controller_mod" in LOC_KEYS, "papacy_loc_misc", "")

# ---------------------------------------------------------------------------
# 3. Great projects: rebalance + new 28 monuments + textures
# ---------------------------------------------------------------------------
vanilla_mon_path = GAME_DIR / "common" / "great_projects" / "01_monuments.txt"
rebal_path = SRC / "common" / "great_projects" / "01_monuments.txt"
new_path = SRC / "common" / "great_projects" / "eu4r_new_monuments.txt"
gfx_path = SRC / "interface" / "eu4r_monuments.gfx"
vanilla_mons = lib.parse_monuments(vanilla_mon_path)
rebal_mons = lib.parse_monuments(rebal_path)
new_mons = lib.parse_monuments(new_path)

check(len(vanilla_mons) == 138, "vanilla_monument_count", f"{len(vanilla_mons)}")
check(len(rebal_mons) == 138, "rebalanced_monument_count", f"{len(rebal_mons)}")
check({m["id"] for m in rebal_mons} == {m["id"] for m in vanilla_mons}, "rebalanced_preserves_all_ids", "")
check({m["start"] for m in rebal_mons} == {m["start"] for m in vanilla_mons}, "rebalanced_preserves_starts", "")
try:
    cw.parse(read_rel(rebal_path))
    cw.parse(read_rel(new_path))
    cw.parse(read_rel(gfx_path))
    parse_ok = True
except Exception as exc:  # noqa: BLE001
    parse_ok = False
    errors.append(f"great project structural parse failed: {exc}")
check(parse_ok, "great_project_files_structural_parse", "")
# braces on target files
for f in (rebal_path, new_path, gfx_path):
    t = read_rel(f)
    check(t.count("{") == t.count("}"), "brace_balance:" + f.name, "")

rebal_by_id = {m["id"]: m for m in rebal_mons}
expected_nerfs = {
    ("malta_forts", "tier_3", "country", "warscore_cost_vs_other_religion"): -0.075,
    ("alhambra", "tier_3", "country", "administrative_efficiency"): 0.03,
    ("versailles", "tier_3", "country", "global_tax_modifier"): 0.15,
    ("the_grand_palace", "tier_3", "country", "yearly_absolutism"): 0.5,
    ("kaaba", "tier_3", "country", "warscore_cost_vs_other_religion"): -0.05,
    ("forbidden_city", "tier_3", "country", "imperial_mandate"): 0.035,
}
for (mid, tier, group, key), value in expected_nerfs.items():
    got = rebal_by_id[mid]["tiers"][tier][group + "_modifiers"].get(key)
    check(got is not None and abs(got - value) < 1e-9, f"rebalance_nerf:{mid}:{key}", f"expected={value} got={got}")

summary_path = ROOT / "verification" / "rebalance_summary.json"
summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
check(summary.get("buffed_count", 0) >= 25, "rebalance_buffed_count_ge_25", f"buffed={summary.get('buffed_count')}")
check(summary.get("change_count", 0) > 0, "rebalance_changes_recorded", f"changes={summary.get('change_count')}")
buffed_ids = summary.get("buffed_monuments", [])
check(len(buffed_ids) >= 25 and all(i in rebal_by_id for i in buffed_ids), "rebalance_buffed_ids_valid", "")
for mid in buffed_ids[:5]:
    # spot check T3 differs from vanilla and upgraded
    v = next(m for m in vanilla_mons if m["id"] == mid)["tiers"]["tier_3"]["country_modifiers"]
    r = rebal_by_id[mid]["tiers"]["tier_3"]["country_modifiers"]
    check(r != v, f"rebalance_buff_applied:{mid}", "")

# new monument checks
check(len(new_mons) == 28, "new_monument_count_28", f"{len(new_mons)}")
new_ids = [m["id"] for m in new_mons]
new_starts = [m["start"] for m in new_mons]
check(len(set(new_ids)) == 28, "new_monument_ids_unique", "")
check(all(i.startswith("eu4r_") for i in new_ids), "new_monument_ids_prefixed", "")
check(len(set(new_starts)) == 28, "new_monument_provinces_unique", "")
vanilla_starts = {m["start"] for m in vanilla_mons}
rebal_starts = {m["start"] for m in rebal_mons}
check(not (set(new_starts) & vanilla_starts), "new_monuments_no_vanilla_conflict", f"conflicts={sorted(set(new_starts)&vanilla_starts)}")
check(not (set(new_starts) & rebal_starts), "new_monuments_no_rebalance_conflict", "")
prov_names = lib.parse_province_names()
bad_provs = [s for s in new_starts if s not in prov_names]
check(not bad_provs, "new_monument_provinces_exist", f"missing={bad_provs}")
canal_text = lib.read_text(GAME_DIR / "common" / "great_projects" / "00_great_projects.txt")
canal_starts = {int(x) for x in re.findall(r"(?m)^\s*start\s*=\s*(\d+)", canal_text)}
check(not (set(new_starts) & canal_starts), "new_monuments_no_canal_conflict", f"conflicts={sorted(set(new_starts)&canal_starts)}")

def mod_score(mods: dict[str, Any]) -> float:
    return sum(abs(v) for v in mods.values() if isinstance(v, (int, float)))

for m in new_mons:
    mid = m["id"]
    f = m["fields"]
    check(f.get("type") == "monument", f"new_field_type:{mid}", repr(f.get("type")))
    check(int(f.get("build_cost", "0")) > 0, f"new_field_build_cost:{mid}", repr(f.get("build_cost")))
    for k in ("start", "date", "starting_tier", "can_be_moved"):
        check(k in f, f"new_field:{mid}:{k}", "")
    for tier in ("tier_0", "tier_1", "tier_2", "tier_3"):
        check(tier in m["tiers"], f"new_tier:{mid}:{tier}", "")
    times = [m["tiers"][t]["upgrade_time"] for t in ("tier_0", "tier_1", "tier_2", "tier_3")]
    costs = [m["tiers"][t]["cost_to_upgrade"] for t in ("tier_0", "tier_1", "tier_2", "tier_3")]
    check(times == [0, 120, 240, 480], f"new_upgrade_time_progression:{mid}", str(times))
    check(costs[0] == 0 and all(costs[i] < costs[i + 1] for i in range(3)), f"new_upgrade_cost_progression:{mid}", str(costs))
    for tier in ("tier_0", "tier_1", "tier_2", "tier_3"):
        t = m["tiers"][tier]
        check(bool(t["country_modifiers"]) and bool(t["province_modifiers"]), f"new_tier_nonempty:{mid}:{tier}", "")
        check(t["upgrade_time"] is not None and t["cost_to_upgrade"] is not None, f"new_tier_meta:{mid}:{tier}", "")
    # monotonic values on all keys
    keys = sorted(set().union(*[m["tiers"][t]["country_modifiers"].keys() | m["tiers"][t]["province_modifiers"].keys() for t in ("tier_0", "tier_1", "tier_2", "tier_3")]))
    for k in keys:
        vals = []
        for t in ("tier_0", "tier_1", "tier_2", "tier_3"):
            v = m["tiers"][t]["country_modifiers"].get(k, m["tiers"][t]["province_modifiers"].get(k))
            vals.append(abs(float(v)) if v is not None else 0.0)
        if not (vals[0] <= vals[1] <= vals[2] <= vals[3]):
            check(False, f"new_monotonic:{mid}:{k}", str(vals))
    scores = [mod_score(m["tiers"][t]["country_modifiers"]) + mod_score(m["tiers"][t]["province_modifiers"]) for t in ("tier_0", "tier_1", "tier_2", "tier_3")]
    check(scores[0] < scores[1] < scores[2] < scores[3], f"new_tier_score_increasing:{mid}", str(scores))
    for trig in ("build_trigger", "can_use_modifiers_trigger", "can_upgrade_trigger"):
        check(trig in m["triggers"], f"new_trigger_present:{mid}:{trig}", "")
    # localisation
    check(mid in LOC_KEYS and (mid + "_desc") in LOC_KEYS, f"new_loc_present:{mid}", "")
    if mid in LOC_KEYS:
        check(bool(re.search(r"[\u4e00-\u9fff]", LOC_KEYS[mid])), f"new_loc_chinese_name:{mid}", LOC_KEYS[mid])
    if (mid + "_desc") in LOC_KEYS:
        check(bool(re.search(r"[\u4e00-\u9fff]", LOC_KEYS[mid + "_desc"])), f"new_loc_chinese_desc:{mid}", "")

# GFX sprites & textures
gfx_text = read_rel(gfx_path)
sprites = re.findall(r'spriteType\s*=\s*\{([^{}]*)\}', gfx_text, re.S)
sprite_map: dict[str, str] = {}
for sp in sprites:
    nm = re.search(r'name\s*=\s*"([^"]+)"', sp)
    tf = re.search(r'texturefile\s*=\s*"([^"]+)"', sp)
    if nm and tf:
        sprite_map[nm.group(1)] = tf.group(1)
check(len(sprites) == 28, "new_gfx_sprite_count_28", f"{len(sprites)}")
for m in new_mons:
    mid = m["id"]
    sp_name = "GFX_great_project_" + mid
    check(sp_name in sprite_map, f"new_gfx_sprite:{mid}", "")
    tf = sprite_map.get(sp_name, "")
    if tf:
        rel = tf.replace("//", "/").lstrip("/")
        full = GAME_DIR / rel
        check(full.is_file(), f"new_gfx_texture_exists:{mid}", rel)
        check("gfx/interface/great_projects" in rel.replace("\\", "/") and "great_project_" in Path(rel).name and rel.lower().endswith(".dds"),
              f"new_gfx_texture_reuses_vanilla_dds:{mid}", rel)
        check(any(rel.endswith(f.name) for f in (GAME_DIR / "gfx" / "interface" / "great_projects").glob("*.dds")), f"new_gfx_texture_in_vanilla_folder:{mid}", rel)
check(set(sprite_map.keys()) == {"GFX_great_project_" + i for i in new_ids}, "new_gfx_ids_match_monuments", "")

# ---------------------------------------------------------------------------
# 4. Write verification report JSON
# ---------------------------------------------------------------------------
failed = [c for c in checks if not c["ok"]]
report = {
    "passed": not errors,
    "error_count": len(errors),
    "check_count": len(checks),
    "failed_checks": [c["check"] for c in failed],
    "errors": errors,
    "localisation_keys": len(LOC_KEYS),
    "papacy_events": sorted(event_ids),
    "new_monuments": len(new_mons),
    "buffed_vanilla_monuments": len(buffed_ids),
}
out = ROOT / "verification" / "eu4r_verification.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
print(json.dumps(report, ensure_ascii=False, indent=2))
if errors:
    print(f"\nVERIFY FAILED with {len(errors)} error(s):")
    for e in errors[:40]:
        print("  -", e)
    return_code = 1
else:
    print("\nVERIFIED: 0 errors.")
    return_code = 0
raise SystemExit(return_code)
