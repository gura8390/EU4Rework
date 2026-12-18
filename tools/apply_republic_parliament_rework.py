"""Reproducibly materialise the vanilla-derived files for the Republic/Parliament rework.

Sources (vanilla EU4 v1.37.5):
  * events/Elections.txt
  * common/parliament_bribes/*.txt
  * common/government_reforms/02_government_reforms_republics.txt
  * common/government_reforms/06_government_reforms_common.txt

Outputs (source/):
  * events/Elections.txt  (event 700/701 candidates rebuilt, all other events preserved)
  * common/parliament_bribes/00_parliament_bribes.txt (consolidated + de-toxified)
    plus empty same-name override files for every vanilla bribe file, so the game
    loads only the consolidated refactored definitions.
  * common/government_reforms/02_government_reforms_republics.txt
  * common/government_reforms/06_government_reforms_common.txt
    (only the republic/constitutional reform modifiers are edited; all other
    structure, triggers, potentials, icons and AI weights stay byte-identical).

Run: python tools/apply_republic_parliament_rework.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from eu4_paths import eu4_game_dir

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"
GAME = eu4_game_dir()


def read_vanilla(path: Path) -> str:
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")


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


# ---------------------------------------------------------------------------
# 1. Elections.txt: rebuild events 700 and 701 candidate options
# ---------------------------------------------------------------------------

def event_line_span(lines: list[str], ev_id: str) -> tuple[int, int]:
    id_line = None
    for i, line in enumerate(lines):
        if re.match(rf"^\s*id\s*=\s*{re.escape(ev_id)}\s*$", line):
            id_line = i
            break
    if id_line is None:
        raise RuntimeError(f"event {ev_id} not found")
    start = id_line
    while start > 0 and "country_event" not in lines[start]:
        start -= 1
    depth = 0
    for j in range(start, len(lines)):
        depth += lines[j].count("{") - lines[j].count("}")
        if depth == 0:
            return start, j + 1
    raise RuntimeError(f"unclosed event {ev_id}")


def split_event_options(block_lines: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Return (header_lines, option_chunks, tail_lines)."""
    starts = []
    depth = 0
    for i, line in enumerate(block_lines):
        if depth == 1 and re.match(r"^\toption\s*=\s*\{", line):
            starts.append(i)
        depth += line.count("{") - line.count("}")
    if not starts:
        raise RuntimeError("no options found")
    chunks = []
    ends = []
    for s in starts:
        depth = 0
        for j in range(s, len(block_lines)):
            depth += block_lines[j].count("{") - block_lines[j].count("}")
            if depth == 0:
                chunks.append("\n".join(block_lines[s:j + 1]))
                ends.append(j + 1)
                break
    header = block_lines[:starts[0]]
    tail = block_lines[ends[-1]:]
    return header, chunks, tail


def option_name(option_text: str) -> str:
    m = re.search(r'^\t\tname\s*=\s*"?([A-Za-z0-9_.\-]+)"?', option_text, re.M)
    return m.group(1) if m else ""


def ruler_define(stats: dict[str, int], min_age: int, max_age: int, female: bool) -> str:
    lines = ["\t\t\t\tdefine_ruler = {"]
    for key in ("adm", "dip", "mil"):
        lines.append(f"\t\t\t\t\t{key} = {stats[key]}")
    lines.append(f"\t\t\t\t\tmin_age = {min_age}")
    lines.append(f"\t\t\t\t\tmax_age = {max_age}")
    if female:
        lines.append("\t\t\t\t\trandom_gender = yes # Allows random gender for republics")
    lines.append("\t\t\t\t}")
    return "\n".join(lines)


