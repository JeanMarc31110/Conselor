"""Extraction prudente des réponses postflop PokerStars depuis les HH texte."""
from __future__ import annotations

import hashlib
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from threading import RLock

from .stars_hand_history import (
    _BLINDS,
    _HAND,
    _SEAT,
    _header_line,
    classify,
    history_dirs,
)

_ACTION_LINE = re.compile(r"^(.+?)\s*:\s*(.*)$")
_NUMBER = re.compile(r"(?<![\w])([0-9]+(?:[.,][0-9]+)?)(?![\w])")
_CARD = re.compile(r"(?i)(10|[2-9tjqka])([cdhs])")
_BRACKETS = re.compile(r"\[([^]]*)\]")
_STREET = re.compile(
    r"^\*{3}\s*(FLOP|TOURNANT|TURN|RIVIÈRE|RIVIERE|RIVER)\s*\*{3}", re.I
)
_SHOW = re.compile(r"(?:montre|shows)\s*\[([^]]+)\]", re.I)
_RETURN = re.compile(
    r"(?:Personne n'a suivi|Uncalled bet).*?(?:retourn[ée]s? à|returned to)", re.I
)
_SUMMARY = re.compile(
    r"^(?:Pot total|Total pot)\s+(.+?)\s*\|\s*(?:Commission|Rake)\s+(.+?)\s*$",
    re.I | re.M,
)
_FRENCH_DATE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\s+(\d{1,2}:\d{2}:\d{2})\b")
_ENGLISH_DATE = re.compile(r"\b(\d{4})/(\d{2})/(\d{2})\s+(\d{2}:\d{2}:\d{2})\b")

_CACHE_LOCK = RLock()
_CACHE_KEY = None
_CACHE_EVENTS = ()


