"""Ranges postflop calculées par Conselor, pas par le modèle.

Le prior dépend de la ligne préflop et du board. Ce n'est pas un solveur.
L'équité du combo du héros est calculée contre les combos vivants pondérés
par ce prior, sur un échantillon de donnes. La ligne et la taille sortent de
cette équité et de l'exploit, et l'exploit n'existe que si le compteur de la
street a assez d'occasions. Sinon, la range reste en régression vers le prior.
"""
from __future__ import annotations

import re

from .auto_observations import LOW_SAMPLE_OPPORTUNITIES

FAMILIES = ("air", "showdown faible", "tirage", "valeur moyenne", "valeur forte")
_PRIORS = {
    "ouverture": (0.22, 0.18, 0.20, 0.22, 0.18),
    "call": (0.12, 0.24, 0.26, 0.24, 0.14),
    "3bet": (0.28, 0.08, 0.14, 0.12, 0.38),
    "4bet": (0.22, 0.04, 0.08, 0.08, 0.58),
    "limp": (0.20, 0.28, 0.22, 0.20, 0.10),
    "blinde": (0.18, 0.26, 0.22, 0.22, 0.12),
}
_ORDER = ("SB", "BTN/SB", "BB", "UTG", "UTG+1", "UTG+2", "UTG+3", "UTG+4", "HJ", "CO", "BTN")
_BLINDS = ("SB", "BB", "BTN/SB")
_AGGRESSION = {
    "flop": ("flop_cbet", "flop_bet"),
    "turn": ("turn_cbet", "turn_bet"),
    "river": ("river_cbet", "river_bet"),
}
_CONTINUE = {
    "flop": ("fold_to_flop_cbet", "flop_fold"),
    "turn": ("fold_to_turn_cbet", "turn_fold"),
    "river": ("fold_to_river_cbet", "river_fold"),
}
_LINE = re.compile(
    r"(?P<stat>[a-z][a-z0-9_]*)\s+(?P<k>\d+)\s*/\s*(?P<n>\d+)\s+\((?P<where>[^)]+)\)"
)
_NIT = ("nit", "serré", "serre", "tight")
_STATION = ("station", "calling", "loose", "paye")
_BLUFF = ("bluff", "agressif", "maniaque")
_ACTION = {"check": "check", "call": "suivi", "bet": "mise", "raise": "relance", "fold": "passe"}
_RANK = {str(rank): rank for rank in range(2, 10)}
_RANK.update({"T": 10, "10": 10, "J": 11, "Q": 12, "K": 13, "A": 14})
# air, showdown faible, tirage, valeur moyenne, valeur forte
_SUIT_FACTOR = {
    "arc-en-ciel": (1.20, 1.10, 0.40, 1.05, 1.10),
    "bicolore": (1.00, 0.95, 1.40, 1.00, 0.95),
    "monotone": (0.62, 0.72, 2.05, 0.92, 0.82),
}
_STRAIGHT_FACTOR = {
    "déconnecté": (1.18, 1.12, 0.42, 1.05, 1.12),
    "ventre": (1.00, 0.95, 1.30, 1.00, 0.95),
    "suite": (0.82, 0.84, 1.65, 1.05, 0.88),
    "suite forte": (0.72, 0.78, 1.90, 1.00, 0.82),
}
_PAIR_FACTOR = {
    "dépairé": (1.0, 1.0, 1.0, 1.0, 1.0),
    "pairé": (1.08, 1.40, 0.38, 1.15, 1.12),
    "brelan": (1.18, 1.20, 0.28, 1.18, 1.22),
}
_HEIGHT_FACTOR = {
    "as": (0.88, 0.84, 0.78, 1.05, 1.40),
    "roi": (0.92, 0.90, 0.84, 1.05, 1.28),
    "dame": (1.00, 1.00, 0.95, 1.05, 1.10),
    "broadway": (1.05, 1.00, 1.05, 1.00, 1.00),
    "moyenne": (1.12, 1.06, 1.10, 0.98, 0.88),
    "basse": (1.28, 1.12, 1.05, 0.88, 0.72),
}
_ACTION_TILT = {
    ("bet", "sec"): (1.35, 0.55, 0.35, 0.85, 1.25),
    ("check", "sec"): (1.10, 1.25, 0.45, 1.15, 0.70),
    ("call", "sec"): (0.70, 1.10, 0.40, 1.20, 1.15),
    ("bet", "monotone tirage"): (0.70, 0.60, 1.75, 0.90, 1.05),
    ("check", "monotone tirage"): (0.80, 0.85, 1.45, 1.00, 0.75),
    ("call", "monotone tirage"): (0.55, 0.75, 1.65, 1.00, 0.90),
    ("bet", "tirage"): (0.75, 0.65, 1.60, 0.95, 1.00),
    ("check", "tirage"): (0.85, 0.90, 1.40, 1.00, 0.80),
    ("call", "tirage"): (0.60, 0.80, 1.55, 1.00, 0.90),
    ("bet", "pairé"): (1.15, 0.80, 0.40, 1.10, 1.25),
    ("check", "pairé"): (1.05, 1.30, 0.40, 1.15, 0.80),
    ("call", "pairé"): (0.75, 1.25, 0.40, 1.15, 1.10),
}


