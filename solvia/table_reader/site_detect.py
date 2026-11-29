"""Detect which poker room Solvia should read (PMU Qt vs PokerStars Cocos)."""
from __future__ import annotations

import os
import sys

SITE_PMU = "pmu"
SITE_POKERSTARS = "pokerstars"
_STARS_ALIASES = frozenset({"pokerstars", "stars", "ps"})
_PMU_ALIASES = frozenset({"pmu", "winamax", "pokerclient"})  # winamax reserved alias unused


def normalize_site(value: str | None) -> str | None:
    if value is None:
        return None
    key = value.strip().lower()
    if not key:
        return None
    if key in _STARS_ALIASES:
        return SITE_POKERSTARS
    if key in _PMU_ALIASES or key == "auto":
        return SITE_PMU if key != "auto" else None
    return None


def _process_names_windows() -> set[str]:
    names: set[str] = set()
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        TH32CS_SNAPPROCESS = 0x00000002
        INVALID = ctypes.c_void_p(-1).value

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [
                ("dwSize", wintypes.DWORD),
                ("cntUsage", wintypes.DWORD),
                ("th32ProcessID", wintypes.DWORD),
                ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
                ("th32ModuleID", wintypes.DWORD),
                ("cntThreads", wintypes.DWORD),
                ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wintypes.DWORD),
                ("szExeFile", wintypes.WCHAR * 260),
            ]

        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snap == INVALID:
            raise OSError("CreateToolhelp32Snapshot failed")
        try:
            entry = PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            if not kernel32.Process32FirstW(snap, ctypes.byref(entry)):
                return names
            while True:
                names.add(entry.szExeFile.lower())
                if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                    break
        finally:
            kernel32.CloseHandle(snap)
    except Exception:
        # Fallback: PowerShell-free attempt via tasklist
        try:
            import subprocess
            out = subprocess.check_output(
                ["tasklist", "/FO", "CSV", "/NH"],
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                errors="ignore",
            )
            for line in out.splitlines():
                if line.startswith('"'):
                    name = line.split('","', 1)[0].strip('"').lower()
                    if name:
                        names.add(name)
        except Exception:
            pass
    return names


def detect_running_clients() -> dict[str, bool]:
    """Return which known clients are running."""
    if sys.platform != "win32":
        return {SITE_PMU: False, SITE_POKERSTARS: False}
    names = _process_names_windows()
    return {
        SITE_PMU: "pokerclient.exe" in names,
        SITE_POKERSTARS: (
            "pokerstars.exe" in names
            or "pokerstarsopengl.exe" in names
        ),
    }


def resolve_site(*, env: dict | None = None, prefer: str | None = None) -> str:
    """Pick the room.

    Order:
    1. Explicit SOLVIA_SITE (not auto) if set
    2. Running client exclusive match
    3. If both running: prefer PMU (historical default)
    4. If none: prefer arg, else PMU
    """
    environ = env if env is not None else os.environ
    forced = normalize_site(environ.get("SOLVIA_SITE"))
    # SOLVIA_SITE=auto means force detection
    raw = (environ.get("SOLVIA_SITE") or "").strip().lower()
    if forced is not None and raw != "auto":
        return forced

    running = detect_running_clients()
    pmu, stars = running[SITE_PMU], running[SITE_POKERSTARS]
    if stars and not pmu:
        return SITE_POKERSTARS
    if pmu and not stars:
        return SITE_PMU
    if pmu and stars:
        return SITE_PMU
    pref = normalize_site(prefer)
    return pref or SITE_PMU


def is_pokerstars(site: str | None = None) -> bool:
    return (site or resolve_site()) == SITE_POKERSTARS