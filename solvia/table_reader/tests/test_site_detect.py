"""Auto room detection (PMU vs PokerStars)."""
from __future__ import annotations

import sys
from pathlib import Path

TR = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[2]
for path in (str(ROOT), str(TR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from site_detect import SITE_PMU, SITE_POKERSTARS, normalize_site, resolve_site


def test_normalize_site():
    assert normalize_site("stars") == SITE_POKERSTARS
    assert normalize_site("PS") == SITE_POKERSTARS
    assert normalize_site("pmu") == SITE_PMU
    assert normalize_site("auto") is None
    assert normalize_site("") is None


def test_resolve_forced_env():
    assert resolve_site(env={"SOLVIA_SITE": "pokerstars"}) == SITE_POKERSTARS
    assert resolve_site(env={"SOLVIA_SITE": "pmu"}) == SITE_PMU


def test_resolve_exclusive_running(monkeypatch):
    import site_detect as sd

    monkeypatch.setattr(sd, "detect_running_clients", lambda: {SITE_PMU: False, SITE_POKERSTARS: True})
    assert resolve_site(env={"SOLVIA_SITE": "auto"}) == SITE_POKERSTARS
    monkeypatch.setattr(sd, "detect_running_clients", lambda: {SITE_PMU: True, SITE_POKERSTARS: False})
    assert resolve_site(env={}) == SITE_PMU


def test_resolve_both_defaults_pmu(monkeypatch):
    import site_detect as sd

    monkeypatch.setattr(sd, "detect_running_clients", lambda: {SITE_PMU: True, SITE_POKERSTARS: True})
    assert resolve_site(env={}) == SITE_PMU