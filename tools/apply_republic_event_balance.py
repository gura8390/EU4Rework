"""Govern stability rewards in the manually authored Republic events eu4r_rep.2-5.

The 40 generated Republic/Parliament flavour events are governed inside
`gen_republic_parliament_flavor.py`; this script applies the same rule to the four
hand-authored civic events in `eu4r_republic_events.txt`:

  * keep +1 stability only for events whose title/description/option names match a
    stability/order/livelihood theme keyword, at most one option per event;
  * add `trigger = { NOT = { stability = 3 } }` to the kept option;
  * replace every other positive `add_stability` effect with a deterministic
    universal reward (prestige / monarch power / treasury / manpower / army or
    navy tradition), avoiding keys already present in that option.

Idempotent.  Run: python tools/apply_republic_event_balance.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
EVENTS = ROOT / "source" / "events"
LOC = ROOT / "source" / "localisation" / "eu4r_republic_l_english.yml"
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402
from gen_republic_parliament_flavor import KEEP_KEYWORDS, choose_reward, effect_key  # noqa: E402

POS_STAB_RE = re.compile(r"^(\s*)add_stability\s*=\s*([0-9.]+)\s*$")
NAME_RE = re.compile(r"^(\s*)name\s*=\s*([A-Za-z0-9_.\-]+)\s*$")
EFFECT_KEY_RE = re.compile(r"^\s*([a-z][a-z0-9_]*)\s*=")


def load_loc() -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in LOC.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r'^\s+([A-Za-z0-9_.\-]+):\d*\s+"((?:\\.|[^"\\])*)"\s*$', raw)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def main() -> int:
    loc = load_loc()
    path = EVENTS / "eu4r_republic_events.txt"
    text, encoding = anr.decode(path)
    lines = text.split("\n")
    changed_events = 0
    replaced = kept = guards = 0

    for ev_id in ("eu4r_rep.2", "eu4r_rep.3", "eu4r_rep.4", "eu4r_rep.5"):
        spans = anr.event_spans(lines)
        if ev_id not in spans:
            raise SystemExit(f"event missing: {ev_id}")
        s, e = spans[ev_id]
        block = "\n".join(lines[s:e])
        tm = re.search(r"(?m)^\s*title\s*=\s*([A-Za-z0-9_.\-]+)", block)
        dm = re.search(r"(?m)^\s*desc\s*=\s*([A-Za-z0-9_.\-]+)", block)
        opts = anr.option_spans(lines, s, e)
        option_names = []
        for os_, oe_ in opts:
            nm = NAME_RE.match(lines[os_ + 1]) if os_ + 1 < oe_ else None
            if not nm:
                for i in range(os_, oe_):
                    nm = NAME_RE.match(lines[i])
                    if nm:
                        break
            option_names.append(loc.get(nm.group(2), "") if nm else "")
        theme_text = " ".join([
            loc.get(tm.group(1), "") if tm else "",
            loc.get(dm.group(1), "") if dm else "",
            *option_names,
        ])
        keep_event = any(k in theme_text for k in KEEP_KEYWORDS)
        keep_idx = -1
        if keep_event:
            for idx, (os_, oe_) in enumerate(opts):
                if any(POS_STAB_RE.match(lines[i]) for i in range(os_, oe_)):
                    keep_idx = idx
                    break

        if not any(any(POS_STAB_RE.match(lines[i]) for i in range(os_, oe_)) for os_, oe_ in opts):
            continue

        for idx in range(len(opts) - 1, -1, -1):
            os_, oe_ = opts[idx]
            pos_lines = [i for i in range(os_, oe_) if POS_STAB_RE.match(lines[i])]
            if not pos_lines:
                continue
            opt_text = "\n".join(lines[os_:oe_])
            existing_keys = set(re.findall(r"(?m)^\s+([a-z][a-z0-9_]*)\s*=", opt_text))
            occurrence = 0
            kept_one = False
            for i in pos_lines:
                m = POS_STAB_RE.match(lines[i])
                indent = m.group(1)
                if idx == keep_idx and not kept_one:
                    lines[i] = f"{indent}add_stability = 1"
                    kept_one = True
                    kept += 1
                else:
                    reward = choose_reward(existing_keys, f"{ev_id}:{idx}:{occurrence}")
                    lines[i] = f"{indent}{reward}"
                    existing_keys.add(effect_key(reward))
                    occurrence += 1
                    replaced += 1

            if idx == keep_idx and kept_one:
                opt_text = "\n".join(lines[os_:oe_])
                if "NOT = { stability = 3 }" not in opt_text:
                    name_line = -1
                    for i in range(os_, oe_):
                        if NAME_RE.match(lines[i]):
                            name_line = i
                            break
                    if name_line < 0:
                        raise SystemExit(f"{ev_id}: option name not found")
                    lines[name_line + 1:name_line + 1] = [
                        "\t\ttrigger = {",
                        "\t\t\tNOT = { stability = 3 }",
                        "\t\t}",
                    ]
                    guards += 1
        changed_events += 1

    if replaced or guards or changed_events:
        anr.encode(path, "\n".join(lines), encoding)
    print(f"events={changed_events}, stability_replaced={replaced}, stability_kept={kept}, guards_added={guards}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
