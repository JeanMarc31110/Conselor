"""Équité du combo du héros contre les combos vivants de la range estimée.

Ce n'est pas un solveur. Chaque combo adverse encore possible est classé,
puis pondéré par les cinq familles déjà estimées. L'équité vient d'un
échantillon fixe de donnes restantes, pas de l'énumération de toutes les
donnes : à trois ou quatre joueurs, cette énumération ne tient pas dans
le conseil.
"""
from __future__ import annotations

import hashlib
import math
import random
from bisect import bisect_left
from functools import lru_cache
from itertools import combinations

TRIALS = 400
_RANK = {str(rank): rank for rank in range(2, 10)}
_RANK.update({"T": 10, "10": 10, "J": 11, "Q": 12, "K": 13, "A": 14})
_SUIT = {"S": 0, "H": 1, "D": 2, "C": 3, "♠": 0, "♥": 1, "♦": 2, "♣": 3}
_DECK = tuple((rank, suit) for rank in range(2, 15) for suit in range(4))
_FIVE_OF_SEVEN = tuple(combinations(range(7), 5))
_FIVE_OF_SIX = tuple(combinations(range(6), 5))
_WINDOWS = tuple(frozenset(range(start, start + 5)) for start in range(2, 11)) + (
    frozenset({14, 2, 3, 4, 5}),
)


def hero_equity_percent(hero_cards, board, villain_percents, trials=TRIALS):
    """Pourcentage entier, ou None si les cartes ne permettent pas le calcul."""
    hero = _cards(hero_cards)
    street = _cards(board)
    if len(hero) != 2 or len(street) < 3 or len(street) > 5:
        return None
    blocked = set(hero) | set(street)
    if len(blocked) != len(hero) + len(street):
        return None
    tables = []
    for percents in villain_percents or []:
        table = _weighted_combos(blocked, street, percents)
        if table:
            tables.append(table)
    if not tables:
        return None
    seed = int.from_bytes(
        hashlib.sha256(
            repr((tuple(sorted(hero)), street, [tuple(item) for item in villain_percents])).encode()
        ).digest()[:8],
        "little",
    )
    rng = random.Random(seed)
    need = 5 - len(street)
    won = 0.0
    done = 0
    for _ in range(trials):
        used = set(blocked)
        holes = []
        failed = False
        for table in tables:
            combo = _pick(rng, table, used)
            if combo is None:
                failed = True
                break
            used.update(combo)
            holes.append(combo)
        if failed:
            continue
        deck = [card for card in _DECK if card not in used]
        if len(deck) < need:
            continue
        runout = street + tuple(rng.sample(deck, need))
        hero_score = _best(hero + runout)
        scores = [hero_score]
        for combo in holes:
            scores.append(_best(combo + runout))
        best = max(scores)
        if hero_score == best:
            won += 1.0 / sum(score == best for score in scores)
        done += 1
    if not done:
        return None
    return int(round(100.0 * won / done))


def combo_range_from_families(board, family_weights, blockers=()):
    """Expand family priors into individually weighted legal hole-card combos.

    Each family receives its requested total mass, distributed uniformly over
    its legal combos. The returned mapping uses canonical two-card tuples.
    """
    street = _cards(board)
    dead = _cards(blockers)
    if (len(street) != len(board or ()) or len(dead) != len(blockers or ())
            or len(street) not in (3, 4, 5)
            or len(set(street + dead)) != len(street) + len(dead)):
        return None
    weights = _valid_family_weights(family_weights)
    if weights is None:
        return None
    blocked = set(street + dead)
    groups = [[] for _ in range(5)]
    live = [card for card in _DECK if card not in blocked]
    for index, first in enumerate(live):
        for second in live[index + 1:]:
            groups[classify_combo((first, second), street)].append((first, second))
    result = {}
    for family, combos in enumerate(groups):
        if weights[family] <= 0 or not combos:
            continue
        share = weights[family] / len(combos)
        result.update((combo, share) for combo in combos)
    return _normalize_combo_range(result)


def update_combo_range(combo_weights, likelihood_by_family, board):
    """Bayesian action update: posterior(combo) ∝ prior(combo) × P(action|family)."""
    prior = _valid_combo_range(combo_weights)
    likelihood = _valid_family_weights(likelihood_by_family, normalize=False)
    street = _cards(board)
    if (prior is None or likelihood is None or len(street) != len(board or ())
            or len(street) not in (3, 4, 5)):
        return None
    updated = {}
    for combo, weight in prior.items():
        if set(combo).intersection(street):
            continue
        factor = likelihood[classify_combo(combo, street)]
        if factor > 0:
            updated[combo] = weight * factor
    return _normalize_combo_range(updated)


