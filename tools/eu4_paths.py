"""Portable path discovery for the EU4 Rework development tools.

Nothing here hardcodes a machine-specific drive or user folder.  Override the
discovery with environment variables when needed:

  EU4_GAME_DIR        Europa Universalis IV install folder (contains eu4.exe)
  EU4_USER_DIR        Documents/Paradox Interactive/Europa Universalis IV
  EU4_MOD_DIR         launcher mod folder (defaults to <EU4_USER_DIR>/mod)
  EU4_WORKSHOP_DIR    steamapps/workshop/content/236850
  EU4_LOC_52_DIRS     os.pathsep-separated localisation folders of the
                      installed Chinese language / supplementary mods
  EU4_EVENTREWORK_DIR optional archived EventRework checkout (legacy checks)

The Steam install and its library folders are discovered from the Windows
registry and libraryfolders.vdf.  Documents is discovered from the Windows
known folder and falls back to ~/Documents.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
APP_ID = "236850"
DEFAULT_52_IDS = ("1999055990", "2334831204")


def _unique(paths):
    out = []
    seen = set()
    for path in paths:
        if not path:
            continue
        p = Path(path)
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def documents_dir() -> Path:
    """The user's Documents folder (Windows known folder, else ~/Documents)."""
    if os.name == "nt":
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
            )
            with key:
                value, _ = winreg.QueryValueEx(key, "Personal")
            expanded = os.path.expandvars(value)
            if expanded:
                return Path(expanded)
        except OSError:
            pass
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [
                    ("Data1", wintypes.DWORD),
                    ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8),
                ]

            folder_id = GUID(
                0xFDD39AD0,
                0x238F,
                0x46AF,
                (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7),
            )
            path_ptr = ctypes.c_wchar_p()
            result = ctypes.windll.shell32.SHGetKnownFolderPath(
                ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr)
            )
            if result == 0 and path_ptr.value:
                value = path_ptr.value
                ctypes.windll.ole32.CoTaskMemFree(path_ptr)
                return Path(value)
        except Exception:  # noqa: BLE001 - discovery only, fall back to home
            pass
    return Path.home() / "Documents"


def _steam_roots() -> list[Path]:
    roots = []
    env = os.environ.get("STEAM_DIR")
    if env:
        roots.append(Path(env))
    if os.name == "nt":
        for hive, subkey, name in (
            ("HKCU", r"Software\Valve\Steam", "SteamPath"),
            ("HKLM", r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
            ("HKLM", r"SOFTWARE\Valve\Steam", "InstallPath"),
        ):
            try:
                import winreg

                hive_obj = winreg.HKEY_CURRENT_USER if hive == "HKCU" else winreg.HKEY_LOCAL_MACHINE
                with winreg.OpenKey(hive_obj, subkey) as key:
                    value, _ = winreg.QueryValueEx(key, name)
                if value:
                    roots.append(Path(os.path.expandvars(value)))
            except OSError:
                pass
        for env_name in ("ProgramFiles(x86)", "ProgramFiles"):
            base = os.environ.get(env_name)
            if not base:
                continue
            candidate = Path(base) / "Steam"
            if candidate.is_dir():
                roots.append(candidate)
    else:
        for candidate in (
            Path.home() / ".steam" / "steam",
            Path.home() / ".local" / "share" / "Steam",
        ):
            if candidate.is_dir():
                roots.append(candidate)
    return _unique(roots)


def _steam_libraries() -> list[Path]:
    libraries = []
    for root in _steam_roots():
        libraries.append(root)
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            try:
                text = vdf.read_text(encoding="utf-8-sig", errors="ignore")
            except OSError:
                continue
            for match in re.finditer(r'"path"\s+"([^"]+)"', text):
                libraries.append(Path(match.group(1).replace("\\\\", "\\")))
    return _unique(libraries)


def eu4_game_dir() -> Path:
    env = os.environ.get("EU4_GAME_DIR")
    if env:
        return Path(env)
    for library in _steam_libraries():
        candidate = library / "steamapps" / "common" / "Europa Universalis IV"
        if (candidate / "eu4.exe").is_file() or (candidate / "map").is_dir():
            return candidate
    raise FileNotFoundError(
        "Europa Universalis IV not found in any Steam library; set EU4_GAME_DIR"
    )


def eu4_user_dir() -> Path:
    env = os.environ.get("EU4_USER_DIR")
    if env:
        return Path(env)
    return documents_dir() / "Paradox Interactive" / "Europa Universalis IV"


def eu4_mod_dir() -> Path:
    env = os.environ.get("EU4_MOD_DIR")
    if env:
        return Path(env)
    return eu4_user_dir() / "mod"


def eu4_workshop_dir() -> Path:
    env = os.environ.get("EU4_WORKSHOP_DIR")
    if env:
        return Path(env)
    candidates = [lib / "steamapps" / "workshop" / "content" / APP_ID for lib in _steam_libraries()]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    for candidate in candidates:
        if candidate.parent.is_dir():
            return candidate
    raise FileNotFoundError(
        "Steam Workshop content for EU4 not found; set EU4_WORKSHOP_DIR"
    )


def eu4_loc_52_dirs() -> list[Path]:
    """Localisation folders of the Chinese language mods used for key checks."""
    env = os.environ.get("EU4_LOC_52_DIRS")
    if env:
        return [Path(part) for part in env.split(os.pathsep) if part]
    try:
        workshop = eu4_workshop_dir()
    except FileNotFoundError:
        return []
    return [workshop / mod_id / "localisation" for mod_id in DEFAULT_52_IDS]


def eu4_eventrework_dir() -> Path | None:
    """Optional archived EventRework checkout, used only by legacy reports."""
    env = os.environ.get("EU4_EVENTREWORK_DIR")
    return Path(env) if env else None


if __name__ == "__main__":
    for label, value in (
        ("game", eu4_game_dir),
        ("user", eu4_user_dir),
        ("mod", eu4_mod_dir),
        ("workshop", eu4_workshop_dir),
    ):
        try:
            print(f"{label}: {value()}")
        except Exception as exc:  # noqa: BLE001
            print(f"{label}: ERROR {exc}")
    print("loc_52:", [str(p) for p in eu4_loc_52_dirs() if p.is_dir()])