def range_estimate_line(spot, stats=None):
    """Une ligne « Estimation » pour le prompt, ou None au préflop."""
    rows = describe_ranges(spot, stats)
    if not rows:
        return None
    parts = []
    for row in rows:
        weights = " ".join(
            f"{name} {pct} %" for name, pct in zip(FAMILIES, row["percents"])
        )
        parts.append(
            f"{row['label']} {row['role']}, {row['path']} largeur {row['width']:.2f} : {weights} "
            f"({row['source']})"
        )
    texture = board_texture(spot.get("board")) or "inconnue"
    detail = _feature_phrase(board_features(spot.get("board")))
    head = f"Estimation : heuristique (non solveur, Bayes par combo; vraisemblances d'action non calibrées), texture {texture}"
    if detail:
        head += f" ({detail})"
    villains = [row for row in rows if not str(row.get("label") or "").startswith("HÉROS")]
    hero = spot.get("hero") if isinstance(spot.get("hero"), dict) else {}
    from .combo_equity import hero_equity_percent_ranges
    equity = hero_equity_percent_ranges(
        hero.get("cards"), spot.get("board"),
        [row.get("_combo_weights") for row in villains],
    )
    plan = recommend_line(spot, rows, stats, equity)
    equity_text = "équité indisponible" if equity is None else f"équité {equity} %"
    ev_line = ""
    if spot.get("room") in {"pmu", "pokerstars"} and spot.get("game_format") == "cash":
        from .postflop_ev import estimate_spot_bet_sizings
        estimate = estimate_spot_bet_sizings(spot)
        if estimate["status"] == "estimated":
            values = [
                f"{row['label']} {row['ev_bet']:.2f} BB "
                f"[{row['ev_interval_95'][0]:.2f}, {row['ev_interval_95'][1]:.2f}], "
                f"n={row['observations']}/{row.get('call_range_observations', 0)} calls"
                for row in estimate["results"]
            ]
            rank = estimate["results"][0].get("decision_confidence")
            tail = " (intervalles qui se chevauchent)" if rank == "overlap_no_clear_winner" else ""
            ev_line = f" EV conditionnelle {spot['room']}, sans EV de check: " + " ; ".join(values) + tail + "."
        else:
            ev_line = f" EV conditionnelle indisponible ({estimate['reason']})."
    return head + ". " + " ; ".join(parts) + f". {equity_text}. " + plan + ev_line


