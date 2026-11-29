"""Vérification déterministe et sans dépendance des faits d'une main Hold'em."""
from __future__ import annotations

from collections import Counter
from itertools import combinations
import re


HAND_FACTS_VERSION = "hand-facts-v2"

_RANKS = {str(rank): rank for rank in range(2, 10)}
_RANKS.update({"T": 10, "10": 10, "J": 11, "Q": 12, "K": 13, "A": 14})
_RANK_LABELS = {value: key for key, value in _RANKS.items() if key != "10"}
_SUIT_INPUT = {
    "S": "S", "H": "H", "D": "D", "C": "C",
    "♠": "S", "♥": "H", "♦": "D", "♣": "C",
}
_SUIT_GLYPHS = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}
_SUIT_ORDER = {"S": 0, "H": 1, "D": 2, "C": 3}
_CARD_RE = re.compile(r"^(10|[2-9TJQKA])([SHDC♠♥♦♣])$", re.IGNORECASE)
_STREETS = {3: "flop", 4: "turn", 5: "river"}
_CATEGORY_NAMES = {
    8: "quinte flush", 7: "carré", 6: "full", 5: "couleur",
    4: "quinte", 3: "brelan", 2: "deux paires", 1: "paire", 0: "hauteur",
}
_STRAIGHT_WINDOWS = [(14, 2, 3, 4, 5)] + [tuple(range(start, start + 5)) for start in range(2, 11)]


def _parse_card(card):
    if not isinstance(card, str):
        return None
    match = _CARD_RE.fullmatch(card.strip())
    if not match:
        return None
    rank_text, suit_text = match.groups()
    rank = _RANKS.get(rank_text.upper())
    suit = _SUIT_INPUT.get(suit_text.upper())
    return (rank, suit) if rank is not None and suit is not None else None


def _card_code(card):
    rank, suit = card
    return f"{_RANK_LABELS[rank]}{suit}"


def _card_display(card):
    rank, suit = card
    return f"{_RANK_LABELS[rank]}{_SUIT_GLYPHS[suit]}"


def _straight_high(ranks):
    unique = set(ranks)
    if len(unique) != 5:
        return None
    if unique == {14, 2, 3, 4, 5}:
        return 5
    low = min(unique)
    return max(unique) if max(unique) - low == 4 else None


def _five_score(cards):
    ranks = [rank for rank, _ in cards]
    counts = Counter(ranks)
    groups = sorted(((count, rank) for rank, count in counts.items()), reverse=True)
    flush = len({suit for _, suit in cards}) == 1
    straight = _straight_high(ranks)
    descending = tuple(sorted(ranks, reverse=True))

    if flush and straight is not None:
        return (8, straight)
    if groups[0][0] == 4:
        quad = groups[0][1]
        return (7, quad, next(rank for rank in ranks if rank != quad))
    if groups[0][0] == 3 and groups[1][0] == 2:
        return (6, groups[0][1], groups[1][1])
    if flush:
        return (5, *descending)
    if straight is not None:
        return (4, straight)
    if groups[0][0] == 3:
        trip = groups[0][1]
        return (3, trip, *sorted((rank for rank in ranks if rank != trip), reverse=True))
    pairs = sorted((rank for rank, count in counts.items() if count == 2), reverse=True)
    if len(pairs) == 2:
        kicker = next(rank for rank, count in counts.items() if count == 1)
        return (2, pairs[0], pairs[1], kicker)
    if len(pairs) == 1:
        pair = pairs[0]
        return (1, pair, *sorted((rank for rank in ranks if rank != pair), reverse=True))
    return (0, *descending)


def _category_kickers(score):
    category = score[0]
    if category in (7, 3, 1):
        return score[2:]
    if category == 2:
        return score[3:]
    if category in (5, 0):
        return score[2:]
    return ()


def _ordered_five(cards, score):
    category = score[0]
    if category in (8, 4):
        high = score[1]
        ranks = [14, 5, 4, 3, 2] if high == 5 else list(range(high, high - 5, -1))
    elif category == 7:
        ranks = [score[1], score[2]]
    elif category == 6:
        ranks = [score[1], score[2]]
    elif category == 3:
        ranks = [score[1], *score[2:]]
    elif category == 2:
        ranks = [score[1], score[2], score[3]]
    elif category == 1:
        ranks = [score[1], *score[2:]]
    else:
        ranks = sorted((rank for rank, _ in cards), reverse=True)

    result = []
    for rank in ranks:
        result.extend(sorted((card for card in cards if card[0] == rank), key=lambda card: _SUIT_ORDER[card[1]]))
    return result


def _rank_text(rank):
    return _RANK_LABELS[rank]


