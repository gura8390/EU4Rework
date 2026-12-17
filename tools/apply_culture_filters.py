"""Add culture/region gates to vanilla generic events with unmistakably Western flavour.

Audit scope: the vanilla override files copied into source/events by
`tools/copy_vanilla_events.py`. For each event listed in FILTERS the script inserts
the condition(s) at the top of the event's `trigger = { ... }` block.

Everything else that reads as Western/Christian in those files is *already* gated by
vanilla (`religion = catholic`, `religion_group = christian`, `technology_group = western`,
`capital_scope = { continent = europe }`, `has_parliament = yes`, `government = republic`, ...)
and is therefore left untouched - see verification/vanilla_rework_report.md.

The script preserves the source encoding (cp1252 / UTF-8) and line endings and is
idempotent: an event whose trigger already contains the condition is skipped.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVENTS = ROOT / "source" / "events"

EUROPE = "capital_scope = { continent = europe }"
CHRISTIAN = "religion_group = christian"

FILTERS = [
    {
        "file": "RandomEvents.txt",
        "id": "872",
        "conditions": [EUROPE],
        "reason": "流动吟游诗人（minstrel）是中世纪西欧的宫廷/市镇艺人，东亚无此制度。",
    },
    {
        "file": "RandomEvents.txt",
        "id": "725",
        "conditions": [EUROPE],
        "reason": "农奴（serf）脱离庄园涌入首都，纯属西欧封建庄园经济；东亚编户齐民无此形态。",
    },
    {
        "file": "Dynastic.txt",
        "id": "9455",
        "conditions": [EUROPE],
        "reason": "Soirée：水晶吊灯、百把小提琴的宫廷舞会（假面舞会式社交），西欧宫廷礼俗。",
    },
    {
        "file": "GreatMen.txt",
        "id": "4021",
        "conditions": [EUROPE],
        "reason": "哲学家以休谟式经验论与怀疑论（“经验之外无可认知”）闻名，属西欧哲学传统。",
    },
    {
        "file": "GreatMen.txt",
        "id": "4026",
        "conditions": [EUROPE],
        "reason": "财政官以《国富论》“看不见的手”与自由放任闻名，即亚当·斯密，西欧政治经济学。",
    },
    {
        "file": "GreatMen.txt",
        "id": "4027",
        "conditions": [CHRISTIAN],
        "reason": "神学家专精教父学（patristics）并以“正统（Orthodoxy）”为标尺，纯基督教神学。",
    },
    {
        "file": "GreatMen.txt",
        "id": "4028",
        "conditions": [EUROPE],
        "reason": "政治家著《论法的精神》并提出三权分立，即孟德斯鸠，西欧启蒙政治学说。",
    },
    # ---- Full vanilla rework (stage 11): remaining culture/religion mismatches ----
    {
        "file": "GreatMen.txt",
        "id": "4022",
        "conditions": [EUROPE],
        "reason": "自然科学家顾问以文艺复兴欧洲天文学为原型（天文仪器、恒星测量、太阳系观测）。",
    },
    {
        "file": "PersonalityEvents.txt",
        "id": "personality_events.39",
        "conditions": [EUROPE],
        "reason": "「All Peace and No Play」以骑士比武（tournament）为消遣，属西欧宫廷武艺文化。",
    },
    {
        "file": "PersonalityEvents.txt",
        "id": "personality_events.15",
        "conditions": [CHRISTIAN],
        "reason": "「Heresiarch?」通篇使用圣经、异端、先知与亵渎信仰等亚伯拉罕/基督教语汇。",
    },
    {
        "file": "Innovativeness.txt",
        "id": "innovativeness_events.2",
        "conditions": [EUROPE],
        "reason": "文本以欧洲乡间庄园（country manor）、私人实验室与熔炉为背景。",
    },
    {
        "file": "RandomEvents.txt",
        "id": "5052",
        "conditions": [EUROPE],
        "reason": "农民骚乱直接以农奴制（serfdom）与庄园地主盘剥为叙事，属西欧封建经济。",
    },
    {
        "file": "RandomEvents.txt",
        "id": "5097",
        "conditions": [EUROPE],
        "reason": "「Peasants Getting Uppity」选项要求强化农奴制（Enforce serfdom）。",
    },
    {
        "file": "RandomEvents.txt",
        "id": "718",
        "conditions": [EUROPE],
        "reason": "「The Fortunes of War」以最贫苦的农奴（serf）为战争代价的叙事意象。",
    },
    {
        "file": "estate_nobles.txt",
        "id": "nobles_estate_events.8",
        "conditions": [EUROPE],
        "reason": "贵族退居乡间庄园（countryside manors），属西欧封建领主语境。",
    },
    {
        "file": "estate_church.txt",
        "id": "church_estate_events.7",
        "conditions": [CHRISTIAN],
        "reason": "文本以字面 Church 与教会自视叙事，仅适用于基督教教会阶层。",
    },
    {
        "file": "estate_church.txt",
        "id": "church_estate_events.10",
        "conditions": [CHRISTIAN],
        "reason": "文本以 old cleric、选举等基督教教会措辞叙事。",
    },
    {
        "file": "estate_burghers.txt",
        "id": "burghers_estate_events.9",
        "conditions": [EUROPE],
        "reason": "行会特权与包买制（Putting-out System）属欧洲早期近代城市经济语境。",
    },
    {
        "file": "Dynastic.txt",
        "id": "9451",
        "conditions": [CHRISTIAN],
        "reason": "继承人夭折事件以「In the arms of the Lord」表达基督教信仰慰藉。",
    },
]


def decode(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("cp1252"), "cp1252"


def encode(path: Path, text: str, encoding: str) -> None:
    if encoding == "utf-8":
        data = text.encode("utf-8")
    elif encoding == "utf-8-sig":
        data = text.encode("utf-8-sig")
    else:
        data = text.encode("cp1252")
    path.write_bytes(data)


def event_span(lines: list[str], ev_id: str) -> tuple[int, int]:
    """Return [start, end) line indexes of the event block with the given id."""
    id_re = re.compile(rf'^\s*id\s*=\s*{re.escape(ev_id)}\s*$')
    for idx, line in enumerate(lines):
        if not id_re.match(line.rstrip("\r")):
            continue
        start = idx
        while start > 0 and not re.match(r'^\s*(country_event|province_event)\s*=\s*\{', lines[start]):
            start -= 1
        depth = 0
        for end in range(start, len(lines)):
            depth += lines[end].count("{") - lines[end].count("}")
            if depth == 0:
                return start, end + 1
        raise SystemExit(f"{ev_id}: unbalanced braces")
    raise SystemExit(f"{ev_id}: event block not found")


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    touched = 0
    for spec in FILTERS:
        path = EVENTS / spec["file"]
        text, encoding = decode(path)
        lines = text.split("\n")
        start, end = event_span(lines, spec["id"])
        block = "\n".join(lines[start:end])
        trig_idx = None
        for idx in range(start, end):
            if re.match(r'^\ttrigger\s*=\s*\{\s*\r?$', lines[idx]):
                trig_idx = idx
                break
        if trig_idx is None:
            raise SystemExit(f"{spec['file']}:{spec['id']}: no top-level trigger block")
        if all(cond in block for cond in spec["conditions"]):
            print(f"skip {spec['file']}:{spec['id']} (already filtered)")
            continue
        insert = [f"\t\t{cond}" for cond in spec["conditions"]]
        lines[trig_idx + 1:trig_idx + 1] = insert
        if not dry_run:
            encode(path, "\n".join(lines), encoding)
        touched += 1
        print(f"patched {spec['file']}:{spec['id']} -> {', '.join(spec['conditions'])}")
    print(f"\n{'would patch' if dry_run else 'patched'} {touched} event(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
