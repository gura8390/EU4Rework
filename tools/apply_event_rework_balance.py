"""Balance governance for merged EventRework custom events.

Scope: source/events/event_rework_*.txt only (604 custom events). Does not touch
vanilla override files, eu4r_* native content, or the parallel Republic/Parliament
flavour files.

Frequency governance (all 496 EventRework MTTH events; triggered-only chain events are
left untouched):
  * country MTTH events: new base MTTH = max(60, round(old * 2.5)) months;
  * random pool events: new base MTTH = max(960, round(old * 2)) months;
  * all MTTH events get a shared per-country 365-day cooldown flag
    `er_custom_mtth_cd` (trigger: not set or older than 365 days; immediate: clear + set),
    capping the total EventRework random-event rate to at most one per year per country.

Reward governance:
  * positive `add_stability` options are kept only for events whose Chinese title/desc
    or option names match a stability/order/livelihood theme keyword list; for those
    events only the first positive-stability option keeps a single +1 stability line (with an option
    trigger `NOT = { stability = 3 }` so it does not overflow);
  * all other positive stability lines are replaced by a deterministic, context-aware
    universal reward chosen from prestige / monarch power / treasury / manpower /
    army-or-navy tradition, avoiding reward keys already present in the same option.

The script preserves file encoding/line endings and is idempotent:
  * frequency changes are skipped when `er_custom_mtth_cd` is already present;
  * kept stability options already carrying the stability trigger are left unchanged.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
EVENTS = ROOT / "source" / "events"
LOC_DIR = ROOT / "source" / "localisation"
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

SHARED_FLAG = "er_custom_mtth_cd"
SHARED_DAYS = 365
COUNTRY_MIN_MTTH = 60
RANDOM_MIN_MTTH = 960

KEEP_KEYWORDS = [
    "稳定", "秩序", "治安", "民变", "叛乱", "动乱", "民怨", "民心", "安抚", "赈",
    "灾", "荒", "疫", "饥", "太平", "和平", "安定", "团结", "守法", "民生",
    "社会", "起义", "抗议", "罢工", "民情", "乡民", "百姓", "水利", "治理",
    "饥荒", "流民", "匪",
]

REWARDS = [
    ("add_prestige", "5"),
    ("add_adm_power", "25"),
    ("add_dip_power", "25"),
    ("add_mil_power", "25"),
    ("add_treasury", "25"),
    ("add_manpower", "2"),
    ("add_army_tradition", "2"),
    ("add_navy_tradition", "2"),
]

POS_STAB_RE = re.compile(r"^(\t+)add_stability\s*=\s*([0-9.]+)\s*$")
TRIGGER_OPEN_RE = re.compile(r"^\ttrigger\s*=\s*\{\s*$")
IMMEDIATE_OPEN_RE = re.compile(r"^\timmediate\s*=\s*\{\s*$")
OPTION_OPEN_RE = re.compile(r"^\toption\s*=\s*\{(?:\s*#.*)?\s*$")
NAME_RE = re.compile(r"^\t\tname\s*=")


def load_loc() -> dict[str, str]:
    out: dict[str, str] = {}
    for yml in sorted(LOC_DIR.glob("event_rework_*_l_english.yml")):
        for raw in yml.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r'^\s+([A-Za-z0-9_.\-]+):\d*\s+"((?:\\.|[^"\\])*)"\s*$', raw)
            if m:
                out[m.group(1)] = m.group(2)
    return out


def event_span(lines: list[str], ev_id: str):
    spans = anr.event_spans(lines)
    return spans.get(ev_id)


def find_top_line(lines: list[str], start: int, end: int, pattern: re.Pattern[str]) -> int:
    for i in range(start, end):
        if pattern.match(lines[i]):
            return i
    return -1


def block_end(lines: list[str], start: int, end: int) -> int:
    """Return exclusive end index of a top-level `... = {` block at start."""
    depth = 0
    for j in range(start, end):
        depth += lines[j].count("{") - lines[j].count("}")
        if depth == 0:
            return j + 1
    raise RuntimeError(f"unbalanced block at line {start + 1}")


def choose_reward(option_text: str, ev_id: str, opt_idx: int, occurrence: int) -> str:
    existing = set(re.findall(r"(?m)^\t+(add_[a-z_]+)\s*=", option_text))
    available = [r for r in REWARDS if r[0] not in existing] or REWARDS
    digest = hashlib.md5(f"{ev_id}:{opt_idx}:{occurrence}".encode("ascii")).hexdigest()
    key, val = available[int(digest, 16) % len(available)]
    return f"{key} = {val}"


def event_keep_stability(block: str, loc: dict[str, str]) -> bool:
    tm = re.search(r"(?m)^\s*title\s*=\s*\"?([A-Za-z0-9_.\-]+)\"?", block)
    dm = re.search(r"(?m)^\s*desc\s*=\s*\"?([A-Za-z0-9_.\-]+)\"?", block)
    title = loc.get(tm.group(1), "") if tm else ""
    desc = loc.get(dm.group(1), "") if dm else ""
    option_names = [
        loc.get(key, "")
        for key in re.findall(r"(?m)^\t\tname\s*=\s*\"?([A-Za-z0-9_.\-]+)\"?", block)
    ]
    text = " ".join([title, desc, *option_names])
    return any(k in text for k in KEEP_KEYWORDS)


def process_file(path: Path, loc: dict[str, str], stats: dict[str, int]) -> None:
    text, encoding = anr.decode(path)
    lines = text.split("\n")
    is_random_pool = path.name.startswith("event_rework_rand_")
    # Process events bottom-up so earlier event line indexes stay valid.
    spans = anr.event_spans(lines)
    event_ids = sorted(spans, key=lambda e: spans[e][0], reverse=True)

    for ev_id in event_ids:
        span = event_span(lines, ev_id)
        if not span:
            continue
        s, e = span
        block = "\n".join(lines[s:e])

        # ---------------- frequency governance ----------------
        is_mtth = re.search(r"(?m)^\tmean_time_to_happen\s*=\s*\{", block) is not None
        if is_mtth and SHARED_FLAG not in block:
            # MTTH months
            mt_start = find_top_line(lines, s, e, re.compile(r"^\tmean_time_to_happen\s*=\s*\{"))
            if mt_start >= 0:
                mt_end = block_end(lines, mt_start, e)
                for i in range(mt_start + 1, mt_end):
                    mm = re.match(r"^(\t+)months\s*=\s*(\d+)\s*$", lines[i])
                    if mm:
                        old = int(mm.group(2))
                        if is_random_pool:
                            new = max(RANDOM_MIN_MTTH, int(old * 2 + 0.5))
                        else:
                            new = max(COUNTRY_MIN_MTTH, int(old * 2.5 + 0.5))
                        lines[i] = f"{mm.group(1)}months = {new}"
                        stats["mtth_changed"] += 1
                        break

            # shared cooldown condition at top of trigger
            s, e = event_span(lines, ev_id)
            tline = find_top_line(lines, s, e, TRIGGER_OPEN_RE)
            if tline < 0:
                raise RuntimeError(f"{path.name}:{ev_id}: top-level trigger not found")
            lines[tline + 1:tline + 1] = [
                "\t\tOR = {",
                f"\t\t\tNOT = {{ has_country_flag = {SHARED_FLAG} }}",
                f"\t\t\thad_country_flag = {{ flag = {SHARED_FLAG} days = {SHARED_DAYS} }}",
                "\t\t}",
            ]

            # shared flag set/clear in immediate (create if missing)
            s, e = event_span(lines, ev_id)
            iline = find_top_line(lines, s, e, IMMEDIATE_OPEN_RE)
            flag_lines = [
                f"\t\tclr_country_flag = {SHARED_FLAG}",
                f"\t\tset_country_flag = {SHARED_FLAG}",
            ]
            if iline >= 0:
                lines[iline + 1:iline + 1] = flag_lines
            else:
                oline = find_top_line(lines, s, e, OPTION_OPEN_RE)
                if oline < 0:
                    raise RuntimeError(f"{path.name}:{ev_id}: no option block to anchor immediate")
                lines[oline:oline] = ["\timmediate = {", *flag_lines, "\t}"]
            stats["cooldown_events"] += 1

        # ---------------- reward governance ----------------
        s, e = event_span(lines, ev_id)
        if not s:
            continue
        block = "\n".join(lines[s:e])
        keep_event = event_keep_stability(block, loc)
        opts = anr.option_spans(lines, s, e)
        # find the first option containing positive stability
        keep_opt_idx = -1
        if keep_event:
            for idx, (os_, oe_) in enumerate(opts):
                if any(POS_STAB_RE.match(lines[i]) for i in range(os_, oe_)):
                    keep_opt_idx = idx
                    break

        for idx in range(len(opts) - 1, -1, -1):
            os_, oe_ = opts[idx]
            opt_text = "\n".join(lines[os_:oe_])
            if not any(POS_STAB_RE.match(lines[i]) for i in range(os_, oe_)):
                continue
            # collect positive stability lines
            pos_lines = [i for i in range(os_, oe_) if POS_STAB_RE.match(lines[i])]
            occurrence = 0
            kept_one = False
            for i in pos_lines:
                m = POS_STAB_RE.match(lines[i])
                indent = m.group(1)
                if idx == keep_opt_idx and not kept_one:
                    # keep a single +1 stability line for a thematic event
                    lines[i] = f"{indent}add_stability = 1"
                    kept_one = True
                    stats["stability_kept"] += 1
                else:
                    reward = choose_reward(opt_text, ev_id, idx, occurrence)
                    lines[i] = f"{indent}{reward}"
                    occurrence += 1
                    stats["stability_replaced"] += 1

            if idx == keep_opt_idx:
                # ensure the kept stability option is hidden at stability +3
                s, e = event_span(lines, ev_id)
                # recompute option span for this option via fresh spans
                opts_now = anr.option_spans(lines, s, e)
                if idx >= len(opts_now):
                    raise RuntimeError(f"{path.name}:{ev_id}: option index lost")
                os_, oe_ = opts_now[idx]
                opt_text = "\n".join(lines[os_:oe_])
                if "NOT = { stability = 3 }" not in opt_text:
                    trig_line = -1
                    for i in range(os_, oe_):
                        if re.match(r"^\t\ttrigger\s*=\s*\{\s*$", lines[i]):
                            trig_line = i
                            break
                    if trig_line >= 0:
                        lines[trig_line + 1:trig_line + 1] = ["\t\t\tNOT = { stability = 3 }"]
                    else:
                        name_line = -1
                        for i in range(os_, oe_):
                            if NAME_RE.match(lines[i]):
                                name_line = i
                                break
                        if name_line < 0:
                            raise RuntimeError(f"{path.name}:{ev_id}: option name not found")
                        lines[name_line + 1:name_line + 1] = [
                            "\t\ttrigger = {",
                            "\t\t\tNOT = { stability = 3 }",
                            "\t\t}",
                        ]
                    stats["stability_guard_added"] += 1

    anr.encode(path, "\n".join(lines), encoding)


def main() -> int:
    loc = load_loc()
    stats = {
        "files": 0,
        "events": 0,
        "mtth_changed": 0,
        "cooldown_events": 0,
        "stability_kept": 0,
        "stability_replaced": 0,
        "stability_guard_added": 0,
    }
    for path in sorted(EVENTS.glob("event_rework_*.txt")):
        stats["files"] += 1
        text, _ = anr.decode(path)
        stats["events"] += len(anr.event_spans(text.split("\n")))
        process_file(path, loc, stats)
    print(stats)
    return 0


if __name__ == "__main__":
    sys.exit(main())
