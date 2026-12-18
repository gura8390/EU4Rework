"""Merge conflict verification for EU4 Rework after absorbing EventRework content.

Checks globally across source/:
  * every top-level event ID in all event files (vanilla overrides + eu4r_* +
    event_rework_*) is unique;
  * custom event files (eu4r_* / event_rework_*) declare a namespace and every
    event id uses that namespace;
  * custom event title/desc/option/custom_tooltip loc keys exist in source loc;
  * custom event pictures exist in the game interface gfx files;
  * source custom modifiers are uniquely defined, do not collide with vanilla
    modifiers, are localised, and every er_/eu4r_ modifier reference resolves;
  * decision IDs are unique, localised, and decision-event references resolve;
  * custom-prefix event references (eu4r_* / event_rework_*) resolve to a source
    event (or, for vanilla references, to a game event);
  * source localisation has no duplicate keys (also checked by validate.py).

Outputs verification/merge_conflict_report.md/.json.
Run: python tools/verify_merged_content.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from eu4_paths import eu4_game_dir

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"
GAME = eu4_game_dir()
sys.path.insert(0, str(TOOLS))
import apply_negative_rework as anr  # noqa: E402

LOC_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
CUSTOM_PREFIXES = ("eu4r_", "event_rework_")
errors: list[str] = []


def read(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def event_blocks(lines: list[str]):
    """Yield (id, start, end) for every top-level country/province event block."""
    out = []
    i = 0
    while i < len(lines):
        if anr.EVENT_START_RE.match(lines[i]):
            depth = 0
            start = i
            for j in range(i, len(lines)):
                depth += lines[j].count("{") - lines[j].count("}")
                if depth == 0:
                    block = "\n".join(lines[start:j + 1])
                    m = re.search(r"(?m)^\s*id\s*=\s*([A-Za-z0-9_.]+)", block)
                    if m:
                        out.append((m.group(1), start, j + 1))
                    i = j
                    break
        i += 1
    return out


def main() -> int:
    # ---- localisation keys ----
    loc_keys: dict[str, str] = {}
    loc_files = sorted((SRC / "localisation").glob("*.yml"))
    for yml in loc_files:
        for raw in yml.read_text(encoding="utf-8-sig").splitlines():
            m = LOC_RE.match(raw)
            if m:
                key, _v, val = m.groups()
                if key in loc_keys:
                    errors.append(f"duplicate loc key across source localisation: {key}")
                loc_keys[key] = val

    # ---- game pictures / modifiers / events ----
    game_pics: set[str] = set()
    iface = GAME / "interface"
    if iface.is_dir():
        for gfx in iface.glob("*.gfx"):
            game_pics.update(re.findall(r'\bname\s*=\s*"([^"]+)"', gfx.read_text(encoding="utf-8-sig", errors="ignore")))

    game_mods: set[str] = set()
    gm_dir = GAME / "common" / "event_modifiers"
    if gm_dir.is_dir():
        for txt in gm_dir.glob("*.txt"):
            t = txt.read_text(encoding="cp1252", errors="ignore")
            game_mods.update(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", t))

    game_event_ids: set[str] = set()
    ge_dir = GAME / "events"
    if ge_dir.is_dir():
        for txt in ge_dir.glob("*.txt"):
            t = read(txt)
            for m in re.finditer(r"(?m)^\s*id\s*=\s*([A-Za-z0-9_.]+)", t):
                game_event_ids.add(m.group(1))

    # ---- events ----
    event_files = sorted((SRC / "events").glob("*.txt"))
    all_event_ids: dict[str, list[str]] = {}
    custom_file_count = 0
    custom_event_count = 0
    custom_option_count = 0
    custom_missing_loc = []
    custom_bad_pic = []
    namespace_errors = []
    event_counts_by_prefix = Counter()
    for path in event_files:
        is_custom = path.name.startswith(CUSTOM_PREFIXES)
        text = read(path)
        lines = text.split("\n")
        blocks = event_blocks(lines)
        namespaces = re.findall(r"(?m)^\s*namespace\s*=\s*([A-Za-z0-9_]+)", text)
        if is_custom:
            custom_file_count += 1
            if not namespaces:
                namespace_errors.append(f"{path.name}: missing namespace declaration")
        for ev_id, start, end in blocks:
            all_event_ids.setdefault(ev_id, []).append(path.name)
            prefix = ev_id.split(".", 1)[0] if "." in ev_id else ev_id
            event_counts_by_prefix["custom" if is_custom else "vanilla_override"] += 1
            if not is_custom:
                continue
            custom_event_count += 1
            if prefix not in namespaces:
                namespace_errors.append(f"{path.name}:{ev_id}: namespace '{prefix}' not declared in file")
            block = "\n".join(lines[start:end])
            # loc keys
            for field in ("title", "desc"):
                m = re.search(rf'(?m)^\s*{field}\s*=\s*"?([A-Za-z0-9_.\-]+)"?', block)
                if not m:
                    custom_missing_loc.append(f"{path.name}:{ev_id}: missing {field}")
                elif m.group(1) not in loc_keys:
                    custom_missing_loc.append(f"{path.name}:{ev_id}: {field} key {m.group(1)}")
            opts = anr.option_spans(lines, start, end)
            if not opts:
                custom_missing_loc.append(f"{path.name}:{ev_id}: no options")
            for os_, oe_ in opts:
                custom_option_count += 1
                otext = "\n".join(lines[os_:oe_])
                nm = re.search(r'(?m)^\t\tname\s*=\s*"?([A-Za-z0-9_.\-]+)"?', otext)
                if not nm:
                    custom_missing_loc.append(f"{path.name}:{ev_id}: option missing name")
                elif nm.group(1) not in loc_keys:
                    custom_missing_loc.append(f"{path.name}:{ev_id}: option key {nm.group(1)}")
            for tt in re.findall(r'\bcustom_tooltip\s*=\s*"?([A-Za-z0-9_.\-]+)"?', block):
                if tt not in loc_keys:
                    custom_missing_loc.append(f"{path.name}:{ev_id}: custom_tooltip {tt}")
            # pictures
            for pic in re.findall(r'(?m)^\s*picture\s*=\s*"?([A-Za-z0-9_]+)"?', block):
                if game_pics and pic not in game_pics:
                    custom_bad_pic.append(f"{path.name}:{ev_id}: {pic}")

    dup_event_ids = {k: v for k, v in all_event_ids.items() if len(v) > 1}
    for ev_id, files in sorted(dup_event_ids.items()):
        errors.append(f"duplicate top-level event id '{ev_id}' in {', '.join(files)}")
    for e in namespace_errors:
        errors.append(e)
    for e in custom_missing_loc:
        errors.append(e)
    for e in custom_bad_pic:
        errors.append(e)

    # ---- custom modifiers ----
    source_mods: dict[str, list[str]] = {}
    for prefix in CUSTOM_PREFIXES:
        for mod_file in sorted((SRC / "common" / "event_modifiers").glob(prefix + "*.txt")):
            t = read(mod_file)
            for m in re.finditer(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", t):
                source_mods.setdefault(m.group(1), []).append(mod_file.name)
    dup_mods = {k: v for k, v in source_mods.items() if len(v) > 1}
    for name, files in sorted(dup_mods.items()):
        errors.append(f"duplicate custom modifier '{name}' in {', '.join(files)}")
    vanilla_mod_collisions = sorted(set(source_mods) & game_mods)
    for name in vanilla_mod_collisions:
        errors.append(f"custom modifier collides with vanilla modifier: {name}")
    mod_loc_missing = []
    for name, files in sorted(source_mods.items()):
        if name not in loc_keys:
            mod_loc_missing.append(name)
        if any(f.startswith("eu4r_") for f in files) and (name + "_desc") not in loc_keys:
            mod_loc_missing.append(name + "_desc")
    for name in mod_loc_missing:
        errors.append(f"custom modifier localisation missing: {name}")

    # opinion modifiers in source (eu4r_opinion_modifiers)
    source_opinion_mods: set[str] = set()
    for op_file in sorted((SRC / "common" / "opinion_modifiers").glob("*.txt")):
        source_opinion_mods |= set(re.findall(r"(?m)^([A-Za-z0-9_]+)\s*=\s*\{", read(op_file)))

    # modifier references in custom event/decision files (prefix er_ / eu4r_)
    used_mods: set[str] = set()
    for path in list((SRC / "events").glob("*.txt")) + list((SRC / "decisions").glob("*.txt")):
        if not path.name.startswith(CUSTOM_PREFIXES):
            continue
        t = read(path)
        used_mods |= set(re.findall(r"add_(?:country|province|ruler)_modifier\s*=\s*\{\s*name\s*=\s*\"?([A-Za-z0-9_]+)", t))
        used_mods |= set(re.findall(r"(?m)^\s*modifier\s*=\s*\"?([A-Za-z0-9_]+)", t))
    for m in sorted(used_mods):
        if m.startswith(("er_", "eu4r_")):
            if m not in source_mods and m not in source_opinion_mods:
                errors.append(f"unresolved custom modifier reference: {m}")

    # ---- decisions ----
    decision_ids: dict[str, list[str]] = {}
    decision_refs: set[str] = set()
    for dpath in sorted((SRC / "decisions").glob("*.txt")):
        text = read(dpath)
        for m in re.finditer(r"(?m)^\t(eu4r_[A-Za-z0-9_]+)\s*=\s*\{", text):
            decision_ids.setdefault(m.group(1), []).append(dpath.name)
        decision_refs |= set(re.findall(r"(?:country_event|province_event)\s*=\s*\{\s*id\s*=\s*([A-Za-z0-9_.]+)", text))
    for did, files in decision_ids.items():
        if len(files) > 1:
            errors.append(f"duplicate decision id '{did}' in {', '.join(files)}")
        for suffix in ("_title", "_desc"):
            if did + suffix not in loc_keys:
                errors.append(f"decision loc missing: {did + suffix}")

    # ---- event references ----
    unresolved_refs = []
    for path in list((SRC / "events").glob("*.txt")) + list((SRC / "decisions").glob("*.txt")):
        t = read(path)
        # ignore comments so commented-out vanilla chains do not look like live references
        t = "\n".join(re.sub(r"#.*$", "", line) for line in t.splitlines())
        for ref in set(re.findall(r"(?:country_event|province_event)\s*=\s*\{\s*id\s*=\s*([A-Za-z0-9_.]+)", t)):
            if ref.startswith(CUSTOM_PREFIXES):
                if ref not in all_event_ids:
                    unresolved_refs.append(f"{path.name}: -> {ref}")
            elif ref not in all_event_ids and ref not in game_event_ids:
                # vanilla reference that does not resolve anywhere (ignore malformed/technical placeholders)
                unresolved_refs.append(f"{path.name}: -> {ref} (not in source/game)")
    for e in unresolved_refs:
        errors.append(f"unresolved event reference: {e}")

    report = {
        "passed": not errors,
        "event_file_count": len(event_files),
        "custom_event_file_count": custom_file_count,
        "vanilla_override_event_file_count": len(event_files) - custom_file_count,
        "custom_event_count": custom_event_count,
        "custom_option_count": custom_option_count,
        "source_custom_modifier_count": len(source_mods),
        "source_custom_modifier_files": sum(1 for p in (SRC / "common" / "event_modifiers").glob("*.txt") if p.name.startswith(CUSTOM_PREFIXES)),
        "source_decisions": len(decision_ids),
        "localisation_files": len(loc_files),
        "localisation_keys": len(loc_keys),
        "duplicate_event_ids": dup_event_ids,
        "duplicate_custom_modifiers": dup_mods,
        "vanilla_modifier_collisions": vanilla_mod_collisions,
        "errors": errors,
    }
    (ROOT / "verification" / "merge_conflict_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    L = [
        "# EU4 Rework：EventRework 合并冲突核验报告",
        "",
        "> 生成工具：`tools/verify_merged_content.py`  ",
        "> 合并来源：已归档的 `EventRework` 工程（38 个自定义事件文件、38 个自定义修正文件、38 个自定义本地化文件）",
        "",
        "## 1. 合并后规模",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| `source/events` 事件文件总数 | {len(event_files)} |",
        f"| 原版覆盖事件文件 | {len(event_files) - custom_file_count} |",
        f"| 自定义事件文件（`eu4r_*` + `event_rework_*`） | {custom_file_count} |",
        f"| 自定义事件数 | {custom_event_count} |",
        f"| 自定义事件选项数 | {custom_option_count} |",
        f"| 源码自定义修正定义数 | {len(source_mods)} |",
        f"| 源码自定义决议数 | {len(decision_ids)} |",
        f"| 源码本地化文件数 | {len(loc_files)} |",
        f"| 源码本地化键数 | {len(loc_keys)} |",
        "",
        "## 2. 冲突核验结果",
        "",
        f"- 重复顶层事件 ID：**{len(dup_event_ids)}**",
        f"- 重复自定义修正定义：**{len(dup_mods)}**",
        f"- 与原版修正撞名：**{len(vanilla_mod_collisions)}**",
        f"- 硬错误合计：**{len(errors)}**",
        "",
        "检查项目：",
        "",
        "1. 全部源事件文件（原版覆盖 + `eu4r_*` + `event_rework_*`）的顶层事件 ID 全局唯一；",
        "2. 自定义事件文件均声明 `namespace`，事件 ID 前缀与 namespace 一致；",
        "3. 自定义事件标题/描述/选项/custom_tooltip 本地化键存在，图标全部为游戏真实 `*_eventPicture`；",
        "4. 自定义 modifier 名称全局唯一、不与原版 modifier 撞名、均有本地化（`eu4r_*` 同时校验 `_desc`）；",
        "5. 自定义事件/决议中所有 `er_` / `eu4r_` 前缀 modifier 引用可解析；",
        "6. 决议 ID 唯一且 `_title`/`_desc` 本地化存在；",
        "7. 自定义前缀事件引用（`eu4r_*` / `event_rework_*`）均可解析到源事件，原版事件引用可解析到源事件或游戏原版；",
        "8. 源码本地化无重复键（`validate.py` 同步检查）。",
        "",
    ]
    if errors:
        L += ["## 3. 错误明细", ""]
        for e in errors[:200]:
            L.append(f"- {e}")
    else:
        L += ["## 3. 结果", "", "- 无冲突、无未解析引用、无本地化缺失；合并内容可独立构建部署。"]
    (ROOT / "verification" / "merge_conflict_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    print(json.dumps({k: v for k, v in report.items() if k not in ("errors", "duplicate_event_ids", "duplicate_custom_modifiers", "vanilla_modifier_collisions")}, ensure_ascii=False, indent=2))
    print(f"errors={len(errors)}")
    if errors:
        for e in errors[:80]:
            print("  -", e)
        return 1
    print("PASSED: merged content conflict checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
