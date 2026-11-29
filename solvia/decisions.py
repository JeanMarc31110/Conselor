"""Sélectionne les captures utiles : une par décision du héros, en partant de la fin."""
from __future__ import annotations

import json


def reversed_lines(path, block=1024 * 1024):
    """Lignes d'un fichier texte, de la fin vers le début, sans tout charger d'un coup."""
    with open(path, "rb") as handle:
        handle.seek(0, 2)
        position = handle.tell()
        pending = b""
        while position > 0:
            step = min(block, position)
            position -= step
            handle.seek(position)
            pending = handle.read(step) + pending
            parts = pending.split(b"\n")
            pending = parts[0]
            for line in reversed(parts[1:]):
                if line.strip():
                    yield line
        if pending.strip():
            yield pending


def _payload_of(line):
    value = json.loads(line)
    if isinstance(value, dict) and isinstance(value.get("payload"), dict):
        return value["payload"]
    return value if isinstance(value, dict) else None


def load_advice_payloads(path, limit):
    """Les `limit` derniers états de tour du héros, dans l'ordre chronologique.

    `limit` None parcourt tout le fichier. Sinon la lecture s'arrête dès
    que ce nombre de décisions (ou, à défaut, de snapshots) est atteint.
    """
    turn_states = []
    snapshots = []
    for raw in reversed_lines(path):
        if (b'"hero_turn_state"' not in raw and b'"decision"' not in raw
                and b'"snapshot"' not in raw):
            continue
        try:
            payload = _payload_of(raw)
        except (UnicodeError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        kind = payload.get("type")
        if kind in ("hero_turn_state", "decision"):
            turn_states.append(payload)
            if limit is not None and len(turn_states) >= limit:
                break
        elif kind == "snapshot" and not turn_states:
            snapshots.append(payload)
            if limit is not None and len(snapshots) >= limit:
                break
    chosen = turn_states if turn_states or not snapshots else snapshots
    if limit is not None:
        chosen = chosen[:limit]
    chosen.reverse()
    return chosen
