"""Cap vanilla `add_years_of_income` effects with a monthly-income ceiling.

For every `add_years_of_income = X` effect in the vanilla override files this script emits:

    if = {
        limit = { monthly_income = <cap> }
        add_treasury = round(|X| * <baseline>)
    }
    else = {
        add_years_of_income = X
    }

Bands (|X| -> monthly income cap / yearly baseline):
    <= 0.15          ->  80 /  960
    <= 0.35          -> 100 / 1200
    <= 0.75          -> 120 / 1440
    >  0.75          -> 150 / 1800

The script preserves the source encoding (UTF-8 with/without BOM, or cp1252) and the
original line endings. It is idempotent: generated `else` blocks are tagged with
`# ER income cap` and skipped on subsequent runs.

Usage:
    python tools/apply_income_cap.py            # rewrite source/events vanilla files
    python tools/apply_income_cap.py --check    # report only, non-zero exit if uncapped
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "source" / "events"

BANDS = ((0.15, 80, 960), (0.35, 100, 1200), (0.75, 120, 1440), (float("inf"), 150, 1800))
MARKER = "ER income cap"

STANDALONE_RE = re.compile(r'^(\s*)add_years_of_income\s*=\s*(-?[0-9.]+)\s*(#.*)?$')
ELSE_INLINE_RE = re.compile(r'^(\s*)else\s*=\s*\{\s*add_years_of_income\s*=\s*(-?[0-9.]+)\s*\}\s*$')
WEIGHT_INLINE_RE = re.compile(r'^(\s*)(\d+)\s*=\s*\{\s*add_years_of_income\s*=\s*(-?[0-9.]+)\s*\}\s*$')
OWNER_INLINE_RE = re.compile(r'^(\s*)(owner)\s*=\s*\{\s*add_years_of_income\s*=\s*(-?[0-9.]+)\s*\}\s*$')


def round_half_away(value: float) -> int:
    return int(value + 0.5) if value >= 0 else -int(-value + 0.5)


def band_for(value: float) -> tuple[int, int]:
    magnitude = abs(value)
    for ceil_abs, income_cap, baseline in BANDS:
        if magnitude <= ceil_abs:
            return income_cap, baseline
    raise AssertionError("unreachable")


def strip_comment(line: str) -> str:
    in_quotes = False
    out = []
    for ch in line:
        if ch == '"':
            in_quotes = not in_quotes
        if ch == "#" and not in_quotes:
            break
        out.append(ch)
    return "".join(out)


def generated_mask(lines: list[str]) -> list[bool]:
    """Mark every line that belongs to a previously generated `# ER income cap` block."""
    mask = [False] * len(lines)
    i = 0
    total = len(lines)
    while i < total:
        code = strip_comment(lines[i])
        if MARKER not in lines[i] or "{" not in code:
            i += 1
            continue
        depth = 0
        j = i
        while j < total:
            mask[j] = True
            part = strip_comment(lines[j])
            depth += part.count("{") - part.count("}")
            j += 1
            if depth <= 0:
                break
        i = j
    return mask


def capped_block(indent: str, value: float, comment: str = "") -> list[str]:
    income_cap, baseline = band_for(value)
    amount = round_half_away(value * baseline)
    tab = "\t"
    return [
        f"{indent}if = {{ # {MARKER}",
        f"{indent}{tab}limit = {{ monthly_income = {income_cap} }}",
        f"{indent}{tab}add_treasury = {amount}",
        f"{indent}}}",
        f"{indent}else = {{ # {MARKER}",
        f"{indent}{tab}add_years_of_income = {value:g}{comment}",
        f"{indent}}}",
    ]


def decode(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def encode(path: Path, text: str, encoding: str) -> None:
    data = text.encode("utf-8") if encoding == "utf-8" else text.encode("utf-8-sig" if encoding == "utf-8-sig" else "cp1252")
    path.write_bytes(data)


def process(path: Path, check_only: bool) -> tuple[int, int, list[str]]:
    text, encoding = decode(path)
    lines = text.split("\n")
    skip = generated_mask(lines)
    out: list[str] = []
    replaced = 0
    remaining = 0
    by_band: dict[int, int] = {}

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if skip[idx] or "add_years_of_income" not in line or stripped.startswith("#"):
            out.append(line)
            continue

        m = STANDALONE_RE.match(line)
        if m:
            indent, value_s, comment = m.groups()
            value = float(value_s)
            if check_only:
                remaining += 1
                out.append(line)
            else:
                replacement = capped_block(indent, value, f" {comment}" if comment else "")
                out.extend(replacement)
                replaced += 1
                by_band[band_for(value)[0]] = by_band.get(band_for(value)[0], 0) + 1
            continue

        m = ELSE_INLINE_RE.match(line)
        if m:
            indent, value_s = m.groups()
            value = float(value_s)
            if check_only:
                remaining += 1
                out.append(line)
            else:
                income_cap, _ = band_for(value)
                amount = round_half_away(value * band_for(value)[1])
                out.extend([
                    f"{indent}else = {{ # {MARKER}",
                    f"{indent}\tif = {{ limit = {{ monthly_income = {income_cap} }} add_treasury = {amount} }}",
                    f"{indent}\telse = {{ add_years_of_income = {value:g} }}",
                    f"{indent}}}",
                ])
                replaced += 1
                by_band[income_cap] = by_band.get(income_cap, 0) + 1
            continue

        m = WEIGHT_INLINE_RE.match(line)
        if m:
            indent, weight, value_s = m.groups()
            value = float(value_s)
            if check_only:
                remaining += 1
                out.append(line)
            else:
                income_cap, baseline = band_for(value)
                amount = round_half_away(value * baseline)
                out.extend([
                    f"{indent}{weight} = {{ # {MARKER}",
                    f"{indent}\tif = {{",
                    f"{indent}\t\tlimit = {{ monthly_income = {income_cap} }}",
                    f"{indent}\t\tadd_treasury = {amount}",
                    f"{indent}\t}}",
                    f"{indent}\telse = {{ add_years_of_income = {value:g} }}",
                    f"{indent}}}",
                ])
                replaced += 1
                by_band[income_cap] = by_band.get(income_cap, 0) + 1
            continue

        m = OWNER_INLINE_RE.match(line)
        if m:
            indent, scope, value_s = m.groups()
            value = float(value_s)
            if check_only:
                remaining += 1
                out.append(line)
            else:
                income_cap, baseline = band_for(value)
                amount = round_half_away(value * baseline)
                out.extend([
                    f"{indent}{scope} = {{ # {MARKER}",
                    f"{indent}\tif = {{",
                    f"{indent}\t\tlimit = {{ monthly_income = {income_cap} }}",
                    f"{indent}\t\tadd_treasury = {amount}",
                    f"{indent}\t}}",
                    f"{indent}\telse = {{ add_years_of_income = {value:g} }}",
                    f"{indent}}}",
                ])
                replaced += 1
                by_band[income_cap] = by_band.get(income_cap, 0) + 1
            continue

        print(f"  WARN unhandled occurrence in {path.name}: {line.strip()!r}")
        out.append(line)

    if not check_only and replaced:
        encode(path, "\n".join(out), encoding)
    return replaced, remaining, [f"{cap}:{count}" for cap, count in sorted(by_band.items())]


def main() -> int:
    check_only = "--check" in sys.argv
    total = total_remaining = 0
    targets = sorted(p for p in EVENTS.glob("*.txt") if not p.name.startswith("event_rework_"))
    if not targets:
        print("no vanilla override files found in source/events")
        return 1
    for path in targets:
        replaced, remaining, bands = process(path, check_only)
        total += replaced
        total_remaining += remaining
        if replaced or remaining:
            print(f"{path.name:28s} capped={replaced:3d} remaining={remaining:3d} bands={','.join(bands) or '-'}")
    if check_only:
        print(f"\nuncapped standalone effects: {total_remaining}")
        return 1 if total_remaining else 0
    print(f"\nrewrote {total} add_years_of_income effects")
    return 0


if __name__ == "__main__":
    sys.exit(main())
