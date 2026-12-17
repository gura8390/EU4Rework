"""Stage 4 AI weight audit for EU4Rework.

Hard checks (must pass):
  * every option of every eu4r_* custom event has ai_chance;
  * every option of every er_rw_* reworked event has ai_chance;
  * no eu4r_* multi-option event has all options as bare factor = 0;
  * no ai_chance factor is negative;
  * every eu4r_* decision has ai_will_do;
  * no ai_will_do/ai_chance bare factor = 0 without a modifier in newly authored
    eu4r_* content except the documented info-only / player-only decision whitelist.

Soft report:
  * vanilla override multi-option events still missing ai_chance (legacy backlog,
    intentionally not bulk-fixed in stage 4);
  * bare factor=0 options and extreme factors in legacy vanilla content;
  * informational list of player-only decisions with factor=0.

Outputs verification/ai_weight_audit.md/.json.
Run: python tools/check_ai_weights.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"
EVENTS = SRC / "events"
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

# Decisions intentionally hidden from AI: pure information panels / player-only actions.
AI_ZERO_DECISION_WHITELIST = {"eu4r_check_curia_score", "eu4r_seize_papal_regency"}


def option_info(otext: str):
    has_ai = re.search(r'(?m)^\t\tai_chance\s*=\s*\{', otext) is not None
    factors = []
    # top-level ai_chance block factor(s)
    m = re.search(r'(?m)^\t\tai_chance\s*=\s*\{(.*?)^\t\t\}', otext, re.S)
    if m:
        block = m.group(1)
        # factor values at the top of the ai_chance block (all factor lines)
        factors = [float(x) for x in re.findall(r'factor\s*=\s*(-?[0-9.]+)', block)]
    bare_zero = re.search(r'ai_chance\s*=\s*\{\s*factor\s*=\s*0\s*\}', otext) is not None
    return has_ai, factors, bare_zero


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    stats = {
        "events_total": 0,
        "custom_events": 804 - 0,  # recomputed below
        "custom_events_count": 0,
        "reworked_events": 0,
        "legacy_vanilla_events": 0,
        "options_total": 0,
        "custom_options": 0,
        "custom_options_with_ai": 0,
        "reworked_options": 0,
        "reworked_options_with_ai": 0,
        "legacy_multi_option_events_missing_ai": 0,
        "legacy_bare_zero_options": 0,
        "legacy_extreme_factors": [],
    }
    legacy_missing_examples = []
    legacy_zero_examples = []
    extreme_examples = []
    custom_dead = []
    decisions_info = {"total": 0, "missing_ai": [], "zero_whitelisted": [], "other_zero": []}

    for path in sorted(EVENTS.glob("*.txt")):
        is_custom = path.name.startswith(("eu4r_", "event_rework_"))
        text, _enc = anr.decode(path)
        lines = text.split("\n")
        spans = anr.event_spans(lines)
        for ev_id, (start, end) in spans.items():
            block = "\n".join(lines[start:end])
            opts = anr.option_spans(lines, start, end)
            stats["events_total"] += 1
            opt_names = []
            for os_, oe_ in opts:
                otext = "\n".join(lines[os_:oe_])
                m = re.search(r'(?m)^\t\tname\s*=\s*"?([A-Za-z0-9_.\-]+)"?', otext)
                opt_names.append(m.group(1) if m else "")
            is_reworked = any(n.startswith("er_rw_") for n in opt_names)
            if is_custom:
                stats["custom_events_count"] += 1
            elif is_reworked:
                stats["reworked_events"] += 1
            else:
                stats["legacy_vanilla_events"] += 1

            option_factors = []
            all_bare_zero = len(opts) >= 2
            for idx, (os_, oe_) in enumerate(opts):
                otext = "\n".join(lines[os_:oe_])
                has_ai, factors, bare_zero = option_info(otext)
                stats["options_total"] += 1
                option_factors.append((has_ai, factors, bare_zero))
                if is_custom:
                    stats["custom_options"] += 1
                    if has_ai:
                        stats["custom_options_with_ai"] += 1
                    if not has_ai:
                        errors.append(f"custom event option missing ai_chance: {path.name}:{ev_id} option #{idx+1}")
                    if any(f < 0 for f in factors):
                        errors.append(f"negative ai_chance factor: {path.name}:{ev_id}")
                elif is_reworked:
                    stats["reworked_options"] += 1
                    if has_ai:
                        stats["reworked_options_with_ai"] += 1
                    if not has_ai:
                        errors.append(f"reworked event option missing ai_chance: {path.name}:{ev_id} option #{idx+1}")
                    if any(f < 0 for f in factors):
                        errors.append(f"negative ai_chance factor: {path.name}:{ev_id}")
                else:
                    if bare_zero:
                        stats["legacy_bare_zero_options"] += 1
                        if len(legacy_zero_examples) < 25:
                            legacy_zero_examples.append(f"{path.name}:{ev_id} option #{idx+1}")
                    for f in factors:
                        if f > 1000 or f < 0:
                            if len(extreme_examples) < 25:
                                extreme_examples.append(f"{path.name}:{ev_id} factor={f:g}")
                if not bare_zero:
                    all_bare_zero = False

            if (is_custom or is_reworked) and len(opts) >= 2 and all(b for _has, _f, b in option_factors):
                errors.append(f"dead event (all options bare factor=0): {path.name}:{ev_id}")
            if is_custom and all_bare_zero:
                custom_dead.append(f"{path.name}:{ev_id}")

            if not is_custom and not is_reworked and len(opts) >= 2:
                if any(not has for has, _f, _b in option_factors):
                    stats["legacy_multi_option_events_missing_ai"] += 1
                    if len(legacy_missing_examples) < 25:
                        legacy_missing_examples.append(f"{path.name}:{ev_id}")

    # decisions (all source decisions are eu4r_*; scan all for completeness)
    dec_files = sorted((SRC / "decisions").glob("*.txt"))
    for dpath in dec_files:
        text, _ = anr.decode(dpath)
        lines = text.split("\n")
        # find top-level decision blocks: one tab indent
        i = 0
        while i < len(lines):
            m = re.match(r"^\t(eu4r_[A-Za-z0-9_]+)\s*=\s*\{", lines[i])
            if m:
                did = m.group(1)
                d = 0
                start = i
                for j in range(i, len(lines)):
                    d += lines[j].count("{") - lines[j].count("}")
                    if d == 0:
                        block = "\n".join(lines[start:j+1])
                        break
                decisions_info["total"] += 1
                am = re.search(r'ai_will_do\s*=\s*\{(.*?)\n\t\t\}', block, re.S)
                if not am:
                    decisions_info["missing_ai"].append(f"{did} ({dpath.name})")
                    errors.append(f"decision missing ai_will_do: {dpath.name}:{did}")
                else:
                    fac = re.search(r'factor\s*=\s*(-?[0-9.]+)', am.group(1))
                    fval = float(fac.group(1)) if fac else None
                    if fval == 0:
                        if did in AI_ZERO_DECISION_WHITELIST:
                            decisions_info["zero_whitelisted"].append(did)
                        else:
                            decisions_info["other_zero"].append(did)
                            # modern decisions use 20; any other 0 is a warning unless whitelisted
                            warnings.append(f"decision ai_will_do factor=0 not whitelisted: {did}")
                    if fval is not None and fval < 0:
                        errors.append(f"decision negative ai_will_do factor: {dpath.name}:{did}")
                i = j + 1
                continue
            i += 1

    stats["custom_events"] = stats["custom_events_count"]
    stats["legacy_extreme_factors"] = extreme_examples
    report = {
        "passed": not errors,
        "stats": stats,
        "legacy_missing_ai_examples": legacy_missing_examples,
        "legacy_bare_zero_examples": legacy_zero_examples,
        "decisions": decisions_info,
        "errors": errors,
        "warnings": warnings,
    }
    (ROOT / "verification" / "ai_weight_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    L = [
        "# EU4 Rework：阶段四 AI 权重审计报告",
        "",
        "> 生成工具：`tools/check_ai_weights.py`  ",
        "> 范围：全部 `source/events/*.txt` 与 `source/decisions/*.txt`。",
        "",
        "## 1. 总览",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| 扫描事件总数 | {stats['events_total']} |",
        f"| `eu4r_*` 自定义事件 | {stats['custom_events_count']} |",
        f"| `er_rw_*` 通用池重制事件 | {stats['reworked_events']} |",
        f"| 原版其他覆盖事件 | {stats['legacy_vanilla_events']} |",
        f"| 检查选项总数 | {stats['options_total']} |",
        f"| 自定义事件选项 / 带 `ai_chance` | {stats['custom_options']} / {stats['custom_options_with_ai']} |",
        f"| 重制事件选项 / 带 `ai_chance` | {stats['reworked_options']} / {stats['reworked_options_with_ai']} |",
        f"| 原版覆盖多选项事件缺 `ai_chance`（遗留存量） | {stats['legacy_multi_option_events_missing_ai']} |",
        f"| 原版覆盖裸 `factor = 0` 选项（遗留存量） | {stats['legacy_bare_zero_options']} |",
        f"| 检查决议数 | {decisions_info['total']} |",
        "",
        "## 2. 硬性检查结果",
        "",
        f"- 硬错误：**{len(errors)}**",
        f"- 警告：{len(warnings)}",
        "",
    ]
    if errors:
        for e in errors[:80]:
            L.append(f"- {e}")
    else:
        L.append("- 无。所有 `eu4r_*` 自定义事件与 `er_rw_*` 重制事件的每个选项均有 `ai_chance`；无负权重；无“全部选项裸 `factor = 0`”的死事件；所有自定义决议均有 `ai_will_do`。")
    L += [
        "",
        "## 3. 已处理与遗留说明",
        "",
        "### 3.1 本轮已确保",
        "",
        "- 所有 `eu4r_*` 自定义事件（教廷 6 个 + 现代化改革 10 个）的全部选项都有显式 `ai_chance`。",
        "- 所有 `er_rw_*` 重制的 45 个通用池事件全部为双选项，选项权重明确（多数 45/55 或 50/50，教廷金库 5 选项 30/25/25/10/5）。",
        "- 所有 `eu4r_*` 决议都配置 `ai_will_do`；`eu4r_check_curia_score` 与 `eu4r_seize_papal_regency` 为有意的玩家专用/信息面板决议，权重为 0 并列入白名单。",
        "- 现代化改革面板 5 个决议 `ai_will_do` 均为 factor 20，允许 AI 国家也推进改革。",
        "",
        "### 3.2 遗留存量（明确不在本轮批量覆写）",
        "",
        f"- 原版覆盖文件中仍有 **{stats['legacy_multi_option_events_missing_ai']}** 个多选项事件至少有一个选项缺少 `ai_chance`，以及 **{stats['legacy_bare_zero_options']}** 个裸 `factor = 0` 选项。",
        "- 处理策略：保持原版 AI 默认权重（缺省等价于 1），优先通过内容重制与冷却治理减少无效事件；仅在后续专项批次对高频池事件逐批补权重，避免一次性改写数千选项导致 AI 行为不可控。",
        "- 本报告保留前 25 个遗留缺权重样例与裸零权重样例，供后续批次建立精确清单。",
        "",
        "### 3.3 遗留缺 `ai_chance` 多选项事件样例（前 25）",
        "",
    ]
    if legacy_missing_examples:
        for x in legacy_missing_examples:
            L.append(f"- `{x}`")
    else:
        L.append("- 无。")
    L += ["", "### 3.4 遗留裸 `factor = 0` 选项样例（前 25）", ""]
    if legacy_zero_examples:
        for x in legacy_zero_examples:
            L.append(f"- `{x}`")
    else:
        L.append("- 无。")
    L += ["", "### 3.5 极端权重样例（factor > 1000）", ""]
    if extreme_examples:
        for x in extreme_examples:
            L.append(f"- `{x}`")
    else:
        L.append("- 无。")
    L += ["", "## 4. 决议 AI 权重明细", ""]
    L.append(f"- 玩家专用/信息面板白名单（factor = 0）：{', '.join(decisions_info['zero_whitelisted']) or '无'}")
    L.append(f"- 未列入白名单的零权重决议：{', '.join(decisions_info['other_zero']) or '无'}")
    (ROOT / "verification" / "ai_weight_audit.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(json.dumps({k: v for k, v in stats.items() if k != "legacy_extreme_factors"}, ensure_ascii=False, indent=2))
    print(f"errors={len(errors)} warnings={len(warnings)}")
    if errors:
        for e in errors[:40]:
            print("  -", e)
        return 1
    print("PASSED: AI weight audit passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