def describe_ranges(spot, stats=None):
    """Ranges des joueurs encore dans le coup. Liste vide au préflop."""
    if not isinstance(spot, dict) or spot.get("street") not in ("flop", "turn", "river"):
        return []
    actions = [item for item in (spot.get("actions") or []) if isinstance(item, dict)]
    roles = _roles(actions)
    active = _active(spot)
    if not active:
        return []
    state = {}
    previous_board = None
    for player in active:
        role = roles.get(player["position"], "blinde" if player["position"] in _BLINDS else "call")
        state[player["position"]] = {
            "player": player,
            "role": role,
            "weights": list(_PRIORS[role]),
            "combo_weights": None,
            "path": [],
            "sources": [],
            "out": False,
        }
    pot = 0.0
    invested = {}
    street = None
    seen = set()

    def _enter(street_name):
        nonlocal previous_board
        if street_name not in ("flop", "turn", "river") or street_name in seen:
            return
        count = {"flop": 3, "turn": 4, "river": 5}[street_name]
        partial = list((spot.get("board") or [])[:count])
        texture = board_texture(partial)
        features = board_features(partial)
        if not texture or not features:
            return
        seen.add(street_name)
        if previous_board is not None:
            from .combo_equity import transition_combo_range
            hero = spot.get("hero") if isinstance(spot.get("hero"), dict) else {}
            blockers = hero.get("cards") if isinstance(hero.get("cards"), list) else ()
            for item in state.values():
                if item["out"]:
                    continue
                if not item["player"].get("hero") and item["combo_weights"] is not None:
                    item["combo_weights"] = transition_combo_range(
                        item["combo_weights"], partial, blockers,
                    )
        for item in state.values():
            if item["out"]:
                continue
            factors = _board_role_factors(item["role"], features)
            if not item["player"].get("hero"):
                from .combo_equity import combo_range_from_families, combo_family_weights, update_combo_range
                if item["combo_weights"] is None:
                    hero = spot.get("hero") if isinstance(spot.get("hero"), dict) else {}
                    blockers = hero.get("cards") if isinstance(hero.get("cards"), list) else ()
                    item["combo_weights"] = combo_range_from_families(
                        partial, item["weights"], blockers,
                    )
                if item["combo_weights"] is not None:
                    item["combo_weights"] = update_combo_range(item["combo_weights"], factors, partial)
                    aggregate = combo_family_weights(item["combo_weights"], partial)
                    if aggregate is not None:
                        item["weights"] = list(aggregate)
            else:
                item["weights"] = _tilt(item["weights"], factors)
            item["texture"] = texture
            item["features"] = features
        previous_board = partial

    for action in actions:
        action_street = action.get("street")
        if action_street != street:
            _enter(action_street)
            street = action_street
            invested = {}
        position = action.get("position")
        kind = action.get("action")
        added = _added(action, invested.get(position, 0.0))
        pot_before = pot
        pot += added
        if isinstance(action.get("total_to_bb"), (int, float)):
            invested[position] = max(invested.get(position, 0.0), float(action["total_to_bb"]))
        else:
            invested[position] = invested.get(position, 0.0) + added
        if action_street == "preflop" or position not in state or state[position]["out"]:
            continue
        if kind == "fold":
            state[position]["out"] = True
            continue
        if kind not in ("check", "call", "bet", "raise"):
            continue
        size = added / (pot_before + added) if added > 0 and pot_before + added > 0 else 0.0
        row = _row_for(state[position]["player"], stats)
        likelihood, source = _action_likelihood(
            kind, size, action_street, row, position, state[position].get("texture"),
        )
        item = state[position]
        if not item["player"].get("hero") and item["combo_weights"] is not None:
            from .combo_equity import combo_family_weights, update_combo_range
            item["combo_weights"] = update_combo_range(
                item["combo_weights"], likelihood, previous_board or [],
            )
            aggregate = combo_family_weights(item["combo_weights"], previous_board or [])
            if aggregate is not None:
                item["weights"] = list(aggregate)
        else:
            # Hero is not assigned a hidden-card range; retain the display-only
            # family update for compatibility with the existing prompt row.
            item["weights"] = _apply_family_likelihood(item["weights"], likelihood)
        state[position]["path"].append(f"{action_street} {_ACTION[kind]}")
        if source:
            state[position]["sources"].append(source)
    _enter(spot.get("street"))
    described = []
    for position in _ordered(state):
        item = state[position]
        if item["out"]:
            continue
        described.append({
            "position": position,
            "label": _label(item["player"]),
            "role": item["role"],
            "path": ", ".join(item["path"]) if item["path"] else "arrivée",
            "width": _width(item["weights"]),
            "percents": [int(round(weight * 100)) for weight in item["weights"]],
            "weights": tuple(item["weights"]),
            "source": _source(item["sources"]),
            "_combo_weights": item["combo_weights"],
        })
    return described