def candidate_option(
    opt_name: str,
    focus: str,
    base_stats: dict[str, int],
    elite_stats: dict[str, int],
    ai_factor: int,
    with_karma: bool,
) -> str:
    focus_faction = {"adm": "adm", "dip": "dip", "mil": "mil"}[focus]
    lines = [
        "\toption = {",
        f'\t\tname = "{opt_name}"',
        f"\t\tai_chance = {{ factor = {ai_factor} }}",
        "\t\tif = {",
        "\t\t\tlimit = { republican_tradition = 80 }",
        "\t\t\tcustom_tooltip = eu4r_rep_high_tradition_tt",
        "\t\t\tif = {",
        "\t\t\t\tlimit = { republic_with_female_rulers_trigger = yes }",
        ruler_define(elite_stats, 26, 36, True),
        "\t\t\t}",
        "\t\t\telse = {",
        ruler_define(elite_stats, 26, 36, False),
        "\t\t\t}",
        "\t\t}",
        "\t\telse = {",
        "\t\t\tif = {",
        "\t\t\t\tlimit = { republic_with_female_rulers_trigger = yes }",
        ruler_define(base_stats, 26, 36, True),
        "\t\t\t}",
        "\t\t\telse = {",
        ruler_define(base_stats, 26, 36, False),
        "\t\t\t}",
        "\t\t}",
        "\t\tif = {",
        "\t\t\tlimit = { has_government_attribute = elections_increase_factions_influence }",
        f"\t\t\tadd_influence_to_{focus_faction}_faction = {{",
        "\t\t\t\tinfluence = 20",
        "\t\t\t}",
        "\t\t}",
    ]
    if with_karma:
        lines.append("\t\tadd_karma = 10")
    lines += [
        "\t\tif = {",
        "\t\t\tlimit = { has_government_attribute = elections_influence_estates }",
        f"\t\t\tadd_estate_loyalty_by_class_{focus_faction} = {{",
        "\t\t\t\tloyalty = 10",
        "\t\t\t}",
        "\t\t}",
        "\t\tif = {",
        "\t\t\tlimit = { has_government_attribute = has_limited_terms }",
        "\t\t\thidden_effect = {",
        "\t\t\t\tset_variable = {",
        "\t\t\t\t\twhich = election_term",
        "\t\t\t\t\tvalue = 1",
        "\t\t\t\t}",
        "\t\t\t}",
        "\t\t}",
        "\t\tif = {",
        "\t\t\tlimit = { has_government_attribute = has_candidate_bonus }",
        "\t\t\tassign_ruler_focus = {",
        f"\t\t\t\ttype = {focus}",
        "\t\t\t}",
        "\t\t}",
        "\t}",
    ]
    return "\n".join(lines)


def technocrat_option(ai_factor: int) -> str:
    lines = [
        "\toption = { # Cross-party technocrat (Pillar 1)",
        "\t\tname = eu4r_rep_technocrat_option",
        f"\t\tai_chance = {{ factor = {ai_factor} }}",
        "\t\tcustom_tooltip = eu4r_rep_technocrat_tt",
        "\t\tadd_republican_tradition = -5",
        "\t\tif = {",
        "\t\t\tlimit = { treasury = 50 }",
        "\t\t\tadd_treasury = -50",
        "\t\t}",
        "\t\tif = {",
        "\t\t\tlimit = { republic_with_female_rulers_trigger = yes }",
        "\t\t\tdefine_ruler = {",
        "\t\t\t\tadm = 4",
        "\t\t\t\tdip = 4",
        "\t\t\t\tmil = 4",
        "\t\t\t\tmin_age = 28",
        "\t\t\t\tmax_age = 34",
        "\t\t\t\trandom_gender = yes # Allows random gender for republics",
        "\t\t\t}",
        "\t\t}",
        "\t\telse = {",
        "\t\t\tdefine_ruler = {",
        "\t\t\t\tadm = 4",
        "\t\t\t\tdip = 4",
        "\t\t\t\tmil = 4",
        "\t\t\t\tmin_age = 28",
        "\t\t\t\tmax_age = 34",
        "\t\t\t}",
        "\t\t}",
        "\t\tif = {",
        "\t\t\tlimit = { has_government_attribute = has_limited_terms }",
        "\t\t\thidden_effect = {",
        "\t\t\t\tset_variable = {",
        "\t\t\t\t\twhich = election_term",
        "\t\t\t\t\tvalue = 1",
        "\t\t\t\t}",
        "\t\t\t}",
        "\t\t}",
        "\t\tif = {",
        "\t\t\tlimit = { has_government_attribute = has_candidate_bonus }",
        "\t\t\tassign_ruler_focus = {",
        "\t\t\t\ttype = rng",
        "\t\t\t}",
        "\t\t}",
        "\t}",
    ]
    return "\n".join(lines)