def _hand_description(score):
    category = score[0]
    if category in (8, 4):
        return f"{_CATEGORY_NAMES[category]} au {_rank_text(score[1])}"
    if category in (7, 3, 1):
        noun = {7: "carré", 3: "brelan", 1: "paire"}[category]
        return f"{noun} de {_rank_text(score[1])}"
    if category == 6:
        return f"full {_rank_text(score[1])} par {_rank_text(score[2])}"
    if category == 2:
        return f"deux paires {_rank_text(score[1])} et {_rank_text(score[2])}"
    return "couleur haute " + _rank_text(score[1]) if category == 5 else "hauteur " + _rank_text(score[1])


def _straight_draw(hero_cards, board, current_score):
    known = list(hero_cards) + list(board)
    ranks = {rank for rank, _ in known}
    if current_score[0] >= 4:
        return {"type": None, "missing_ranks": [], "board_only_ranks": []}

    candidate_outs = set()
    endpoint_candidates = {}
    for window in _STRAIGHT_WINDOWS:
        present = set(window) & ranks
        missing = set(window) - ranks
        if len(present) == 4 and len(missing) == 1:
            rank = next(iter(missing))
            candidate_outs.add(rank)
            if rank in (window[0], window[-1]):
                endpoint_candidates.setdefault(tuple(sorted(present)), set()).add(rank)

    hero_outs = set()
    board_only_outs = set()
    known_set = set(known)
    for rank in candidate_outs:
        for suit in _SUIT_ORDER:
            future = (rank, suit)
            if future in known_set:
                continue
            candidates = known + [future]
            after_score = max(_five_score(five) for five in combinations(candidates, 5))
            if after_score <= current_score:
                continue
            for five in combinations(candidates, 5):
                score = _five_score(five)
                if score[0] not in (4, 8) or future not in five:
                    continue
                if any(card in hero_cards for card in five):
                    hero_outs.add(rank)
                elif any(card in board for card in five):
                    board_only_outs.add(rank)

    endpoint_outs = [
        ends & hero_outs for ends in endpoint_candidates.values()
    ]
    draw_type = None
    if hero_outs:
        draw_type = "open_ended" if any(len(ends) == 2 for ends in endpoint_outs) else "gutshot"
    return {
        "type": draw_type,
        "missing_ranks": [_rank_text(rank) for rank in sorted(hero_outs)],
        "board_only_ranks": [_rank_text(rank) for rank in sorted(board_only_outs - hero_outs)],
    }


def _unavailable(reason):
    return {
        "available": False,
        "reason": reason,
        "line": f"Faits vérifiés (code, prioritaires sur toute raison passée): indisponibles ({reason}).",
    }


