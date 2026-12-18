"""Stage 1 batch 2: cooldown flags for the next tier of high-frequency generic events.

The audit Top 30 (tools/apply_cooldowns.py) covered the highest expected-frequency
events. This batch handles the remaining generic-pool events whose expected trigger
rate is still >= 1.0 per century after Top 30:

  * CorruptionEvents: 9 events at 2.5 / century  -> 3650-day (10 year) cooldown
  * estate_led_regencies: 7 events at 1.25 / century -> 1825-day (5 year) cooldown

Each event gets the correct cooldown trigger
`OR = { NOT = { has_country_flag = flag } had_country_flag = { flag = flag days = N } }`
plus `clr_country_flag` + `set_country_flag = eu4r_cd_<id>` in every option.
The remaining lower-frequency periodic candidates are intentionally left for later
batches (see verification/event_pool_budget.md).
"""

from __future__ import annotations

import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from apply_cooldowns import decode, encode, event_spans, option_spans, trigger_line  # noqa: E402
import re  # noqa: E402

ROOT = TOOLS.parent
EVENTS = ROOT / "source" / "events"

BATCH2_COOLDOWNS = [
    # CorruptionEvents: expected 2.5 / century each, 10-year cooldown
    ("CorruptionEvents.txt", "corruption_event.2", 3650),
    ("CorruptionEvents.txt", "corruption_event.3", 3650),
    ("CorruptionEvents.txt", "corruption_event.4", 3650),
    ("CorruptionEvents.txt", "corruption_event.5", 3650),
    ("CorruptionEvents.txt", "corruption_event.6", 3650),
    ("CorruptionEvents.txt", "corruption_event.7", 3650),
    ("CorruptionEvents.txt", "corruption_event.8", 3650),
    ("CorruptionEvents.txt", "corruption_event.9", 3650),
    ("CorruptionEvents.txt", "corruption_event.10", 3650),
    # Estate-led regency: expected 1.25 / century each, 5-year cooldown
    ("estate_led_regencies.txt", "estate_regency_events.2", 1825),
    ("estate_led_regencies.txt", "estate_regency_events.3", 1825),
    ("estate_led_regencies.txt", "estate_regency_events.4", 1825),
    ("estate_led_regencies.txt", "estate_regency_events.5", 1825),
    ("estate_led_regencies.txt", "estate_regency_events.6", 1825),
    ("estate_led_regencies.txt", "estate_regency_events.7", 1825),
    ("estate_led_regencies.txt", "estate_regency_events.9", 1825),
]


def main() -> int:
    applied = skipped = 0
    by_file: dict[str, list[tuple[str, int]]] = {}
    for name, ev_id, days in BATCH2_COOLDOWNS:
        by_file.setdefault(name, []).append((ev_id, days))
    for name, entries in by_file.items():
        path = EVENTS / name
        text, encoding = decode(path)
        lines = text.split("\n")
        spans = event_spans(lines)
        ordered = []
        for ev_id, days in entries:
            if ev_id not in spans:
                raise SystemExit(f"event not found: {name}:{ev_id}")
            ordered.append((spans[ev_id][0], ev_id, days))
        changed = False
        for _, ev_id, days in sorted(ordered, reverse=True):
            start, end = event_spans(lines)[ev_id]
            flag = "eu4r_cd_" + ev_id.replace(".", "_")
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
            start, end = event_spans(lines)[ev_id]
            opts = option_spans(lines, start, end)
            if not opts:
                raise SystemExit(f"no options: {name}:{ev_id}")
            for (os, oe) in reversed(opts):
                lines[oe - 1:oe - 1] = [
                    f"\t\tclr_country_flag = {flag}",
                    f"\t\tset_country_flag = {flag}",
                ]
            applied += 1
            changed = True
        if changed:
            encode(path, "\n".join(lines), encoding)
    print(f"applied batch-2 cooldown flags to {applied} event(s), skipped {skipped} already-filtered event(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