BASE_STATS = {
    "adm": {"adm": 5, "dip": 2, "mil": 2},
    "dip": {"adm": 2, "dip": 5, "mil": 2},
    "mil": {"adm": 2, "dip": 2, "mil": 5},
}
ELITE_STATS = {
    "adm": {"adm": 5, "dip": 3, "mil": 2},
    "dip": {"adm": 3, "dip": 5, "mil": 2},
    "mil": {"adm": 3, "dip": 2, "mil": 5},
}


def rebuild_elections(text: str) -> str:
    lines = text.split("\n")

    # --- event 701 ---
    s, e = event_line_span(lines, "701")
    block_lines = lines[s:e]
    header, opts, tail = split_event_options(block_lines)
    by_name = {option_name(o): o for o in opts}
    for key in ("EVTOPTB700", "EVTOPTC700", "EVTOPTD700", "EVTOPTE700"):
        if key not in by_name:
            raise RuntimeError(f"701 missing option {key}")
    new_opts = [
        candidate_option("EVTOPTB700", "adm", BASE_STATS["adm"], ELITE_STATS["adm"], 40, False),
        candidate_option("EVTOPTC700", "dip", BASE_STATS["dip"], ELITE_STATS["dip"], 30, False),
        candidate_option("EVTOPTD700", "mil", BASE_STATS["mil"], ELITE_STATS["mil"], 30, False),
        technocrat_option(15),
        by_name["EVTOPTE700"],
    ]
    new_block = "\n".join(header) + "\n" + "\n".join(new_opts) + "\n" + "\n".join(tail)
    lines[s:e] = new_block.split("\n")

    # --- event 700 (recompute spans after 701 edit) ---
    s, e = event_line_span(lines, "700")
    block_lines = lines[s:e]
    header, opts, tail = split_event_options(block_lines)
    by_name = {option_name(o): o for o in opts}
    for key in ("EVTOPTA700", "EVTOPTB700", "EVTOPTC700", "EVTOPTD700", "EVTOPTE700"):
        if key not in by_name:
            raise RuntimeError(f"700 missing option {key}")
    reelect = by_name["EVTOPTA700"]
    if "add_scaled_republican_tradition = -10" not in reelect:
        raise RuntimeError("700 option A: expected add_scaled_republican_tradition = -10")
    reelect = reelect.replace("add_scaled_republican_tradition = -15", "add_scaled_republican_tradition = -11")
    reelect = reelect.replace("add_scaled_republican_tradition = -10", "add_scaled_republican_tradition = -7")
    if "\t\trandom_list = {" not in reelect:
        raise RuntimeError("700 option A: random_list anchor missing")
    reelect = reelect.replace(
        "\t\trandom_list = {",
        "\t\tadd_country_modifier = {\n"
        "\t\t\tname = eu4r_rep_experienced_executive\n"
        "\t\t\tduration = 1460\n"
        "\t\t}\n"
        "\t\trandom_list = {",
        1,
    )
    new_opts = [
        reelect,
        candidate_option("EVTOPTB700", "adm", BASE_STATS["adm"], ELITE_STATS["adm"], 20, True),
        candidate_option("EVTOPTC700", "dip", BASE_STATS["dip"], ELITE_STATS["dip"], 20, True),
        candidate_option("EVTOPTD700", "mil", BASE_STATS["mil"], ELITE_STATS["mil"], 20, True),
        technocrat_option(15),
        by_name["EVTOPTE700"],
    ]
    new_block = "\n".join(header) + "\n" + "\n".join(new_opts) + "\n" + "\n".join(tail)
    lines[s:e] = new_block.split("\n")
    return "\n".join(lines)