def verify_hand_facts(hero_cards, board, street=None):
    """Retourne la meilleure main de cinq cartes et les tirages, ou un état explicite.

    Les formats acceptés comprennent AS/TC/10S, les variantes minuscules, ainsi que
    les symboles de couleur utilisés par l'affichage des prompts (A♠, T♣, 10♦).
    Un board vide représente le préflop et ne produit volontairement aucun fait.
    """
    if not isinstance(board, (list, tuple)):
        return _unavailable("board absent ou illisible")
    if len(board) == 0:
        return {"available": False, "reason": "préflop", "line": None}
    if len(board) not in _STREETS:
        return _unavailable(f"nombre de cartes du board invalide ({len(board)}; attendu 3, 4 ou 5)")
    if street is not None and str(street).lower() != _STREETS[len(board)]:
        return _unavailable("street incohérente avec le nombre de cartes du board")
    if not isinstance(hero_cards, (list, tuple)) or len(hero_cards) != 2:
        return _unavailable("cartes héros absentes ou nombre différent de 2")

    parsed_hero = [_parse_card(card) for card in hero_cards]
    if any(card is None for card in parsed_hero):
        return _unavailable("carte héros inconnue ou invalide")
    parsed_board = [_parse_card(card) for card in board]
    if any(card is None for card in parsed_board):
        return _unavailable("carte du board inconnue ou invalide")
    all_cards = parsed_hero + parsed_board
    if len(set(all_cards)) != len(all_cards):
        return _unavailable("carte dupliquée entre les cartes héros et le board")

    board_street = _STREETS[len(parsed_board)]
    best_score = None
    best_five = None
    for five in combinations(all_cards, 5):
        score = _five_score(five)
        tie_key = tuple(sorted((_card_code(card) for card in five)))
        if best_score is None or score > best_score or (score == best_score and tie_key < best_tie_key):
            best_score, best_five, best_tie_key = score, five, tie_key

    sorted_best = _ordered_five(best_five, best_score)
    hero_suited = Counter(suit for _, suit in parsed_hero)
    all_suited = Counter(suit for _, suit in all_cards)
    color_counts = {
        suit: {"total": all_suited[suit], "hero": hero_suited[suit]}
        for suit in ("S", "H", "D", "C")
    }
    flush_draws = []
    backdoor_flushes = []
    if board_street in ("flop", "turn"):
        for suit, count in color_counts.items():
            if board_street == "flop" and count["total"] == 3 and count["hero"] >= 1:
                hero_ranks = [rank for rank, card_suit in parsed_hero if card_suit == suit]
                backdoor_flushes.append({
                    "suit": suit,
                    "total": count["total"],
                    "hero_cards": count["hero"],
                    "hero_highest": _rank_text(max(hero_ranks)) if hero_ranks else None,
                })
            if count["total"] != 4:
                continue
            hero_ranks = [rank for rank, card_suit in parsed_hero if card_suit == suit]
            unseen_suit_ranks = [rank for rank in range(2, 15)
                                 if (rank, suit) not in set(all_cards)]
            flush_draws.append({
                "suit": suit,
                "total": count["total"],
                "hero_cards": count["hero"],
                "hero_highest": _rank_text(max(hero_ranks)) if hero_ranks else None,
                "max": bool(hero_ranks) and max(hero_ranks) > max(unseen_suit_ranks, default=0),
            })

    straight_draw = _straight_draw(parsed_hero, parsed_board, best_score) if board_street in ("flop", "turn") else {
        "type": None, "missing_ranks": [], "board_only_ranks": [],
    }
    board_plays = None
    if len(parsed_board) == 5:
        board_plays = _five_score(parsed_board) == best_score

    category = best_score[0]
    kickers = [_rank_text(rank) for rank in _category_kickers(best_score)]
    counts = Counter(rank for rank, _ in all_cards)
    board_counts = Counter(rank for rank, _ in parsed_board)
    result = {
        "available": True,
        "street": board_street,
        "category": _CATEGORY_NAMES[category],
        "category_code": category,
        "score": best_score,
        "description": _hand_description(best_score),
        "best_five": [_card_code(card) for card in sorted_best],
        "kickers": kickers,
        "rank_multiplicity": {_rank_text(rank): count for rank, count in sorted(counts.items(), reverse=True)},
        "board_plays": board_plays,
        "board_paired": any(count >= 2 for count in board_counts.values()),
        "color_counts": color_counts,
        "flush_draws": flush_draws,
        "backdoor_flushes": backdoor_flushes,
        "straight_draw": straight_draw,
    }
    result["line"] = format_hand_facts(result)
    return result


def format_hand_facts(facts):
    """Produit la ligne courte à intégrer après le board/cartes du spot."""
    if facts.get("line") is not None:
        return facts["line"]
    if not facts.get("available"):
        return _unavailable(facts.get("reason", "raison inconnue"))["line"]

    best_five = " ".join(_card_display(_parse_card(card)) for card in facts["best_five"])
    kickers = "-".join(facts["kickers"]) or "aucun"
    board_plays = "n/a" if facts["board_plays"] is None else ("oui" if facts["board_plays"] else "non")
    parts = [
        f"main exacte = {facts['description']} (catégorie la plus haute)",
        f"5 cartes={best_five}",
        f"kickers={kickers}",
        f"board seul={board_plays}",
    ]
    draw = facts["straight_draw"]
    if facts["street"] == "river":
        parts.append("tirage couleur: aucun; tirage quinte: aucun tirage (river)")
    else:
        if facts["flush_draws"]:
            flush_text = []
            for flush in facts["flush_draws"]:
                max_text = "max" if flush["max"] else "non max"
                highest = flush["hero_highest"] or "aucune"
                flush_text.append(
                    f"{_SUIT_GLYPHS[flush['suit']]} {max_text} ({flush['total']} cartes "
                    f"dont {flush['hero_cards']} héros, hauteur {highest})"
                )
            parts.append("tirage couleur: " + "; ".join(flush_text))
        else:
            parts.append("tirage couleur: aucun")
        for backdoor in facts["backdoor_flushes"]:
            parts.append(
                f"backdoor couleur {_SUIT_GLYPHS[backdoor['suit']]} "
                f"({backdoor['total']} cartes, 2 streets nécessaires, "
                f"hauteur héros {backdoor['hero_highest']})"
            )
        if draw["type"]:
            label = "ouvert" if draw["type"] == "open_ended" else "ventral"
            parts.append(f"tirage quinte: {label} (rangs complétants {','.join(draw['missing_ranks'])})")
        else:
            parts.append("tirage quinte: aucun")
        if draw["board_only_ranks"]:
            parts.append(
                "quinte possible au board (pas un tirage du héros): "
                + ",".join(draw["board_only_ranks"])
            )
    if facts["board_paired"] and any(draw["max"] for draw in facts["flush_draws"]):
        parts.append("board pairé: full/carré possibles")
    return "Faits vérifiés (code, prioritaires sur toute raison passée): " + "; ".join(parts) + "."
