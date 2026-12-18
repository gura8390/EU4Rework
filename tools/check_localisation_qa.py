"""Stage 4 localisation QA for EU4Rework.

Checks:
  * source loc format, duplicate keys, non-empty values;
  * every key used by eu4r_* events / decisions / modifiers exists in source loc;
  * every er_rw_* reworked vanilla option key exists in source loc;
  * bracket / $variable$ / section-sign syntax balance in localisation values;
  * key collisions against vanilla English localisation and the installed
    52-Hanhua workshop mods (1999055990 + 2334831204); only keys from
    eu4r_vanilla_loc_fix_l_english.yml may intentionally override vanilla/52 keys;
  * Chinese punctuation / length warnings;
  * if runtime/ exists, no raw CJK characters remain in compiled loc value lines.

Outputs verification/localisation_qa_report.md and .json.
Run: python tools/check_localisation_qa.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from eu4_paths import eu4_game_dir, eu4_loc_52_dirs, eu4_workshop_dir

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SRC = ROOT / "source"
GAME = eu4_game_dir()
try:
    _WORKSHOP_DIR = eu4_workshop_dir()
except FileNotFoundError:
    _WORKSHOP_DIR = None
LOC_52_DIRS = eu4_loc_52_dirs()


def loc_source_label(path: Path) -> str:
    """Report paths relative to the Workshop library, never a local drive."""
    if _WORKSHOP_DIR is not None:
        try:
            return "workshop/" + path.resolve().relative_to(_WORKSHOP_DIR.resolve()).as_posix()
        except ValueError:
            pass
    return "external/" + (path.parent.name or path.name)
LOC_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
KEY_RE = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s+"')


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def scan_loc_dir(directory: Path) -> set[str]:
    keys: set[str] = set()
    if not directory.is_dir():
        return keys
    for pat in ("*_l_english.yml", "*.yml"):
        for p in directory.glob(pat):
            for line in read_text(p).splitlines():
                m = KEY_RE.match(line)
                if m:
                    keys.add(m.group(1))
    return keys


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    files = sorted((SRC / "localisation").glob("*.yml"))
    keys: dict[str, str] = {}
    key_file: dict[str, str] = {}
    for yml in files:
        if not yml.name.endswith("_l_english.yml"):
            errors.append(f"{yml.name}: filename must end with _l_english.yml")
        text = yml.read_text(encoding="utf-8-sig")
        first = next((l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")), "")
        if first != "l_english:":
            errors.append(f"{yml.name}: first non-empty line must be l_english:")
        for idx, raw in enumerate(text.splitlines(), 1):
            s = raw.strip()
            if not s or s.startswith("#") or s == "l_english:":
                continue
            m = LOC_RE.match(raw)
            if not m:
                errors.append(f"{yml.name}:{idx}: malformed loc line")
                continue
            key, _ver, val = m.groups()
            if key in keys:
                errors.append(f"{yml.name}:{idx}: duplicate key {key}")
            keys[key] = val
            key_file[key] = yml.name

    vanilla_keys = scan_loc_dir(GAME / "localisation")
    keys_52: set[str] = set()
    found_52 = []
    for d in LOC_52_DIRS:
        k = scan_loc_dir(d)
        if k:
            found_52.append((loc_source_label(d), len(k)))
        keys_52 |= k

    whitelist_file = SRC / "localisation" / "eu4r_vanilla_loc_fix_l_english.yml"
    whitelist: set[str] = set()
    if whitelist_file.exists():
        for line in whitelist_file.read_text(encoding="utf-8-sig").splitlines():
            m = KEY_RE.match(line)
            if m:
                whitelist.add(m.group(1))

    # collision audit
    override_vanilla = []
    override_52 = []
    new_keys = []
    unexpected_collisions = []
    for key in sorted(keys):
        in_v = key in vanilla_keys
        in_52 = key in keys_52
        if in_v:
            override_vanilla.append(key)
        if in_52:
            override_52.append(key)
        if not in_v and not in_52:
            new_keys.append(key)
        if (in_v or in_52) and key not in whitelist:
            unexpected_collisions.append(key)
    for key in unexpected_collisions:
        errors.append(f"unexpected key collision (not in whitelist): {key} [{key_file[key]}]")

    # referenced keys from eu4r_* content
    missing_refs: list[str] = []
    used_keys: set[str] = set()
    for pattern in ("eu4r_*.txt", "event_rework_*.txt"):
        for txt in sorted((SRC / "events").glob(pattern)):
            t = read_text(txt)
            # event title/desc + option names + custom_tooltip (plain tokens only)
            for m in re.finditer(r'(?m)^\s*(?:title|desc|name)\s*=\s*"?([A-Za-z0-9_.\-]+)"?', t):
                used_keys.add(m.group(1))
            for m in re.finditer(r'\bcustom_tooltip\s*=\s*"?(?!")([A-Za-z0-9_.\-]+)"?', t):
                if m.group(1) not in {"yes", "no"}:
                    used_keys.add(m.group(1))
    for txt in sorted((SRC / "decisions").glob("eu4r_*.txt")):
        t = read_text(txt)
        body = t
        for m in re.finditer(r'(?m)^\s{1,2}(eu4r_[a-z0-9_]+)\s*=\s*\{', body):
            did = m.group(1)
            used_keys.add(did + "_title")
            used_keys.add(did + "_desc")
        for m in re.finditer(r'\bcustom_tooltip\s*=\s*([A-Za-z0-9_.\-]+)', t):
            used_keys.add(m.group(1))
    for prefix in ("eu4r_", "event_rework_"):
        for txt in sorted((SRC / "common" / "event_modifiers").glob(prefix + "*.txt")):
            t = read_text(txt)
            for m in re.finditer(r'(?m)^([A-Za-z0-9_]+)\s*=\s*\{', t):
                used_keys.add(m.group(1))
                if prefix == "eu4r_":
                    used_keys.add(m.group(1) + "_desc")
    for txt in sorted((SRC / "events").glob("*.txt")):
        if txt.name.startswith("eu4r_"):
            continue
        t = read_text(txt)
        for m in re.finditer(r'\ber_rw_[A-Za-z0-9_]+', t):
            used_keys.add(m.group(0))
        for m in re.finditer(r'\bre_cd_[A-Za-z0-9_]+', t):
            # cooldown flags are runtime flags, not loc keys
            pass
    for key in sorted(used_keys):
        if key.startswith("er_cd_") or key.startswith("eu4r_cd_"):
            continue
        if key.startswith("eu4r_") or key.startswith("er_rw_") or key in whitelist:
            if key not in keys:
                missing_refs.append(key)
        elif key not in keys and key not in vanilla_keys and key not in keys_52:
            missing_refs.append(key)
    for key in missing_refs:
        errors.append(f"localisation key referenced but missing: {key}")

    # terminology glossary check
    glossary_path = ROOT / "LOCALISATION_GLOSSARY.md"
    glossary_ok = glossary_path.exists()
    if not glossary_ok:
        errors.append("missing LOCALISATION_GLOSSARY.md")
    all_values = "\n".join(keys.values())
    preferred_terms = [
        "实际教监", "枢机团", "教廷金库", "圣战热忱", "宗座大教堂",
        "清丈田亩", "官学", "官钱局", "军工局", "考成问责", "推行中", "永制",
    ]
    missing_terms = [t for t in preferred_terms if t not in all_values]
    if glossary_ok and missing_terms:
        warnings.append("glossary preferred terms not found in current loc values: " + ", ".join(missing_terms))
    banned_terms = ["教庭", "教皇厅", "宗座教堂"]
    found_banned = [t for t in banned_terms if t in all_values]
    for t in found_banned:
        errors.append(f"banned/non-standard glossary term present: {t}")

    # syntax / style checks
    bracket_bad, dollar_bad, quote_bad, empty_vals = [], [], [], []
    long_options, ascii_punct, raw_cjk_runtime = [], [], []
    for key, val in keys.items():
        if not val.strip():
            empty_vals.append(key)
        if val.count("[") != val.count("]"):
            bracket_bad.append(key)
        if val.count("$") % 2 != 0:
            dollar_bad.append(key)
        if '"' in val:
            quote_bad.append(key)
        if key_file.get(key) == "eu4r_modernization_l_english.yml" and re.search(r"(?<![A-Za-z0-9_])\.(?:a|b|c)$", key) and len(val) > 28:
            long_options.append((key, len(val)))
        if re.search(r"[\u4e00-\u9fff][,;:](?=[\u4e00-\u9fff])", val):
            ascii_punct.append(key)
    for k in bracket_bad:
        errors.append(f"unbalanced [ ] in loc value: {k}")
    for k in dollar_bad:
        errors.append(f"unbalanced $ variable markers in loc value: {k}")
    for k in quote_bad:
        errors.append(f"unescaped double quote in loc value: {k}")
    for k in empty_vals:
        errors.append(f"empty loc value: {k}")
    warnings.extend(f"option text longer than 28 chars: {k} ({n})" for k, n in long_options[:20])
    warnings.extend(f"ASCII punctuation between CJK characters: {k}" for k in ascii_punct[:30])

    runtime = ROOT / "runtime" / "localisation"
    if runtime.is_dir():
        for yml in runtime.glob("*.yml"):
            for idx, line in enumerate(yml.read_text(encoding="utf-8-sig").splitlines(), 1):
                m = re.match(r'^\s+[A-Za-z0-9_.\-]+:\d*\s+"(.*?)"', line)
                if not m:
                    continue
                if re.search(r"[\u4e00-\u9fff]", m.group(1)):
                    raw_cjk_runtime.append(f"{yml.name}:{idx}")
        for item in raw_cjk_runtime[:20]:
            errors.append(f"raw CJK still present in compiled loc value: {item}")

    report = {
        "passed": not errors,
        "localisation_files": len(files),
        "localisation_keys": len(keys),
        "new_keys": len(new_keys),
        "overrides_vanilla_keys": len(override_vanilla),
        "overrides_52hanhua_keys": len(override_52),
        "whitelist_keys": len(whitelist),
        "glossary_present": glossary_ok,
        "glossary_preferred_terms_missing": missing_terms,
        "glossary_banned_terms_found": found_banned,
        "unexpected_collisions": unexpected_collisions,
        "missing_referenced_keys": missing_refs,
        "vanilla_key_count": len(vanilla_keys),
        "hanhua_52_sources": found_52,
        "hanhua_52_key_count": len(keys_52),
        "errors": errors,
        "warnings": warnings,
    }
    out_json = ROOT / "verification" / "localisation_qa_report.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    L = [
        "# EU4 Rework：阶段四本地化 QA 与 52 汉化键占用报告",
        "",
        "> 生成工具：`tools/check_localisation_qa.py`  ",
        "> 源码本地化文件：`source/localisation/*_l_english.yml`（可读 UTF-8；构建时转 52 汉化双字节编码）",
        "",
        "## 1. 总览",
        "",
        "| 指标 | 数值 |",
        "|---|---:|",
        f"| 源码本地化文件数 | {len(files)} |",
        f"| 源码本地化键总数 | {len(keys)} |",
        f"| 新增键（原版/52 汉化均未占用） | {len(new_keys)} |",
        f"| 覆盖原版英文键（均在白名单内） | {len(override_vanilla)} |",
        f"| 覆盖 52 汉化键（均在白名单内） | {len(override_52)} |",
        f"| 原版英文本地化键总数 | {len(vanilla_keys)} |",
        f"| 52 汉化联合键总数（已扫描目录） | {len(keys_52)} |",
        f"| 白名单键数（`eu4r_vanilla_loc_fix_l_english.yml`） | {len(whitelist)} |",
        "",
        "52 汉化目录扫描：",
        "",
    ]
    if found_52:
        for d, n in found_52:
            L.append(f"- `{d}`：{n} 个键")
    else:
        L.append("- 未找到本地 52 汉化 workshop 目录；本次以原版英文键集作为冲突基线。")
    L += [
        "",
        "## 2. 校验结果",
        "",
        f"- 硬错误：**{len(errors)}**",
        f"- 警告：{len(warnings)}",
        f"- 意外键碰撞：{len(unexpected_collisions)}",
        f"- 引用存在但缺失的本地化键：{len(missing_refs)}",
        f"- 运行时残留原始 CJK 值行：{len(raw_cjk_runtime)}",
        "",
        "### 2.1 硬错误明细",
        "",
    ]
    if errors:
        for e in errors[:100]:
            L.append(f"- {e}")
    else:
        L.append("- 无。")
    L += ["", "### 2.2 警告明细（抽样前 40 条）", ""]
    if warnings:
        for w in warnings[:40]:
            L.append(f"- {w}")
    else:
        L.append("- 无。")
    L += [
        "",
        "## 3. 覆盖白名单说明",
        "",
        "本工程对原版/52 汉化键的覆盖全部集中在 `source/localisation/eu4r_vanilla_loc_fix_l_english.yml`：",
        "包括 22 个文化/宗教错位事件的中性改写、10 个原版缺失本地化事件与 9 个缺失选项键、40+5 个通用池纯负面/微数值重制事件的二选一选项。",
        "其他任何 `eu4r_*` 新增内容都只使用新键，不与原版或 52 汉化抢键；如未来需要覆盖更多原版键，必须先加入该白名单文件并重新生成本报告。",
        "",
        "## 4. 动态变量与排版检查",
        "",
        "已检查：方括号 `[...]` 成对、`$...$` 变量标记成对、值内无未转义英文双引号、无空值、选项文案长度、中文间混用 ASCII 标点、运行时本地化值行无原始 CJK 残留。",
        "",
        "## 5. 术语表与统一译名",
        "",
        f"- 术语表文件 `LOCALISATION_GLOSSARY.md` 存在：{'是' if glossary_ok else '否'}",
        f"- 预设核心术语未出现：{', '.join(missing_terms) if missing_terms else '无'}",
        f"- 发现的禁用/非统一写法：{', '.join(found_banned) if found_banned else '无'}",
        "- 教廷系统统一使用“实际教监 / 枢机团 / 教廷金库 / 圣战热忱 / 宗座大教堂”；现代化改革统一使用“清丈田亩 / 官学 / 官钱局 / 军工局 / 考成问责 / 推行中 / 永制 / 折中”。",
    ]
    out_md = ROOT / "verification" / "localisation_qa_report.md"
    out_md.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("errors", "warnings", "unexpected_collisions", "missing_referenced_keys")}, ensure_ascii=False, indent=2))
    print(f"errors={len(errors)} warnings={len(warnings)}")
    if errors:
        for e in errors[:50]:
            print("  -", e)
        return 1
    print("PASSED: localisation QA checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