def materialize_elections() -> None:
    vanilla = GAME / "events" / "Elections.txt"
    text = read_vanilla(vanilla)
    out = rebuild_elections(text)
    for token in (
        "id = 700", "id = 701", "id = elections.707", "id = elections.711",
        "id = elections.720", "id = elections.721", "id = elections.800",
        "adm = 5", "dip = 3", "mil = 3", "adm = 4", "eu4r_rep_technocrat_option",
        "min_age = 26", "max_age = 36", "min_age = 28", "max_age = 34",
        "add_scaled_republican_tradition = -7", "add_scaled_republican_tradition = -11",
        "eu4r_rep_experienced_executive", "duration = 1460",
    ):
        if token not in out:
            raise RuntimeError(f"Elections.txt output missing token: {token}")
    if "add_scaled_republican_tradition = -10" in out:
        raise RuntimeError("Elections.txt still contains old -10 reelection cost")
    if not brace_balanced(out):
        raise RuntimeError("Elections.txt braces unbalanced")
    dst = SOURCE / "events" / "Elections.txt"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(out, encoding="utf-8", newline="\n")
    print(f"Wrote {dst}")


# ---------------------------------------------------------------------------
# 2. Parliament bribes: consolidate and de-toxify
# ---------------------------------------------------------------------------

INCOME_TO_FIXED_SINGLE = {
    "-0.32": "-40", "-0.16": "-30", "-0.08": "-25",
    "-0.04": "-15", "-0.02": "-10", "-0.01": "-5",
}
INCOME_TO_FIXED_NATIONAL = {
    "-0.8": "-240", "-0.4": "-160", "-0.2": "-100",
    "-0.1": "-60", "-0.05": "-30",
}


def replace_income_values(block: str, mapping: dict[str, str]) -> str:
    for old, new in mapping.items():
        block = block.replace(f'add_years_of_income = {old}"', f'add_treasury = {new}"')
    return block


def clamp_effect(text: str, key: str, max_abs: float) -> str:
    """Clamp the magnitude of an add/change effect value, preserving sign."""
    pat = re.compile(rf"({re.escape(key)}\s*=\s*)(-?[0-9]+(?:\.[0-9]+)?)")

    def repl(m: re.Match[str]) -> str:
        raw = float(m.group(2))
        sign = -1.0 if raw < 0 else 1.0
        val = min(abs(raw), max_abs)
        if abs(val - round(val)) < 1e-9:
            shown = str(int(round(val)))
        else:
            shown = f"{val:g}"
        if sign < 0:
            shown = "-" + shown
        return m.group(1) + shown

    return pat.sub(repl, text)