def transition_combo_range(combo_weights, board, blockers=()):
    """Condition a posterior on newly dealt cards and remove known blockers."""
    prior = _valid_combo_range(combo_weights)
    street = _cards(board)
    dead = _cards(blockers)
    if (prior is None or len(street) != len(board or ())
            or len(dead) != len(blockers or ()) or len(street) not in (3, 4, 5)
            or len(set(street + dead)) != len(street) + len(dead)):
        return None
    blocked = set(street + dead)
    return _normalize_combo_range({
        combo: weight for combo, weight in prior.items()
        if not set(combo).intersection(blocked)
    })


def combo_family_weights(combo_weights, board):
    """Aggregate an individual-combo posterior into the five display families."""
    weights = _valid_combo_range(combo_weights)
    street = _cards(board)
    if weights is None or len(street) != len(board or ()) or len(street) not in (3, 4, 5):
        return None
    totals = [0.0] * 5
    for combo, weight in weights.items():
        if set(combo).intersection(street):
            continue
        totals[classify_combo(combo, street)] += weight
    return _normalize_values(totals)


def hero_equity_percent_ranges(hero_cards, board, villain_ranges, trials=TRIALS):
    """Estimate equity against one or more individually weighted combo ranges."""
    hero = _cards(hero_cards)
    street = _cards(board)
    if (len(hero) != 2 or len(street) < 3 or len(street) > 5
            or len(set(hero + street)) != len(hero) + len(street)
            or not isinstance(trials, int) or trials <= 0):
        return None
    blocked = set(hero + street)
    tables = []
    canonical_ranges = []
    for raw_range in villain_ranges or []:
        weights = _valid_combo_range(raw_range)
        if weights is None:
            return None
        legal = {combo: weight for combo, weight in weights.items()
                 if not set(combo).intersection(blocked)}
        table = _combo_table(legal)
        if not table:
            return None
        tables.append(table)
        canonical_ranges.append(tuple(sorted((combo, round(weight, 12))
                                             for combo, weight in legal.items())))
    if not tables:
        return None
    seed = int.from_bytes(hashlib.sha256(repr((hero, street, canonical_ranges)).encode()).digest()[:8], "little")
    rng = random.Random(seed)
    need = 5 - len(street)
    won = 0.0
    done = 0
    for _ in range(trials):
        used = set(blocked)
        holes = []
        for table in tables:
            combo = _pick(rng, table, used)
            if combo is None:
                break
            used.update(combo)
            holes.append(combo)
        if len(holes) != len(tables):
            continue
        deck = [card for card in _DECK if card not in used]
        if len(deck) < need:
            continue
        runout = street + tuple(rng.sample(deck, need))
        scores = [_best(hero + runout)] + [_best(combo + runout) for combo in holes]
        best = max(scores)
        if scores[0] == best:
            won += 1.0 / sum(score == best for score in scores)
        done += 1
    return int(round(100.0 * won / done)) if done else None


def _valid_family_weights(values, normalize=True):
    if not isinstance(values, (tuple, list)) or len(values) != 5:
        return None
    try:
        parsed = [float(value) for value in values]
    except (TypeError, ValueError):
        return None
    if any(not math.isfinite(value) or value < 0 for value in parsed) or sum(parsed) <= 0:
        return None
    total = sum(parsed)
    return _normalize_values(parsed) if normalize else parsed


def _normalize_values(values):
    total = sum(values)
    return [value / total for value in values] if total > 0 else None


def _valid_combo_range(values):
    if not isinstance(values, dict) or not values:
        return None
    parsed = {}
    for combo, raw_weight in values.items():
        if (not isinstance(combo, tuple) or len(combo) != 2 or combo[0] == combo[1]
                or combo[0] not in _DECK or combo[1] not in _DECK):
            return None
        try:
            weight = float(raw_weight)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(weight) or weight < 0:
            return None
        if weight > 0:
            parsed[tuple(sorted(combo))] = weight
    return _normalize_combo_range(parsed)


def _normalize_combo_range(values):
    total = sum(values.values())
    if total <= 0:
        return None
    return {combo: weight / total for combo, weight in values.items() if weight > 0}


def _combo_table(weights):
    total = 0.0
    table = []
    for combo, weight in sorted(weights.items()):
        if weight <= 0:
            continue
        total += weight
        table.append((combo, total))
    return table


