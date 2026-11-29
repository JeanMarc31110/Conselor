"""Extraction prudente de quelques libellés tournoi visibles dans le client PMU."""
from __future__ import annotations

import re

from .game_format import tournament_context_from_title


_LABEL = re.compile(
    r"\b(?:antes?|level|niveau|players?\s+remaining|joueurs?\s+restants?|"
    r"places?\s+paid|places?\s+payées?|prize\s+pool|dotation|bounty|prime|"
    r"tournament|tournoi)\b",
    re.IGNORECASE,
)
_ANTE = re.compile(r"\bantes?\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(€|eur|bb|chips?)?(?![\w])", re.IGNORECASE)
_LEVEL = re.compile(r"\b(?:blind\s*)?(?:level|niveau)\s*[:#]?\s*(\d+)\b", re.IGNORECASE)
_REMAINING = re.compile(r"\b(?:players?\s+remaining|joueurs?\s+restants?)\s*[:#]?\s*(\d+)\b", re.IGNORECASE)
_PAID = re.compile(r"\bplaces?\s+(?:paid|payées?)\s*[:#]?\s*(\d+)\b", re.IGNORECASE)


def decode_tournament_text(records):
    """Parse uniquement les libellés visibles et explicitement étiquetés.

    Les valeurs d'ante sans unité restent des nombres bruts avec unité inconnue;
    aucune conversion en BB, devise ou profondeur n'est faite.
    """
    labels = []
    for record in records if isinstance(records, list) else ():
        if not isinstance(record, dict) or record.get("type") != "table_text":
            continue
        label = record.get("label")
        if (record.get("shown") is True and record.get("hero") is not True and isinstance(label, str)
                and len(label) <= 160 and _LABEL.search(label)):
            labels.append({"label": label.strip(), "object": str(record.get("object") or "")[:96]})

    info = {"ante": None, "ante_unit": None, "level": None, "remaining": None,
            "paid_places": None, "payouts": None, "prize_pool": None, "prize_pool_unit": None,
            "stacks": None, "bounty_values": None, "table_text": labels}
    bounties = []
    for item in labels:
        label = item["label"]
        match = _ANTE.search(label)
        if match and info["ante"] is None:
            number = _number(match.group(1))
            if number is not None:
                info["ante"] = number
                unit = match.group(2)
                info["ante_unit"] = "bb" if unit and unit.lower() == "bb" else (
                    "currency" if unit and unit.lower() in {"€", "eur"} else
                    "chips" if unit and unit.lower().startswith("chip") else None
                )
        for key, pattern in (("level", _LEVEL), ("remaining", _REMAINING), ("paid_places", _PAID)):
            match = pattern.search(label)
            if match and info[key] is None:
                info[key] = int(match.group(1))
        pool = re.search(r"\b(?:prize\s+pool|dotation)\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(€|eur)?(?![\w])", label, re.IGNORECASE)
        if pool and info["prize_pool"] is None:
            info["prize_pool"] = _number(pool.group(1))
            if info["prize_pool"] is not None and pool.group(2):
                info["prize_pool_unit"] = "currency"
        bounty = re.search(
            r"\b(?:bounty|prime)(?:\s+value)?\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(€|eur|bb)(?![\w])",
            label, re.IGNORECASE,
        )
        if bounty:
            unit = bounty.group(2).lower()
            number = _number(bounty.group(1))
            if number is not None:
                bounties.append({"value": number,
                                 "unit": "bb" if unit == "bb" else "currency"})
    if bounties:
        info["bounty_values"] = bounties
    return info


def _number(value):
    if re.fullmatch(r"\d{1,3}[,.]\d{3}", value):
        return None  # séparateur décimal ou séparateur de milliers ambigu.
    normalized = value.replace(",", ".")
    return float(normalized) if "." in normalized else int(normalized)


def tournament_context_for_spot(title, *, game_format=None, format_source=None, table_text=None):
    """Assemble les dimensions titrées et valeurs effectivement visibles, sans cache."""
    context = tournament_context_from_title(title) if isinstance(title, str) and title.strip() else {
        "structure": game_format if format_source == "option" and game_format in {"cash", "mtt", "jackpot"} else "unknown",
        "speed": "unknown", "payout": "unknown", "bounty": "unknown",
        "unknown": ["speed", "payout", "bounty"] if format_source == "option" else ["structure", "speed", "payout", "bounty"],
        "ambiguous": [],
    }
    source = "table_title" if isinstance(title, str) and title.strip() else (
        "option" if format_source == "option" else "unknown"
    )
    observed = decode_tournament_text(table_text)
    result = {
        **context,
        "source": source,
        "title": title if isinstance(title, str) and title.strip() else None,
        **{key: observed[key] for key in (
            "ante", "ante_unit", "level", "remaining", "paid_places", "payouts",
            "prize_pool", "prize_pool_unit", "stacks", "bounty_values", "table_text",
        )},
    }
    unknown = list(result["unknown"])
    for key in ("ante", "level", "remaining", "paid_places", "payouts", "prize_pool", "stacks", "bounty_values"):
        if result[key] is None and key not in unknown:
            unknown.append(key)
    result["unknown"] = unknown
    return result
