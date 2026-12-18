"""Shared read-only parsers for EU4Rework Great Projects tools."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterator

from eu4_paths import eu4_game_dir

GAME_DIR = eu4_game_dir()


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def strip_comments(text: str) -> str:
    chars = list(text)
    inq = False
    esc = False
    i = 0
    n = len(chars)
    while i < n:
        c = chars[i]
        if inq:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                inq = False
        else:
            if c == '"':
                inq = True
            elif c == "#":
                while i < n and chars[i] not in "\r\n":
                    chars[i] = " "
                    i += 1
                continue
        i += 1
    return "".join(chars)


def match_brace(s: str, open_idx: int) -> int:
    depth = 0
    i = open_idx
    n = len(s)
    inq = False
    while i < n:
        c = s[i]
        if inq:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                inq = False
        else:
            if c == '"':
                inq = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    return -1


def iter_members(body: str) -> Iterator[tuple[str, bool, str]]:
    """Iterate direct members of a block. Keys may contain hyphens."""
    i = 0
    n = len(body)
    while i < n:
        while i < n and body[i].isspace():
            i += 1
        if i >= n:
            break
        start = i
        while i < n and not body[i].isspace() and body[i] not in "={}":
            i += 1
        key = body[start:i]
        while i < n and body[i].isspace():
            i += 1
        if i >= n:
            break
        if body[i] != "=":
            while i < n and body[i] not in "\r\n":
                i += 1
            continue
        i += 1
        while i < n and body[i].isspace():
            i += 1
        if i >= n:
            break
        if body[i] == "{":
            end = match_brace(body, i)
            if end < 0:
                end = n - 1
            yield key, True, body[i + 1:end]
            i = end + 1
        else:
            if body[i] == '"':
                j = i + 1
                while j < n:
                    if body[j] == "\\":
                        j += 2
                        continue
                    if body[j] == '"':
                        break
                    j += 1
                yield key, False, body[i + 1:j]
                i = j + 1
            else:
                j = i
                while j < n and not body[j].isspace():
                    j += 1
                yield key, False, body[i:j]
                i = j


def iter_top_blocks(text: str) -> Iterator[tuple[str, str]]:
    """Yield (name, body) for top-level `name = { ... }` blocks."""
    clean = strip_comments(text)
    n = len(clean)
    i = 0
    while i < n:
        while i < n and clean[i].isspace():
            i += 1
        if i >= n:
            break
        start = i
        while i < n and not clean[i].isspace() and clean[i] not in "={}":
            i += 1
        key = clean[start:i]
        if not key:
            i += 1
            continue
        while i < n and clean[i].isspace():
            i += 1
        if i >= n or clean[i] != "=":
            while i < n and clean[i] not in "\r\n":
                i += 1
            continue
        i += 1
        while i < n and clean[i].isspace():
            i += 1
        if i >= n:
            break
        if clean[i] == "{":
            end = match_brace(clean, i)
            if end < 0:
                end = n - 1
            yield key, clean[i + 1:end]
            i = end + 1
        else:
            j = i
            while j < n and not clean[j].isspace():
                j += 1
            i = j


def top_level_spans(text: str) -> list[tuple[str, int, int]]:
    """Return (name, body_start, body_end) offsets in original text for top-level blocks."""
    spans: list[tuple[str, int, int]] = []
    i = 0
    n = len(text)
    inq = False
    while i < n:
        c = text[i]
        if inq:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                inq = False
            i += 1
            continue
        if c == '"':
            inq = True
            i += 1
            continue
        if c == "#":
            while i < n and text[i] not in "\r\n":
                i += 1
            continue
        if c.isspace() or c in "{}":
            i += 1
            continue
        start = i
        while i < n and not text[i].isspace() and text[i] not in "={}":
            i += 1
        key = text[start:i]
        j = i
        while j < n and text[j].isspace():
            j += 1
        if j >= n or text[j] != "=":
            i = i if i > start else start + 1
            continue
        j += 1
        while j < n and text[j].isspace():
            j += 1
        if j >= n or text[j] != "{":
            i = j
            continue
        end = match_brace(text, j)
        if end < 0:
            end = n - 1
        spans.append((key, j + 1, end))
        i = end + 1
    return spans


def parse_modifier_body(body: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    mods: dict[str, Any] = {}
    conditional: list[dict[str, Any]] = []
    for k, is_block, v in iter_members(body):
        if is_block:
            if k == "conditional_modifier":
                trig = ""
                mod = {}
                for kk, bb, vv in iter_members(v):
                    if kk == "trigger":
                        trig = vv.strip()
                    elif kk == "modifier":
                        for mk, mb, mv in iter_members(vv):
                            if not mb:
                                try:
                                    mod[mk] = float(mv)
                                except ValueError:
                                    mod[mk] = mv.strip()
                conditional.append({"trigger": trig, "modifier": mod})
            continue
        try:
            mods[k] = float(v)
        except ValueError:
            mods[k] = v.strip()
    return mods, conditional


def parse_monument_block(name: str, body: str) -> dict[str, Any]:
    d: dict[str, Any] = {
        "id": name,
        "raw": body,
        "fields": {},
        "triggers": {},
        "tiers": {},
    }
    for k, is_block, v in iter_members(body):
        if k in ("start", "starting_tier", "build_cost", "type", "date", "can_be_moved", "move_days_per_unit_distance"):
            d["fields"][k] = v.strip() if not is_block else v.strip()
        elif k in ("build_trigger", "can_use_modifiers_trigger", "can_upgrade_trigger", "keep_trigger", "on_built", "on_destroyed") and is_block:
            d["triggers"][k] = v.strip()
        elif re.match(r"tier_[0-3]$", k) and is_block:
            tier: dict[str, Any] = {
                "upgrade_time": None,
                "cost_to_upgrade": None,
                "province_modifiers": {},
                "country_modifiers": {},
                "area_modifier": {},
                "conditionals": [],
            }
            for kk, bb, vv in iter_members(v):
                if kk == "upgrade_time" and bb:
                    mm = re.search(r"months\s*=\s*(\d+)", vv)
                    if mm:
                        tier["upgrade_time"] = int(mm.group(1))
                elif kk == "cost_to_upgrade" and bb:
                    mm = re.search(r"factor\s*=\s*([0-9.]+)", vv)
                    if mm:
                        tier["cost_to_upgrade"] = float(mm.group(1))
                elif kk == "province_modifiers" and bb:
                    tier["province_modifiers"], cond = parse_modifier_body(vv)
                    tier["conditionals"] += cond
                elif kk == "country_modifiers" and bb:
                    tier["country_modifiers"], cond = parse_modifier_body(vv)
                    tier["conditionals"] += cond
                elif kk == "area_modifier" and bb:
                    tier["area_modifier"], _ = parse_modifier_body(vv)
            d["tiers"][k] = tier
    try:
        d["start"] = int(str(d["fields"].get("start", "0")).strip())
    except ValueError:
        d["start"] = 0
    try:
        d["starting_tier"] = int(str(d["fields"].get("starting_tier", "0")).strip())
    except ValueError:
        d["starting_tier"] = 0
    d["start"] = d["start"] if isinstance(d["start"], int) else 0
    return d


def parse_monuments(path: Path) -> list[dict[str, Any]]:
    text = read_text(path)
    out = []
    for name, body in iter_top_blocks(text):
        if "start" in body and "tier_0" in body:
            out.append(parse_monument_block(name, body))
    return out


def parse_areas() -> dict[int, str]:
    text = strip_comments(read_text(GAME_DIR / "map" / "area.txt"))
    out: dict[int, str] = {}
    for name, body in iter_top_blocks(text):
        if name == "color":
            continue
        body = re.sub(r"color\s*=\s*\{[^{}]*\}", "", body)
        nums = re.findall(r"\d+", body)
        if not nums:
            continue
        for x in nums:
            out[int(x)] = name
    return out


def parse_regions() -> dict[str, list[str]]:
    text = strip_comments(read_text(GAME_DIR / "map" / "region.txt"))
    out: dict[str, list[str]] = {}
    for name, body in iter_top_blocks(text):
        if not name.endswith("_region"):
            continue
        m = re.search(r"areas\s*=\s*\{([^{}]*)\}", body, re.S)
        if not m:
            out[name] = []
            continue
        out[name] = re.findall(r"[A-Za-z0-9_]+", m.group(1))
    return out


def parse_continents() -> dict[int, str]:
    text = strip_comments(read_text(GAME_DIR / "map" / "continent.txt"))
    out: dict[int, str] = {}
    for name, body in iter_top_blocks(text):
        if name == "color":
            continue
        for x in re.findall(r"\d+", body):
            out[int(x)] = name
    return out


def parse_superregions() -> dict[str, list[str]]:
    text = strip_comments(read_text(GAME_DIR / "map" / "superregion.txt"))
    out: dict[str, list[str]] = {}
    for name, body in iter_top_blocks(text):
        out[name] = re.findall(r"[A-Za-z0-9_]+_region", body)
    return out


def parse_province_names() -> dict[int, str]:
    out: dict[int, str] = {}
    for p in (GAME_DIR / "history" / "provinces").glob("*.txt"):
        m = re.match(r"(\d+)\s*-\s*(.*)\.txt$", p.name)
        if m:
            out[int(m.group(1))] = m.group(2)
    return out


def build_geo_index() -> dict[str, Any]:
    areas = parse_areas()
    regions = parse_regions()
    continents = parse_continents()
    superregions = parse_superregions()
    area_to_region: dict[str, str] = {}
    for rn, al in regions.items():
        for a in al:
            area_to_region[a] = rn
    region_to_super: dict[str, str] = {}
    for sr, rl in superregions.items():
        for r in rl:
            region_to_super[r] = sr
    region_to_continent: dict[str, str] = {}
    for pid, area in areas.items():
        reg = area_to_region.get(area)
        cont = continents.get(pid)
        if reg and cont and reg not in region_to_continent:
            region_to_continent[reg] = cont
    return {
        "areas": areas,
        "regions": regions,
        "area_to_region": area_to_region,
        "continents": continents,
        "superregions": superregions,
        "region_to_super": region_to_super,
        "region_to_continent": region_to_continent,
        "province_names": parse_province_names(),
    }


def province_info(pid: int, geo: dict[str, Any]) -> dict[str, Any]:
    area = geo["areas"].get(pid, "?")
    region = geo["area_to_region"].get(area, "?")
    return {
        "province": pid,
        "province_name": geo["province_names"].get(pid, "?"),
        "area": area,
        "region": region,
        "continent": geo["continents"].get(pid, geo["region_to_continent"].get(region, "?")),
        "superregion": geo["region_to_super"].get(region, "?"),
    }