def hero_river_equity_by_family(hero_cards, board):
    """Équité river exacte contre chaque famille de combos adverses.

    Chaque famille est uniforme parmi ses combos encore vivants. Le caller
    peut ensuite mélanger ces équités avec des poids mesurés séparément.
    """
    hero = _cards(hero_cards)
    street = _cards(board)
    if len(hero) != 2 or len(street) != 5 or len(set(hero + street)) != 7:
        return None
    blocked = set(hero + street)
    live = [card for card in _DECK if card not in blocked]
    hero_score = _best(hero + street)
    wins = [0.0] * 5
    totals = [0] * 5
    for index, first in enumerate(live):
        for second in live[index + 1:]:
            hole = (first, second)
            family = classify_combo(hole, street)
            villain_score = _best(hole + street)
            totals[family] += 1
            if hero_score > villain_score:
                wins[family] += 1.0
            elif hero_score == villain_score:
                wins[family] += 0.5
    return {
        "equity_by_family": [wins[i] / totals[i] if totals[i] else None for i in range(5)],
        "combo_counts": totals,
        "enumerated_combos": sum(totals),
    }


def hero_equity_by_family(hero_cards, board, trials=1000):
    """Équité par famille, exacte river et Monte Carlo pré-river."""
    try:
        key = (tuple(hero_cards), tuple(board), int(trials))
    except (TypeError, ValueError):
        return None
    return _hero_equity_by_family_cached(*key)


@lru_cache(maxsize=128)
def _hero_equity_by_family_cached(hero_cards, board, trials):
    if len(board) == 5:
        result = hero_river_equity_by_family(hero_cards, board)
        if result is not None:
            result["equity_trials"] = None
        return result
    values = []
    counts = []
    for family in range(5):
        weights = [0.0] * 5
        weights[family] = 1.0
        value = hero_equity_percent(hero_cards, board, [weights], trials=trials)
        values.append(None if value is None else value / 100.0)
        counts.append(None)
    if all(value is None for value in values):
        return None
    return {"equity_by_family": values, "combo_counts": counts,
            "enumerated_combos": None, "equity_trials": trials}


def score5(cards):
    """Force d'exactement cinq cartes. Même ordre que hand_facts._five_score."""
    ranks = [card[0] for card in cards]
    flush = cards[0][1] == cards[1][1] == cards[2][1] == cards[3][1] == cards[4][1]
    count = [0] * 15
    for rank in ranks:
        count[rank] += 1
    quads = trips = None
    pairs = []
    for rank in range(14, 1, -1):
        seen = count[rank]
        if seen == 4:
            quads = rank
        elif seen == 3:
            trips = rank if trips is None else trips
        elif seen == 2:
            pairs.append(rank)
    distinct = [rank for rank in range(14, 1, -1) if count[rank]]
    straight = _straight_high(distinct)
    if flush and straight is not None:
        return (8, straight)
    if quads is not None:
        return (7, quads, next(rank for rank in ranks if rank != quads))
    if trips is not None and pairs:
        return (6, trips, pairs[0])
    if flush:
        return (5, *sorted(ranks, reverse=True))
    if straight is not None:
        return (4, straight)
    if trips is not None:
        return (3, trips, *sorted((rank for rank in ranks if rank != trips), reverse=True))
    if len(pairs) == 2:
        kicker = next(rank for rank in ranks if rank not in pairs)
        return (2, pairs[0], pairs[1], kicker)
    if len(pairs) == 1:
        pair = pairs[0]
        return (1, pair, *sorted((rank for rank in ranks if rank != pair), reverse=True))
    return (0, *sorted(ranks, reverse=True))


def classify_combo(hole, board):
    """0 air, 1 showdown faible, 2 tirage, 3 valeur moyenne, 4 valeur forte."""
    cards = (hole[0], hole[1], *board)
    score = score5(cards) if len(cards) == 5 else _best(cards)
    category = score[0]
    hole_ranks = {hole[0][0], hole[1][0]}
    board_high = max(card[0] for card in board)
    if category >= 2:
        return 4
    if category == 1 and score[1] in hole_ranks:
        pair = score[1]
        if pair > board_high or (pair == board_high and score[2] >= 13):
            return 4
        if pair == board_high:
            return 3
        return 1
    if category == 1:
        return 1
    # Une fois la river connue, un tirage manqué n'est plus une famille de tirage.
    if len(board) < 5 and (_flush_draw(hole, board) or _straight_draw(hole_ranks, [card[0] for card in cards])):
        return 2
    return 0


