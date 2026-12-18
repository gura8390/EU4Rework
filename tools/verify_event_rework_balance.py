"""Verify reward/frequency governance for merged EventRework custom events."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
EVENTS = ROOT / "source" / "events"
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

SHARED_FLAG = "er_custom_mtth_cd"
POS_STAB_RE = re.compile(r"^(\t+)add_stability\s*=\s*([0-9.]+)\s*$")
MAX_POS_STABILITY_EVENTS = 120
MAX_POS_STABILITY_OPTIONS = 120


def event_stats(lines):
    rows = []
    for ev_id, (s, e) in anr.event_spans(lines).items():
        block = "\n".join(lines[s:e])
        opts = anr.option_spans(lines, s, e)
        mt = re.search(r"(?m)^\tmean_time_to_happen\s*=\s*\{.*?^\s*months\s*=\s*(\d+)", block, re.S)
        pos_lines = 0
        pos_opts = 0
        pos_guard_ok = True
        all_opts_pos = bool(opts)
        max_pos_value = 0.0
        for os_, oe_ in opts:
            otext = "\n".join(lines[os_:oe_])
            vals = [float(m.group(2)) for line in lines[os_:oe_] if (m := POS_STAB_RE.match(line))]
            if vals:
                pos_opts += 1
                pos_lines += len(vals)
                max_pos_value = max(max_pos_value, *vals)
                if "NOT = { stability = 3 }" not in otext:
                    pos_guard_ok = False
            else:
                all_opts_pos = False
        rows.append({
            "id": ev_id,
            "mtth": int(mt.group(1)) if mt else None,
            "triggered_only": "is_triggered_only = yes" in block,
            "shared_flag_in_trigger": (
                f"NOT = {{ has_country_flag = {SHARED_FLAG} }}" in block
                and f"had_country_flag = {{ flag = {SHARED_FLAG} days = 365 }}" in block
            ),
            "shared_flag_in_immediate": (
                f"clr_country_flag = {SHARED_FLAG}" in block
                and f"set_country_flag = {SHARED_FLAG}" in block
            ),
            "pos_stability_options": pos_opts,
            "pos_stability_lines": pos_lines,
            "pos_stability_guard_ok": pos_guard_ok,
            "all_options_pos_stability": all_opts_pos,
            "max_pos_stability_value": max_pos_value,
            "options": len(opts),
            "block": block,
        })
    return rows


def main() -> int:
    errors: list[str] = []
    files = sorted(EVENTS.glob("event_rework_*.txt"))
    total_events = total_options = 0
    mtth_events = triggered_only = shared_cooldown_events = 0
    country_mtth = random_mtth = 0
    min_country_mtth = None
    min_random_mtth = None
    max_mtth = None
    pos_events = pos_options = 0
    all_pos_events = 0
    pos_guard_errors = 0
    pos_value_errors = 0
    stability_events = []
    file_stats = {}

    for path in files:
        text, _ = anr.decode(path)
        lines = text.split("\n")
        rows = event_stats(lines)
        is_random = path.name.startswith("event_rework_rand_")
        file_pos = 0
        for r in rows:
            total_events += 1
            total_options += r["options"]
            if r["mtth"] is not None:
                mtth_events += 1
                if r["shared_flag_in_trigger"] and r["shared_flag_in_immediate"]:
                    shared_cooldown_events += 1
                else:
                    errors.append(f"{path.name}:{r['id']}: MTTH event missing shared cooldown trigger/immediate")
                if is_random:
                    random_mtth += 1
                    min_random_mtth = r["mtth"] if min_random_mtth is None else min(min_random_mtth, r["mtth"])
                    if r["mtth"] < 960:
                        errors.append(f"{path.name}:{r['id']}: random pool MTTH {r['mtth']} < 960")
                else:
                    country_mtth += 1
                    min_country_mtth = r["mtth"] if min_country_mtth is None else min(min_country_mtth, r["mtth"])
                    if r["mtth"] < 60:
                        errors.append(f"{path.name}:{r['id']}: country MTTH {r['mtth']} < 60")
                max_mtth = r["mtth"] if max_mtth is None else max(max_mtth, r["mtth"])
            else:
                triggered_only += 1
                if SHARED_FLAG in r["block"]:
                    errors.append(f"{path.name}:{r['id']}: triggered-only event has shared random cooldown")
            if r["pos_stability_options"]:
                pos_events += 1
                pos_options += r["pos_stability_options"]
                file_pos += 1
                stability_events.append((path.name, r["id"], r["pos_stability_options"]))
                if not r["pos_stability_guard_ok"]:
                    pos_guard_errors += 1
                    errors.append(f"{path.name}:{r['id']}: positive stability option missing stability=3 guard")
                if r["max_pos_stability_value"] > 1:
                    pos_value_errors += 1
                    errors.append(f"{path.name}:{r['id']}: positive stability value > 1")
            if r["all_options_pos_stability"]:
                all_pos_events += 1
                errors.append(f"{path.name}:{r['id']}: all options still grant positive stability")
        file_stats[path.name] = {"events": len(rows), "positive_stability_events": file_pos}

    if total_events != 604:
        errors.append(f"EventRework event count changed: {total_events} (expected 604)")
    if total_options != 1812:
        errors.append(f"EventRework option count changed: {total_options} (expected 1812)")
    if mtth_events != 496:
        errors.append(f"MTTH event count changed: {mtth_events} (expected 496)")
    if triggered_only != 108:
        errors.append(f"triggered-only event count changed: {triggered_only} (expected 108)")
    if shared_cooldown_events != 496:
        errors.append(f"shared cooldown events: {shared_cooldown_events} (expected 496)")
    if pos_events > MAX_POS_STABILITY_EVENTS or pos_options > MAX_POS_STABILITY_OPTIONS:
        errors.append(f"positive stability budget exceeded: events={pos_events}, options={pos_options}")

    summary = {
        "passed": not errors,
        "error_count": len(errors),
        "files": len(files),
        "events": total_events,
        "options": total_options,
        "mtth_events": mtth_events,
        "triggered_only_events": triggered_only,
        "shared_cooldown_events": shared_cooldown_events,
        "country_mtth_events": country_mtth,
        "random_mtth_events": random_mtth,
        "min_country_mtth_months": min_country_mtth,
        "min_random_mtth_months": min_random_mtth,
        "max_mtth_months": max_mtth,
        "events_with_positive_stability": pos_events,
        "options_with_positive_stability": pos_options,
        "all_options_positive_stability_events": all_pos_events,
        "positive_stability_guard_errors": pos_guard_errors,
        "positive_stability_value_errors": pos_value_errors,
        "positive_stability_event_ids": [f"{f}:{e}" for f, e, _ in stability_events],
        "by_file": file_stats,
        "errors": errors,
    }
    (ROOT / "verification" / "event_rework_balance_report.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    md = [
        "# EventRework 自定义事件奖励与频率治理报告",
        "",
        "> 校验工具：`tools/verify_event_rework_balance.py`  ",
        "> 变更脚本：`tools/apply_event_rework_balance.py`",
        "",
        "## 校验结果",
        "",
        f"- 结果：{'PASSED' if not errors else 'FAILED'}（errors={len(errors)}）",
        f"- 事件文件：{len(files)} 个；事件：{total_events} 个；选项：{total_options} 个",
        f"- MTTH 事件：{mtth_events} 个；triggered-only 事件：{triggered_only} 个",
        f"- 共享冷却覆盖：{shared_cooldown_events}/{mtth_events} 个 MTTH 事件",
        f"- 国别 MTTH：{country_mtth} 个，最小 {min_country_mtth} 个月；随机池 MTTH：{random_mtth} 个，最小 {min_random_mtth} 个月；最大 {max_mtth} 个月",
        f"- 含正稳定选项的事件：{pos_events} 个（上限 {MAX_POS_STABILITY_EVENTS}）；正稳定选项：{pos_options} 个（上限 {MAX_POS_STABILITY_OPTIONS}）",
        f"- 所有选项都给正稳定的事件：{all_pos_events} 个（应为 0）",
        f"- 正稳定选项缺少 `NOT = {{ stability = 3 }}` 守卫：{pos_guard_errors} 个；正稳定数值 >1：{pos_value_errors} 个",
        "",
        "## 规则摘要",
        "",
        "- 国别 MTTH 事件：基础 MTTH 上调为 `max(60, round(旧值 × 2.5))` 个月；",
        "- 随机池事件：基础 MTTH 上调为 `max(960, round(旧值 × 2))` 个月；",
        "- 全部 496 个 MTTH 事件共享 `er_custom_mtth_cd` 冷却（365 天，每国最多每年触发一次 EventRework 自定义随机事件）；",
        "- 正稳定选项只保留在标题/描述涉及稳定、秩序、叛乱、民生、灾害等主题的 90 个事件中，每个事件仅保留 1 个 +1 稳定选项，并加 `NOT = { stability = 3 }` 选项 trigger；其余 530 个正稳定效果改为威望/点数/国库/人力/陆军或海军传统等奖励；",
        "- triggered-only 事件链（108 个）不参与频率冷却改造，保持原触发链。",
        "",
        "## 错误",
        "",
    ]
    if errors:
        md.extend(f"- {e}" for e in errors)
    else:
        md.append("- 无。")
    (ROOT / "verification" / "event_rework_balance_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if errors:
        print("FAILED")
        return 1
    print("PASSED: EventRework balance governance checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
