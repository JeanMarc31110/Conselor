"""Room detection for Solvia (PMU vs PokerStars)."""
from __future__ import annotations

import sys
from pathlib import Path

_tr = Path(__file__).resolve().parent / "table_reader"
if str(_tr) not in sys.path:
    sys.path.insert(0, str(_tr))

from site_detect import (  # noqa: E402
    SITE_PMU,
    SITE_POKERSTARS,
    detect_running_clients,
    is_pokerstars,
    normalize_site,
    resolve_site,
)

__all__ = [
    "SITE_PMU",
    "SITE_POKERSTARS",
    "detect_running_clients",
    "is_pokerstars",
    "normalize_site",
    "resolve_site",
]