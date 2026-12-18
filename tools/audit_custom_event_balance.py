"""Audit custom event frequency and stability-reward load in EU4 Rework.

Covers all custom event files: event_rework_*.txt (EventRework merged content) and
eu4r_*.txt (EU4 Rework native content: papacy, modernization, republic/parliament).

For each custom event it records:
  * MTTH base months (if any), is_triggered_only, fire_only_once, cooldown flag;
  * option count and how many options contain positive/negative add_stability;
  * whether any option / all options grant positive stability.

Outputs:
  verification/custom_event_balance_audit.md
  verification/custom_event_balance_audit.json

Run: python tools/audit_custom_event_balance.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"
EVENTS = SRC / "events"
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

POS_STAB_RE = re.compile(r"add_stability\s*=\s*[1-9][0-9.]*")
NEG_STAB_RE = re.compile(r"add_stability\s*=\s*-[0-9.]+")


def event_stats(path: Path):
    text, _enc = anr.decode(path)
    lines = text.split("\n")
    spans = anr.event_spans(lines)
    rows = []
    for ev_id, (s, e) in spans.items():
        block = "\n".join(lines[s:e])
        opts = anr.option_spans(lines, s, e)
        mt = re.search(r"(?m)^\s*mean_time_to_happen\s*=\s*\{.*?^\s*months\s*=\s*(\d+)", block, re.S)
        mtth = int(mt.group(1)) if mt else None
        pos_flags = []
        neg_flags = []
        for os_, oe_ in opts:
            otext = "\n".join(lines[os_:oe_])
            pos_flags.append(bool(POS_STAB_RE.search(otext)))
            neg_flags.append(bool(NEG_STAB_RE.search(otext)))
        rows.append({
            "file": path.name,
            "id": ev_id,
            "mtth": mtth,
            "triggered_only": "is_triggered_only = yes" in block,
            "fire_only_once": "fire_only_once = yes" in block,
            "cooldown": ("had_country_flag" in block and "days =" in block) or "_cd" in block,
            "options": len(opts),
            "options_pos_stability": sum(pos_flags),
            "options_neg_stability": sum(neg_flags),
            "has_pos_stability": any(pos_flags),
            "all_options_pos_stability": bool(opts) and all(pos_flags),
        })
    return rows


def summarize(rows):
    return {
        "events": len(rows),
        "options": sum(r["options"] for r in rows),
        "events_with_positive_stability_option": sum(1 for r in rows if r["has_pos_stability"]),
        "events_all_options_positive_stability": sum(1 for r in rows if r["all_options_pos_stability"]),
        "options_with_positive_stability": sum(r["options_pos_stability"] for r in rows),
        "options_with_negative_stability": sum(r["options_neg_stability"] for r in rows),
        "mtth_events": sum(1 for r in rows if r["mtth"] is not None),
        "triggered_only_events": sum(1 for r in rows if r["triggered_only"]),
        "fire_only_once_events": sum(1 for r in rows if r["fire_only_once"]),
        "cooldown_events": sum(1 for r in rows if r["cooldown"]),
        "min_mtth": min((r["mtth"] for r in rows if r["mtth"] is not None), default=None),
        "max_mtth": max((r["mtth"] for r in rows if r["mtth"] is not None), default=None),
    }


def main() -> int:
    all_rows = []
    by_file = {}
    for path in sorted(EVENTS.glob("*.txt")):
        if path.name.startswith(("event_rework_", "eu4r_")):
            rows = event_stats(path)
            by_file[path.name] = rows
            all_rows.extend(rows)

    event_rework = [r for r in all_rows if r["file"].startswith("event_rework_")]
    event_rework_rand = [r for r in event_rework if "rand" in r["file"]]
    event_rework_country = [r for r in event_rework if "rand" not in r["file"]]
    eu4r = [r for r in all_rows if r["file"].startswith("eu4r_")]

    summary = {
        "all_custom": summarize(all_rows),
        "event_rework_all": summarize(event_rework),
        "event_rework_random_pools": summarize(event_rework_rand),
        "event_rework_country": summarize(event_rework_country),
        "eu4r_native": summarize(eu4r),
        "by_file": {name: summarize(rows) for name, rows in sorted(by_file.items())},
    }

    # top lists
    country_mtth = [r for r in event_rework_country if r["mtth"] is not None]
    low_mtth = sorted(country_mtth, key=lambda r: (r["mtth"], r["file"], r["id"]))[:40]
    country_pos = sorted(event_rework_country, key=lambda r: (-r["options_pos_stability"], r["file"], r["id"]))[:20]
    eu4r_pos = sorted(eu4r, key=lambda r: (-r["options_pos_stability"], r["file"], r["id"]))[:20]
    summary["country_lowest_mtth"] = low_mtth
    summary["country_most_stability_options"] = country_pos
    summary["eu4r_most_stability_options"] = eu4r_pos

    (ROOT / "verification" / "custom_event_balance_audit.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    L = []
    L.append("# EU4 Rework：自定义事件频率与稳定度奖励审计")
    L.append("")
    L.append("> 生成工具：`tools/audit_custom_event_balance.py`  ")
    L.append("> 范围：`source/events/event_rework_*.txt`（EventRework 合并内容）与 `source/events/eu4r_*.txt`（EU4 Rework 原生内容）。")
    L.append("")
    L.append("## 1. 汇总")
    L.append("")
    L.append("| 分组 | 事件数 | 选项数 | 含正稳定选项的事件 | 全部选项都给正稳定 | 正稳定选项数 | MTTH 事件 | fire_only_once | 冷却事件 | MTTH 最小–最大（月） |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for label, key in (
        ("全部自定义事件", "all_custom"),
        ("EventRework 全部", "event_rework_all"),
        ("EventRework 随机池", "event_rework_random_pools"),
        ("EventRework 国别", "event_rework_country"),
        ("EU4 Rework 原生（eu4r_*）", "eu4r_native"),
    ):
        s = summary[key]
        L.append(
            f"| {label} | {s['events']} | {s['options']} | {s['events_with_positive_stability_option']} | "
            f"{s['events_all_options_positive_stability']} | {s['options_with_positive_stability']} | "
            f"{s['mtth_events']} | {s['fire_only_once_events']} | {s['cooldown_events']} | "
            f"{s['min_mtth']}–{s['max_mtth']} |"
        )
    L.append("")
    L.append("## 2. 关键发现")
    L.append("")
    s = summary["event_rework_country"]
    L.append(f"- EventRework 国别事件：{s['events']} 个事件，{s['mtth_events']} 个为 MTTH 触发（其中 {s['fire_only_once_events']} 个 fire_only_once），MTTH 最短 {s['min_mtth']} 个月、最长 {s['max_mtth']} 个月；{s['cooldown_events']} 个带冷却 flag。")
    s = summary["event_rework_random_pools"]
    L.append(f"- EventRework 随机池：{s['events']} 个事件，全部带冷却，MTTH {s['min_mtth']}–{s['max_mtth']} 个月；其中 {s['events_with_positive_stability_option']} 个事件至少一个选项给正稳定。")
    s = summary["eu4r_native"]
    L.append(f"- EU4 Rework 原生事件：{s['events']} 个事件，{s['events_with_positive_stability_option']} 个至少一个选项给正稳定；其中含并行加入的共和/议会风味事件。")
    L.append(f"- 全部自定义事件中，{summary['all_custom']['events_with_positive_stability_option']} / {summary['all_custom']['events']} 个事件至少有一个 +稳定选项；{summary['all_custom']['events_all_options_positive_stability']} 个事件所有选项都给 +稳定。")
    L.append("")
    L.append("## 3. EventRework 国别事件 MTTH 最低的 40 个")
    L.append("")
    L.append("| MTTH(月) | 文件 | 事件 | 选项数 | 正稳定选项数 |")
    L.append("|---:|---|---|---:|---:|")
    for r in low_mtth:
        L.append(f"| {r['mtth']} | `{r['file']}` | `{r['id']}` | {r['options']} | {r['options_pos_stability']} |")
    L.append("")
    L.append("## 4. 稳定度选项最多的 EventRework 国别事件（前 20）")
    L.append("")
    L.append("| 文件 | 事件 | MTTH(月) | 选项数 | 正稳定选项数 |")
    L.append("|---|---|---:|---:|---:|")
    for r in country_pos:
        L.append(f"| `{r['file']}` | `{r['id']}` | {r['mtth']} | {r['options']} | {r['options_pos_stability']} |")
    L.append("")
    L.append("## 5. 稳定度选项最多的 EU4 Rework 原生事件（前 20）")
    L.append("")
    L.append("| 文件 | 事件 | MTTH(月) | 选项数 | 正稳定选项数 |")
    L.append("|---|---|---:|---:|---:|")
    for r in eu4r_pos:
        L.append(f"| `{r['file']}` | `{r['id']}` | {r['mtth']} | {r['options']} | {r['options_pos_stability']} |")
    L.append("")
    L.append("## 6. 按文件汇总（仅列出含正稳定选项的事件）")
    L.append("")
    L.append("| 文件 | 事件数 | MTTH 事件 | 冷却事件 | 含正稳定选项事件 | 正稳定选项数 |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for name, s in summary["by_file"].items():
        if s["events_with_positive_stability_option"]:
            L.append(f"| `{name}` | {s['events']} | {s['mtth_events']} | {s['cooldown_events']} | {s['events_with_positive_stability_option']} | {s['options_with_positive_stability']} |")
    L.append("")
    L.append("> 说明：MTTH 为基础月数，未计入 trigger 条件、修正因子与冷却；统计用于定位奖励与频率问题，不等同于游戏内实际触发次数。")
    (ROOT / "verification" / "custom_event_balance_audit.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(json.dumps({k: v for k, v in summary.items() if k not in ("by_file", "country_lowest_mtth", "country_most_stability_options", "eu4r_most_stability_options")}, ensure_ascii=False, indent=2))
    print("wrote verification/custom_event_balance_audit.md/.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