def _active(spot):
    players = []
    hero = spot.get("hero") if isinstance(spot.get("hero"), dict) else {}
    if hero.get("position"):
        players.append({"position": hero.get("position"), "name": hero.get("name"), "hero": True})
    opponents = spot.get("active_opponents")
    if not isinstance(opponents, list):
        opponents = spot.get("opponents") or []
    for opponent in opponents:
        if (not isinstance(opponent, dict) or opponent.get("folded")
                or opponent.get("status") == "pause_stack_masqué" or not opponent.get("position")):
            continue
        players.append({
            "position": opponent.get("position"),
            "name": opponent.get("name"),
            "hero": False,
        })
    return players


def _ordered(state):
    known = [position for position in _ORDER if position in state]
    rest = [position for position in state if position not in known]
    return known + rest


def _label(player):
    name = str(player.get("name") or "").strip()
    if len(name) > 24:
        name = name[:24]
    who = "HÉROS" if player.get("hero") else name
    return f"{who} {player['position']}".strip()


def _roles(actions):
    roles = {}
    raises = []
    for action in actions:
        if action.get("street") != "preflop":
            continue
        position = action.get("position")
        kind = action.get("action")
        if not position or position in roles and kind not in ("bet", "raise"):
            continue
        try:
            total = float(action.get("total_to_bb") or 0)
        except (TypeError, ValueError):
            total = 0.0
        if kind in ("bet", "raise"):
            if position in _BLINDS and total <= 1.05 and position not in raises:
                continue
            raises.append(position)
            roles[position] = {1: "ouverture", 2: "3bet"}.get(len(raises), "4bet")
        elif kind == "call":
            roles[position] = "limp" if not raises else "call"
        elif kind == "check":
            roles.setdefault(position, "blinde")
    return roles


def _added(action, already):
    if isinstance(action.get("added_bb"), (int, float)) and not isinstance(action.get("added_bb"), bool):
        return max(0.0, float(action["added_bb"]))
    try:
        total = float(action.get("total_to_bb") or 0)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, total - already)


def _parsed_cards(board):
    cards = []
    for card in board or []:
        if not isinstance(card, str) or len(card) < 2:
            continue
        rank = _RANK.get(card[:-1].upper())
        suit = card[-1].upper()
        if rank and suit in "SHDC":
            cards.append((rank, suit))
    return cards


def board_features(board):
    """Hauteur, suite, couleur, paire, overcards. None sous trois cartes."""
    cards = _parsed_cards(board)
    if len(cards) < 3:
        return None
    ranks = [rank for rank, _suit in cards]
    suits = [suit for _rank, suit in cards]
    suit_max = max(suits.count(suit) for suit in set(suits))
    if any(ranks.count(rank) >= 3 for rank in set(ranks)):
        paired = "brelan"
    elif len(ranks) != len(set(ranks)):
        paired = "pairé"
    else:
        paired = "dépairé"
    if suit_max >= 3:
        suit = "monotone"
    elif suit_max == 2:
        suit = "bicolore"
    else:
        suit = "arc-en-ciel"
    distinct = sorted(set(ranks))
    if 14 in distinct and any(rank <= 5 for rank in distinct) and not any(5 < rank < 14 for rank in distinct):
        distinct = sorted({1 if rank == 14 else rank for rank in distinct})
    high = max(ranks)
    if high >= 14:
        height = "as"
    elif high >= 13:
        height = "roi"
    elif high >= 12:
        height = "dame"
    elif high >= 10:
        height = "broadway"
    elif high >= 8:
        height = "moyenne"
    else:
        height = "basse"
    straight = "déconnecté"
    if len(distinct) >= 2:
        gaps = [distinct[index + 1] - distinct[index] for index in range(len(distinct) - 1)]
        span = distinct[-1] - distinct[0]
        if len(distinct) >= 3 and span <= 2:
            straight = "suite forte"
        elif len(distinct) >= 3 and span <= 4:
            straight = "suite"
        elif any(gap <= 4 for gap in gaps):
            straight = "ventre"
    return {
        "height": height,
        "straight": straight,
        "suits": suit,
        "paired": paired,
        "overcards": sum(1 for rank in ranks if rank >= 13),
    }


