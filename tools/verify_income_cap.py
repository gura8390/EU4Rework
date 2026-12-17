"""Verify every generated `# ER income cap` block is arithmetically consistent.

Re-derives the expected monthly-income ceiling and `add_treasury` amount from the
original `add_years_of_income` value kept in the fallback branch and compares it with
what is actually written in the override files.

Usage:
    python tools/verify_income_cap.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "source" / "events"

BANDS = ((0.15, 80, 960), (0.35, 100, 1200), (0.75, 120, 1440), (float("inf"), 150, 1800))
MARKER = "# ER income cap"

BLOCK_RE = re.compile(
    r"if = \{ # ER income cap\s*\n"
    r"\s*limit = \{ monthly_income = (?P<cap>\d+) \}\s*\n"
    r"\s*add_treasury = (?P<amount>-?\d+)\s*\n"
    r"\s*\}\s*\n"
    r"\s*else = \{ # ER income cap\s*\n"
    r"\s*add_years_of_income = (?P<value>-?[0-9.]+)\s*(?:#[^\n]*)?\n"
    r"\s*\}",
)

INLINE_RE = re.compile(
    r"else = \{ # ER income cap\s*\n"
    r"\s*if = \{ limit = \{ monthly_income = (?P<cap>\d+) \} add_treasury = (?P<amount>-?\d+) \}\s*\n"
    r"\s*else = \{ add_years_of_income = (?P<value>-?[0-9.]+) \}\s*\n"
    r"\s*\}",
)

WEIGHT_RE = re.compile(
    r"(\d+) = \{ # ER income cap\s*\n"
    r"\s*if = \{\s*\n"
    r"\s*limit = \{ monthly_income = (?P<cap>\d+) \}\s*\n"
    r"\s*add_treasury = (?P<amount>-?\d+)\s*\n"
    r"\s*\}\s*\n"
    r"\s*else = \{ add_years_of_income = (?P<value>-?[0-9.]+) \}\s*\n"
    r"\s*\}",
)

OWNER_RE = re.compile(
    r"owner = \{ # ER income cap\s*\n"
    r"\s*if = \{\s*\n"
    r"\s*limit = \{ monthly_income = (?P<cap>\d+) \}\s*\n"
    r"\s*add_treasury = (?P<amount>-?\d+)\s*\n"
    r"\s*\}\s*\n"
    r"\s*else = \{ add_years_of_income = (?P<value>-?[0-9.]+) \}\s*\n"
    r"\s*\}",
)


def round_half_away(value: float) -> int:
    return int(value + 0.5) if value >= 0 else -int(-value + 0.5)


def expected(value: float) -> tuple[int, int]:
    magnitude = abs(value)
    for ceil_abs, cap, baseline in BANDS:
        if magnitude <= ceil_abs:
            return cap, round_half_away(value * baseline)
    raise AssertionError("unreachable")


def main() -> int:
    total = 0
    errors: list[str] = []
    for path in sorted(p for p in EVENTS.glob("*.txt") if not p.name.startswith("event_rework_")):
        text = path.read_bytes().decode("cp1252", errors="replace")
        seen = 0
        for regex in (BLOCK_RE, INLINE_RE, WEIGHT_RE, OWNER_RE):
            for m in regex.finditer(text):
                seen += 1
                value = float(m.group("value"))
                cap, amount = expected(value)
                if int(m.group("cap")) != cap or int(m.group("amount")) != amount:
                    line = text[: m.start()].count("\n") + 1
                    errors.append(
                        f"{path.name}:{line}: add_years_of_income={value:g} "
                        f"expected cap={cap} amount={amount}, got cap={m.group('cap')} amount={m.group('amount')}"
                    )
        total += seen
        if seen:
            print(f"{path.name:28s} verified blocks={seen:3d}")
    print(f"\nverified {total} capped blocks, {len(errors)} mismatch(es)")
    for e in errors:
        print("  -", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
