"""Parseur borné des historiques XML PMU de sessions terminées."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
import xml.etree.ElementTree as ET

from .game_format import tournament_context_from_gametype, tournament_context_from_title


ACTION_TYPES = {
    "0": "fold",
    "1": "small_blind",
    "2": "big_blind",
    "3": "call",
    "4": "check",
    "5": "bet",
    "7": "all_in",
    "23": "raise",
}
ROUND_STREETS = {1: "preflop", 2: "flop", 3: "turn", 4: "river"}
_MONEY = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?)\s*(?:€|EUR)?\s*$", re.IGNORECASE)
_THOUSANDS_SEP = re.compile(r"(?<=\d)[\s\u00a0\u202f\u2009\u2007](?=\d{3})")
_CARD = re.compile(r"^([SHDC])(10|[2-9TJQKA])$", re.IGNORECASE)
_GAMETYPE_KEYS = {"gametype", "gametypename", "tournamenttype"}
_TITLE_KEYS = {"title", "tabletitle", "tablename", "tournamentname"}
_START_STACK_KEYS = {"startstack", "startingstack", "initialstack", "initialchips"}


class HistoryParseError(ValueError):
    """XML illisible ou qui ne correspond pas à une session PMU reconnue."""


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _child(element, name):
    return next((child for child in list(element) if _local(child.tag) == name), None)


def _children(element, name):
    return [child for child in list(element) if _local(child.tag) == name]


def _metadata(node):
    result = {"gametype": [], "title": []}
    if node is None:
        return result
    for key, value in node.attrib.items():
        normalized = re.sub(r"[^a-z]", "", key.lower())
        target = "gametype" if normalized in _GAMETYPE_KEYS else "title" if normalized in _TITLE_KEYS else None
        if target and value.strip():
            result[target].append(value.strip())
    for child in list(node):
        normalized = re.sub(r"[^a-z]", "", _local(child.tag))
        target = "gametype" if normalized in _GAMETYPE_KEYS else "title" if normalized in _TITLE_KEYS else None
        value = (child.text or "").strip()
        if target and value:
            result[target].append(value)
    return result


def _explicit_start_stack(player):
    for key, value in player.items():
        normalized = re.sub(r"[^a-z]", "", key.lower())
        if normalized in _START_STACK_KEYS:
            amount = parse_money(value)
            if amount is not None and amount >= 0:
                return amount
    return None


def parse_money(value):
    if not isinstance(value, str):
        return None
    # PMU writes tournament chip amounts with a space thousands separator ("51 775").
    normalized = _THOUSANDS_SEP.sub("", value)
    match = _MONEY.fullmatch(normalized)
    if match is None:
        return None
    try:
        return Decimal(match.group(1).replace(",", "."))
    except InvalidOperation:
        return None


def _card_token(token):
    match = _CARD.fullmatch(token.strip()) if isinstance(token, str) else None
    if match is None:
        return None
    suit, rank = match.groups()
    return rank.upper() + suit.upper()


def parse_cards(value):
    if not isinstance(value, str):
        return []
    tokens = value.split()
    if not tokens or any(token.upper() in {"X", "XX"} for token in tokens):
        return []
    cards = [_card_token(token) for token in tokens]
    if any(card is None for card in cards):
        return []
    return cards


def _completed(players, rounds, actions, board, payout):
    if not payout:
        return False, "no_payout"
    if len(board) == 5 and {0, 1, 2, 3, 4}.issubset(rounds):
        return True, "river_and_payout"
    active = set(players)
    folded = set()
    for action in actions:
        if action["type"] == "0" and action["player"] in active:
            folded.add(action["player"])
            if len(active - folded) == 1:
                return True, "single_player_after_fold_and_payout"
    return False, "not_logically_finished"


def _parse_game(game, inherited_metadata=None):
    gamecode = game.attrib.get("gamecode", "").strip()
    if not gamecode:
        return None
    general = _child(game, "general")
    if general is None:
        return None
    start_node = _child(general, "startdate")
    startdate = (start_node.text or "").strip() if start_node is not None else ""
    metadata = _metadata(game)
    general_metadata = _metadata(general)
    for key in metadata:
        metadata[key].extend(general_metadata[key])
        if inherited_metadata:
            metadata[key].extend(inherited_metadata.get(key) or ())
    gametype = " ".join(dict.fromkeys(metadata["gametype"]))
    title = " ".join(dict.fromkeys(metadata["title"]))
    context_text = " ".join(value for value in (gametype, title) if value)
    format_context = (
        tournament_context_from_gametype(context_text) if gametype
        else tournament_context_from_title(context_text) if title
        else tournament_context_from_title(None)
    )
    players_node = _child(general, "players")
    players = {}
    if players_node is not None:
        for player in _children(players_node, "player"):
            name = (player.attrib.get("name") or "").strip()
            if name:
                players[name] = dict(player.attrib)
    if not players:
        return None
    starting_stacks = {
        name: amount for name, attributes in players.items()
        if (amount := _explicit_start_stack(attributes)) is not None
    }

    rounds = {}
    actions = []
    board = []
    boards_by_street = {"flop": [], "turn": [], "river": []}
    pockets = {}
    big_blinds = []
    for round_node in _children(game, "round"):
        try:
            number = int(round_node.attrib.get("no", ""))
        except ValueError:
            continue
        rounds[number] = round_node
        street = "blinds" if number == 0 else ROUND_STREETS.get(number, "unknown")
        for child in list(round_node):
            kind = _local(child.tag)
            if kind == "action":
                action_type = str(child.attrib.get("type", ""))
                action = {
                    "round": number,
                    "street": street,
                    "player": (child.attrib.get("player") or "").strip(),
                    "type": action_type,
                    "action": ACTION_TYPES.get(action_type, "unknown"),
                    "sum": child.attrib.get("sum", ""),
                }
                actions.append(action)
                if number == 0 and action_type == "2":
                    amount = parse_money(action["sum"])
                    if amount is not None and amount > 0:
                        big_blinds.append(amount)
            elif kind == "cards":
                card_type = (child.attrib.get("type") or "").strip().lower()
                tokens = parse_cards(child.text or "")
                if card_type == "pocket":
                    player = (child.attrib.get("player") or "").strip()
                    if player and len(tokens) == 2:
                        pockets[player] = tokens
                    else:
                        pockets[player] = []
                elif card_type in {"flop", "turn", "river"}:
                    board.extend(tokens)
                    boards_by_street[card_type] = list(board)

    # A positive winner payout is direct evidence the hand settled. Rake alone
    # can be present on intermediate player records and is not sufficient.
    payout = any((parse_money(player.get("win")) or Decimal(0)) > 0
                 for player in players.values())
    complete, completion_reason = _completed(
        players, rounds, actions, board, payout,
    )
    return {
        "gamecode": gamecode,
        "startdate": startdate,
        "gametype": gametype or None,
        "table_title": title or None,
        "game_format": format_context["structure"],
        "format_tags": format_context,
        "players": tuple(players),
        "player_data": players,
        "actions": actions,
        "board": board,
        "boards_by_street": boards_by_street,
        "pockets": pockets,
        "starting_stacks_eur": starting_stacks,
        "big_blind_eur": max(big_blinds) if big_blinds else None,
        "complete": complete,
        "completion_reason": completion_reason,
    }


def _session_metadata(root):
    """Métadonnées héritées par chaque game : attributs/enfants directs de la
    session ET son bloc <general> (où les vrais XML PMU rangent gametype,
    tablename et tournamentname)."""
    result = _metadata(root)
    general = _child(root, "general")
    if general is not None:
        nested = _metadata(general)
        for key in result:
            result[key].extend(nested[key])
    return result


def parse_session_xml(data):
    """Parse les game de premier niveau; un XML tronqué entier est rejeté."""
    try:
        root = ET.fromstring(data)
    except (ET.ParseError, TypeError) as exc:
        raise HistoryParseError(f"XML incomplet ou illisible: {exc}") from exc
    inherited = _session_metadata(root)
    games = [_parse_game(child, inherited) for child in list(root) if _local(child.tag) == "game"]
    return [game for game in games if game is not None]