def board_texture(board):
    """Étiquette courte, dérivée des traits fins. Approximation, pas un solveur."""
    features = board_features(board)
    if not features:
        return None
    straight = features["straight"] in ("suite", "suite forte")
    if features["paired"] == "brelan":
        return "brelan"
    if features["paired"] == "pairé" and features["suits"] == "monotone":
        return "pairé monotone"
    if features["paired"] == "pairé":
        return "pairé"
    if features["suits"] == "monotone" and straight:
        return "monotone tirage"
    if features["suits"] == "monotone":
        return "monotone"
    if features["suits"] == "bicolore" and straight:
        return "tirage"
    if straight:
        return "connecté"
    if features["suits"] == "bicolore":
        return "bicolore"
    return "sec"


def _feature_phrase(features):
    if not features:
        return ""
    return (
        f"hauteur {features['height']}, {features['straight']}, {features['suits']}, "
        f"{features['paired']}, overcards {features['overcards']}"
    )


def _product(*groups):
    out = [1.0, 1.0, 1.0, 1.0, 1.0]
    for group in groups:
        out = [left * right for left, right in zip(out, group)]
    return tuple(out)


def _board_role_factors(role, features):
    over = features["overcards"]
    shared = _product(
        _SUIT_FACTOR[features["suits"]],
        _STRAIGHT_FACTOR[features["straight"]],
        _PAIR_FACTOR[features["paired"]],
        _HEIGHT_FACTOR[features["height"]],
        (1 + 0.06 * over, 1.0, 0.92 ** over if over else 1.0, 1.0, 1 + 0.14 * over),
    )
    raiser = role in ("ouverture", "3bet", "4bet")
    caller = role in ("call", "limp", "blinde")
    if raiser and features["height"] in ("as", "roi"):
        role_factor = (0.72, 0.88, 0.82, 1.12, 1.55 + 0.12 * over)
    elif caller and features["height"] in ("as", "roi"):
        role_factor = (1.45, 1.18, 0.90, 0.75, 0.52)
    elif raiser and features["height"] in ("basse", "moyenne"):
        role_factor = (1.35, 0.95, 1.08, 0.82, 0.68)
    elif caller and features["height"] in ("basse", "moyenne"):
        role_factor = (0.78, 1.18, 1.12, 1.18, 1.08)
    else:
        role_factor = (1.0, 1.0, 1.0, 1.0, 1.0)
    return _product(shared, role_factor)


def _tilt(weights, factors):
    tilted = _normalize([weight * factor for weight, factor in zip(weights, factors)])
    return tilted or list(weights)


def _action_likelihood(kind, size, street, row, position, texture=None):
    """Relative action likelihood by hand family; heuristic, not empirically calibrated."""
    like = list(_likelihood(kind, size))
    tilt_kind = "bet" if kind == "raise" else kind
    tilt = _ACTION_TILT.get((tilt_kind, texture))
    if tilt:
        like = [factor * extra for factor, extra in zip(like, tilt)]
    source = None
    if row is not None:
        like, source = _deviate(like, kind, street, row, position)
    return like, source


def _apply_family_likelihood(prior, likelihood):
    return _normalize([weight * factor for weight, factor in zip(prior, likelihood)]) or list(prior)


def _likelihood(kind, size):
    size = 0.0 if size < 0 else 1.0 if size > 1 else size
    if kind == "check":
        return (0.75, 0.80, 0.55, 0.60, 0.35)
    if kind in ("bet", "raise"):
        return (
            0.70 * (1 - 0.65 * size),
            0.25 * (1 - 0.80 * size),
            0.55 * (1 - 0.25 * size),
            0.40 * (1 - 0.35 * size),
            0.50 + 0.45 * size,
        )
    return (
        0.15 * (1 - 0.70 * size),
        0.45 * (1 - 0.40 * size),
        0.60,
        0.55,
        0.35 + 0.25 * size,
    )


def _row_for(player, stats):
    rows = [row for row in stats or [] if isinstance(row, dict)]
    if player.get("name"):
        named = [row for row in rows if row.get("name") == player["name"]]
        if named:
            return named[0]
    if player.get("hero"):
        return None
    positional = [row for row in rows if row.get("position") == player["position"]]
    return positional[0] if len(positional) == 1 else None


