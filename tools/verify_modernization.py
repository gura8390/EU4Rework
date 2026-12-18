"""Stage 1 + Stage 4 acceptance checks for EU4Rework.

Covers:
  * stage 1 batch-2 cooldown flags (16 events) and pool budget report counts;
  * stage 4 modernization reform panel: 5 decisions, 10-event chain, 15 modifiers,
    full localisation, every option ai_chance, valid event pictures;
  * stage 4 papacy tooltip additions (hidden effects now explained);
  * stage 4 reports produced by style lint / loc QA / AI audit (when present).

Run: python tools/verify_modernization.py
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
import apply_negative_rework as anr  # noqa: E402
import apply_cooldowns_batch2 as b2  # noqa: E402

LOC_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
errors: list[str] = []


def read(p: Path) -> str:
    raw = p.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def load_loc() -> dict[str, str]:
    out = {}
    for yml in (SRC / "localisation").glob("*.yml"):
        for raw in yml.read_text(encoding="utf-8-sig").splitlines():
            m = LOC_RE.match(raw)
            if m:
                out[m.group(1)] = m.group(3)
    return out


def event_spans_for(path: Path):
    text = read(path)
    lines = text.split("\n")
    return lines, anr.event_spans(lines)


def main() -> int:
    loc = load_loc()
    game_pics = set()
    for gfx in (GAME / "interface").glob("*.gfx"):
        game_pics.update(re.findall(r'\bname\s*=\s*"([^"]+)"', gfx.read_text(encoding="utf-8-sig", errors="ignore")))

    # ---- 1. batch 2 cooldown flags ----
    batch2_ok = 0
    if len(b2.BATCH2_COOLDOWNS) != 16:
        errors.append(f"batch2 must contain 16 events, got {len(b2.BATCH2_COOLDOWNS)}")
    for name, ev_id, days in b2.BATCH2_COOLDOWNS:
        path = SRC / "events" / name
        lines, spans = event_spans_for(path)
        if ev_id not in spans:
            errors.append(f"batch2 event missing: {name}:{ev_id}")
            continue
        start, end = spans[ev_id]
        block = "\n".join(lines[start:end])
        flag = "eu4r_cd_" + ev_id.replace(".", "_")
        if (f"NOT = {{ has_country_flag = {flag} }}" not in block
                or f"had_country_flag = {{ flag = {flag} days = {days} }}" not in block):
            errors.append(f"batch2 cooldown trigger missing: {name}:{ev_id}")
            continue
        opts = anr.option_spans(lines, start, end)
        sets = len(re.findall(rf"set_country_flag\s*=\s*{flag}\b", block))
        if not opts or sets < len(opts):
            errors.append(f"batch2 cooldown flag not set in every option: {name}:{ev_id}")
            continue
        batch2_ok += 1

    # ---- 2. pool budget report ----
    budget_path = ROOT / "verification" / "event_pool_budget.json"
    budget_ok = False
    if budget_path.exists():
        b = json.loads(budget_path.read_text(encoding="utf-8"))
        if b.get("periodic_random_candidate_count") == 1225 and b.get("generic_candidate_count") == 737 and b.get("processed_candidate_count") == 46 and b.get("batch2_candidate_count") == 16:
            budget_ok = True
        else:
            errors.append("event_pool_budget.json counts mismatch (expect 1225/737/46/16)")
    else:
        errors.append("missing verification/event_pool_budget.json (run audit_event_pool_budget.py)")

    # ---- 3. modernization decisions ----
    dec_path = SRC / "decisions" / "eu4r_modernization_decisions.txt"
    dec_text = read(dec_path)
    dec_lines = dec_text.split("\n")
    dec_blocks: dict[str, str] = {}
    i = 0
    while i < len(dec_lines):
        m = re.match(r"^\t(eu4r_md_[A-Za-z0-9_]+)\s*=\s*\{", dec_lines[i])
        if m:
            did = m.group(1)
            d = 0
            for j in range(i, len(dec_lines)):
                d += dec_lines[j].count("{") - dec_lines[j].count("}")
                if d == 0:
                    dec_blocks[did] = "\n".join(dec_lines[i:j + 1])
                    i = j
                    break
        i += 1
    expect_decisions = {
        "eu4r_md_census": ("eu4r_md_census", 1, "eu4r_md_census_tt"),
        "eu4r_md_academy": ("eu4r_md_academy", 2, "eu4r_md_academy_tt"),
        "eu4r_md_currency": ("eu4r_md_currency", 3, "eu4r_md_currency_tt"),
        "eu4r_md_arsenal": ("eu4r_md_arsenal", 4, "eu4r_md_arsenal_tt"),
        "eu4r_md_admin": ("eu4r_md_admin", 5, "eu4r_md_admin_tt"),
    }
    dec_ok = 0
    for did, (key, ev_num, tt_key) in expect_decisions.items():
        if did not in dec_blocks:
            errors.append(f"decision missing: {did}")
            continue
        b = dec_blocks[did]
        ok = True
        for token in (f'set_country_flag = eu4r_md_{key.split("_", 2)[2]}_active',):
            pass
        short = key
        for token in (
            f"NOT = {{ has_country_flag = {short}_done }}",
            f"NOT = {{ has_country_flag = {short}_active }}",
            "is_year = 1450",
            f"custom_tooltip = {tt_key}",
            f"country_event = {{ id = eu4r_modernization.{ev_num} }}",
            f"add_country_modifier = {{",
            f"name = {short}_interim",
            "ai_will_do = {",
            "factor = 20",
        ):
            # tolerates whitespace/newlines in the modifier block via simple token checks
            if token == "add_country_modifier = {" or token == "ai_will_do = {":
                if token.split("=")[0].strip() not in b:
                    ok = False
            elif token not in b:
                ok = False
        if f"set_country_flag = {short}_active" not in b:
            ok = False
        for suffix in ("_title", "_desc", "_tt"):
            if did + suffix not in loc:
                ok = False
        if ok:
            dec_ok += 1
        else:
            errors.append(f"decision check failed: {did}")

    # ---- 3b. decision tooltip hygiene: all complex effects must be hidden ----
    decision_tooltip_ok = 0
    decision_total = 0
    decision_tooltip_errors: list[str] = []
    for dpath in sorted((SRC / "decisions").glob("eu4r_*.txt")):
        dtext = read(dpath)
        dlines = dtext.split("\n")
        i = 0
        while i < len(dlines):
            m = re.match(r"^\t(eu4r_[A-Za-z0-9_]+)\s*=\s*\{", dlines[i])
            if not m:
                i += 1
                continue
            did = m.group(1)
            d = 0
            end = i
            for j in range(i, len(dlines)):
                d += dlines[j].count("{") - dlines[j].count("}")
                if d == 0:
                    end = j
                    break
            block = "\n".join(dlines[i:end + 1])
            decision_total += 1
            em = re.search(r"(?m)^\t\teffect\s*=\s*\{", block)
            if not em:
                decision_tooltip_errors.append(f"{did}: missing effect block")
                i = end + 1
                continue
            # extract effect block by brace counting from the `effect = {` line
            e_start_line = i + block[:em.start()].count("\n")
            depth = 0
            eff_lines = []
            for k in range(e_start_line, end + 1):
                line = dlines[k]
                eff_lines.append(line)
                depth += line.count("{") - line.count("}")
                if depth == 0:
                    break
            top_tokens = []
            depth = 0
            for k, line in enumerate(eff_lines):
                if k > 0 and depth == 1:
                    tm = re.match(r"^\t\t\t([A-Za-z_][A-Za-z0-9_]*)", line)
                    if tm and tm.group(1) not in {"#" }:
                        top_tokens.append(tm.group(1))
                depth += line.count("{") - line.count("}")
            visible = [t for t in top_tokens if t not in ("custom_tooltip", "hidden_effect")]
            if visible:
                decision_tooltip_errors.append(f"{did}: visible non-tooltip effects {visible[:5]}")
            if "custom_tooltip" not in top_tokens or "hidden_effect" not in top_tokens:
                decision_tooltip_errors.append(f"{did}: must use custom_tooltip + hidden_effect")
            for tt in re.findall(r'custom_tooltip\s*=\s*([A-Za-z0-9_.\-]+)', "\n".join(eff_lines)):
                if tt not in loc:
                    decision_tooltip_errors.append(f"{did}: custom_tooltip loc missing {tt}")
            if not any(err.startswith(did + ":") for err in decision_tooltip_errors):
                decision_tooltip_ok += 1
            i = end + 1
    for e in decision_tooltip_errors:
        errors.append("decision tooltip hygiene: " + e)

    # ---- 4. modernization events ----
    ev_path = SRC / "events" / "eu4r_modernization_events.txt"
    ev_lines, ev_spans = event_spans_for(ev_path)
    expect_ids = [f"eu4r_modernization.{n}" for n in range(1, 11)]
    ev_ok = 0
    chain_pairs = {1: 6, 2: 7, 3: 8, 4: 9, 5: 10}
    for ev_id in expect_ids:
        if ev_id not in ev_spans:
            errors.append(f"modernization event missing: {ev_id}")
            continue
        s, e = ev_spans[ev_id]
        block = "\n".join(ev_lines[s:e])
        opts = anr.option_spans(ev_lines, s, e)
        ok = True
        if len(opts) != 2:
            ok = False
        for field in ("title", "desc"):
            m = re.search(rf'(?m)^\s*{field}\s*=\s*([A-Za-z0-9_.\-]+)', block)
            if not m or m.group(1) not in loc:
                ok = False
        pm = re.search(r'(?m)^\s*picture\s*=\s*"?([A-Za-z0-9_]+)"?', block)
        if not pm or pm.group(1) not in game_pics:
            ok = False
        for os_, oe_ in opts:
            otext = "\n".join(ev_lines[os_:oe_])
            nm = re.search(r'(?m)^\t\tname\s*=\s*([A-Za-z0-9_.\-]+)', otext)
            if not nm or nm.group(1) not in loc:
                ok = False
            if not re.search(r'(?m)^\t\tai_chance\s*=\s*\{', otext):
                ok = False
        n = int(ev_id.rsplit(".", 1)[1])
        if n in chain_pairs:
            if f"country_event = {{ id = eu4r_modernization.{chain_pairs[n]} days =" not in block:
                ok = False
        # outcome events must set matching done flag
        outcome_map = {6: "census", 7: "academy", 8: "currency", 9: "arsenal", 10: "admin"}
        if n in outcome_map:
            if f"set_country_flag = eu4r_md_{outcome_map[n]}_done" not in block:
                ok = False
            if f"clr_country_flag = eu4r_md_{outcome_map[n]}_active" not in block:
                ok = False
        if ok:
            ev_ok += 1
        else:
            errors.append(f"modernization event check failed: {ev_id}")

    # ---- 5. modifiers ----
    mod_path = SRC / "common" / "event_modifiers" / "eu4r_modernization_modifiers.txt"
    mod_text = read(mod_path)
    mod_defs = re.findall(r'(?m)^([A-Za-z0-9_]+)\s*=\s*\{', mod_text)
    expected_mods = []
    for key in ("census", "academy", "currency", "arsenal", "admin"):
        expected_mods += [f"eu4r_md_{key}_interim", f"eu4r_md_{key}_legacy", f"eu4r_md_{key}_compromise"]
    mod_ok = 0
    for m in expected_mods:
        if m not in mod_defs:
            errors.append(f"modernization modifier missing: {m}")
            continue
        if m not in loc or (m + "_desc") not in loc:
            errors.append(f"modernization modifier loc missing: {m}")
            continue
        if m not in dec_text and m not in "\n".join(ev_lines):
            errors.append(f"modernization modifier never referenced: {m}")
            continue
        mod_ok += 1

    # ---- 6. papacy tooltip additions ----
    pap_text = read(SRC / "events" / "eu4r_papacy_events.txt")
    tip_ok = 0
    for suffix in ("a", "b", "c", "d"):
        key = f"eu4r_papacy.20.{suffix}.tooltip"
        if key in pap_text and key in loc:
            tip_ok += 1
        else:
            errors.append(f"papacy tooltip missing: {key}")

    # ---- 7. stage 4 reports ----
    reports = {}
    for name, fname in (
        ("style", "event_style_report.json"),
        ("loc_qa", "localisation_qa_report.json"),
        ("ai", "ai_weight_audit.json"),
    ):
        p = ROOT / "verification" / fname
        if p.exists():
            try:
                r = json.loads(p.read_text(encoding="utf-8"))
                reports[name] = bool(r.get("passed"))
                if not r.get("passed"):
                    errors.append(f"stage-4 report not passed: {fname}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"cannot parse stage-4 report {fname}: {exc}")
        else:
            errors.append(f"missing stage-4 report: {fname}")

    print("=== Stage 1 + Stage 4 verification ===")
    print(f"batch2 cooldown events:       {batch2_ok}/{len(b2.BATCH2_COOLDOWNS)}")
    print(f"pool budget report counts:    {'OK' if budget_ok else 'FAIL'}")
    print(f"modernization decisions:      {dec_ok}/5")
    print(f"modernization events:         {ev_ok}/10")
    print(f"modernization modifiers:      {mod_ok}/15")
    print(f"decision tooltip hygiene:     {decision_tooltip_ok}/{decision_total}")
    print(f"papacy custom tooltips:       {tip_ok}/4")
    print(f"stage-4 reports passed:       {sum(1 for v in reports.values() if v)}/{len(reports)}")
    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        for e in errors[:80]:
            print("  -", e)
        return 1
    print("\nPASSED: all stage 1 + stage 4 acceptance checks satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