def materialize_bribes() -> None:
    src_dir = GAME / "common" / "parliament_bribes"
    vanilla_files = sorted(src_dir.glob("*.txt"))
    if not vanilla_files:
        raise RuntimeError("vanilla parliament_bribes directory empty")
    parts = [
        "# EU4 Rework - Parliament bribes consolidated and de-toxified.",
        "# Materialised from vanilla common/parliament_bribes/*.txt by",
        "# tools/apply_republic_parliament_rework.py. All 27 vanilla files are",
        "# overridden by empty same-name files so only these definitions load.",
        "",
    ]
    for vf in vanilla_files:
        content = read_vanilla(vf)
        if vf.name == "monetary_support.txt":
            marker = "national_monetary_support = {"
            if marker not in content:
                raise RuntimeError("monetary_support.txt anchor missing")
            single, national = content.split(marker, 1)
            single = replace_income_values(single, INCOME_TO_FIXED_SINGLE)
            national = replace_income_values(marker + national, INCOME_TO_FIXED_NATIONAL)
            content = single + national
        parts.append(f"# ===== {vf.name} =====")
        parts.append(content.rstrip())
        parts.append("")
    combined = "\n".join(parts)

    # Stability bribes: turn harsh stability hits into light prestige costs.
    combined = combined.replace('add_stability = -4', 'add_prestige = -5')
    combined = combined.replace('add_stability = -2', 'add_prestige = -3')
    combined = combined.replace('add_stability = -1', 'add_prestige = -2')

    caps = {
        "add_prestige": 5,
        "add_corruption": 0.25,
        "add_inflation": 0.25,
        "add_war_exhaustion": 0.5,
        "add_army_tradition": 5,
        "add_navy_tradition": 5,
        "add_republican_tradition": 5,
        "add_legitimacy": 5,
        "add_devotion": 5,
        "add_horde_unity": 5,
        "add_meritocracy": 5,
        "add_imperial_influence": 4,
        "add_mandate": 4,
        "add_mercantilism": 2,
        "change_government_reform_progress": 10,
        "add_local_autonomy": 8,
        "add_next_institution_embracement": 2,
        "add_yearly_manpower": 0.1,
        "add_yearly_sailors": 0.1,
        "add_army_professionalism": 0.05,
        "add_church_power": 20,
        "add_papal_influence": 20,
        "add_fervor": 10,
        "add_harmony": 5,
        "add_patriarch_authority": 0.1,
        "add_piety": 5,
        "add_karma": 5,
    }
    for key, cap in caps.items():
        combined = clamp_effect(combined, key, cap)

    # Power-cost penalties: cap the multi-seat "national" values at 20.
    for key in ("adm_power_cost", "dip_power_cost", "mil_power_cost"):
        combined = clamp_effect(combined, key, 20)

    if "add_years_of_income" in combined:
        raise RuntimeError("unbounded add_years_of_income still present after refactor")
    if "add_stability" in combined:
        raise RuntimeError("stability penalty still present after refactor")
    if not brace_balanced(combined):
        raise RuntimeError("consolidated parliament bribes braces unbalanced")

    dst_dir = SOURCE / "common" / "parliament_bribes"
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / "00_parliament_bribes.txt"
    dst.write_text(combined, encoding="utf-8", newline="\n")
    # Empty overrides for every vanilla file name (including a defensive
    # 00_parliament_bribes.txt-style loader is not needed: our file is new).
    for vf in vanilla_files:
        (dst_dir / vf.name).write_text(
            f"# Overridden by 00_parliament_bribes.txt (EU4 Rework Republic/Parliament rework).\n",
            encoding="utf-8",
            newline="\n",
        )
    print(f"Wrote {dst} and {len(vanilla_files)} override stubs")


# ---------------------------------------------------------------------------
# 3. Government reforms: the documented -40 fix and Tier 6-10 competitiveness
# ---------------------------------------------------------------------------

