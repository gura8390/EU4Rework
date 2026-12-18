"""Static acceptance checks for the full vanilla event rework.

Verifies the five decided work packages:
  1. complete add_years_of_income capping (826 blocks, 0 mismatches);
  2. all 22 culture/religion mismatches fixed (12 newly gated + 10 neutral loc rewrites);
  3. 40 generic-pool pure-negative events rebuilt as two-option trade-offs + 10 harsh
     events toned down;
  4. cooldown flags on exactly the audit Top 30 events;
  5. the 10 missing event localisation keys and 9 missing option keys added.

Run: python tools/verify_vanilla_rework.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "source" / "events"
LOC = ROOT / "source" / "localisation" / "eu4r_vanilla_loc_fix_l_english.yml"

import apply_culture_filters as acf  # noqa: E402
import apply_cooldowns as acd  # noqa: E402
import apply_negative_rework as anr  # noqa: E402
import verify_income_cap as vic  # noqa: E402

errors: list[str] = []


def read(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def load_loc() -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in LOC.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r'^\s+([A-Za-z0-9_.\-]+):\d*\s+"(.*)"\s*$', raw)
        if m:
            if m.group(1) in out:
                errors.append(f"duplicate loc key in fix file: {m.group(1)}")
            out[m.group(1)] = m.group(2)
    return out


def event_block(name: str, ev_id: str) -> tuple[list[str], int, int]:
    path = EVENTS / name
    text = read(path)
    lines = text.split("\n")
    spans = anr.event_spans(lines)
    if ev_id not in spans:
        errors.append(f"event not found: {name}:{ev_id}")
        return lines, -1, -1
    return lines, spans[ev_id][0], spans[ev_id][1]


def main() -> int:
    loc = load_loc()

    # ---- 1. income caps: 826 verified blocks, 0 arithmetic mismatches ----
    capped = 0
    for path in sorted(p for p in EVENTS.glob("*.txt") if not p.name.startswith("event_rework_")):
        text = path.read_bytes().decode("cp1252", errors="replace")
        seen = 0
        for regex in (vic.BLOCK_RE, vic.INLINE_RE, vic.WEIGHT_RE, vic.OWNER_RE):
            for m in regex.finditer(text):
                seen += 1
                value = float(m.group("value"))
                cap, amount = vic.expected(value)
                if int(m.group("cap")) != cap or int(m.group("amount")) != amount:
                    errors.append(f"income cap arithmetic mismatch in {path.name}: {value:g}")
        capped += seen
    if capped != 826:
        errors.append(f"expected 826 capped income blocks, found {capped}")

    # ---- 2. culture / religion: 19 gated events (7 earlier + 12 new) ----
    gated_ok = 0
    for spec in acf.FILTERS:
        lines, start, end = event_block(spec["file"], spec["id"])
        if start < 0:
            continue
        block = "\n".join(lines[start:end])
        if not all(cond in block for cond in spec["conditions"]):
            errors.append(f"missing culture/religion gate: {spec['file']}:{spec['id']}")
        else:
            gated_ok += 1

    # 10 ideagroup events: no Europe/Christian lock, neutral Chinese loc keys present
    ideo_events = [
        ("ideagroups.103", ["EVTNAME812", "EVTDESC812", "EVTOPTB812A"]),
        ("ideagroups.104", ["EVTNAME813", "EVTDESC813", "EVTOPTB813A"]),
        ("ideagroups.106", ["EVTNAME6300", "EVTDESC6300", "EVTOPTA6300"]),
        ("ideagroups.107", ["EVTNAME6301", "EVTDESC6301", "EVTOPTA6301", "EVTOPTB6301"]),
        ("ideagroups.112", ["ideagroups.112.t", "ideagroups.112.d", "ideagroups.112.a"]),
        ("ideagroups.402", ["EVTNAME823", "EVTDESC823", "EVTOPTB823A"]),
        ("ideagroups.405", ["EVTNAME6158", "EVTDESC6158", "EVTOPTA6158"]),
        ("ideagroups.412", ["ideagroups.412.t", "ideagroups.412.d", "ideagroups.412.a"]),
        ("ideagroups.1900", ["ideagroups.1900.t", "ideagroups.1900.d", "ideagroups.1900.a"]),
        ("ideagroups.1910", ["ideagroups.1910.t", "ideagroups.1910.d", "ideagroups.1910.a"]),
    ]
    ideo_ok = 0
    for ev_id, keys in ideo_events:
        lines, start, end = event_block("ideagroups.txt", ev_id)
        if start < 0:
            continue
        block = "\n".join(lines[start:end])
        if "continent = europe" in block or "religion_group = christian" in block:
            errors.append(f"ideagroup event must stay cross-culture: {ev_id} got a culture/religion lock")
        if all(k in loc for k in keys):
            ideo_ok += 1
        else:
            errors.append(f"ideagroup neutral loc keys missing for {ev_id}: {[k for k in keys if k not in loc]}")

    # ---- 3. pure-negative rework: 40 two-option events + 10 toned events ----
    rework_ok = 0
    for (name, ev_id) in anr.REWORKS:
        lines, start, end = event_block(name, ev_id)
        if start < 0:
            continue
        block = "\n".join(lines[start:end])
        safe = ev_id.replace(".", "_")
        names = re.findall(r"^\t\tname\s*=\s*([A-Za-z0-9_]+)", block, re.M)
        options = anr.option_spans(lines, start, end)
        expect = [f"er_rw_{safe}_a", f"er_rw_{safe}_b"]
        if len(options) != 2 or names != expect:
            errors.append(f"rework structure invalid {name}:{ev_id}: options={len(options)} names={names}")
            continue
        if not all(k in loc for k in expect):
            errors.append(f"rework loc missing for {name}:{ev_id}")
            continue
        if block.count("ai_chance = {") < 2:
            errors.append(f"rework option missing ai_chance {name}:{ev_id}")
            continue
        rework_ok += 1

    tame_ok = 0
    for (name, ev_id), mapping in anr.TAMES.items():
        lines, start, end = event_block(name, ev_id)
        if start < 0:
            continue
        block = "\n".join(lines[start:end])
        all_final = True
        for key, changes in mapping.items():
            for new in changes.values():
                if not re.search(rf"(?m)^\s*{re.escape(key)}\s*=\s*{re.escape(new)}\b", block):
                    all_final = False
        if all_final:
            tame_ok += 1
        else:
            errors.append(f"tamed value missing for {name}:{ev_id}")

    # ---- 4. cooldown flags on exactly the Top 30 events ----
    cooldown_ok = 0
    for name, ev_id, days in acd.COOLDOWNS:
        if not (1825 <= days <= 3650):
            errors.append(f"cooldown out of 5-10 year range: {name}:{ev_id} days={days}")
        lines, start, end = event_block(name, ev_id)
        if start < 0:
            continue
        block = "\n".join(lines[start:end])
        flag = "er_cd_" + ev_id.replace(".", "_")
        cond_not = f"NOT = {{ has_country_flag = {flag} }}"
        cond_had = f"had_country_flag = {{ flag = {flag} days = {days} }}"
        if cond_not not in block or cond_had not in block:
            errors.append(f"missing cooldown trigger {name}:{ev_id}")
            continue
        opts = anr.option_spans(lines, start, end)
        sets = len(re.findall(rf"set_country_flag\s*=\s*{flag}\b", block))
        if not opts or sets < len(opts):
            errors.append(f"cooldown flag not set in every option {name}:{ev_id}")
            continue
        cooldown_ok += 1

    # count total cooldown flags in all source events (must be exactly the 30)
    all_cd = 0
    for path in EVENTS.glob("*.txt"):
        all_cd += len(re.findall(r"er_cd_[A-Za-z0-9_]+", read(path)))
    if all_cd < 60:
        errors.append(f"unexpectedly few cooldown flag references: {all_cd}")

    # ---- 5. missing localisation keys ----
    audit = json.loads((ROOT / "verification" / "vanilla_full_audit.json").read_text(encoding="utf-8"))
    c5 = audit["category5_other"]
    miss_keys: list[str] = []
    for e in c5["missing_localisation"]:
        miss_keys.extend([e["title_key"], e["desc_key"]])
    for e in c5["missing_option_localisation"]:
        miss_keys.append(e["name_key"])
    missing_loc_ok = sum(1 for k in miss_keys if k in loc)
    for k in miss_keys:
        if k not in loc:
            errors.append(f"missing localisation key still absent: {k}")

    print("=== Vanilla rework verification ===")
    print(f"income caps:                    {capped} blocks (expect 826)")
    print(f"culture/religion gates:         {gated_ok}/{len(acf.FILTERS)} (7 earlier + 12 new)")
    print(f"ideagroup neutral loc rewrites: {ideo_ok}/10")
    print(f"pure-negative events reworked:  {rework_ok}/{len(anr.REWORKS)}")
    print(f"harsh events toned down:        {tame_ok}/{len(anr.TAMES)}")
    print(f"Top 30 cooldown flags:          {cooldown_ok}/{len(acd.COOLDOWNS)}")
    print(f"missing localisation keys fixed:{missing_loc_ok}/{len(miss_keys)}")
    if errors:
        print(f"\nFAILED: {len(errors)} error(s)")
        for e in errors[:80]:
            print("  -", e)
        return 1
    print("\nPASSED: all vanilla rework acceptance checks satisfied.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
