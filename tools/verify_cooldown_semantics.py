"""Verify cooldown trigger semantics across all event/decision files.

EU4 `had_country_flag = { flag = X days = N }` means "flag X was last set at least
N days ago".  Therefore a cooldown flag must be used as:

    OR = {
        NOT = { has_country_flag = X }
        had_country_flag = { flag = X days = N }
    }

The inverted form `NOT = { had_country_flag = { ... } }` allows repeated firing for
N days and then blocks forever.  This audit checks every `*_cd*` flag used with
`had_country_flag` and also requires a `clr_country_flag = X` immediately before
each `set_country_flag = X` so the timer restarts on each firing.

Run: python tools/verify_cooldown_semantics.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"

INVERTED_RE = re.compile(
    r"NOT\s*=\s*\{\s*had_country_flag\s*=\s*\{\s*flag\s*=\s*([A-Za-z0-9_]+)\s*days\s*=\s*(\d+)\s*\}\s*\}",
    re.S,
)
HAD_RE = re.compile(
    r"had_country_flag\s*=\s*\{\s*flag\s*=\s*([A-Za-z0-9_]+)\s*days\s*=\s*(\d+)\s*\}",
    re.S,
)
NOT_HAS_RE = re.compile(r"NOT\s*=\s*\{\s*has_country_flag\s*=\s*([A-Za-z0-9_]+)\s*\}", re.S)
SET_RE = re.compile(r"(?m)^(\s*)set_country_flag\s*=\s*([A-Za-z0-9_]+)\s*$")
CLEAR_RE = re.compile(r"^\s*clr_country_flag\s*=\s*([A-Za-z0-9_]+)\s*$")


def main() -> int:
    files = sorted(list((SRC / "events").glob("*.txt")) + list((SRC / "decisions").glob("*.txt")))
    texts = {}
    for p in files:
        try:
            texts[p] = p.read_text(encoding="utf-8-sig", errors="replace")
        except Exception:
            continue

    cooldown_flags: set[str] = set()
    inverted: list[dict] = []
    for p, text in texts.items():
        for m in HAD_RE.finditer(text):
            flag = m.group(1)
            if "_cd" in flag.lower():
                cooldown_flags.add(flag)
        for m in INVERTED_RE.finditer(text):
            flag = m.group(1)
            if "_cd" in flag.lower():
                inverted.append({
                    "file": str(p.relative_to(SRC)),
                    "line": text[:m.start()].count("\n") + 1,
                    "flag": flag,
                })

    errors: list[str] = []
    for item in inverted:
        errors.append(f"{item['file']}:{item['line']}: inverted cooldown for {item['flag']}")

    per_flag = {}
    for flag in sorted(cooldown_flags):
        has_or = False
        not_has = False
        had = False
        set_count = 0
        clear_count = 0
        missing_clear: list[str] = []
        for p, text in texts.items():
            if NOT_HAS_RE.search(text) and any(m.group(1) == flag for m in NOT_HAS_RE.finditer(text)):
                not_has = True
            if any(m.group(1) == flag for m in HAD_RE.finditer(text)):
                had = True
            # clear immediately before set (allow blank/comment? require previous non-empty line)
            lines = text.split("\n")
            for i, line in enumerate(lines):
                m = SET_RE.match(line)
                if not m or m.group(2) != flag:
                    continue
                set_count += 1
                prev = ""
                for j in range(i - 1, -1, -1):
                    if lines[j].strip():
                        prev = lines[j]
                        break
                cm = CLEAR_RE.match(prev)
                if cm and cm.group(1) == flag:
                    clear_count += 1
                else:
                    missing_clear.append(f"{p.relative_to(SRC)}:{i+1}")
        if not_has and had:
            has_or = True
        if not has_or:
            errors.append(f"flag {flag}: missing OR {{ NOT has_country_flag / had_country_flag }} cooldown trigger")
        if set_count == 0:
            errors.append(f"flag {flag}: no set_country_flag found")
        if missing_clear:
            errors.append(f"flag {flag}: set_country_flag without preceding clr_country_flag at {missing_clear[:5]}")
        per_flag[flag] = {
            "or_trigger": has_or,
            "not_has_trigger": not_has,
            "had_flag_trigger": had,
            "set_count": set_count,
            "clear_count": clear_count,
            "missing_clear": missing_clear,
        }

    summary = {
        "passed": not errors,
        "error_count": len(errors),
        "files_scanned": len(texts),
        "cooldown_flags": len(cooldown_flags),
        "inverted_triggers": len(inverted),
        "flags": per_flag,
        "errors": errors,
    }
    (ROOT / "verification" / "cooldown_semantics_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    md = [
        "# 冷却触发器语义审计",
        "",
        "> 工具：`tools/verify_cooldown_semantics.py`  ",
        "> 规则：`had_country_flag = { flag = X days = N }` 表示“flag X 最后一次设置至少在 N 天前”，冷却必须写成 `OR = { NOT = { has_country_flag = X } had_country_flag = { flag = X days = N } }`；禁止 `NOT = { had_country_flag = { ... } }` 反转写法。",
        "",
        f"- 扫描文件：{len(texts)} 个事件/决议文件",
        f"- 检查的冷却 flag：{len(cooldown_flags)} 个",
        f"- 反转触发器：{len(inverted)} 处",
        f"- 错误：{len(errors)} 条",
        "",
    ]
    if errors:
        md.append("## 错误")
        md.append("")
        md.extend(f"- {e}" for e in errors)
    else:
        md.append("## 结果")
        md.append("")
        md.append("- 所有 `*_cd*` 冷却 flag 均使用正确的 `OR` 语义，且每次 `set_country_flag` 前均有 `clr_country_flag`。")
    (ROOT / "verification" / "cooldown_semantics_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k not in ("flags",)}, ensure_ascii=False, indent=2))
    if errors:
        print("FAILED")
        return 1
    print("PASSED: cooldown trigger semantics verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
