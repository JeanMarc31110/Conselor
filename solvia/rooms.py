"""Chemins des bases : la room choisit le dossier, le format choisit le fichier."""
from __future__ import annotations

import json
import os
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_ALIASES = {
    "pmu": "pmu",
    "pokerclient": "pmu",
    "pokerstars": "pokerstars",
    "stars": "pokerstars",
    "ps": "pokerstars",
}


def project_root():
    return _ROOT


def load_config():
    try:
        payload = json.loads((_ROOT / "solvia.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def current_room():
    """Room forcée par SOLVIA_SITE. None si le processus n'a pas choisi."""
    raw = (os.environ.get("SOLVIA_SITE") or "").strip().lower()
    return _ALIASES.get(raw)


def room_relative(kind, room=None):
    """Chemin relatif écrit dans rooms.<room>.<kind>, ou None."""
    key = room or current_room()
    if key not in ("pmu", "pokerstars"):
        return None
    block = load_config().get("rooms")
    if not isinstance(block, dict):
        return None
    chosen = block.get(key)
    if not isinstance(chosen, dict):
        return None
    value = chosen.get(kind)
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def absolute_path(relative):
    path = Path(relative)
    return path if path.is_absolute() else _ROOT / path