def _cards(raw):
    parsed = []
    for card in raw or []:
        if not isinstance(card, str) or len(card) < 2:
            continue
        rank = _RANK.get(card[:-1].upper())
        suit = _SUIT.get(card[-1].upper(), _SUIT.get(card[-1]))
        if rank and suit is not None:
            parsed.append((rank, suit))
    return tuple(parsed)


def _weighted_combos(blocked, board, percents):
    weights = list(percents) if isinstance(percents, (list, tuple)) and len(percents) == 5 else [1, 1, 1, 1, 1]
    groups = [[] for _ in range(5)]
    live = [card for card in _DECK if card not in blocked]
    for index, first in enumerate(live):
        for second in live[index + 1:]:
            groups[classify_combo((first, second), board)].append((first, second))
    total = 0.0
    weighted = []
    for family, combos in enumerate(groups):
        if not combos or weights[family] <= 0:
            continue
        share = float(weights[family]) / len(combos)
        for combo in combos:
            total += share
            weighted.append((combo, total))
    return weighted


def transition_family_weights(prior_weights, previous_board, board, blockers=()):
    """Move an aggregate range between streets by reclassifying its combos.

    Family weights describe the old board. Conditioning only on the new card
    while keeping those labels unchanged loses completed draws (and misses
    other made-hand transitions). This applies the old family weights uniformly
    to their legal combos, removes combos blocked by the new board, and sums
    their probability into families classified on the new board.
    """
    if not isinstance(prior_weights, (list, tuple)) or len(prior_weights) != 5:
        return None
    try:
        prior = tuple(float(value) for value in prior_weights)
    except (TypeError, ValueError):
        return None
    if any(value < 0 or not math.isfinite(value) for value in prior) or sum(prior) <= 0:
        return None
    old = _cards(previous_board)
    new = _cards(board)
    dead = _cards(blockers)
    if (len(old) != len(previous_board or ()) or len(new) != len(board or ())
            or len(dead) != len(blockers or ())):
        return None
    if (len(old) not in (3, 4) or len(new) <= len(old) or len(new) > 5
            or new[:len(old)] != old or len(set(new + dead)) != len(new) + len(dead)):
        return None
    matrix = _family_transition_matrix(old, new, dead)
    transitioned = [
        sum(prior[old_family] * matrix[old_family][new_family]
            for old_family in range(5))
        for new_family in range(5)
    ]
    total = sum(transitioned)
    if total <= 0:
        return None
    return tuple(value / total for value in transitioned)


@lru_cache(maxsize=128)
def _family_transition_matrix(previous_board, board, blockers):
    blocked = set(previous_board) | set(blockers)
    live = [card for card in _DECK if card not in blocked]
    old_counts = [0] * 5
    transitions = [[0] * 5 for _ in range(5)]
    newly_dealt = set(board[len(previous_board):])
    for index, first in enumerate(live):
        for second in live[index + 1:]:
            combo = (first, second)
            old_family = classify_combo(combo, previous_board)
            old_counts[old_family] += 1
            if newly_dealt.intersection(combo):
                continue
            new_family = classify_combo(combo, board)
            transitions[old_family][new_family] += 1
    return tuple(
        tuple(count / old_counts[family] if old_counts[family] else 0.0
              for count in row)
        for family, row in enumerate(transitions)
    )


def _pick(rng, table, used):
    total = table[-1][1]
    for _ in range(16):
        target = rng.random() * total
        index = bisect_left(table, target, key=lambda item: item[1])
        combo = table[min(index, len(table) - 1)][0]
        if combo[0] not in used and combo[1] not in used:
            return combo
    for combo, _total in table:
        if combo[0] not in used and combo[1] not in used:
            return combo
    return None


def _best(cards):
    count = len(cards)
    if count <= 5:
        return score5(cards)
    pattern = _FIVE_OF_SEVEN if count == 7 else _FIVE_OF_SIX
    best = None
    for indexes in pattern:
        score = score5(tuple(cards[index] for index in indexes))
        if best is None or score > best:
            best = score
    return best


def _straight_high(descending):
    if len(descending) != 5:
        return None
    ordered = tuple(sorted(descending))
    if ordered == (2, 3, 4, 5, 14):
        return 5
    if ordered[-1] - ordered[0] == 4:
        return ordered[-1]
    return None


def _flush_draw(hole, board):
    counts = [0, 0, 0, 0]
    for card in hole + board:
        counts[card[1]] += 1
    return any(counts[card[1]] == 4 for card in hole)


def _straight_draw(hole_ranks, ranks):
    present = set(ranks)
    for window in _WINDOWS:
        got = window & present
        if len(got) >= 4 and got & hole_ranks:
            return True
    return False
