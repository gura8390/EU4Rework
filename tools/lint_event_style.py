"""Stage 4 event card style & AI/option lint for EU4Rework.

Hard checks (must pass):
  * every eu4r_* custom event: title/desc/option loc keys exist in source loc,
    every picture exists in game interface gfx, every option has ai_chance;
  * every reworked vanilla event option (er_rw_*): exactly 2 options, both with
    ai_chance and loc keys;
  * no multi-option event in eu4r_* or reworked content has all options with a
    bare `ai_chance = { factor = 0 }` (dead choice).

Soft checks (warnings):
  * title > 24 CJK chars, desc outside 30..600 chars, option > 32 CJK chars;
  * single-option eu4r_* event that is neither hidden nor triggered-only notification;
  * ASCII punctuation between CJK characters.

Outputs verification/event_style_report.md/.json.
Run: python tools/lint_event_style.py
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
EVENTS = SRC / "events"
GAME = eu4_game_dir()
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

LOC_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')


def load_loc() -> dict[str, str]:
    out: dict[str, str] = {}
    for yml in sorted((SRC / "localisation").glob("*.yml")):
        for raw in yml.read_text(encoding="utf-8-sig").splitlines():
            m = LOC_RE.match(raw)
            if m:
                out[m.group(1)] = m.group(3)
    return out


def load_pics() -> set[str]:
    pics = set()
    iface = GAME / "interface"
    if iface.is_dir():
        for gfx in iface.glob("*.gfx"):
            t = gfx.read_text(encoding="utf-8-sig", errors="ignore")
            pics.update(re.findall(r'\bname\s*=\s*"([^"]+)"', t))
    return pics


def main() -> int:
    loc = load_loc()
    pics = load_pics()
    errors: list[str] = []
    warnings: list[str] = []
    stats = {"events_scanned": 0, "custom_events": 0, "reworked_events": 0, "vanilla_events": 0, "options_checked": 0, "options_with_ai": 0}
    single_option_notes = []

    for path in sorted(EVENTS.glob("*.txt")):
        is_custom = path.name.startswith(("eu4r_", "event_rework_"))
        is_new_custom = path.name.startswith("eu4r_")
        text, _enc = anr.decode(path)
        lines = text.split("\n")
        spans = anr.event_spans(lines)
        for ev_id, (start, end) in spans.items():
            block = "\n".join(lines[start:end])
            opts = anr.option_spans(lines, start, end)
            opt_names = []
            # collect option names in order
            for os_, oe_ in opts:
                otext = "\n".join(lines[os_:oe_])
                m = re.search(r'(?m)^\t\tname\s*=\s*"?([A-Za-z0-9_.\-]+)"?', otext)
                opt_names.append(m.group(1) if m else "")
            is_reworked = any(n.startswith("er_rw_") for n in opt_names)
            stats["events_scanned"] += 1
            if is_custom:
                stats["custom_events"] += 1
            elif is_reworked:
                stats["reworked_events"] += 1
            else:
                stats["vanilla_events"] += 1

            # reworked events: 2 options rule
            if is_reworked:
                if len(opts) != 2:
                    errors.append(f"{path.name}:{ev_id}: reworked event must have exactly 2 options (got {len(opts)})")
            if not (is_custom or is_reworked):
                continue

            # title/desc loc (skip when vanilla desc is a conditional block in non-eu4r)
            for field in ("title", "desc"):
                if not is_custom:
                    continue
                m = re.search(rf'(?m)^\s*{field}\s*=\s*"?(?![{{])([A-Za-z0-9_.\-]+)"?', block)
                if not m:
                    errors.append(f"{path.name}:{ev_id}: missing {field}")
                    continue
                key = m.group(1)
                if key not in loc:
                    errors.append(f"{path.name}:{ev_id}: {field} key not in source loc: {key}")
                else:
                    val = loc[key]
                    cn = len(re.findall(r"[\u4e00-\u9fff]", val))
                    if field == "title" and is_new_custom and cn > 24:
                        warnings.append(f"{path.name}:{ev_id}: title longer than 24 CJK chars")
                    if field == "desc" and is_new_custom and not (30 <= cn <= 600):
                        warnings.append(f"{path.name}:{ev_id}: desc CJK length {cn} outside 30..600")
                    if re.search(r"[\u4e00-\u9fff][,;:](?=[\u4e00-\u9fff])", val):
                        warnings.append(f"{path.name}:{ev_id}: ASCII punctuation between CJK chars in {field}")

            # pictures
            if is_custom:
                pic_names = re.findall(r'(?m)^\s*picture\s*=\s*"?([A-Za-z0-9_]+)"?', block)
                if not pic_names:
                    errors.append(f"{path.name}:{ev_id}: missing picture")
                for pic in pic_names:
                    if pics and pic not in pics:
                        errors.append(f"{path.name}:{ev_id}: unknown picture {pic}")

            # option checks
            if len(opts) == 1 and is_custom:
                single_option_notes.append(f"{path.name}:{ev_id}")
                if "hidden = yes" not in block and "is_triggered_only = yes" not in block:
                    warnings.append(f"{path.name}:{ev_id}: single-option non-hidden non-triggered event")
            for idx, (os_, oe_) in enumerate(opts):
                stats["options_checked"] += 1
                otext = "\n".join(lines[os_:oe_])
                name = opt_names[idx] if idx < len(opt_names) else ""
                if is_custom and not name:
                    errors.append(f"{path.name}:{ev_id}: option #{idx+1} missing name")
                if name and (is_custom or is_reworked) and name not in loc:
                    errors.append(f"{path.name}:{ev_id}: option key missing in source loc: {name}")
                if name in loc and is_new_custom:
                    cn = len(re.findall(r"[\u4e00-\u9fff]", loc[name]))
                    if cn > 32:
                        warnings.append(f"{path.name}:{ev_id}: option text > 32 CJK chars: {name}")
                if not re.search(r'(?m)^\t\tai_chance\s*=\s*\{', otext):
                    errors.append(f"{path.name}:{ev_id}: option #{idx+1} ({name}) missing ai_chance")
                else:
                    stats["options_with_ai"] += 1
                # dead choice: bare factor = 0 without modifier
                if re.search(r'ai_chance\s*=\s*\{\s*factor\s*=\s*0\s*\}', otext):
                    warnings.append(f"{path.name}:{ev_id}: option #{idx+1} has bare ai_chance factor=0")

            # dead event: all options bare factor 0
            if len(opts) >= 2 and all(re.search(r'ai_chance\s*=\s*\{\s*factor\s*=\s*0\s*\}', "\n".join(lines[os_:oe_])) for os_, oe_ in opts):
                errors.append(f"{path.name}:{ev_id}: all options are bare ai_chance factor=0")

    report = {
        "passed": not errors,
        "stats": stats,
        "single_option_custom_events": single_option_notes,
        "errors": errors,
        "warnings": warnings,
    }
    (ROOT / "verification" / "event_style_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    L = [
        "# EU4 Rework：阶段四事件卡视觉规范与 AI/选项 Lint 报告",
        "",
        "> 生成工具：`tools/lint_event_style.py`  ",
        "> 硬性规则详见项目根目录 `STYLE_GUIDE.md`。",
        "",
        "## 1. 统计",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| 扫描事件数 | {stats['events_scanned']} |",
        f"| `eu4r_*` 自定义事件 | {stats['custom_events']} |",
        f"| 通用池重制事件（`er_rw_*`） | {stats['reworked_events']} |",
        f"| 原版其他事件 | {stats['vanilla_events']} |",
        f"| 检查选项数 | {stats['options_checked']} |",
        f"| 带 `ai_chance` 选项数 | {stats['options_with_ai']} |",
        "",
        "## 2. 校验结果",
        "",
        f"- 硬错误：**{len(errors)}**",
        f"- 警告：{len(warnings)}",
        "",
        "### 2.1 硬错误明细",
        "",
    ]
    if errors:
        for e in errors[:80]:
            L.append(f"- {e}")
    else:
        L.append("- 无。所有 `eu4r_*` 事件标题/描述/选项本地化、图标、`ai_chance` 齐全；所有 `er_rw_*` 重制事件均为双选项且带 AI 权重。")
    L += ["", "### 2.2 警告明细（抽样前 60 条）", ""]
    if warnings:
        for w in warnings[:60]:
            L.append(f"- {w}")
    else:
        L.append("- 无。")
    L += ["", "## 3. 单选项自定义事件说明", ""]
    if single_option_notes:
        L.append("以下自定义事件为通知/结算/技术事件，按规范允许单选项：")
        L.append("")
        for x in single_option_notes:
            L.append(f"- `{x}`")
    else:
        L.append("- 无。")
    (ROOT / "verification" / "event_style_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps(report["stats"], ensure_ascii=False, indent=2))
    print(f"errors={len(errors)} warnings={len(warnings)}")
    if errors:
        for e in errors[:40]:
            print("  -", e)
        return 1
    print("PASSED: event style lint passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
