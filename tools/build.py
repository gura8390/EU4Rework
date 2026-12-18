"""Build EU4Rework runtime mod (with 52-Chinese localisation encoding) and optionally deploy."""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

from localisation_codec import encode

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"
RUNTIME = ROOT / "runtime"
MOD_DIR = Path(r"<local-path> Interactive\Europa Universalis IV\mod")
TARGET_DIR = MOD_DIR / "EU4Rework"
LAUNCHER_MOD = MOD_DIR / "EU4Rework.mod"

LOC_LINE_RE = re.compile(r'^(\s+[A-Za-z0-9_.\-]+:\d*\s+")((?:\\.|[^"\\])*)("(?:\s*#.*)?)$')


def encode_localisation_file(src: Path, dst: Path) -> None:
    text = src.read_text(encoding="utf-8-sig")
    out_lines: list[str] = []
    for line in text.splitlines():
        m = LOC_LINE_RE.match(line)
        if m:
            prefix, value, suffix = m.groups()
            out_lines.append(f"{prefix}{encode(value)}{suffix}")
        else:
            out_lines.append(line)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\r\n".join(out_lines) + "\r\n", encoding="utf-8-sig")


def build_runtime() -> None:
    if RUNTIME.exists():
        shutil.rmtree(RUNTIME)
    RUNTIME.mkdir(parents=True)

    shutil.copy2(SOURCE / "descriptor.mod", RUNTIME / "descriptor.mod")

    for sub in ("events", "decisions", "common", "interface", "gfx"):
        src_sub = SOURCE / sub
        if src_sub.is_dir() and any(src_sub.rglob("*")):
            shutil.copytree(src_sub, RUNTIME / sub)

    # Harmony extension: Lua, manifest, its own UTF-8 localisation, UI assets.
    # Tests stay in source; the game loads only the extension folders.
    harmony_src = SOURCE / "eu4-harmony"
    if harmony_src.is_dir():
        shutil.copytree(
            harmony_src,
            RUNTIME / "eu4-harmony",
            ignore=shutil.ignore_patterns("tests"),
        )

    loc_src = SOURCE / "localisation"
    loc_dst = RUNTIME / "localisation"
    loc_dst.mkdir(parents=True, exist_ok=True)
    if loc_src.is_dir():
        for yml in sorted(loc_src.glob("*.yml")):
            encode_localisation_file(yml, loc_dst / yml.name)

    print(f"Built runtime mod at {RUNTIME}")


def deploy_mod() -> None:
    if not MOD_DIR.is_dir():
        raise RuntimeError(f"EU4 mod directory not found: {MOD_DIR}")
    if TARGET_DIR.exists():
        shutil.rmtree(TARGET_DIR)
    shutil.copytree(RUNTIME, TARGET_DIR)

    descriptor = (RUNTIME / "descriptor.mod").read_text(encoding="utf-8-sig").rstrip()
    launcher_text = descriptor + f'\npath="{TARGET_DIR.as_posix()}"\n'
    LAUNCHER_MOD.write_text(launcher_text, encoding="utf-8")
    print(f"Deployed to {TARGET_DIR} and {LAUNCHER_MOD}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deploy", action="store_true", help="Deploy built mod to EU4 mod folder")
    args = parser.parse_args()
    build_runtime()
    if args.deploy:
        deploy_mod()
    return 0


if __name__ == "__main__":
    sys.exit(main())
