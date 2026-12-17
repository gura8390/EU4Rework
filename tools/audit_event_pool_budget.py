"""Generate the stage-1 event pool budget report for EU4Rework.

Reads the vanilla full audit JSON (verification/vanilla_full_audit.json), joins the
Top 30 and batch-2 cooldown lists, and writes:
  * verification/event_pool_budget.md   (Chinese report)
  * verification/event_pool_budget.json (machine-readable summary)

Run: python tools/audit_event_pool_budget.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import apply_cooldowns as top  # noqa: E402
import apply_cooldowns_batch2 as b2  # noqa: E402

AUDIT = ROOT / "verification" / "vanilla_full_audit.json"
OUT_MD = ROOT / "verification" / "event_pool_budget.md"
OUT_JSON = ROOT / "verification" / "event_pool_budget.json"

BANDS = [
    ("≥ 2.0", 2.0, float("inf")),
    ("1.0 – 2.0", 1.0, 2.0),
    ("0.5 – 1.0", 0.5, 1.0),
    ("0.25 – 0.5", 0.25, 0.5),
    ("< 0.25", 0.0, 0.25),
]


def ser_set(items):
    return sorted({(f, i) for f, i, *_ in items})


def main() -> int:
    j = json.loads(AUDIT.read_text(encoding="utf-8"))
    c4 = j["category4_spam"]
    candidates = c4["periodic_random_candidates"]
    actions = c4["periodic_action_summary"]
    top_set = set(ser_set(top.COOLDOWNS))
    b2_set = set(ser_set(b2.BATCH2_COOLDOWNS))
    processed = top_set | b2_set
    gen = [e for e in candidates if e.get("generic_pool")]
    gen_keys = {(e["file"], e["id"]) for e in gen}

    def is_proc(e):
        return (e["file"], e["id"]) in processed

    top_in_cand = [e for e in candidates if (e["file"], e["id"]) in top_set]
    b2_in_cand = [e for e in candidates if (e["file"], e["id"]) in b2_set]
    processed_cand = [e for e in candidates if is_proc(e)]
    remaining = [e for e in candidates if not is_proc(e)]
    gen_remaining = [e for e in remaining if (e["file"], e["id"]) in gen_keys]

    def band_counts(events):
        out = Counter()
        for e in events:
            v = e["expected_per_century"]
            for label, lo, hi in BANDS:
                if lo <= v < hi:
                    out[label] += 1
                    break
        return out

    def exp_sum(events):
        return round(sum(e["expected_per_century"] for e in events), 2)

    pool_rows = []
    for a in actions:
        action = a["action"]
        all_c = [e for e in candidates if e.get("on_action") == action]
        gen_c = [e for e in all_c if e.get("generic_pool")]
        pool_rows.append({
            "action": action,
            "interval_years": a["interval_years"],
            "random_events_members": a["random_events_members"],
            "direct_events_members": a["direct_events_members"],
            "candidate_count": len(all_c),
            "generic_candidate_count": len(gen_c),
            "processed_count": sum(1 for e in all_c if is_proc(e)),
            "remaining_count": sum(1 for e in all_c if not is_proc(e)),
        })

    remaining_by_action = Counter(e.get("on_action") for e in gen_remaining)
    remaining_by_file = Counter(e["file"] for e in gen_remaining)
    top_remaining = sorted(gen_remaining, key=lambda e: -e["expected_per_century"])[:25]

    summary = {
        "periodic_random_candidate_count": c4["periodic_random_candidate_count"],
        "periodic_direct_candidate_count": c4["periodic_direct_candidate_count"],
        "generic_candidate_count": len(gen),
        "top30_candidate_count": len(top_in_cand),
        "batch2_candidate_count": len(b2_in_cand),
        "processed_candidate_count": len(processed_cand),
        "remaining_candidate_count": len(remaining),
        "remaining_generic_candidate_count": len(gen_remaining),
        "generic_processed_count": len([e for e in gen if is_proc(e)]),
        "processed_expected_per_century_sum": exp_sum(processed_cand),
        "remaining_expected_per_century_sum": exp_sum(remaining),
        "remaining_generic_expected_per_century_sum": exp_sum(gen_remaining),
        "processed_band_counts": dict(band_counts(processed_cand)),
        "remaining_band_counts": dict(band_counts(remaining)),
        "remaining_generic_band_counts": dict(band_counts(gen_remaining)),
        "remaining_generic_by_action": dict(remaining_by_action),
        "remaining_generic_by_file": dict(remaining_by_file),
        "pools": pool_rows,
        "top30_list": [{"file": f, "id": i, "days": d} for f, i, d in top.COOLDOWNS],
        "batch2_list": [{"file": f, "id": i, "days": d} for f, i, d in b2.BATCH2_COOLDOWNS],
    }
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    L = []
    L.append("# EU4 Rework：阶段一事件池预算与冷却治理报告")
    L.append("")
    L.append("> 数据来源：`verification/vanilla_full_audit.json`（原版 v1.37.5 全量事件审计）  ")
    L.append("> 统计口径：`expected_per_century = (weight / pool_total) × (100 / 间隔年数)`，为 trigger 每次满足时的理论上限，用于排序与预算，不代表必然触发。")
    L.append("")
    L.append("## 1. 总览")
    L.append("")
    L.append("| 指标 | 数值 |")
    L.append("|---|---:|")
    L.append(f"| 周期 random_events 候选（无 fire_only_once 且无 flag 门槛） | {summary['periodic_random_candidate_count']} |")
    L.append(f"| 周期 events 直发候选 | {summary['periodic_direct_candidate_count']} |")
    L.append(f"| 通用/随机/理念/阶层/海陆军池候选（generic pool） | {summary['generic_candidate_count']} |")
    L.append(f"| 已治理：审计第 4.2 节 Top 30 | {summary['top30_candidate_count']} |")
    L.append(f"| 已治理：第二批高频通用事件 | {summary['batch2_candidate_count']} |")
    L.append(f"| 已治理候选合计（去重） | {summary['processed_candidate_count']} |")
    L.append(f"| 尚未处理候选 | {summary['remaining_candidate_count']} |")
    L.append(f"| 其中通用池尚未处理 | {summary['remaining_generic_candidate_count']} |")
    L.append("")
    L.append("治理原则：**只对高频、高权重、高重复度事件加独立冷却，不一次性重写全部 1,225 个周期候选**，保留原版事件库的整体节奏与历史事件触发结构。")
    L.append("")
    L.append("## 2. 冷却治理批次")
    L.append("")
    L.append("### 2.1 Top 30（第一批，`er_cd_` 冷却）")
    L.append("")
    L.append("| 文件 | 事件 | 冷却天数 |")
    L.append("|---|---|---:|")
    for f, i, d in top.COOLDOWNS:
        L.append(f"| `{f}` | `{i}` | {d} |")
    L.append("")
    L.append("### 2.2 第二批：剩余高频通用事件（`eu4r_cd_` 冷却）")
    L.append("")
    L.append("第二批 = Top 30 之外、通用池中 `expected_per_century ≥ 1.0` 的全部候选：")
    L.append("")
    L.append("| 文件 | 事件 | 冷却天数 |")
    L.append("|---|---|---:|")
    for f, i, d in b2.BATCH2_COOLDOWNS:
        L.append(f"| `{f}` | `{i}` | {d} |")
    L.append("")
    L.append("## 3. 期望频率分布（治理前 vs 治理后）")
    L.append("")
    L.append("| 期望区间（次/世纪） | 已治理候选 | 未处理候选 |")
    L.append("|---|---:|---:|")
    pb = summary["processed_band_counts"]
    rb = summary["remaining_band_counts"]
    for label, _, _ in BANDS:
        L.append(f"| {label} | {pb.get(label, 0)} | {rb.get(label, 0)} |")
    L.append("")
    L.append(f"- 已治理候选的期望频率理论上限合计：**{summary['processed_expected_per_century_sum']} 次/世纪**；未处理候选合计：**{summary['remaining_expected_per_century_sum']} 次/世纪**。")
    L.append("- 说明：加冷却后，最高频事件的单池触发频率已被压到“冷却期决定的上限”；本表“未处理候选”仅统计尚未加冷却的事件，不表示它们全部高频。")
    L.append("")
    L.append("## 4. 剩余高频通用候选（按池/文件）")
    L.append("")
    L.append("### 4.1 剩余候选按 on_action 池")
    L.append("")
    L.append("| on_action | 剩余通用候选数 |")
    L.append("|---|---:|")
    for a, n in remaining_by_action.most_common():
        L.append(f"| `{a}` | {n} |")
    L.append("")
    L.append("### 4.2 剩余候选按文件（前 20）")
    L.append("")
    L.append("| 文件 | 剩余通用候选数 |")
    L.append("|---|---:|")
    for f, n in remaining_by_file.most_common(20):
        L.append(f"| `{f}` | {n} |")
    L.append("")
    L.append("### 4.3 剩余通用候选中期望频率最高的 25 个")
    L.append("")
    L.append("| 期望/世纪 | on_action | 文件 | 事件 | 权重/池 | 选项数 | 标题 |")
    L.append("|---:|---|---|---|---:|---:|---|")
    for e in top_remaining:
        L.append(f"| {e['expected_per_century']:.2f} | `{e['on_action']}` | `{e['file']}` | `{e['id']}` | {e['weight']}/{e['pool_total']} | {e['option_count']} | {e['title'] or '-'} |")
    L.append("")
    L.append("## 5. 后续批次建议")
    L.append("")
    L.append("1. **第三批**：`SubjectInteractionEvents` 等每世纪约 0.56 次的中频事件，可按条约互动状态分组补 5 年冷却。")
    L.append("2. **第四批**：`ideagroups` / `RandomEvents` 中 0.25–0.5 次区间的理念组/通用随机事件，按“理念组开启后一次性/十年冷却”处理。")
    L.append("3. **低频尾部（< 0.25 次/世纪）**：保留原版 MTTH 节奏，不批量加冷却；仅对纯通知、零效果事件做人工合并评估。")
    L.append("4. 任何后续批次仍需遵守：不碰历史灾害/内战/宗教战争事件；只改事件层，不覆盖 `on_actions` 权重池结构。")
    L.append("")
    L.append("## 6. 池结构原始摘要")
    L.append("")
    L.append("| on_action | 间隔(年) | random 成员 | events 直发成员 | 审计候选 | 其中通用池 | 已治理 | 未处理 |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for p in pool_rows:
        L.append(f"| `{p['action']}` | {p['interval_years']} | {p['random_events_members']} | {p['direct_events_members']} | {p['candidate_count']} | {p['generic_candidate_count']} | {p['processed_count']} | {p['remaining_count']} |")
    L.append("")
    L.append("机器可读明细见 `verification/event_pool_budget.json`。")
    OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")

    print(json.dumps({k: v for k, v in summary.items() if k not in ("pools", "top30_list", "batch2_list", "remaining_generic_by_action", "remaining_generic_by_file")}, ensure_ascii=False, indent=2))
    print(f"wrote {OUT_MD} and {OUT_JSON}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