def extract_stars_postflop_responses(text):
    """Retourne les réponses à une mise postflop dont les montants se réconcilient.

    Une main n'est retenue que si les actions contribuent au pot récapitulé
    (pot + commission) à 0,01 EUR près. Les mains all-in, les formats non cash,
    les contributions/actions illisibles et les mains incomplètes sont exclues.
    """
    if not isinstance(text, str) or "PokerStars Hand #" not in text and "Main PokerStars" not in text:
        return []
    text = text.replace("\u00a0", " ").replace("\u202f", " ").replace("\ufeff", "")
    matches = list(_HAND.finditer(text))
    output = []
    for index, match in enumerate(matches):
        block = text[match.start():matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        output.extend(_extract_hand(block, index))
    return output


def _extract_hand(block, hand_index):
    if classify(_header_line(block)) != "cash":
        return []
    if not re.search(r"\*{3}\s*(?:SYNTHÈSE|SYNTHESE|SUMMARY)\s*\*{3}", block, re.I):
        return []
    if re.search(r"all-in|tapis complet", block, re.I):
        return []
    raw_header = block.splitlines()[0].strip() if block.splitlines() else ""
    header = _header_line(block)
    if "EUR" not in raw_header.upper() and "€" not in raw_header:
        return []
    blind_match = _BLINDS.search(header)
    if blind_match is None:
        return []
    try:
        big_blind = Decimal(blind_match.group(2).replace(",", "."))
    except InvalidOperation:
        return []
    if big_blind <= 0:
        return []

    names = tuple(dict.fromkeys(name.strip() for name in _SEAT.findall(block)))
    if len(names) < 2:
        return []
    street = "preflop"
    street_committed = {name: Decimal(0) for name in names}
    folded = set()
    total_contributed = Decimal(0)
    boards = {}
    current_board = []
    actions = []
    shown = {}
    invalid = False

    for raw_line in block.splitlines():
        line = raw_line.strip()
        marker = _STREET.match(line)
        if marker:
            label = marker.group(1).upper()
            street = "flop" if label == "FLOP" else "turn" if label in {"TURN", "TOURNANT"} else "river"
            expected = {"flop": 3, "turn": 4, "river": 5}[street]
            groups = _BRACKETS.findall(line)
            card_tokens = [token for group in groups for token in _CARD.findall(group)]
            parsed_cards = [rank + suit.upper() for rank, suit in card_tokens]
            if len(parsed_cards) >= expected:
                current_board = parsed_cards[-expected:]
                if len(set(current_board)) == expected:
                    boards[street] = current_board[:]
                else:
                    boards.pop(street, None)
            else:
                boards.pop(street, None)
            street_committed = {name: Decimal(0) for name in names}
            continue

        if _RETURN.search(line):
            amounts = _amounts(line)
            if len(amounts) != 1 or amounts[0] > total_contributed:
                invalid = True
                break
            total_contributed -= amounts[0]
            continue

        match = _ACTION_LINE.match(line)
        if not match:
            continue
        actor, action_text = match.group(1).strip(), match.group(2).strip()
        if actor not in street_committed:
            continue
        shown_match = _SHOW.search(action_text)
        if shown_match:
            cards = [rank + suit.upper() for rank, suit in _CARD.findall(shown_match.group(1))]
            if len(cards) == 2 and cards[0] != cards[1]:
                shown[actor] = cards

        lower = action_text.lower()
        if lower.startswith(("passe", "parole", "folds", "checks")):
            if lower.startswith(("passe", "folds")):
                folded.add(actor)
                actions.append({"street": street, "player": actor, "action": "fold"})
            else:
                actions.append({"street": street, "player": actor, "action": "check"})
            continue

        is_blind = bool(re.search(r"met la (?:petite|grosse) blind|posts? (?:the )?(?:small|big) blind", lower))
        is_ante = bool(re.search(r"met l[’']ante|posts? (?:the )?ante", lower))
        is_call = bool(re.match(r"(?:suit|calls?)\b", lower))
        is_bet = bool(re.match(r"(?:mise|bets?)\b", lower))
        is_raise = bool(re.match(r"(?:relance|raises?)\b", lower))
        if not (is_blind or is_ante or is_call or is_bet or is_raise):
            # Contributions in an unfamiliar notation make this hand unusable.
            if re.search(r"blind|ante|straddle|suit|call|mise|bet|relance|raise", lower):
                invalid = True
                break
            continue

        amounts = _amounts(action_text)
        if is_blind or is_ante:
            if len(amounts) != 1:
                invalid = True
                break
            delta = amounts[0]
            if is_blind:
                street_committed[actor] += delta
        elif is_call:
            if len(amounts) != 1:
                invalid = True
                break
            amount_to_call = max(street_committed.values()) - street_committed[actor]
            if amount_to_call < 0 or abs(amounts[0] - amount_to_call) > Decimal("0.0101"):
                invalid = True
                break
            delta = amount_to_call
            street_committed[actor] += delta
        elif is_bet:
            if len(amounts) != 1 or max(street_committed.values()) > Decimal("0.0001"):
                invalid = True
                break
            delta = amounts[0]
            street_committed[actor] += delta
        else:
            if len(amounts) != 2:
                invalid = True
                break
            raise_increment, target = amounts
            current_max = max(street_committed.values())
            if (target < current_max
                    or abs(target - current_max - raise_increment) > Decimal("0.0101")
                    or target < street_committed[actor]):
                invalid = True
                break
            delta = target - street_committed[actor]
            street_committed[actor] = target

        if delta < 0:
            invalid = True
            break
        total_contributed += delta
        actions.append({"street": street, "player": actor,
                        "action": "call" if is_call else "bet" if is_bet else "raise" if is_raise else "post",
                        "delta": delta, "pot_before": total_contributed - delta})

    if invalid:
        return []
    summary = _SUMMARY.search(block)
    if summary is None:
        return []
    pot_amounts, rake_amounts = _amounts(summary.group(1)), _amounts(summary.group(2))
    if len(pot_amounts) != 1 or len(rake_amounts) != 1:
        return []
    if abs(total_contributed - pot_amounts[0] - rake_amounts[0]) > Decimal("0.0101"):
        return []

    hand_date = _hand_date(raw_header)
    hand_key = hashlib.sha256(header.encode("utf-8", errors="replace")).hexdigest()[:20]
    responses = []
    for index, action in enumerate(actions):
        if action["street"] not in {"flop", "turn", "river"} or action["action"] != "bet":
            continue
        board = boards.get(action["street"], [])
        expected_board = {"flop": 3, "turn": 4, "river": 5}[action["street"]]
        if len(board) != expected_board or action["pot_before"] <= 0 or action["delta"] <= 0:
            continue
        prior_folds = {row["player"] for row in actions[:index] if row["action"] == "fold"}
        if len(set(names) - prior_folds) != 2:
            continue
        response = None
        for row in actions[index + 1:]:
            if row["street"] != action["street"]:
                break
            if row["player"] == action["player"] or row["action"] in {"post", "check"}:
                continue
            if row["action"] in {"fold", "call", "raise"}:
                response = row
                break
        if response is None:
            continue
        family = None
        if response["action"] == "call" and response["player"] in shown:
            from .combo_equity import _cards, classify_combo
            hole = _cards(shown[response["player"]])
            parsed_board = _cards(board)
            if len(hole) == 2 and len(parsed_board) == len(board):
                family = classify_combo(hole, parsed_board)
        try:
            ratio = float(action["delta"] / action["pot_before"])
        except (ZeroDivisionError, OverflowError):
            continue
        if ratio < 0.33:
            bucket = "<33%"
        elif ratio < 0.67:
            bucket = "33-67%"
        elif ratio <= 1.0:
            bucket = "67-100%"
        else:
            bucket = ">100%"
        from .range_estimate import board_texture
        responses.append({
            "date": hand_date,
            "_hand_key": hand_key,
            "big_blind_eur": format(big_blind.normalize(), "f"),
            "street": action["street"],
            "texture": board_texture(board),
            "size_bucket": bucket,
            "response": response["action"],
            "call_family": family,
            "sizing_verified": True,
            "sizing_validation": "action contributions reconcile to PokerStars total pot plus rake within EUR 0.01",
        })
    return responses


def load_recent_stars_postflop_responses(history_dir=None, *, max_files=100):
    """Charge les derniers HH PokerStars, y compris les dossiers de joueur imbriqués."""
    root_dirs = [Path(history_dir)] if history_dir is not None else history_dirs()
    files = []
    for root in root_dirs:
        if root.is_dir():
            files.extend(path for path in root.rglob("*.txt") if path.is_file())
    files = sorted(set(files), key=lambda path: path.stat().st_mtime_ns)[-max_files:]
    key = tuple((str(path.resolve()), path.stat().st_size, path.stat().st_mtime_ns) for path in files)
    global _CACHE_KEY, _CACHE_EVENTS
    with _CACHE_LOCK:
        if key == _CACHE_KEY:
            return tuple(_CACHE_EVENTS)
        events = []
        seen = set()
        for path in files:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError):
                continue
            for row in extract_stars_postflop_responses(text):
                unique = (row["_hand_key"], row["street"], row["size_bucket"])
                if unique in seen:
                    continue
                seen.add(unique)
                events.append(row)
        _CACHE_EVENTS = tuple(events)
        _CACHE_KEY = key
        return tuple(_CACHE_EVENTS)


def _amounts(text):
    result = []
    for raw in _NUMBER.findall(text):
        try:
            result.append(Decimal(raw.replace(",", ".")))
        except InvalidOperation:
            return []
    return result


def _hand_date(header):
    match = _FRENCH_DATE.search(header)
    if match:
        day, month, year, clock = match.groups()
        return _normalized_date(year, month, day, clock)
    match = _ENGLISH_DATE.search(header)
    if match:
        year, month, day, clock = match.groups()
        return _normalized_date(year, month, day, clock)
    return ""


def _normalized_date(year, month, day, clock):
    try:
        return datetime.strptime(f"{year}-{month}-{day} {clock}", "%Y-%m-%d %H:%M:%S").strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    except ValueError:
        return ""