def _deviate(like, kind, street, row, position):
    note = _note_text(row)
    used = None
    if kind in ("bet", "raise"):
        pair = _pair(row, position, _AGGRESSION.get(street, ()))
        if pair and pair[1] >= LOW_SAMPLE_OPPORTUNITIES:
            rate = pair[0] / pair[1]
            like[0] *= max(0.45, min(1.7, 0.55 + rate))
            used = f"écart {_AGGRESSION[street][0]} {pair[0]}/{pair[1]}"
            if _has(note, _NIT):
                like[0] *= 0.45
                like[1] *= 0.70
                like[4] *= 1.60
                used += " et note"
            elif _has(note, _BLUFF):
                like[0] *= 1.35
                used += " et note"
    elif kind == "call":
        pair = _pair(row, position, _CONTINUE.get(street, ()))
        if pair and pair[1] >= LOW_SAMPLE_OPPORTUNITIES:
            rate = pair[0] / pair[1]
            factor = max(0.45, min(1.6, 1.15 - 0.7 * rate))
            like[0] *= factor
            like[1] *= factor
            used = f"écart {_CONTINUE[street][0]} {pair[0]}/{pair[1]}"
            if _has(note, _STATION):
                like[1] *= 1.35
                used += " et note"
    return like, used


def _pair(row, position, names):
    positional = {}
    overall = {}
    counts = row.get("counts") if isinstance(row.get("counts"), dict) else {}
    for name in names:
        pair = _valid_count(counts.get(name))
        if pair:
            positional[name] = pair
    for line in row.get("lines") or []:
        match = _LINE.search(str(line))
        if not match or match.group("stat") not in names:
            continue
        pair = (int(match.group("k")), int(match.group("n")))
        if pair[1] <= 0 or pair[0] > pair[1]:
            continue
        target = positional if match.group("where") == position else overall
        target.setdefault(match.group("stat"), pair)
    for name in names:
        if name in positional:
            return positional[name]
    for name in names:
        if name in overall:
            return overall[name]
    return None