def find_top_block(text: str, name: str) -> tuple[int, int]:
    m = re.search(rf"(?m)^{re.escape(name)}\s*=\s*\{{", text)
    if not m:
        raise RuntimeError(f"reform block not found: {name}")
    start = m.start()
    depth = 0
    for i in range(m.end() - 1, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return start, i + 1
    raise RuntimeError(f"unclosed reform block: {name}")


def replace_in_block(text: str, name: str, old: str, new: str) -> str:
    s, e = find_top_block(text, name)
    block = text[s:e]
    if old not in block:
        raise RuntimeError(f"{name}: expected token not found: {old!r}")
    block = block.replace(old, new, 1)
    return text[:s] + block + text[e:]


def add_modifiers(text: str, name: str, additions: list[str]) -> str:
    s, e = find_top_block(text, name)
    block = text[s:e]
    m = re.search(r"(?m)^(\t+)modifiers\s*=\s*\{[ \t]*\n", block)
    if not m:
        raise RuntimeError(f"{name}: modifiers block not found")
    for line in additions:
        key = line.split("=")[0].strip()
        if re.search(rf"(?m)^\s*{re.escape(key)}\s*=", block):
            raise RuntimeError(f"{name}: modifier already present: {key}")
    insert_at = m.end()
    indent = m.group(1) + "\t"
    addition_text = "".join(f"{indent}{line}\n" for line in additions)
    block = block[:insert_at] + addition_text + block[insert_at:]
    return text[:s] + block + text[e:]


BOOSTS_REPUBLICS = {
    "administrative_divisions_reform": [
        "administrative_efficiency = 0.05",
        "governing_capacity_modifier = 0.10",
        "development_cost = -0.05",
    ],
    "provincial_governments_reform": [
        "governing_capacity_modifier = 0.10",
        "development_cost = -0.05",
    ],
    "union_of_states_reform": [
        "advisor_cost = -0.10",
    ],
    "cultural_administration_reform": [
        "governing_capacity_modifier = 0.10",
    ],
    "presidential_reform": [
        "administrative_efficiency = 0.05",
        "advisor_cost = -0.10",
    ],
    "estate_council_reform": [
        "administrative_efficiency = 0.05",
        "advisor_cost = -0.10",
    ],
    "attorney_general_reform": [
        "administrative_efficiency = 0.05",
        "advisor_cost = -0.10",
    ],
    "legislative_assembly_reform": [
        "administrative_efficiency = 0.05",
        "governing_capacity_modifier = 0.10",
    ],
    "national_constituent_reform": [
        "administrative_efficiency = 0.05",
        "governing_capacity_modifier = 0.10",
    ],
    "two_chamber_reform": [
        "administrative_efficiency = 0.05",
        "governing_capacity_modifier = 0.10",
    ],
    "broaden_executive_powers_reform": [
        "administrative_efficiency = 0.05",
    ],
    "reinforce_republican_values_reform": [
        "administrative_efficiency = 0.05",
        "advisor_cost = -0.10",
    ],
    "federal_senate_reform": [
        "administrative_efficiency = 0.05",
        "governing_capacity_modifier = 0.10",
    ],
}

BOOSTS_COMMON = {
    "parliamentary_reform": [
        "administrative_efficiency = 0.05",
        "governing_capacity_modifier = 0.10",
        "advisor_cost = -0.10",
    ],
}


def materialize_reforms() -> None:
    src = GAME / "common" / "government_reforms"
    rep_text = read_vanilla(src / "02_government_reforms_republics.txt")
    common_text = read_vanilla(src / "06_government_reforms_common.txt")

    # --- absolutism: remove the -40 base hole and soften extreme mid/late penalties
    rep_text = replace_in_block(rep_text, "republic_mechanic", "max_absolutism = -40", "max_absolutism = -15")
    rep_text = replace_in_block(rep_text, "frequent_elections_reform", "max_absolutism = -10", "max_absolutism = -5")
    rep_text = replace_in_block(rep_text, "estate_council_reform", "max_absolutism = -25", "max_absolutism = -10")
    rep_text = replace_in_block(
        rep_text, "consolidate_power_into_different_candidates_reform", "max_absolutism = -20", "max_absolutism = -10"
    )

    for name, additions in BOOSTS_REPUBLICS.items():
        rep_text = add_modifiers(rep_text, name, additions)
    for name, additions in BOOSTS_COMMON.items():
        common_text = add_modifiers(common_text, name, additions)

    if "max_absolutism = -40" in rep_text:
        raise RuntimeError("-40 absolutism penalty still present")
    if not brace_balanced(rep_text) or not brace_balanced(common_text):
        raise RuntimeError("government reforms braces unbalanced")

    dst = SOURCE / "common" / "government_reforms"
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "02_government_reforms_republics.txt").write_text(rep_text, encoding="utf-8", newline="\n")
    (dst / "06_government_reforms_common.txt").write_text(common_text, encoding="utf-8", newline="\n")
    print(f"Wrote {dst / '02_government_reforms_republics.txt'} and 06_government_reforms_common.txt")


def main() -> int:
    if not GAME.is_dir():
        raise SystemExit(f"EU4 game directory not found: {GAME}")
    materialize_elections()
    materialize_bribes()
    materialize_reforms()
    print("Reproducible Republic/Parliament vanilla-derived materialisation complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
