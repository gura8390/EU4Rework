"""Repair inverted `had_country_flag` cooldown triggers.

EU4's `had_country_flag = { flag = X days = N }` is true when flag X was last set
at least N days ago.  A cooldown trigger must therefore be:

    OR = {
        NOT = { has_country_flag = X }
        had_country_flag = { flag = X days = N }
    }

Some generated/older content used the inverted form:

    NOT = { had_country_flag = { flag = X days = N } }

which allows the event repeatedly for the first N days after the flag is set and
then blocks it forever.  This script fixes only flags containing `_cd` (cooldown
flags), preserving intentional vanilla "not had flag within N days" conditions.
It also inserts `clr_country_flag = X` before every targeted `set_country_flag = X`
so repeated cooldown cycles restart from the current firing time.

Run: python tools/fix_cooldown_semantics.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

INVERTED_RE = re.compile(
    r"NOT\s*=\s*\{\s*had_country_flag\s*=\s*\{\s*flag\s*=\s*([A-Za-z0-9_]+)\s*days\s*=\s*(\d+)\s*\}\s*\}",
    re.S,
)
SET_RE = re.compile(r"^(\s*)set_country_flag\s*=\s*([A-Za-z0-9_]+)\s*$")
CLEAR_RE = re.compile(r"^\s*clr_country_flag\s*=\s*([A-Za-z0-9_]+)\s*$")


def is_target(flag: str) -> bool:
    return "_cd" in flag.lower()


def fix_text(text: str) -> tuple[str, int, int]:
    triggers = 0
    clears = 0

    def repl(m: re.Match[str]) -> str:
        nonlocal triggers
        flag, days = m.group(1), m.group(2)
        if not is_target(flag):
            return m.group(0)
        triggers += 1
        start = m.start()
        line_start = text.rfind("\n", 0, start) + 1
        indent = text[line_start:start]
        return (
            "OR = {\n"
            f"{indent}\tNOT = {{ has_country_flag = {flag} }}\n"
            f"{indent}\thad_country_flag = {{ flag = {flag} days = {days} }}\n"
            f"{indent}}}"
        )

    text = INVERTED_RE.sub(repl, text)

    lines = text.split("\n")
    out: list[str] = []
    for line in lines:
        m = SET_RE.match(line)
        if m:
            indent, flag = m.group(1), m.group(2)
            if is_target(flag):
                prev = out[-1] if out else ""
                cm = CLEAR_RE.match(prev)
                if not (cm and cm.group(1) == flag):
                    out.append(f"{indent}clr_country_flag = {flag}")
                    clears += 1
        out.append(line)
    return "\n".join(out), triggers, clears


def main() -> int:
    total_files = 0
    total_triggers = 0
    total_clears = 0
    changed_files = 0
    for sub in ("events", "decisions"):
        for path in sorted((SRC / sub).glob("*.txt")):
            text, encoding = anr.decode(path)
            new, triggers, clears = fix_text(text)
            if new != text:
                anr.encode(path, new, encoding)
                changed_files += 1
            total_files += 1
            total_triggers += triggers
            total_clears += clears
            if triggers or clears:
                print(f"{path.relative_to(SRC)}: triggers={triggers}, clear_before_set={clears}")
    print(f"files={total_files}, changed={changed_files}, triggers_fixed={total_triggers}, clears_added={total_clears}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
