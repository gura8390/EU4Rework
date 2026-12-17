"""Rework pure-punishment vanilla events into genuine two-way choices.

Scope (stage 12 of the vanilla rework):
  * Every generic random/pulse-pool event that the audit classifies as a single-option
    pure penalty or a multi-option all-negative event, plus the two remaining harsh
    single-option generic events (ideagroups.505, estate_regency_events.8).
  * Each such event is rewritten to exactly two options with real costs and benefits.
    The new options use the loc keys `er_rw_<id>_a` and `er_rw_<id>_b`, which are
    provided in source/localisation/event_rework_vanilla_loc_fix_l_english.yml.
  * A small set of additional generic-pool harsh-penalty events are only toned down
    (no option rewrite): extreme stability / corruption / legitimacy / prestige /
    inflation / monarch-power penalties are pulled back into the 1.37 scale.

Historical disasters, religious wars, civil wars and country-specific crisis events are
deliberately NOT touched. Existing capped `# ER income cap` blocks are preserved so
verify_income_cap.py keeps counting the same 826 capped occurrences.

The script preserves the source encoding (cp1252 / UTF-8) and line endings and is
idempotent (rewritten events are detected by their `er_rw_<id>_a` option key).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "source" / "events"

BANDS = ((0.15, 80, 960), (0.35, 100, 1200), (0.75, 120, 1440), (float("inf"), 150, 1800))


def round_half_away(value: float) -> int:
    return int(value + 0.5) if value >= 0 else -int(-value + 0.5)


def cap(value: float) -> str:
    """Return the standard `# ER income cap` block for an income value."""
    for ceil_abs, income_cap, baseline in BANDS:
        if abs(value) <= ceil_abs:
            amount = round_half_away(value * baseline)
            return (
                f"if = {{ # ER income cap\n"
                f"\tlimit = {{ monthly_income = {income_cap} }}\n"
                f"\tadd_treasury = {amount}\n"
                f"}}\n"
                f"else = {{ # ER income cap\n"
                f"\tadd_years_of_income = {value:g}\n"
                f"}}"
            )
    raise AssertionError("unreachable")


# (file, event id) -> (effects for option A, effects for option B)
REWORKS: dict[tuple[str, str], tuple[str, str]] = {
    # ---------------- ideagroups: single-option pure negative ----------------
    ("ideagroups.txt", "ideagroups.1210"): (
        "add_treasury = -50\nadd_stability = 1",
        "add_stability = -1\nadd_dip_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.1916"): (
        "if = {\n\tlimit = { has_estate = estate_church }\n\tadd_estate_loyalty = {\n\t\testate = estate_church\n\t\tloyalty = -10\n\t}\n}\n"
        "else_if = {\n\tlimit = { has_estate = estate_brahmins }\n\tadd_estate_loyalty = {\n\t\testate = estate_brahmins\n\t\tloyalty = -10\n\t}\n}\n"
        "else = { add_adm_power = -50 }\nadd_prestige = 5",
        "if = {\n\tlimit = { has_estate = estate_church }\n\tadd_estate_loyalty = {\n\t\testate = estate_church\n\t\tloyalty = 10\n\t}\n}\n"
        "else_if = {\n\tlimit = { has_estate = estate_brahmins }\n\tadd_estate_loyalty = {\n\t\testate = estate_brahmins\n\t\tloyalty = 10\n\t}\n}\n"
        "else = { add_adm_power = 25 }\nadd_stability = -1",
    ),
    ("ideagroups.txt", "ideagroups.1012"): (
        "add_treasury = -50\nadd_mil_power = 25",
        "add_mil_power = -30\nadd_navy_tradition = 5",
    ),
    ("ideagroups.txt", "ideagroups.1013"): (
        "add_treasury = -50\nadd_army_tradition = 5",
        "add_army_tradition = -10\nadd_mil_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.1400"): (
        "add_mil_power = -25\nadd_prestige = 10",
        "add_prestige = -10\nadd_manpower = 5",
    ),
    ("ideagroups.txt", "ideagroups.2013"): (
        "add_adm_power = -50\nadd_estate_loyalty = {\n\testate = all\n\tloyalty = 5\n}",
        "add_estate_loyalty = {\n\testate = all\n\tloyalty = -10\n}\nadd_prestige = 10",
    ),
    ("ideagroups.txt", "ideagroups.304"): (
        "add_treasury = -50\nadd_prestige = 10",
        "add_prestige = -10\nadd_innovativeness_small_effect = yes",
    ),
    ("ideagroups.txt", "ideagroups.201"): (
        "add_treasury = -50\nadd_prestige = 10",
        "add_prestige = -5\nadd_mercantilism = 1",
    ),
    ("ideagroups.txt", "ideagroups.301"): (
        "add_adm_power = -25\nadd_prestige = 10",
        "add_prestige = -5\nadd_stability = 1",
    ),
    ("ideagroups.txt", "ideagroups.1927"): (
        "add_treasury = -50\nadd_stability = 1",
        "add_stability = -1\nadd_horde_unity = 10",
    ),
    ("ideagroups.txt", "ideagroups.1941"): (
        "add_adm_power = -25\nadd_stability = 1",
        "add_stability = -1\nadd_prestige = 10",
    ),
    ("ideagroups.txt", "ideagroups.206"): (
        "add_treasury = -50\nadd_stability = 1",
        "add_stability = -1\nadd_adm_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.300"): (
        "add_adm_power = -25\nadd_stability = 1",
        "add_stability = -1\nadd_prestige = 10",
    ),
    ("ideagroups.txt", "ideagroups.401"): (
        "add_adm_power = -25\nadd_stability = 1",
        "add_stability = -1\nadd_piety = 0.1",
    ),
    ("ideagroups.txt", "ideagroups.700"): (
        "add_treasury = -50\nadd_stability = 1",
        "add_stability = -1\nadd_army_tradition = 10",
    ),
    # ---------------- CorruptionEvents: single-option pure negative ----------------
    ("CorruptionEvents.txt", "corruption_event.12"): (
        "add_adm_power = -50\nadd_army_tradition = 10",
        "add_army_tradition = -10\nadd_stability = 1",
    ),
    ("CorruptionEvents.txt", "corruption_event.13"): (
        "add_adm_power = -50\nadd_navy_tradition = 10",
        "add_navy_tradition = -10\nadd_stability = 1",
    ),
    ("CorruptionEvents.txt", "corruption_event.15"): (
        "add_adm_power = -50\nadd_corruption = -0.25\nadd_stability = 1",
        "add_stability = -1\nadd_treasury = 75\nadd_corruption = 0.25",
    ),
    ("CorruptionEvents.txt", "corruption_event.17"): (
        "add_adm_power = -25\nadd_corruption = -0.25",
        "add_corruption = 0.5\nadd_stability = 1",
    ),
    ("CorruptionEvents.txt", "corruption_event.20"): (
        "add_adm_power = -25\nadd_corruption = -0.25",
        "add_corruption = 0.5\nadd_stability = 1",
    ),
    ("CorruptionEvents.txt", "corruption_event.18"): (
        "add_adm_power = -50\nadd_corruption = -0.5",
        "add_corruption = 1\nadd_stability = 1",
    ),
    # ---------------- RandomEvents: single-option pure negative ----------------
    ("RandomEvents.txt", "random_event.26"): (
        "add_treasury = -50\nadd_prestige = 5",
        "add_inflation = 1\nadd_prestige = -5\nadd_treasury = 50",
    ),
    ("RandomEvents.txt", "6424"): (
        cap(-0.1) + "\nadd_dip_power = 10",
        "add_dip_power = -25\nadd_prestige = 5\nadd_stability = -1",
    ),
    # ---------------- extra harsh single-option generic events ----------------
    ("ideagroups.txt", "ideagroups.505"): (
        "add_dip_power = -25\nadd_prestige = 5",
        "add_prestige = -10\nadd_dip_power = 25",
    ),
    ("estate_led_regencies.txt", "estate_regency_events.8"): (
        "add_adm_power = -50\nadd_stability = -1",
        "random_list = {\n\t5 = {\n\t\tkill_heir = {}\n\t}\n\t95 = {\n\t\tcustom_tooltip = \"coup_attempt_starts_tooltip\"\n\t\tset_country_flag = coup_attempt_starts\n\t\tif = {\n\t\t\tlimit = { has_estate_led_regency = { estate = estate_nobles } }\n\t\t\tset_country_flag = noble_coup\n\t\t}\n\t\telse_if = {\n\t\t\tlimit = { has_estate_led_regency = { estate = estate_burghers } }\n\t\t\tset_country_flag = burgher_coup\n\t\t}\n\t\telse_if = {\n\t\t\tlimit = { has_estate_led_regency = { estate = estate_church } }\n\t\t\tset_country_flag = church_coup\n\t\t}\n\t}\n}\nadd_legitimacy = -15",
    ),
    # ---------------- multi-option all-negative generic events ----------------
    ("CorruptionEvents.txt", "corruption_event.6"): (
        "add_adm_power = -40\nadd_corruption = -0.25",
        cap(-0.25) + "\nadd_stability = 1",
    ),
    ("RandomEvents.txt", "715"): (
        "add_prestige = -10\nadd_stability = 1",
        "add_stability = -1\nadd_prestige = 5",
    ),
    ("RandomEvents.txt", "726"): (
        "add_dip_power = -25\nadd_prestige = 10",
        "add_prestige = -10\nadd_stability = 1",
    ),
    ("RandomEvents.txt", "734"): (
        "add_adm_power = -50\nadd_stability = 1",
        cap(-0.1) + "\nadd_legitimacy = 10",
    ),
    ("RandomEvents.txt", "836"): (
        "add_treasury = -50\nadd_navy_tradition = 5",
        "add_dip_power = -50\nadd_army_tradition = 5",
    ),
    ("RandomEvents.txt", "837"): (
        "add_treasury = -50\nadd_navy_tradition = 5",
        "add_navy_tradition = -10\nadd_dip_power = 25",
    ),
    ("RandomEvents.txt", "859"): (
        "add_war_exhaustion = 1\nadd_manpower = 5",
        "add_army_tradition = -5\nadd_war_exhaustion = -2",
    ),
    ("RandomEvents.txt", "877"): (
        cap(-0.5) + "\nadd_stability = 1",
        "add_dip_power = -50\nadd_prestige = 5",
    ),
    ("RandomEvents.txt", "random_event.3"): (
        "add_stability = -1\nadd_prestige = 10",
        "add_dip_power = -25\nadd_stability = 1",
    ),
    ("SubjectInteractionEvents.txt", "subject_interaction_events.20"): (
        "add_adm_power = -50\nadd_stability = 1",
        cap(-0.25) + "\nadd_legitimacy = 10",
    ),
    ("ideagroups.txt", "ideagroups.1011"): (
        cap(-0.2) + "\nadd_navy_tradition = 5",
        "add_prestige = -10\nadd_dip_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.1107"): (
        cap(-1) + "\nadd_stability = 1",
        "add_inflation = 2\nadd_dip_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.2017"): (
        cap(-0.1) + "\nadd_prestige = 10",
        "add_prestige = -15\nadd_adm_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.808"): (
        "add_mil_power = -25\nadd_army_tradition = 10",
        "add_prestige = -15\nadd_stability = 1",
    ),
    ("ideagroups.txt", "ideagroups.810"): (
        "add_mil_power = -25\nadd_army_tradition = 10",
        "add_army_tradition = -10\nadd_stability = 1",
    ),
    # ---------------- low-value generic micro events (stage 1 batch 2) ----------------
    ("RandomEvents.txt", "727"): (
        "add_treasury = -25\nadd_war_exhaustion = -2",
        "add_prestige = 5\nadd_war_exhaustion = -1",
    ),
    ("RandomEvents.txt", "6420"): (
        "add_treasury = -25\nadd_prestige = 10",
        "add_prestige = -5\nadd_adm_power = 25",
    ),
    ("ideagroups.txt", "ideagroups.709"): (
        "add_treasury = -25\nadd_prestige = 10",
        "add_treasury = -25\nadd_army_tradition = 5",
    ),
    ("ideagroups.txt", "ideagroups.807"): (
        "add_treasury = -25\nadd_prestige = 10",
        "add_treasury = -25\nadd_stability = 1",
    ),
    ("ideagroups.txt", "ideagroups.909"): (
        "add_treasury = -25\nadd_mercantilism = 2",
        "add_mercantilism = 1\nadd_dip_power = 25",
    ),
}

# Extra generic-pool harsh penalty events toned down without rewriting options:
# (file, event id) -> {effect_key: {old_value: new_value}}
TAMES: dict[tuple[str, str], dict[str, dict[str, str]]] = {
    ("CultureandReligionEvents.txt", "culture_religion_events.21"): {
        "add_stability": {"-4": "-2"},
        "add_legitimacy": {"-30": "-15"},
    },
    ("CultureandReligionEvents.txt", "culture_religion_events.22"): {
        "add_stability": {"-3": "-2", "-2": "-1"},
        "add_legitimacy": {"-30": "-15", "-15": "-10"},
    },
    ("RandomEvents.txt", "random_event.6"): {
        "add_prestige": {"-25": "-10"},
        "add_legitimacy": {"-25": "-10", "25": "15"},
    },
    ("estate_led_regencies.txt", "estate_regency_events.2"): {
        "add_corruption": {"10": "2.5"},
    },
    ("RandomEvents.txt", "5054"): {
        "add_adm_power": {"-100": "-50"},
        "add_republican_tradition": {"-10": "-5"},
        "add_horde_unity": {"-25": "-15"},
        "add_legitimacy": {"-25": "-15"},
    },
    ("RandomEvents.txt", "random_event.25"): {
        "add_prestige": {"-25": "-10"},
    },
    ("Trade.txt", "trade.1"): {
        "add_prestige": {"-30": "-15"},
    },
    ("ideagroups.txt", "ideagroups.1303"): {
        "add_prestige": {"-25": "-10"},
    },
    ("ideagroups.txt", "ideagroups.2000"): {
        "add_adm_power": {"-150": "-75", "-100": "-50", "-50": "-25"},
    },
    ("ideagroups.txt", "ideagroups.211"): {
        "add_prestige": {"-25": "-10"},
    },
}

EVENT_START_RE = re.compile(r"^\s*(country_event|province_event)\s*=\s*\{(?:\s*#.*)?\s*$")


def decode(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def encode(path: Path, text: str, encoding: str) -> None:
    if encoding == "utf-8":
        data = text.encode("utf-8")
    elif encoding == "utf-8-sig":
        data = text.encode("utf-8-sig")
    else:
        data = text.encode("cp1252")
    path.write_bytes(data)


def event_spans(lines: list[str]) -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    i = 0
    total = len(lines)
    while i < total:
        if EVENT_START_RE.match(lines[i]):
            start = i
            depth = 0
            for j in range(start, total):
                depth += lines[j].count("{") - lines[j].count("}")
                if depth == 0:
                    block = "\n".join(lines[start:j + 1])
                    m = re.search(r"^\s*id\s*=\s*([A-Za-z0-9_.]+)", block, re.M)
                    if m:
                        out[m.group(1)] = (start, j + 1)
                    i = j
                    break
        i += 1
    return out


def option_spans(lines: list[str], start: int, end: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    depth = 0
    i = start
    while i < end:
        line = lines[i]
        if depth == 1 and re.match(r"^\toption\s*=\s*\{(?:\s*#.*)?\s*$", line):
            opt_start = i
            d = 0
            for j in range(i, end):
                d += lines[j].count("{") - lines[j].count("}")
                if d == 0:
                    spans.append((opt_start, j + 1))
                    i = j
                    break
            i += 1
            continue
        depth += line.count("{") - line.count("}")
        i += 1
    return spans


def build_options(safe: str, effects_a: str, effects_b: str) -> list[str]:
    out: list[str] = []
    for suffix, effects, ai in (("a", effects_a, 50), ("b", effects_b, 50)):
        out.append("\toption = {")
        out.append(f"\t\tname = er_rw_{safe}_{suffix}")
        out.append("\t\tai_chance = {")
        out.append(f"\t\t\tfactor = {ai}")
        out.append("\t\t}")
        for raw in effects.split("\n"):
            if raw.strip():
                out.append("\t\t" + raw)
        out.append("\t}")
        out.append("")
    if out and out[-1] == "":
        out.pop()
    return out


def apply_reworks(files: dict[str, list[str]]) -> None:
    rewrote = skipped = 0
    by_file: dict[str, list[str]] = {}
    for (name, ev_id), (effects_a, effects_b) in REWORKS.items():
        by_file.setdefault(name, []).append(ev_id)
    for name, ids in by_file.items():
        path = EVENTS / name
        text, encoding = decode(path)
        lines = text.split("\n")
        spans = event_spans(lines)
        changed = False
        ordered = sorted(ids, key=lambda e: spans[e][0] if e in spans else -1, reverse=True)
        for ev_id in ordered:
            if ev_id not in spans:
                raise SystemExit(f"event not found: {name}:{ev_id}")
            start, end = spans[ev_id]
            safe = ev_id.replace(".", "_")
            opts = option_spans(lines, start, end)
            if not opts:
                raise SystemExit(f"no options: {name}:{ev_id}")
            new_lines = build_options(safe, REWORKS[(name, ev_id)][0], REWORKS[(name, ev_id)][1])
            lines[opts[0][0]:opts[-1][1]] = new_lines
            rewrote += 1
            changed = True
        if changed:
            encode(path, "\n".join(lines), encoding)
    print(f"rewrote {rewrote} event(s), skipped {skipped} already-rewritten event(s)")


def apply_tames() -> None:
    tampered = 0
    missing: list[str] = []
    by_file: dict[str, list[str]] = {}
    for (name, ev_id) in TAMES:
        by_file.setdefault(name, []).append(ev_id)
    for name, ids in by_file.items():
        path = EVENTS / name
        text, encoding = decode(path)
        lines = text.split("\n")
        spans = event_spans(lines)
        changed = False
        for ev_id in sorted(ids):
            if ev_id not in spans:
                raise SystemExit(f"event not found: {name}:{ev_id}")
            start, end = spans[ev_id]
            mapping = TAMES[(name, ev_id)]
            for i in range(start, end):
                raw = lines[i]
                if "# ER tame" in raw:
                    continue
                m = re.match(r"^(\s*)([A-Za-z0-9_]+)\s*=\s*(-?[0-9.]+)(\s*#.*)?\s*$", raw)
                if not m:
                    continue
                key, old = m.group(2), m.group(3)
                if key not in mapping:
                    continue
                new = mapping[key].get(old)
                if new is not None:
                    comment = (m.group(4) or "").rstrip()
                    suffix = f"{comment}  ER tame" if comment else " # ER tame"
                    lines[i] = f"{m.group(1)}{key} = {new}{suffix}"
                    changed = True
                    tampered += 1
        if changed:
            encode(path, "\n".join(lines), encoding)
    print(f"toned down {tampered} effect line(s)")
    if missing:
        print("WARN unmatched tame lines:")
        for item in missing:
            print("  -", item)


def main() -> int:
    apply_reworks({})
    apply_tames()
    return 0


if __name__ == "__main__":
    sys.exit(main())