def _valid_count(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    hits, total = value
    if isinstance(hits, bool) or isinstance(total, bool):
        return None
    if not isinstance(hits, int) or not isinstance(total, int):
        return None
    if total <= 0 or hits < 0 or hits > total:
        return None
    return hits, total


def _note_text(row):
    parts = []
    if isinstance(row.get("note"), str):
        parts.append(row["note"])
    for item in row.get("notes") or []:
        if isinstance(item, dict) and isinstance(item.get("note"), str):
            parts.append(item["note"])
    return " ".join(parts).lower()


def _has(text, words):
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def _source(sources):
    if not sources:
        return "prior heuristique, non calibré"
    return sources[-1]


def _normalize(weights):
    total = sum(weights)
    if total <= 0:
        return None
    return [weight / total for weight in weights]


def _width(weights):
    total = sum(weight * weight for weight in weights)
    if total <= 0:
        return float(len(FAMILIES))
    return 1.0 / total


def recommend_line(spot, rows, stats=None, equity=None):
    """Ligne et taille à partir de l'équité du combo et de l'exploit documenté."""
    limits = spot.get("limits") if isinstance(spot.get("limits"), dict) else {}
    to_call = _number(limits.get("to_call_bb"), spot.get("to_call_bb"))
    pot = _number(spot.get("pot_bb"), 0.0)
    facing = to_call > 0.05
    hero = next((row for row in rows if str(row.get("label") or "").startswith("HÉROS")), None)
    villains = [row for row in rows if row is not hero]
    exploit = _exploit_kind(spot, villains, stats)
    multi = len(villains) > 1
    if equity is None:
        if facing and limits.get("can_fold", True):
            return "Ligne : fold (équité indisponible)."
        return "Ligne : check (équité indisponible)."
    if facing:
        return _line_facing(equity, exploit, to_call, pot, limits)
    return _line_betting(equity, exploit, pot, limits, multi)


def _number(value, default):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return float(default or 0)
    return float(value)


def _exploit_kind(spot, villains, stats):
    """Nit, station ou bluff seulement avec un compteur d'au moins 10 occasions."""
    street = spot.get("street")
    if street not in _AGGRESSION:
        return None
    for villain in villains:
        player = {"name": _villain_name(villain), "position": villain.get("position"), "hero": False}
        row = _row_for(player, stats)
        if row is None:
            continue
        note = _note_text(row)
        folded = _pair(row, villain.get("position"), _CONTINUE[street])
        bet = _pair(row, villain.get("position"), _AGGRESSION[street])
        samples = [pair for pair in (folded, bet) if pair and pair[1] >= LOW_SAMPLE_OPPORTUNITIES]
        if not samples:
            continue
        fold_rate = folded[0] / folded[1] if folded and folded[1] >= LOW_SAMPLE_OPPORTUNITIES else None
        bet_rate = bet[0] / bet[1] if bet and bet[1] >= LOW_SAMPLE_OPPORTUNITIES else None
        if _has(note, _NIT) or (fold_rate is not None and fold_rate >= 0.60):
            return "nit"
        if _has(note, _STATION) or (fold_rate is not None and fold_rate <= 0.35):
            return "station"
        if _has(note, _BLUFF) and bet_rate is not None and bet_rate >= 0.70:
            return "bluff"
    return None


def _villain_name(row):
    label = str(row.get("label") or "")
    position = str(row.get("position") or "")
    if label.endswith(" " + position):
        return label[: -(len(position) + 1)].strip()
    return label.strip()


def _line_facing(equity, exploit, to_call, pot, limits):
    price = to_call / (pot + to_call) if pot + to_call > 0 else 1.0
    need = price
    if exploit == "nit":
        need += 0.12
    elif exploit == "station":
        need -= 0.05
    elif exploit == "bluff":
        need -= 0.06
    can_fold = bool(limits.get("can_fold", True))
    can_call = bool(limits.get("can_call", True))
    text = f"équité {equity} %"
    if equity >= need * 100:
        why = f"{text}, au-dessus de la cote"
        if exploit == "nit":
            why += ", malgré le nit"
        return _legal(f"Ligne : suivi ({why}).", "call", can_call, can_fold)
    why = f"{text}, sous la cote"
    if exploit == "nit":
        why += ", nit documenté"
    return _legal(f"Ligne : fold ({why}).", "fold", can_fold, can_call)


def _line_betting(equity, exploit, pot, limits, multi):
    can_check = bool(limits.get("can_check", True))
    can_bet = bool(limits.get("can_bet", True))
    text = f"équité {equity} %"
    if exploit == "station":
        if equity >= 62:
            return _bet(0.75, f"{text}, value contre une station", pot, limits, can_bet, can_check)
        return _check_or(f"Ligne : check ({text}, pas de bluff contre une station).", can_check, can_bet)
    if exploit == "nit":
        if multi and equity < 55:
            return _check_or(f"Ligne : check ({text}, multiway).", can_check, can_bet)
        return _bet(0.33, f"{text}, petite mise, nit qui fold", pot, limits, can_bet, can_check)
    if multi and equity < 64:
        return _check_or(f"Ligne : check ({text}, multiway, équité insuffisante).", can_check, can_bet)
    if equity >= 68:
        return _bet(0.66, f"{text}, value", pot, limits, can_bet, can_check)
    if equity >= 48:
        return _bet(0.33, f"{text}, mise fine", pot, limits, can_bet, can_check)
    return _check_or(f"Ligne : check ({text}, sous le seuil de mise).", can_check, can_bet)


def _legal(text, kind, allowed, other):
    if allowed:
        return text
    if other and kind == "fold":
        return "Ligne : suivi (fold interdit)."
    if other:
        return "Ligne : fold (suivi interdit)."
    return "Ligne : check."


def _check_or(text, can_check, can_bet):
    if can_check or not can_bet:
        return text
    return _bet(0.33, "check interdit", 0, {}, can_bet, False)


def _bet(fraction, why, pot, limits, can_bet, can_check):
    if not can_bet:
        return _check_or(f"Ligne : check ({why}, mise interdite).", can_check, False)
    base = pot if pot > 0 else 1.0
    amount = round(base * fraction, 2)
    high = limits.get("max_total_bb")
    low = limits.get("min_bet_to_bb")
    if isinstance(high, (int, float)) and not isinstance(high, bool):
        amount = min(amount, float(high))
    if isinstance(low, (int, float)) and not isinstance(low, bool):
        amount = max(amount, float(low))
    amount = round(amount, 2)
    percent = int(round(fraction * 100))
    return f"Ligne : mise {amount:.2f} BB, {percent} % du pot ({why})."
