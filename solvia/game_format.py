"""Choisit le skill de conseil selon le format de la table."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

SKILLS = {
    "cash": "nlhe-cashgame-6max",
    "mtt": "nlhe-mtt",
    "jackpot": "nlhe-jackpot-sng",
}
LABELS = {
    "cash": "cash 6-max",
    "mtt": "MTT",
    "jackpot": "jackpot Sit and Go",
}
_ROOT = Path(__file__).resolve().parents[1]
_JACKPOT = re.compile(
    r"twister|expresso|spin\s*&\s*go|spin\s+and\s+go|spin\s+and\s+gold|\bspin\b",
    re.IGNORECASE,
)
_MTT = re.compile(
    r"\bmtt\b|tournoi|tournament|freezeout|satellite|\brebuy\b|\bbounty\b|\bpko\b"
    r"|double\s+ko|double\s+knockout|\bniveau\b|\blevel\b|\bantes?\b|star\s*rewards",
    re.IGNORECASE,
)
_CASH = re.compile(
    r"cash|\d+(?:[.,]\d+)?\s*€\s*/\s*\d+",
    re.IGNORECASE,
)
_CASH_LABEL = re.compile(r"\bcash\b|\d+(?:[.,]\d+)?\s*€\s*/\s*\d+", re.IGNORECASE)
_MTT_LABEL = re.compile(
    r"\bmtt\b|tournoi|tournament|freezeout|satellite|qualif(?:ier|ication)?|\brebuy\b|\bbounty\b|\bpko\b"
    r"|double\s+ko|double\s+knockout|\bniveau\b|\blevel\b|\bantes?\b|star\s*rewards",
    re.IGNORECASE,
)
_JACKPOT_LABEL = re.compile(
    r"twister|expresso|spin\s*&\s*go|spin\s+and\s+go|spin\s+and\s+gold|\bspin\b|\bjackpot\b",
    re.IGNORECASE,
)
_SATELLITE = re.compile(r"satellite|qualif(?:ier|ication)?", re.IGNORECASE)
_HYPER = re.compile(r"\bhyper(?:[-\s]?turbo)?\b", re.IGNORECASE)
_TURBO = re.compile(r"\bturbo\b", re.IGNORECASE)
_REGULAR = re.compile(r"\bregular\b|\bnormal\b", re.IGNORECASE)
_MYSTERY = re.compile(r"\bmystery(?:\s+bounty)?\b", re.IGNORECASE)
_PKO = re.compile(r"\bpko\b|progressive\s+knockout", re.IGNORECASE)
_KO = re.compile(r"\bko\b|knockout", re.IGNORECASE)
_BOUNTY = re.compile(r"\bbounty\b", re.IGNORECASE)
_NO_BOUNTY = re.compile(r"\bno\s+bounty\b|\bwithout\s+bounty\b", re.IGNORECASE)


def _tournament_context(text):
    value = text.strip() if isinstance(text, str) else ""
    if not value:
        return {
            "structure": "unknown", "speed": "unknown", "payout": "unknown",
            "bounty": "unknown", "unknown": ["structure", "speed", "payout", "bounty"],
            "ambiguous": [],
        }

    labels = set()
    if _CASH_LABEL.search(value):
        labels.add("cash")
    if _MTT_LABEL.search(value):
        labels.add("mtt")
    if _JACKPOT_LABEL.search(value):
        labels.add("jackpot")
    ambiguous = []
    if len(labels) == 1:
        structure = next(iter(labels))
    else:
        structure = "unknown"
        if len(labels) > 1:
            ambiguous.append("structure")

    hyper = bool(_HYPER.search(value))
    turbo = bool(_TURBO.search(value))
    regular = bool(_REGULAR.search(value))
    speed_labels = sum((hyper, turbo and not hyper, regular))
    if speed_labels > 1:
        speed = "unknown"
        ambiguous.append("speed")
    elif hyper:
        speed = "hyper"
    elif turbo:
        speed = "turbo"
    elif regular:
        speed = "regular"
    elif re.search(r"\bsuperstack\b", value, re.IGNORECASE):
        speed = "unknown"
        ambiguous.append("speed:superstack")
    else:
        speed = "unknown"

    if _SATELLITE.search(value):
        payout = "satellite"
    elif structure in ("mtt", "jackpot"):
        payout = "classic"
    elif structure == "cash":
        payout = "none"
    else:
        payout = "unknown"

    mystery = bool(_MYSTERY.search(value))
    pko = bool(_PKO.search(value))
    ko = bool(_KO.search(value))
    bounty = bool(_BOUNTY.search(value))
    no_bounty = bool(_NO_BOUNTY.search(value))
    if no_bounty and (mystery or pko or ko or bounty):
        bounty_type = "bounty_unknown"
        ambiguous.append("bounty:none-conflict")
    elif no_bounty:
        bounty_type = "none"
    elif mystery and (pko or ko):
        bounty_type = "bounty_unknown"
        ambiguous.append("bounty:mystery-ko")
    elif mystery:
        bounty_type = "mystery"
    elif pko and ko:
        bounty_type = "bounty_unknown"
        ambiguous.append("bounty:ko-pko")
    elif pko:
        bounty_type = "pko"
    elif ko:
        bounty_type = "ko"
    elif bounty:
        bounty_type = "bounty_unknown"
        ambiguous.append("bounty:type")
    elif structure == "cash":
        bounty_type = "none"
    else:
        bounty_type = "unknown"

    values = {"structure": structure, "speed": speed, "payout": payout,
              "bounty": bounty_type}
    unknown = [key for key, item in values.items() if item == "unknown"]
    return {**values, "unknown": unknown, "ambiguous": ambiguous}


def tournament_context_from_title(title):
    """Classifie les dimensions explicitement nommées dans un titre de table."""
    return _tournament_context(title)


def tournament_context_from_gametype(text):
    """Classifie les dimensions explicitement nommées dans un champ gametype."""
    return _tournament_context(text)


def prompt_format(game_format=None, format_source=None, title=None):
    """Famille confirmée pour les consignes et observations auto, sinon unknown."""
    context = tournament_context_from_title(title)
    if format_source is None and game_format is None and not title:
        return "cash"  # API de prompt legacy avant l'ajout des métadonnées de format.
    if format_source == "defaut" or "structure" in context["ambiguous"]:
        return "unknown"
    if game_format not in SKILLS:
        return context["structure"]
    if context["structure"] not in ("unknown", game_format):
        return "unknown"
    return game_format


class FormatError(ValueError):
    pass


def _normalize(value):
    text = str(value or "").strip().lower().replace("_", "-")
    aliases = {
        "auto": "auto",
        "cash": "cash",
        "cash6": "cash",
        "cash-6max": "cash",
        "6max": "cash",
        "mtt": "mtt",
        "tournoi": "mtt",
        "jackpot": "jackpot",
        "twister": "jackpot",
        "expresso": "jackpot",
        "spin": "jackpot",
        "sng": "jackpot",
    }
    if text not in aliases:
        raise FormatError(
            "Format inconnu. Utiliser auto, cash, mtt ou jackpot."
        )
    return aliases[text]


def detect_format(title):
    """Lit le format dans le titre de fenêtre. None si le lecteur ne le dit pas.

    Le nombre de joueurs encore assis ne suffit pas : une table courte
    peut être un cash, un MTT ou un jackpot.
    """
    if not isinstance(title, str) or not title.strip():
        return None
    if _JACKPOT.search(title):
        return "jackpot"
    if _MTT.search(title):
        return "mtt"
    if _CASH.search(title):
        return "cash"
    return None


def configured_format(explicit=None):
    """Option explicite : argument, puis SOLVIA_FORMAT, puis solvia.json, sinon auto."""
    if explicit:
        return _normalize(explicit)
    env = os.environ.get("SOLVIA_FORMAT")
    if env:
        return _normalize(env)
    path = _ROOT / "solvia.json"
    if path.is_file():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            payload = None
        if isinstance(payload, dict) and payload.get("format"):
            return _normalize(payload["format"])
    return "auto"


def resolve_format(title, configured="auto"):
    """Retourne (format, source) avec source parmi table, option, defaut."""
    mode = _normalize(configured or "auto")
    if mode != "auto":
        return mode, "option"
    detected = detect_format(title)
    if detected:
        return detected, "table"
    return "cash", "defaut"


def skill_instruction(spot):
    """Ligne de contrat : un seul skill, sans fréquence ni EV inventées."""
    key = spot.get("game_format") or "cash"
    if key not in SKILLS:
        key = "cash"
    source = spot.get("format_source")
    if source not in ("table", "option", "defaut"):
        source = "table"
    title_context = tournament_context_from_title(spot.get("table_title"))
    format_unknown = prompt_format(key, source, spot.get("table_title")) == "unknown"
    if format_unknown:
        format_label = "format inconnu"
        fallback = " Le skill cash 6-max est seulement un fallback de chargement; ne présume pas un cash."
    else:
        format_label = LABELS[key]
        fallback = ""
    how = {
        "table": "format lu sur le titre de la table",
        "option": "format imposé par l'option",
        "defaut": "format non détecté; fallback de skill cash uniquement",
    }[source if source in ("table", "option", "defaut") else "defaut"]
    return (
        f"Format {format_label}. Le skill {SKILLS[key]} a déjà été donné ({how}).{fallback} "
        "La stratégie vient de ce skill. N'ouvre aucun fichier et n'appelle aucun outil. "
        "Profondeur, tapis effectifs, SPR, prix du call et actions légales sont déjà dans la fiche Calculs. "
        "Cite le SPR de la fiche pour CHAQUE street. Ne le recalcule pas. "
        "Les adversaires listés sont ceux encore dans le coup (les joueurs couchés sont retirés). "
        "Choisis call, mise ou relance selon le skill, le prix et les ranges : value seulement si moins bien paie réellement "
        "ou si un profil fiable le justifie; une main forte à SPR ≤ 2 n'impose pas seule un tapis. "
        "N'invente ni fréquence, ni EV, ni le mot GTO. "
        "Un tapis agressif est bet ou raise au maximum autorisé, pas un autre mot. "
        "Si une donnée indispensable manque, renvoie action null, sans fold de repli."
    )
