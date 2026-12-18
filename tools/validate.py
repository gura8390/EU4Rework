"""Static validator for EU4Rework mod (events, decisions, great_projects, on_actions, modifiers, localisation)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from localisation_codec import encode
from eu4_paths import eu4_game_dir

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"
GAME_DIR = eu4_game_dir()

LOC_LINE_RE = re.compile(r'^\s+([A-Za-z0-9_.\-]+):(\d*)\s+"((?:\\.|[^"\\])*)"\s*(?:#.*)?$')
PICTURE_RE = re.compile(r'name\s*=\s*"([^"]+)"')


def read_text_safe(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp1252", errors="replace")


def strip_comment(line: str) -> str:
    in_quotes = False
    out = []
    for ch in line:
        if ch == '"':
            in_quotes = not in_quotes
        if ch == "#" and not in_quotes:
            break
        out.append(ch)
    return "".join(out)


def check_braces(path: Path) -> list[str]:
    errors = []
    text = read_text_safe(path)
    depth = 0
    for idx, raw in enumerate(text.splitlines(), 1):
        line = strip_comment(raw)
        in_quotes = False
        for ch in line:
            if ch == '"':
                in_quotes = not in_quotes
            elif not in_quotes:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth < 0:
                        errors.append(f"{path.relative_to(SOURCE)}:{idx}: unexpected closing brace '}}'")
                        depth = 0
    if depth != 0:
        errors.append(f"{path.relative_to(SOURCE)}: unclosed braces (remaining depth={depth})")
    return errors


def load_game_pictures() -> set[str]:
    pics: set[str] = set()
    iface = GAME_DIR / "interface"
    if not iface.is_dir():
        return pics
    for gfx in iface.glob("*.gfx"):
        try:
            text = gfx.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for m in PICTURE_RE.finditer(text):
            pics.add(m.group(1))
    return pics


def parse_localisation() -> tuple[dict[str, str], list[str]]:
    keys: dict[str, str] = {}
    errors: list[str] = []
    loc_dir = SOURCE / "localisation"
    if not loc_dir.is_dir():
        return keys, []
    for yml in sorted(loc_dir.glob("*.yml")):
        if not yml.name.endswith("_l_english.yml"):
            errors.append(f"{yml.name}: EU4 localisation file must end with '_l_english.yml'")
        try:
            text = yml.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError as exc:
            errors.append(f"{yml.name}: invalid UTF-8: {exc}")
            continue
        lines = text.splitlines()
        first_non_empty = next((l.strip() for l in lines if l.strip() and not l.strip().startswith("#")), "")
        if first_non_empty != "l_english:":
            errors.append(f"{yml.name}: first non-empty line must be 'l_english:' (got {first_non_empty!r})")
        for idx, raw in enumerate(lines, 1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#") or stripped == "l_english:":
                continue
            m = LOC_LINE_RE.match(raw)
            if not m:
                errors.append(f"{yml.name}:{idx}: malformed localisation line: {raw[:80]}")
                continue
            key, _, val = m.groups()
            if key in keys:
                errors.append(f"{yml.name}:{idx}: duplicate localisation key '{key}'")
            keys[key] = val
            try:
                encode(val)
            except ValueError as exc:
                errors.append(f"{yml.name}:{idx}: non-BMP character in '{key}': {exc}")
    return keys, errors


def main() -> int:
    errors: list[str] = []
    stats = {
        "txt_files": 0,
        "gfx_files": 0,
        "event_files": 0,
        "decision_files": 0,
        "great_project_files": 0,
        "modifier_files": 0,
        "localisation_keys": 0,
    }

    game_pics = load_game_pictures()
    loc_keys, loc_errors = parse_localisation()
    errors.extend(loc_errors)
    stats["localisation_keys"] = len(loc_keys)

    # Check braces on every .txt and .gfx file under source/
    for txt in sorted(SOURCE.rglob("*.txt")):
        stats["txt_files"] += 1
        rel = txt.relative_to(SOURCE).as_posix()
        if rel.startswith("events/"):
            stats["event_files"] += 1
        elif rel.startswith("decisions/"):
            stats["decision_files"] += 1
        elif rel.startswith("common/great_projects/"):
            stats["great_project_files"] += 1
        elif rel.startswith("common/event_modifiers/"):
            stats["modifier_files"] += 1
        errors.extend(check_braces(txt))

        # Check custom event pictures & common pitfalls on eu4r_* files
        if txt.name.startswith("eu4r_"):
            text = read_text_safe(txt)
            if rel.startswith("events/"):
                for pic_m in re.finditer(r'\bpicture\s*=\s*"?([A-Za-z0-9_]+)"?', text):
                    if game_pics and pic_m.group(1) not in game_pics:
                        errors.append(f"{rel}: unknown event picture '{pic_m.group(1)}'")
                if re.search(r'(?<![A-Za-z0-9_])war\s*=\s*(yes|no)\b', text):
                    errors.append(f"{rel}: invalid trigger 'war = yes/no' (use 'is_at_war')")
            if rel.startswith("common/event_modifiers/"):
                for idx, raw in enumerate(text.splitlines(), 1):
                    line = strip_comment(raw).strip()
                    if re.match(r'^(land_maintenance|naval_maintenance)\s*=', line):
                        errors.append(f"{rel}:{idx}: use '*_modifier' instead of '{line.split('=')[0].strip()}'")

    for gfx in sorted(SOURCE.rglob("*.gfx")):
        stats["gfx_files"] += 1
        errors.extend(check_braces(gfx))

    report = {
        "passed": len(errors) == 0,
        "stats": stats,
        "error_count": len(errors),
        "errors": errors,
    }
    report_path = ROOT / "verification" / "static-report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(stats, ensure_ascii=False, indent=2))
    if errors:
        print(f"\nFAILED with {len(errors)} error(s):")
        for e in errors[:50]:
            print("  -", e)
        return 1
    print("\nPASSED: 0 errors.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
