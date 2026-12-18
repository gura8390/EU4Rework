"""Add per-event 5-10 year cooldown flags to the audit's Top 30 spam events.

Source: VANILLA_FULL_AUDIT.md section 4.2 (periodic-pulse expected-frequency Top 30).
Only those 30 events are touched - the remaining 1,225 periodic candidates keep their
vanilla pacing.

For every listed event the script:
  * prepends the correct cooldown trigger
    `OR = { NOT = { has_country_flag = flag } had_country_flag = { flag = flag days = N } }`
    to the top-level trigger;
  * appends `clr_country_flag` + `set_country_flag = er_cd_<id>` to every option.

Cooldown durations: 1825 days (5 years), 2920 days (8 years) or 3650 days (10 years),
chosen by expected frequency / event role. The script preserves the file encoding and
line endings and is idempotent (it skips events that already contain the flag check).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "source" / "events"

# (file, event id, cooldown days)
COOLDOWNS = [
    ("PersianInfluence.txt", "promoting_art_events.3", 1825),
    ("PersianInfluence.txt", "promoting_art_events.4", 1825),
    ("PersianInfluence.txt", "promoting_art_events.5", 1825),
    ("PersianInfluence.txt", "promoting_art_events.6", 1825),
    ("PersianInfluence.txt", "promoting_art_events.7", 1825),
    ("flavorDAN.txt", "kalmar_union_events.7", 3650),
    ("flavorDAN.txt", "kalmar_union_events.8", 3650),
    ("ChineseFactions.txt", "china_events.57", 3650),
    ("ChineseFactions.txt", "china_events.47", 2920),
    ("ChineseFactions.txt", "china_events.51", 2920),
    ("ChineseFactions.txt", "china_events.54", 2920),
    ("ChineseFactions.txt", "china_events.58", 2920),
    ("ChineseFactions.txt", "china_events.60", 2920),
    ("CorruptionEvents.txt", "corruption_event.11", 3650),
    ("CorruptionEvents.txt", "corruption_event.12", 3650),
    ("CorruptionEvents.txt", "corruption_event.13", 3650),
    ("CorruptionEvents.txt", "corruption_event.14", 3650),
    ("CorruptionEvents.txt", "corruption_event.15", 3650),
    ("CorruptionEvents.txt", "corruption_event.1", 3650),
    ("EstatePrivilegesAndAgendasEvents.txt", "estate_privileges_and_agendas_events.4", 3650),
    ("EstatePrivilegesAndAgendasEvents.txt", "estate_privileges_and_agendas_events.5", 3650),
    ("FlavorGBR.txt", "flavor_gbr.103", 2920),
    ("FlavorGBR.txt", "flavor_gbr.104", 2920),
    ("FlavorGBR.txt", "flavor_gbr.105", 2920),
    ("FlavorGBR.txt", "flavor_gbr.106", 2920),
    ("FlavorGBR.txt", "flavor_gbr.107", 2920),
    ("FlavorGBR.txt", "flavor_gbr.108", 2920),
    ("FlavorGBR.txt", "flavor_gbr.109", 2920),
    ("FlavorGBR.txt", "flavor_gbr.110", 2920),
    ("FlavorGBR.txt", "flavor_gbr.111", 2920),
]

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
        path.write_bytes(text.encode("utf-8"))
    elif encoding == "utf-8-sig":
        path.write_bytes(text.encode("utf-8-sig"))
    else:
        path.write_bytes(text.encode("cp1252"))


def event_spans(lines: list[str]) -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    i = 0
    while i < len(lines):
        if EVENT_START_RE.match(lines[i]):
            depth = 0
            for j in range(i, len(lines)):
                depth += lines[j].count("{") - lines[j].count("}")
                if depth == 0:
                    block = "\n".join(lines[i:j + 1])
                    m = re.search(r"^\s*id\s*=\s*([A-Za-z0-9_.]+)", block, re.M)
                    if m:
                        out[m.group(1)] = (i, j + 1)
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
            d = 0
            for j in range(i, end):
                d += lines[j].count("{") - lines[j].count("}")
                if d == 0:
                    spans.append((i, j + 1))
                    i = j
                    break
            i += 1
            continue
        depth += line.count("{") - line.count("}")
        i += 1
    return spans


def trigger_line(lines: list[str], start: int, end: int) -> int:
    depth = 0
    for i in range(start, end):
        if depth == 1 and re.match(r"^\ttrigger\s*=\s*\{\s*$", lines[i]):
            return i
        depth += lines[i].count("{") - lines[i].count("}")
    return -1


def main() -> int:
    applied = skipped = 0
    by_file: dict[str, list[tuple[str, int]]] = {}
    for name, ev_id, days in COOLDOWNS:
        by_file.setdefault(name, []).append((ev_id, days))
    for name, entries in by_file.items():
        path = EVENTS / name
        text, encoding = decode(path)
        lines = text.split("\n")
        changed = False
        # bottom-up so line shifts from a rewritten event never invalidate earlier spans
        ordered = []
        spans = event_spans(lines)
        for ev_id, days in entries:
            if ev_id not in spans:
                raise SystemExit(f"event not found: {name}:{ev_id}")
            ordered.append((spans[ev_id][0], ev_id, days))
        for _, ev_id, days in sorted(ordered, reverse=True):
            start, end = event_spans(lines)[ev_id]
            flag = "er_cd_" + ev_id.replace(".", "_")
            block = "\n".join(lines[start:end])
            if f"had_country_flag = {{ flag = {flag}" in block:
                skipped += 1
                continue
            tline = trigger_line(lines, start, end)
            if tline < 0:
                raise SystemExit(f"no top-level trigger: {name}:{ev_id}")
            lines[tline + 1:tline + 1] = [
                "\t\tOR = {",
                f"\t\t\tNOT = {{ has_country_flag = {flag} }}",
                f"\t\t\thad_country_flag = {{ flag = {flag} days = {days} }}",
                "\t\t}",
            ]
            # recompute spans after the insertion
            start, end = event_spans(lines)[ev_id]
            opts = option_spans(lines, start, end)
            if not opts:
                raise SystemExit(f"no options: {name}:{ev_id}")
            for (os, oe) in reversed(opts):
                # closing line of the option is lines[oe-1]; insert before it
                lines[oe - 1:oe - 1] = [
                    f"\t\tclr_country_flag = {flag}",
                    f"\t\tset_country_flag = {flag}",
                ]
            applied += 1
            changed = True
        if changed:
            encode(path, "\n".join(lines), encoding)
    print(f"applied cooldown flags to {applied} event(s), skipped {skipped} already-filtered event(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
